"""Mac-initiated channel for the HA viewer. Never open a port or use a Cherry session."""
import argparse
import getpass
import http.client
import json
from pathlib import Path
import re
import secrets
import subprocess
import time

from assistant.evaluation import map_field_turn as field
from assistant.map import queries, rainmapper_read as api
from rainmapper_core import mushroom_map_assistant as protocol

ROOT = Path(__file__).resolve().parents[2]
VOICE = ROOT / "local/runtime/map-assistant"
SETTINGS = VOICE / "ha-bridge.json"
READERS = {"registros": queries.records, "observaciones": queries.summary, "condiciones": queries.conditions}
ERRORS = (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError,
          http.client.HTTPException, subprocess.SubprocessError, api.Unavailable)


def transcribe(raw, lang):
    import base64
    if lang != "es" or not 16000 <= len(raw) <= protocol.PCM_LIMIT or len(raw) % 2:
        raise ValueError
    data = {"id": 1, "lang": lang, "pcm": base64.b64encode(raw).decode()}
    result = subprocess.run([VOICE/"venv/bin/python", "-B", ROOT/"assistant/map/transcribe.py",
                             VOICE/"ggml-small.bin"], input=(json.dumps(data)+"\n").encode(),
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True, timeout=14)
    return {"text": json.loads(result.stdout)["text"]}


def healthy():
    conn = http.client.HTTPConnection("127.0.0.1", 9931, timeout=2)
    try:
        models = field.local.request(conn, "/v1/models")["data"]
        return len(models) == 1 and Path(models[0]["id"]).name == field.local.MODEL
    finally:
        conn.close()


def compute(action, body, exchange):
    if action == "transcribe":
        return transcribe(body, "es")
    data = json.loads(body)
    if action == "forecast":
        return {"analysis": field.forecast_note(data)}
    if action == "suggest-species":
        from rainmapper_core.mushroom_map_read import ALIASES
        return {"suggestion": field.suggest_species(data["species"], data["profiles"], ALIASES)}
    if action != "interpret":
        raise ValueError

    def read(name, args):
        def get(path, **params):
            if path not in (api.OBSERVATIONS, api.RECORDS, api.CONDITIONS):
                raise ValueError
            return exchange({"read": path.rsplit("/", 1)[1], "params": params})
        extra = {"detalle": False} if name == "condiciones" else (
            {"ficha": True} if name == "registros" and args.get("ultima") else {})
        return queries.run(lambda: READERS[name](**args, **extra, reader=get))

    plan = field.interpret(data, reader=read, progress=lambda text: exchange({"evidence":text}))
    return {"plan": plan}


class Rejected(Exception):
    pass


class Connection:
    def __init__(self, host, port, key):
        self.host, self.port, self.key = host, port, key

    def post(self, action, data, ticket=""):
        body = protocol.encode(data)
        if len(body) > protocol.TEXT_LIMIT:
            raise ValueError
        conn = http.client.HTTPConnection(self.host, self.port, timeout=protocol.POLL_SECONDS + 5)
        try:
            conn.request("POST", protocol.PREFIX + action, body, {
                "Authorization": "Bearer " + self.key, "Content-Type": "application/json", "X-Turn": ticket})
            response = conn.getresponse()
            if response.status == 204:
                return None
            if response.status != 200:
                raise Rejected(response.status)
            method = response.getheader("X-Action", "")
            limit = protocol.PCM_LIMIT if method == "transcribe" else protocol.reads.LIMIT
            if response.length is None or response.length > limit:
                raise ValueError
            return response.getheader("X-Turn"), method, response.read()
        finally:
            conn.close()

    def once(self):
        voice = (VOICE/"venv/bin/python").is_file() and (VOICE/"ggml-small.bin").is_file()
        job = self.post("poll", {"voice": voice})
        if job is None:
            return
        ticket, action, body = job
        if not re.fullmatch(r"[a-zA-Z0-9_-]{32}", ticket):
            raise ValueError

        def exchange(data):
            return json.loads(self.post("exchange", data, ticket)[2])

        exchange({"accepted": True})
        try:
            result = compute(action, body, exchange)
            event = {"result": result}
            if len(protocol.encode(event)) > protocol.TEXT_LIMIT:
                raise ValueError
        except field.local.ModelBusy:
            event = {"error":"busy"}
        except (ValueError, KeyError, TypeError):
            event = {"error":"unclear"}
        except ERRORS:
            event = {"error":"offline"}
        exchange(event)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair", action="store_true", help="Vincular con Home Assistant por Tailscale")
    options = parser.parse_args()
    if options.pair:
        peer, _ = api.homeassistant()
        SETTINGS.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if SETTINGS.exists():
            raise SystemExit("Ya hay un vínculo. Retira la clave en HA y el fichero ha-bridge.json para renovarlo.")
        key = getpass.getpass("Clave de HA (Intro para generar una nueva): ").strip()
        if not key:
            key = secrets.token_urlsafe(32)
        if not re.fullmatch(r"[a-zA-Z0-9_-]{43,96}", key):
            raise SystemExit("Clave inválida. Usa una clave aleatoria de 43 a 96 caracteres.")
        with SETTINGS.open("x") as stream:
            SETTINGS.chmod(0o600)
            json.dump({"peer":peer, "key":key}, stream)
        subprocess.run(["/usr/bin/pbcopy"], input=key.encode(), check=True)
        print("Clave copiada. Pégala en map_assistant_token de Rainmapper y vacía el portapapeles.")
        return
    if not SETTINGS.is_file() or SETTINGS.stat().st_mode & 0o077:
        raise SystemExit("Primero vincula el Mac con --pair. El fichero de configuración debe ser privado.")
    settings = json.loads(SETTINGS.read_bytes())
    state = None
    while True:
        try:
            peer, ip = api.homeassistant()
            if settings["peer"] != peer:
                raise SystemExit("El destino de Tailscale ha cambiado. Revisa la vinculación.")
            if not healthy():
                raise OSError
            if state != "active":
                print("Qwen disponible. Conectando con Rainmapper por Tailscale…", flush=True)
                state = "active"
            link = Connection(ip, 8099, settings["key"])
            until = time.monotonic() + 45
            while time.monotonic() < until:
                link.once()
                if not healthy():
                    raise OSError
            continue
        except Rejected as exc:
            if exc.args[0] == 409:
                time.sleep(.25)
                continue
            if exc.args[0] in (401,403,404):
                raise SystemExit("Revisa la versión de Rainmapper y la clave del asistente en HA.")
        except ERRORS:
            pass
        if state != "offline":
            print("Esperando a Qwen y Rainmapper…", flush=True)
            state = "offline"
        time.sleep(5)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
