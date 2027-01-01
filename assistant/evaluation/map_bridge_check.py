"""Opt-in local test. Docker container has disposable accounts, no production credentials."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
import json
from pathlib import Path
import secrets
import subprocess
import sys
import time
from urllib.parse import urlencode
import wave

from assistant.map import bridge
from .map_ha_local import FILES, image_args


SERVER = """
import json, os, sys, hashlib, secrets
from pathlib import Path
from http.server import ThreadingHTTPServer
import web_server as web
assert len(FILES) == len(sys.argv)-1
for name, digest in zip(FILES, sys.argv[1:]):
    assert hashlib.sha256((Path('/app')/name).read_bytes()).hexdigest() == digest, name
os.environ['RAINMAPPER_MAP_ASSISTANT_TOKEN'] = secrets.token_urlsafe(32)
web.USERS_JSON_PATH, web.DEVICES_PATH = Path('/tmp/users.json'), Path('/tmp/devices.json')
password = secrets.token_urlsafe()
users = {name:dict(username=name,role='free',password=web.hash_password(password),
    can_use_map_assistant='true',can_use_observations_map=access,can_use_known_sites_map=access,can_use_historical_map=access,
    can_use_prediction_map=access) for name,access in [('full','true'),('limited','false')]}
web.write_users(users)
server = ThreadingHTTPServer(('0.0.0.0',8099),web.RainmapperHandler)
auth={}
for name in users:
    code,data=web.login_user(name,password,'','local')
    assert code==200
    auth[name]={'Authorization':'Bearer '+data['session_token'],'X-Rainmapper-Device':data['device_id']}
print(json.dumps([os.environ['RAINMAPPER_MAP_ASSISTANT_TOKEN'],auth]),flush=True)
server.serve_forever()
"""


def check(port, key, users, wav):
    assert bridge.healthy()
    mac = bridge.Connection("127.0.0.1", port, key)
    prefix = bridge.protocol.PREFIX
    def request(action, body, who="full", want=200):
        headers = dict(users[who])
        path = prefix + action
        if isinstance(body, bytes):
            headers["X-Assistant-Language"] = "es"
        elif body is None:
            path = action
            headers["X-Assistant-Explain"] = "1"
        else:
            body = json.dumps(body).encode()
        conn = HTTPConnection("127.0.0.1",port,timeout=37)
        start = time.monotonic()
        try:
            conn.request("GET" if body is None else "POST",path,body,headers)
            res = conn.getresponse()
            raw = res.read(16385)
            print(action.split("?")[0], who, res.status, len(raw), round(time.monotonic()-start,2), "s", flush=True)
            assert res.status == want and len(raw) <= 16384, (res.status, want)
            return [json.loads(s) for s in raw.splitlines()]
        finally:
            conn.close()

    data = dict(text="¿En qué meses se suelen coger Lactarius deliciosus según las observaciones que tenemos?",
                lang="es", phase="start", species=None, day=None, radius=30, zones=[], selected=0)
    request("interpret",data,want=503)
    with ThreadPoolExecutor(1) as pool:
        def ready():
            j = pool.submit(mac.once)
            for _ in range(50):
                if request("warmup",{})[0]["online"]:
                    return j
                if j.done():
                    j.result()
                time.sleep(.05)
            raise AssertionError("Mac disconnected")

        def turn(*args, job=None, **kwargs):
            j = job or ready()
            result = request(*args, **kwargs)
            try:
                j.result(timeout=12)
            except bridge.Rejected as exc:
                assert kwargs.get("want") in (400,403) and exc.args[0] == 409
            return result
        if wav:
            with wave.open(wav) as audio:
                assert (audio.getnchannels(),audio.getframerate(),audio.getsampwidth()) == (1,16000,2)
                text = turn("transcribe",audio.readframes(audio.getnframes()))[0]["text"]
                assert "camagrocs" in text.lower(), text
        # Follow the viewer's two turns, including explicit confirmation of the catalog match.
        question = "observaciones de rovellon cerca de solsona"
        plan = turn("interpret", dict(data, text=question))[0]["plan"]
        assert plan["tool"] == "aclarar" and plan["args"]["motivo"] == "radio", plan
        assert plan["args"]["municipio"].casefold() == "solsona"
        plan = turn("interpret", dict(data, text=question+" — 20 km"))[0]["plan"]
        assert plan["tool"] == "mostrar_registros", plan
        args = plan["args"]
        assert args == dict(especie="rovellon", municipio=args["municipio"], radio_km=20), args
        assert args["municipio"].casefold() == "solsona"
        path = bridge.api.BASE+"/read/map-records?"
        params = dict(place=args["municipio"], radius=args["radio_km"], species=args["especie"])
        job = ready()
        assert request(path+urlencode(params), None, want=400)[0]["error"] == "unknown_species"
        suggestion = turn("suggest-species", {"species":params["species"]}, job=job)[0]["suggestion"]
        assert suggestion and suggestion["scientific"] == "Lactarius deliciosus", suggestion
        params["species"] = suggestion["scientific"]
        job = ready()
        request(path+urlencode(params), None, who="limited", want=403)
        records = request(path+urlencode(params), None)[0]
        assert records["registros"] == 18 and len(records["puntos"]) == 5
        latest = records["puntos"][0]
        detail = request(bridge.api.BASE+"/observations/detail?"+urlencode(
            dict(id=latest["id"], revision=records["revision"])), None)[0]
        assert detail["observation"]["coordinates"] == latest["point"]
        print("Solsona · 20 km · 18 registros · ficha verificada", flush=True)
        # A public reference point, never a user's GPS fix.
        nearby = dict(data, point=[2.17,41.39], text="Observaciones de cualquier especie del año 2026 "
                      "en un radio de 100 kilómetros desde mi ubicación.")
        response = turn("interpret",nearby,job=job)
        answer = response[-1]["plan"]["args"]
        assert response[0]["evidence"] == answer["texto"]
        assert all(term in answer["texto"] for term in ("100 km", "2026", "100 observaciones de 7 especies"))
        print(answer["texto"], answer.get("analisis"), flush=True)
        assert answer.get("analisis")
        turn("interpret",nearby,who="limited",want=403)
        missing = dict(data, text="¿Cuál ha sido la última observación de Llanegas?")
        problem = turn("interpret",missing,want=400)[0]
        assert problem["error"] == "unknown_species" and problem["species"].casefold() == "llanegas"
        suggested = turn("suggest-species",{"species":problem["species"]})[0]["suggestion"]
        assert suggested and suggested["scientific"] == "Hygrophorus latitabundus", suggested
        confirmed = dict(data, text=missing["text"].replace("Llanegas",suggested["scientific"]))
        assert "2026-10-08" in turn("interpret",confirmed)[0]["evidence"]
        response = turn("interpret",data)
        assert response[0]["evidence"] == response[-1]["plan"]["args"]["texto"]
        print("Historial, explicación:", bool(response[-1]["plan"]["args"].get("analisis")))
        turn("interpret",data,who="limited",want=403)
        text="¿Cuáles son las zonas donde hemos cogido robellones que están más cerca de mí? En un radio de 50 km desde mi ubicacion"
        plan = turn("interpret",dict(data,text=text))[0]["plan"]
        assert plan["tool"] == "zonas_hallazgos" and plan["args"].get("desde_punto") and plan["args"]["radio_km"] == 50, plan
        suggestion = turn("suggest-species",{"species":plan["args"]["especie"]})[0]["suggestion"]
        assert suggestion and suggestion["scientific"] == "Lactarius deliciosus", suggestion
        query = dict(species=suggestion["scientific"],point=[1.9,42],radius=50)
        request("findings",query,who="limited",want=403)
        request("findings",query,want=503)
        job = pool.submit(mac.once)
        result = request("findings",query)[0]
        distances = [p["distancia_km"] for p in result["puntos"]]
        assert distances and sorted(distances)==distances and max(distances)<=50
        print("Distancias",distances)
        forecast = bridge.api.BASE+"/read/map-forecast?date=tomorrow"
        request(forecast,None,who="limited",want=403)
        result = request(forecast,None)
        job.result(timeout=12)
        assert result[0]["result"]["consulta"]=="forecast" and result[1].get("analysis"), result[-1].keys()
        print("Paridad de imagen, permisos, puente, Qwen y Predictor OK")


def run():
    name = "rainmapper-link-"+secrets.token_hex(5)
    cmd = image_args(["--name",name,"-p","127.0.0.1::8099"])
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as container:
        try:
            container.stdin.write(("FILES="+repr(FILES)+"\n"+SERVER).encode())
            container.stdin.close()
            line = container.stdout.readline()
            if not line:
                raise RuntimeError("Container startup failed")
            key, users = json.loads(line)
            port = int(subprocess.check_output(["docker","port",name,"8099/tcp"]).split(b":")[-1])
            check(port,key,users,sys.argv[1] if len(sys.argv)>1 else None)
        finally:
            if container.poll() is None:
                subprocess.run(["docker","stop","-t","1",name],check=True,stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    run()
