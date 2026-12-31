"""Loopback-only Qwen plan inspector. No real account, tool invocation or conversation log."""
import asyncio
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import secrets
import time
import webbrowser

from assistant.map.interpret import check_slot, ModelBusy
from . import mcp_cases
from .mcp_plan import accepted_plan, connect, contract, decide, definitions, resolve_plan, REVIEW

HOST = "127.0.0.1:9932"
URL = "http://" + HOST
EXAMPLES = {
    ("transfer", "correccion"): "Cambiar la zona",
    ("acceptance", "Valls"): "Revisar la lluvia",
    ("acceptance", "boundary4"): "Detectar una fecha inventada",
    ("base", "salida"): "Combinar dos herramientas",
    ("base", "contraste"): "Comparar meses",
    ("transfer", "denegado"): "Sin permiso",
    ("acceptance", "Berga"): "Provar en català",
}


def examples():
    cases = {(t.suite, t.case): t for t in [*mcp_cases.regression(), *mcp_cases.acceptance()]}
    return [(label, cases[key]) for key, label in EXAMPLES.items()]


class Session:
    def __init__(self, trial):
        self.trial = trial
        self.history = []

    def turn(self, text, config, functions):
        if len(self.history) >= 24:
            raise ValueError("limit")
        history = [*self.history, dict(role="user", content=text)]
        client, model = connect()
        try:
            check_slot(client)
            start = time.monotonic()
            row = decide(client, model, config, history)
            questions = [m["content"] for m in history if m["role"] == "user"]
            row.update(resolve_plan(row, config, functions, questions, self.trial.account, self.trial.lang))
            row["total"] = round(time.monotonic()-start, 3)
        finally:
            client.close()
        # A free question can propose a valid read outside the selected synthetic dataset.
        if row.get("error"):
            row["error"] = ("Sin datos simulados para esos parámetros en este ejemplo. Puedes ver el plan de Qwen."
                            if row["error"] == "No matching synthetic reply" or row["error"].startswith("'")
                            else "Se ha bloqueado el plan por un error de validación.")
        self.history = [*history, dict(role="assistant", content=json.dumps(accepted_plan(row), ensure_ascii=False))]
        return row


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, value, status=200):
        page = isinstance(value, bytes)
        data = value if page else json.dumps(value, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", ("text/html" if page else "application/json") + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; "
                         "style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") != HOST:
            return self.send({}, 403)
        if self.path == "/":
            return self.send(Path(__file__).with_suffix(".html").read_bytes())
        if self.path == "/examples":
            return self.send(dict(prompt=self.server.config[0], review=REVIEW,
                                  examples=[dict(name=name, questions=[q for q, _, _ in t.turns])
                                            for name, t in self.server.cases]))
        self.send({}, 404)

    def do_POST(self):
        if (self.headers.get("Host") != HOST or self.headers.get("Origin") != URL
                or self.headers.get_content_type() != "application/json"):
            return self.send({}, 403)
        sessions = self.server.sessions
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= 8192:
                return self.send({}, 400)
            data = json.loads(self.rfile.read(n))
            token = data.get("session")
            if self.path == "/new" and 0 <= data["example"] < len(self.server.cases):
                sessions.pop(token, None)
                if len(sessions) >= 8:
                    sessions.popitem(last=False)
                token = secrets.token_urlsafe()
                sessions[token] = Session(self.server.cases[data["example"]][1])
                return self.send(dict(session=token))
            if self.path != "/turn" or token not in sessions:
                return self.send(dict(problem="Inicia una sesión nueva."), 400)
            text = data["text"].strip()
            if not 1 <= len(text) <= 500:
                return self.send(dict(problem="Escribe entre 1 y 500 caracteres."), 400)
            if len(sessions[token].history) >= 24:
                return self.send(dict(problem="Has llegado a 12 turnos. Inicia otra sesión."), 400)
            return self.send(sessions[token].turn(text, self.server.config, self.server.functions))
        except ModelBusy:
            self.send(dict(problem="Qwen está ocupado. Vuelve a probar en unos segundos."), 409)
        except (OSError, ValueError, TypeError, AttributeError, KeyError, IndexError):
            self.send(dict(problem="No se pudo completar el turno. Comprueba Qwen en el puerto 9931."), 400)


def main():
    tools = asyncio.run(definitions())
    with HTTPServer(("127.0.0.1", 9932), Handler) as server:
        server.cases = examples()
        server.config = contract(tools)
        server.functions = {t["function"]["name"]: t["function"] for t in tools}
        server.sessions = OrderedDict()
        print(URL, "· Ctrl+C para cerrar la demostración. Qwen seguirá activo.", flush=True)
        webbrowser.open(URL)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
