"""Opt-in Mac integration test with temporary login and the local snapshot."""
import argparse
from http.client import HTTPConnection
import json
from pathlib import Path
import secrets
import sys
import tempfile
from threading import Thread
from time import monotonic
import wave

from . import map_private as preview
from .map_private_password import profile


def check(wav=None, qwen=False):
    sys.path.insert(0, str(preview.ROOT/"rainmapper-app/app"))
    import web_server as web
    secret = secrets.token_urlsafe()
    with tempfile.TemporaryDirectory() as tmp:
        store = Path(tmp)/"account.json"
        user = dict(profile(), password=web.hash_password(secret))
        def save():
            store.write_text(json.dumps({"users":[user]}))
            store.chmod(0o600)
        save()
        with preview.viewer(store) as handler, preview.server(handler) as httpd:
            Thread(target=httpd.serve_forever, daemon=True).start()
            auth = {"Origin":httpd.origin}
            def request(path, body=None, want=200, headers=None):
                connection = HTTPConnection(*httpd.server_address, timeout=60)
                start = monotonic()
                try:
                    if isinstance(body, dict):
                        body = json.dumps(body).encode()
                    connection.request("POST" if body is not None else "GET", path, body=body,
                                       headers=auth if headers is None else headers)
                    response = connection.getresponse()
                    if response.getheader("Content-Type") == "application/x-ndjson":
                        first = response.readline()
                        print("Primer dato verificado", round(monotonic()-start, 2), "s", flush=True)
                        raw = response.read()
                        if path.startswith(preview.BASE+"/read/map-forecast?"):
                            assert json.loads(first)["result"]["consulta"] == "forecast"
                            assert json.loads(raw)["analysis"]
                            print(json.loads(raw)["analysis"], flush=True)
                        else:
                            assert json.loads(first)["evidence"] == json.loads(raw)["plan"]["args"]["texto"]
                    else:
                        raw = response.read()
                    print(path.split("?")[0], response.status, len(raw), round(monotonic()-start, 2), "s", flush=True)
                    assert response.status == want
                    if want == 200 and "json" in response.getheader("Content-Type",""):
                        return json.loads(raw.splitlines()[-1])
                finally:
                    connection.close()
            base = preview.BASE
            record = base+"/read/map-records?species=Lactarius+deliciosus"
            request(record, want=401)
            request("/assistant-preview/interpret", {}, 401)
            suggest = "/assistant-preview/suggest-species"
            request(suggest, {"species":"Marsot"}, 401)
            request("/auth/login", {}, 403, {})
            request("/auth/login", {"username":"other"}, 401)
            result = request("/auth/login", dict(username=preview.NAME,password=secret,device_id="fixture"))
            auth.update({"Authorization":"Bearer "+result["session_token"],"X-Rainmapper-Device":"fixture"})
            assert request("/auth/session", {})["user"]["can_use_map_assistant"]
            request("/admin", want=404)
            request(base+"/query", {}, 404)
            request(preview.VIEW+"data/source_status.json")
            request(preview.VIEW+"data/01d.geojson")
            request(base+"/capabilities")
            request(base+"/observations/species")
            request(suggest, {"species":"Marsot","lat":42}, 422)
            data = request(record)
            assert data["puntos"][0]["point"]
            print("Última observación",data["puntos"][0]["fecha"])
            from urllib.parse import urlencode
            point = data["puntos"][0]
            detail = request(base+"/observations/detail?"+urlencode(
                dict(id=point["id"], revision=data["revision"], lang="es")))
            assert detail["observation"]["coordinates"] == point["point"]
            for query in ("site?place=alinya","forecast?date=today&species=Lactarius+deliciosus",
                          "conditions?species=Cantharellus+lutescens&days=15&place=berga&radius=30"):
                data = request(base+"/read/map-"+query)
                print("Ubicaciones", len(data.get("puntos",data.get("ejemplos",[]))))
            if wav:
                with wave.open(wav) as audio:
                    assert (audio.getnchannels(),audio.getframerate(),audio.getsampwidth()) == (1,16000,2)
                    text = request("/assistant-preview/transcribe",audio.readframes(audio.getnframes()),
                                   headers={**auth,"X-Assistant-Language":"es"})["text"]
                    assert text
                    print(text)
            if qwen:
                request("/assistant-preview/warmup", {})
                data = dict(text="¿Cuándo fue la última salida por Lactarius deliciosus?",phase="start",selected=0,
                            lang="es",species=None,day=None,radius=30,zones=[])
                question = dict(data, text="¿Cuál ha sido la última observación de Llanegas?")
                request("/assistant-preview/interpret", question, 400)
                name = request(suggest, {"species":"Llanegas"})["suggestion"]["scientific"]
                assert name == "Hygrophorus latitabundus"
                question["text"] = question["text"].replace("Llanegas", name)
                assert name in request("/assistant-preview/interpret", question)["plan"]["args"]["texto"]
                question = dict(data, text="¿Dónde puedo ir a buscar Lactarius deliciosus mañana?")
                plan = request("/assistant-preview/interpret", question)["plan"]
                assert plan["tool"] == "buscar"
                assert plan["args"] == {"especie":"Lactarius deliciosus","dia":"mañana"}
                forecast = base+"/read/map-forecast?"
                general = dict(data, text="¿Qué especies tienen predicción favorable para mañana?")
                result = request("/assistant-preview/interpret", general)["plan"]
                assert result == {"tool":"buscar","args":{"dia":"mañana","todas":True}}, result
                for params in ("date=tomorrow", "date=tomorrow&species=Hygrophorus+latitabundus"):
                    msg = request(forecast+params, headers={**auth, "X-Assistant-Explain":"1"})
                    assert msg["analysis"]
                for day in ("tomorrow", "today"):
                    response = request(forecast+urlencode({"species":plan["args"]["especie"],"date":day}))
                    assert response["especie_solicitada"] == "lactarius_deliciosus"
                    print("Predictor", response["fecha"], response["estado"], response["favorables"],
                          len(response["puntos"]), flush=True)
                    if response["estado"] == "fuera_temporada":
                        assert not response["puntos"]
                question = dict(data, text="Observaciones de Marsot.")
                plan = request("/assistant-preview/interpret", question)["plan"]
                assert plan["tool"] == "mostrar_registros" and plan["args"]["especie"].casefold() == "marsot"
                records = base+"/read/map-records?"
                request(records+urlencode({"species":plan["args"]["especie"]}), want=400)
                candidate = request(suggest, {"species":plan["args"]["especie"]})["suggestion"]
                assert candidate == {"scientific":"Hygrophorus marzuolus","names":["Marçot","Marzuelo"]}
                confirmed = request(records+urlencode({"species":candidate["scientific"]}))
                assert confirmed["especie"] == candidate["scientific"]
                print("Marçot confirmado", confirmed["registros"], len(confirmed["puntos"]), flush=True)
                question = dict(data, text="Muéstrame Rovellón 2026.")
                plan = request("/assistant-preview/interpret", question)["plan"]
                assert plan["tool"] == "mostrar_registros" and plan["args"]["anio"] == 2026
                species = plan["args"]["especie"]
                assert species.casefold() == "rovellón"
                request(records+urlencode({"species":species,"year":2026}), want=400)
                candidate = request(suggest, {"species":species})["suggestion"]
                assert candidate["scientific"] == "Lactarius deliciosus"
                confirmed = request(records+urlencode({"species":candidate["scientific"],"year":2026}))
                assert confirmed["registros"] >= len(confirmed["puntos"]) > 0
                assert all(row["fecha"].startswith("2026-") for row in confirmed["puntos"])
                print("Rovelló 2026 confirmado", confirmed["registros"], len(confirmed["puntos"]), flush=True)
                result = request("/assistant-preview/interpret", data)
                assert result["plan"]["tool"] == "lectura" and "registro" in result["plan"]["args"]
                for phrase in ("¿En qué meses se suelen coger Lactarius deliciosus, según las observaciones que tenemos?",
                               "en que meses se suelen coger Lactarius deliciosus segun las observaciones que tenemos?"):
                    answer = request("/assistant-preview/interpret", dict(data, text=phrase))["plan"]["args"]
                    assert answer["historial"] == {"especie":"Lactarius deliciosus"}
                    assert "septiembre 27/4" in answer["texto"] and "64" in answer["texto"]
                    print(answer["analisis"], flush=True)
                for phrase in ("del mes de noviembre", "durante el mes de noviembre"):
                    question = dict(data, text=f"Muéstrame Observaciones de Rovellons {phrase}.")
                    plan = request("/assistant-preview/interpret", question)["plan"]
                    assert plan["tool"] == "mostrar_registros"
                    args = plan["args"]
                    assert {k:v.casefold() for k,v in args.items()} == dict(especie="rovellons", mes="noviembre")
                for year in ("", "&year=2026"):
                    rows = request(base+"/read/map-records?species=Lactarius+deliciosus&month=11"+year)
                    assert rows["registros"] >= len(rows["puntos"]) > 0
                    assert all(p["fecha"][5:7] == "11" and (not year or p["fecha"][:4] == "2026")
                               for p in rows["puntos"])
                    print("Noviembre", year or "todos", rows["registros"], len(rows["puntos"]))
            user["can_use_observations_map"] = False
            save()
            request(record, want=403)
            request(base+"/read/map-forecast?species=Lactarius+deliciosus&date=tomorrow", want=403)
            request(base+"/read/map-forecast?date=tomorrow", want=403, headers={**auth,"X-Assistant-Explain":"1"})
            request(suggest, {"species":"Marsot"}, 403)
            user["can_use_map_assistant"] = False
            save()
            request("/assistant-preview/warmup", {}, 403)
            request("/auth/logout", {})
            request("/auth/session", {}, 401)
            httpd.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--wav")
    parser.add_argument("--qwen", action="store_true")
    check(**vars(parser.parse_args()))
