"""Single-use, in-memory rendezvous between the signed-in map and a private Mac.

Only an already waiting Mac can receive a turn. No user identity, credentials,
file paths or map markers cross the channel. The browser thread owns every read.
"""
from dataclasses import dataclass, field
import json
import os
import re
import secrets
from threading import Condition
from time import monotonic
from urllib.parse import urlencode

from . import mushroom_map_read as reads

PERMISSION = "can_use_map_assistant"
PREFIX = reads.contract.API_PATH + "/assistant/"
PCM_LIMIT = 12 * 16000 * 2
TEXT_LIMIT = 4096
POLL_SECONDS = 8
TURN_SECONDS = 30
ACCEPT_SECONDS = 3
READS = {"records", "observations", "conditions"}
JSON = "application/json; charset=utf-8"
PRIVATE = {"Cache-Control": "private, no-store"}


def token():
    value = os.environ.get("RAINMAPPER_MAP_ASSISTANT_TOKEN", "")
    return value if re.fullmatch(r"[a-zA-Z0-9_-]{43,96}", value) else ""


def encode(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


class Failure(Exception):
    def __init__(self, status=503):
        self.status = status


@dataclass
class Turn:
    action: str
    body: bytes
    ticket: str = field(default_factory=lambda: secrets.token_urlsafe(24))
    deadline: float = field(default_factory=lambda: monotonic() + TURN_SECONDS)
    event: dict | None = None
    response: bytes | None = None


class Channel:
    def __init__(self):
        self.cv = Condition()
        self.waiting_until = 0
        self.voice = False
        self.current = None

    def available(self):
        return self.waiting_until > monotonic()

    def online(self):
        with self.cv:
            return self.cv.wait_for(lambda: self.available() or self.current is not None, .65)

    def poll(self, voice):
        with self.cv:
            if self.current or self.waiting_until:
                raise Failure(409)
            self.voice = voice
            self.waiting_until = monotonic() + POLL_SECONDS
            self.cv.notify_all()
            try:
                self.cv.wait_for(lambda: self.current, POLL_SECONDS)
                return self.current
            finally:
                self.waiting_until = 0

    def start(self, action, body):
        with self.cv:
            # A follow-up after transcription can beat renewal of the poll.
            if not self.current and not self.available():
                self.cv.wait_for(lambda: self.available() or self.current, .65)
            if self.current:
                raise Failure(429)
            if not self.available() or (action == "transcribe" and not self.voice):
                raise Failure()
            self.current = Turn(action, body)
            self.cv.notify_all()
            return self.current

    def stop(self, turn):
        with self.cv:
            if self.current is turn:
                self.current = None
                self.cv.notify_all()

    def exchange(self, ticket, event):
        with self.cv:
            turn = self.current
            if (not turn or turn.ticket != ticket or turn.event is not None
                    or monotonic() >= turn.deadline):
                raise Failure(409)
            turn.event = event
            self.cv.notify_all()
            if "result" in event or "error" in event:
                self.cv.wait_for(lambda: self.current is not turn, 1)
                return b"{}"
            self.cv.wait_for(lambda: self.current is not turn or turn.response is not None,
                             max(0, turn.deadline - monotonic()))
            if turn.response is None:
                raise Failure(409)
            reply = turn.response
            turn.event = turn.response = None
            self.cv.notify_all()
            return reply

    def receive(self, turn, *, accepting=False):
        with self.cv:
            timeout = max(0, turn.deadline - monotonic())
            if not self.cv.wait_for(lambda: turn.event is not None and turn.response is None,
                                    min(timeout, ACCEPT_SECONDS) if accepting else timeout):
                raise Failure(503 if accepting else 504)
            return turn.event

    def acknowledge(self, turn, reply):
        with self.cv:
            turn.response = reply
            self.cv.notify_all()


channel = Channel()


def send(handler, status, data):
    handler.send_bytes(status, encode(data), JSON, PRIVATE)


def mac(handler, action, key):
    supplied, _ = handler.auth_credentials()
    if not secrets.compare_digest(key.encode(), supplied.encode()):
        raise Failure(403)
    body = handler.read_request_body()
    if action == "poll":
        if body not in (b'{"voice":true}', b'{"voice":false}'):
            raise Failure(400)
        turn = channel.poll(body == b'{"voice":true}')
        if not turn:
            return handler.send_bytes(204, b"", JSON, PRIVATE)
        headers = {**PRIVATE, "X-Turn": turn.ticket, "X-Action": turn.action}
        return handler.send_bytes(200, turn.body, "application/octet-stream", headers)
    event = json.loads(body)
    if not isinstance(event, dict):
        raise Failure(400)
    reply = channel.exchange(handler.headers.get("X-Turn", ""), event)
    handler.send_bytes(200, reply, JSON, PRIVATE)


def authorize(handler, user, action=""):
    current = handler.assistant_session()
    if not current or current.get("username") != user["username"]:
        raise Failure(401)
    if current.get(PERMISSION) is not True:
        raise Failure(403)
    if action and current.get(reads.observations.PERMISSION) is not True:
        raise Failure(403)
    if (action in ("forecast", "conditions", "site", "findings")
            or (action == "records" and user.get(reads.sites.PERMISSION) is True)):
        if current.get(reads.sites.PERMISSION) is not True:
            raise Failure(403)
    if action == "conditions" and current.get(reads.history.PERMISSION) is not True:
        raise Failure(403)
    if action == "forecast" and not reads.contract.can_access(current):
        raise Failure(403)
    return current


def first(handler, data):
    handler.send_response(200)
    handler.send_header("Content-Type", "application/x-ndjson")
    handler.send_header("Cache-Control", "private, no-store")
    handler.send_header("Connection", "close")
    handler.send_header("X-Accel-Buffering", "no")
    handler.end_headers()
    handler.close_connection = True
    handler.wfile.write(encode(data) + b"\n")
    handler.wfile.flush()


def run(handler, user, action, body, *, forecast=None):
    scope = ""
    streaming = False
    point = None
    turn = None
    try:
        if action == "forecast":
            scope = "forecast"
            authorize(handler, user, scope)
            first(handler, {"result": forecast})
            streaming = True
            body = encode({k: v for k, v in forecast.items() if k != "puntos"})
        elif action == "suggest-species":
            from .mushroom_read_places import valid_lookup
            scope = "records"
            current = authorize(handler, user, scope)
            data = json.loads(body)
            if not isinstance(data, dict) or set(data) != {"species"} or not valid_lookup(data["species"]):
                raise Failure(400)
            code, result = reads.dispatch("seasons", "", current, False)
            if code != 200:
                raise Failure(code)
            body = encode(dict(species=data["species"], profiles=result["perfiles"]))
        elif action == "transcribe":
            if handler.headers.get("X-Assistant-Language") != "es" or len(body) < 16000 or len(body) % 2:
                raise Failure(400)
        elif action == "interpret":
            data = json.loads(body)
            if isinstance(data, dict) and "point" in data:
                # The origin belongs to this HA request only. Never forward it to the Mac.
                point = data.pop("point")
                reads.private_origin(point)
                body = encode(data)
            if (not isinstance(data, dict) or set(data) - {"text", "lang", "phase", "species", "day",
                    "radius", "zones", "selected", "recordPage"} or data.get("lang") != "es"
                    or not isinstance(data.get("text"), str) or not 1 <= len(data["text"]) <= 320):
                raise Failure(400)
        else:
            raise Failure(404)
        if len(body) > (PCM_LIMIT if action == "transcribe" else reads.LIMIT):
            raise Failure(413)
        authorize(handler, user, scope)
        turn = channel.start(action, body)
        # A long poll may still be waiting on HA after the Mac went to sleep.
        # Require receipt before allowing the longer inference deadline.
        if channel.receive(turn, accepting=True) != {"accepted": True}:
            raise Failure()
        authorize(handler, user, scope)
        channel.acknowledge(turn, b"{}")
        while True:
            event = channel.receive(turn)
            if set(event) == {"read", "params"} and action == "interpret" and not scope:
                scope = event["read"]
                if scope not in READS or not isinstance(event["params"], dict):
                    raise Failure(400)
                current = authorize(handler, user, scope)
                code, payload = reads.dispatch(scope, urlencode(event["params"]), current, False,
                                               assistant=True, point=point)
                authorize(handler, user, scope)
                if code in (400, 503):
                    return send(handler, code, reads.read_error(code, payload, event["params"]))
                if code != 200:
                    raise Failure(code)
                channel.acknowledge(turn, encode(payload))
                continue
            authorize(handler, user, scope)
            if set(event) == {"evidence"} and action == "interpret" and scope and not streaming:
                if not isinstance(event["evidence"], str) or len(event["evidence"]) > 1100:
                    raise Failure(400)
                evidence = event["evidence"]
                first(handler, event)
                streaming = True
                channel.acknowledge(turn, b"{}")
                continue
            if set(event) == {"error"}:
                raise Failure({"busy": 429, "unclear": 422, "timeout": 504}.get(event["error"], 503))
            result = event.get("result")
            field = {"forecast":"analysis", "interpret":"plan", "transcribe":"text",
                     "suggest-species":"suggestion"}[action]
            if not isinstance(result, dict) or set(result) != {field}:
                raise Failure()
            if action == "interpret":
                plan = result[field]
                if not isinstance(plan, dict) or (plan.get("tool") == "lectura") != bool(scope):
                    raise Failure()
            if streaming:
                handler.wfile.write(encode(result))
            else:
                send(handler, 200, result)
            return
    except Failure as exc:
        if not streaming:
            raise
        if exc.status == 504:
            try:
                authorize(handler, user, scope)
            except Failure:
                handler.wfile.write(encode({"error":"mapAccess"}))
                return
            if action == "interpret":
                handler.wfile.write(encode({"plan":{"tool":"lectura","args":{"texto":evidence}}}))
            else:
                handler.wfile.write(encode({"error":"timeout"}))
            return
        handler.wfile.write(encode({"error": "mapAccess" if exc.status in (401,403) else "offline"}))
    finally:
        if turn:
            channel.stop(turn)


def serve(handler, action):
    key = token()
    try:
        if not key:
            raise Failure(404)
        if action in ("poll", "exchange"):
            return mac(handler, action, key)
        # A visible map checks the link periodically. Don't persist last_seen_at
        # or keep a session active just because the user left the map open.
        if action == "warmup":
            user = handler.assistant_session()
            if not user:
                raise Failure(401)
        else:
            user = handler.require_authentication()
        if not user:
            return
        if user.get(PERMISSION) is not True:
            raise Failure(403)
        if action == "findings":
            authorize(handler, user, "findings")
            if not channel.online():
                raise Failure()
            code, result = reads.findings(handler.read_request_body(), user)
            authorize(handler, user, "findings")
            return send(handler, code, result)
        if action == "warmup":
            online = channel.online()
            return send(handler, 200, {"online": online, "voice": online and channel.voice})
        if action not in ("interpret", "transcribe", "suggest-species"):
            raise Failure(404)
        run(handler, user, action, handler.read_request_body())
    except Failure as exc:
        error = {400:"invalid_parameters", 401:"mapAccess", 403:"mapAccess", 422:"unclear", 429:"busy", 504:"timeout"}.get(exc.status, "offline")
        send(handler, exc.status, {"error": error})
    except (ValueError, KeyError, TypeError, RecursionError, OverflowError) as exc:
        send(handler, getattr(exc, "status", 400), {"error": "invalid_parameters"})
