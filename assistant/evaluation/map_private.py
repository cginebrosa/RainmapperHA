"""Temporary authenticated field preview. Run on the Mac, never in the HA image."""
import argparse
from assistant.map.bridge import transcribe
from collections import deque
from contextlib import ExitStack, contextmanager
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import socket
import ssl
import subprocess
from tempfile import TemporaryDirectory
import threading
import time
from urllib.parse import urlencode, urlsplit

from assistant.map import queries
from . import map_field_turn as field
from .map_private_password import NAME, STORE, FLAGS
from .map_read_local import ROOT, local_copy

VIEW = "/protected/maplibre/"
BASE = queries.api.BASE
LIB = ROOT / "local/evidence/2026-09-27-observation-checks/observation-popup-layout"
READS = {"registros": (queries.records, {}),
         "observaciones": (queries.summary, {}),
         "condiciones": (queries.conditions, {"detalle": False})}
ACTIONS = {"lectura", "mostrar_registros", "zonas_hallazgos", "paginar", "buscar", "zoom", "volver", "voz", "reiniciar", "aclarar"}


class ReadFailure(Exception):
    """Carry the same public errors as the HA channel through the local reader."""


@contextmanager
def viewer(store=STORE):
    os.environ.update(RAINMAPPER_APP_VERSION="local-ha-ui", RAINMAPPER_MAP_ASSISTANT_DEMO="true",
                      RAINMAPPER_MAPLIBRE_OBSERVATIONS_MOBILE_ENABLED="true")
    with local_copy() as (web, ui, root):
        from rainmapper_core import mushroom_map_read as reads
        share = ROOT / "docker-data"
        assets = ROOT / "rainmapper_core/viewers/maplibre-viewer"
        web.PUBLIC_DATA_PATH = share/"PublicData"
        web.SOURCE_STATUS_PATH = share/"Data/source_status.json"
        web.MAPLIBRE_VIEWER_ASSETS_PATH = assets
        web.USERS_JSON_PATH = store
        web.DEVICES_PATH = root/"preview-devices.json"
        if store.stat().st_mode & 0o077 or set(web.read_users()) != {NAME}:
            raise ValueError("Revisa la cuenta de prueba y sus permisos")
        initial = store.stat().st_ino
        login_lock = threading.RLock()
        computing = threading.Lock()
        failures = deque()

        class Preview(web.RainmapperHandler):
            timeout = 15
            streaming = False

            def log_message(self, *args):
                pass

            def end_headers(self):
                self.send_header("Cache-Control", "private, no-store")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Permissions-Policy", "microphone=(self), geolocation=(self)")
                self.send_header("X-Content-Type-Options", "nosniff")
                super().end_headers()

            def send_bytes(self, status, content, content_type, headers=None):
                if self.path.partition("?")[0] == VIEW+"config.js" and status == 200:
                    content += (b"\nObject.assign(window.RAINMAPPER_CONFIG.predictionMap,"
                                b"{assistantField:true,assistantLocalVoice:true,assistantLocalQwen:true});\n")
                super().send_bytes(status, content, content_type, headers)

            def authenticated_user(self):
                with login_lock:
                    if store.stat().st_ino != initial:
                        return None
                    user = super().authenticated_user()
                    if user and user["username"] == NAME:
                        return user

            def login(self, data):
                with login_lock:
                    now = time.monotonic()
                    while failures and failures[0] < now - 60:
                        failures.popleft()
                    if len(failures) >= 6:
                        return self.send_json(429, {"ok": False})
                    failures.append(now)
                    if (store.stat().st_ino != initial or data.get("username") != NAME or
                            not isinstance(data.get("password"), str) or
                            not re.fullmatch(r"[\w-]{0,128}", data.get("device_id", ""))):
                        return self.send_json(401, {"ok": False})
                    code, body = web.login_user(NAME, data["password"], data.get("device_id", ""), "Mac preview")
                    if code == 200:
                        failures.pop()
                    self.send_json(code, body)

            def access(self):
                user = self.authenticated_user()
                if not user or user.get("can_use_map_assistant") is not True:
                    raise PermissionError
                return user

            def read(self, name, args, point=None):
                def get(path, **params):
                    if path not in (queries.api.OBSERVATIONS, queries.api.RECORDS, queries.api.CONDITIONS):
                        raise ValueError
                    code, payload = reads.dispatch(path.rsplit("/", 1)[1], urlencode(params), self.access(), False,
                                                   assistant=True, point=point)
                    self.access()
                    if code != 200:
                        raise ReadFailure(code, reads.read_error(code, payload, params))
                    return payload
                function, defaults = READS[name]
                if name == "registros" and args.get("ultima"):
                    defaults = {"ficha": True}
                return queries.run(lambda: function(**args, **defaults, reader=get))

            def stream_first(self, data):
                self.access()
                self.send_response(200)
                self.send_header("Content-Type", "application/x-ndjson")
                self.send_header("Connection", "close")
                self.end_headers()
                self.streaming = self.close_connection = True
                self.wfile.write((json.dumps(data, ensure_ascii=False)+"\n").encode())
                self.wfile.flush()

            def evidence(self, text):
                self.stream_first({"evidence": text})

            def forecast(self, query):
                code, result = reads.dispatch("map-forecast", query, self.access(), False)
                if code != 200:
                    return self.send_json(code, result)

                def check_access():
                    if not reads.contract.can_access(self.species_access()):
                        raise PermissionError

                check_access()
                self.stream_first({"result": result})
                if not computing.acquire(blocking=False):
                    return self.reply(429, {"error":"busy"})
                try:
                    note = field.forecast_note(result)
                    check_access()
                    self.reply(200, {"analysis":note})
                finally:
                    computing.release()

            def species_access(self):
                user = self.access()
                if user.get("can_use_observations_map") is not True:
                    raise PermissionError
                return user

            def suggest(self, data):
                from rainmapper_core.mushroom_read_places import valid_lookup
                user = self.species_access()
                if not isinstance(data, dict) or set(data) != {"species"} or not valid_lookup(data["species"]):
                    raise ValueError
                code, catalog = reads.dispatch("seasons", "", user, False)
                if code != 200:
                    raise ValueError
                suggestion = field.suggest_species(data["species"], catalog["perfiles"])
                self.species_access()
                return {"suggestion": suggestion}

            def reply(self, status, data):
                if self.streaming:
                    self.wfile.write(json.dumps(data, ensure_ascii=False).encode())
                else:
                    self.send_json(status, data)

            def assistant(self, path, body):
                self.access()
                if not computing.acquire(blocking=False):
                    return self.send_json(429, {"error":"busy"})
                try:
                    if path == "/assistant-preview/transcribe":
                        data = transcribe(body, self.headers.get("X-Assistant-Language"))
                    elif path == "/assistant-preview/warmup":
                        field.local.warmup(field.FIELD_TOOLS, prompt=field.PROMPT)
                        data = {"ok": True}
                    elif path == "/assistant-preview/suggest-species":
                        data = self.suggest(json.loads(body))
                    else:
                        request = json.loads(body)
                        point = request.pop("point", None)
                        plan = field.interpret(request, progress=self.evidence,
                                               reader=lambda name, args: self.read(name, args, point))
                        if plan["tool"] not in ACTIONS:
                            raise ValueError
                        data = {"plan":plan}
                    self.access()
                    self.reply(200, data)
                finally:
                    computing.release()

            def dispatch(self):
                post = self.command == "POST"
                path, _, query = self.path.partition("?")
                if self.headers.get_all("Host") != [self.server.authority] or len(query) > 2048:
                    return self.send_error(400)
                if post:
                    if self.headers.get("Origin") != self.server.origin or "Transfer-Encoding" in self.headers:
                        return self.send_error(403)
                    size = int(self.headers.get("Content-Length", 0))
                    if not 0 <= size <= (384000 if path == "/assistant-preview/transcribe" else 4096):
                        return self.send_error(413)
                    body = self.rfile.read(size)
                    if path == "/auth/login":
                        return self.login(json.loads(body))
                elif path == "/":
                    return self.redirect_to(VIEW+"index.html?assistant=demo")
                elif path.startswith(VIEW):
                    rel = path[len(VIEW):]
                    if not re.fullmatch(r"[\w.-]+|data/(?:\d{2}d\.geojson|source_status\.json)", rel):
                        return self.send_error(404)
                    if rel in ("maplibre.css", "maplibre.js", "assistant-qwen.js"):
                        folder = assets.parent/"prediction-map" if rel.startswith("assistant") else LIB
                        return self.send_bytes(200, (folder/rel).read_bytes(),
                                               "text/css" if rel.endswith(".css") else "application/javascript")
                    def page(html):
                        return html.replace("https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.", "maplibre.")
                    return ui.serve_viewer(self, rel, assets=assets, config_js=web.auth_required_config_js(),
                                           cache_bust=page)
                user = self.require_authentication()
                if not user:
                    return
                if path == "/auth/session":
                    return self.send_json(200, {"ok":True, "user":user})
                if path == "/auth/device-settings":
                    return self.send_json(200, {"ok":True, "settings":{}})
                if post and path == "/auth/logout":
                    with login_lock:
                        return self.logout_current_device()
                if post and path == BASE+"/assistant/findings":
                    status, payload = reads.findings(body, user)
                    self.species_access()
                    return self.send_json(status, payload)
                if post and path in {"/assistant-preview/"+a for a in ("warmup","interpret","transcribe","suggest-species")}:
                    return self.assistant(path, body)
                if not post and path == BASE+"/capabilities":
                    return self.send_json(200, {**{k:user[k] for k in FLAGS}, "contract":ui.contract.CONTRACT_ID,
                        "history_contract":ui.history.CONTRACT, "executors":{"local":False,"worker":False}})
                if (not post and path == BASE+"/read/map-forecast" and
                        self.headers.get("X-Assistant-Explain") == "1"):
                    return self.forecast(query)
                if not post and path in {BASE+p for p in ("/known-sites", "/observations/detail",
                        "/observations/species", "/observations/points", "/observations/photo",
                        "/read/map-records", "/read/map-site", "/read/map-forecast", "/read/map-conditions")}:
                    return ui.serve_api(self, path)
                self.send_error(404)

            def do_GET(self):
                try:
                    self.dispatch()
                except ReadFailure as exc:
                    self.reply(*exc.args)
                except PermissionError:
                    self.reply(403, {"error":"mapAccess"})
                except (ValueError, KeyError, TypeError, AttributeError):
                    self.reply(422, {"error":"unclear"})
                except TimeoutError:
                    self.reply(504, {"error":"timeout"})
                except field.local.ModelBusy:
                    self.reply(429, {"error":"busy"})
                except (OSError, subprocess.SubprocessError):
                    self.reply(503, {"error":"offline"})

            do_POST = do_GET

            def do_HEAD(self):
                self.send_error(405)

        yield Preview


class Server(ThreadingHTTPServer):
    rainmapper_listener_role = "web"

    def verify_request(self, request, address):
        return address[0] in self.allowed

    def process_request_thread(self, request, address):
        if self.tls:
            request.settimeout(10)
            try:
                request = self.tls.wrap_socket(request, server_side=True)
            except OSError:
                request.close()
                return
        super().process_request_thread(request, address)

    def handle_error(self, request, address):
        print("Error de conexión en el visor", flush=True)


def server(handler, address="127.0.0.1", port=0, *, tls=None, domain=None, allowed=()):
    if address != "127.0.0.1" and not (tls and domain and allowed):
        raise ValueError
    class Listener(Server):
        address_family = socket.AF_INET6 if ":" in address else socket.AF_INET
    httpd = Listener((address, port), handler)
    httpd.tls = tls
    httpd.allowed = set(allowed) | {address}
    httpd.authority = f"{domain or address}:{httpd.server_port}"
    httpd.origin = ("https://" if tls else "http://") + httpd.authority
    return httpd


def certificate(domain):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    with TemporaryDirectory() as tmp:
        crt, key = Path(tmp)/"mac.crt", Path(tmp)/"mac.key"
        subprocess.run(["tailscale","cert","--cert-file",crt,"--key-file",key,domain],
                       check=True, timeout=100, stdout=subprocess.DEVNULL)
        ctx.load_cert_chain(crt, key)
    return ctx


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--iphone", help="Nombre MagicDNS corto del único móvil autorizado")
    args = parser.parse_args()
    with ExitStack() as stack:
        handler = stack.enter_context(viewer())
        servers = [stack.enter_context(server(handler, port=8128))]
        if args.iphone:
            state = json.loads(subprocess.check_output(["tailscale","status","--json"]))
            suffix = state["CurrentTailnet"]["MagicDNSSuffix"]
            domain = state["Self"]["DNSName"].rstrip(".")
            if not state["CurrentTailnet"]["MagicDNSEnabled"] or domain not in state["CertDomains"]:
                raise ValueError("Falta HTTPS de Tailscale")
            phone, = [p for p in state["Peer"].values() if p["DNSName"].rstrip(".") == args.iphone+"."+suffix]
            ctx = certificate(domain)
            for address in state["Self"]["TailscaleIPs"]:
                servers.append(stack.enter_context(server(handler, address, 8443, tls=ctx, domain=domain,
                                                             allowed=phone["TailscaleIPs"])))
        for listener in servers:
            threading.Thread(target=listener.serve_forever, daemon=True).start()
            print(listener.origin+"/", flush=True)
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            for listener in servers:
                listener.shutdown()


if __name__ == "__main__":
    main()
