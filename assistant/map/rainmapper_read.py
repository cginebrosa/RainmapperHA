"""Mac only. Read aggregate data from the authenticated map, never submit queries."""
import fcntl
import http.client
import ipaddress
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import time
from contextlib import contextmanager
from urllib.parse import urlencode

SESSION = Path.home() / "Library/Application Support/Rainmapper/map-assistant/session.json"
SOURCE = "Rainmapper HA"
BASE = "/api/mushrooms/prediction-map"
# The map's /capabilities rejects authenticated users without any overlay.
STATUS = "/auth/session"
SPECIES = BASE + "/observations/species"
RECORDS = BASE + "/read/records"
MUNICIPALITY = BASE + "/read/municipality"
WEATHER = BASE + "/read/weather"
FORECAST = BASE + "/read/forecast"
SEASONS = BASE + "/read/seasons"
OBSERVATIONS = BASE + "/read/observations"
CONDITIONS = BASE + "/read/conditions"
LIMITS = {STATUS: 4096, SPECIES: 16384, RECORDS: 8192, MUNICIPALITY: 8192, WEATHER: 8192, FORECAST: 8192,
          SEASONS: 8192, OBSERVATIONS: 8192, CONDITIONS: 8192}
FIELDS = {STATUS: set(), SPECIES: set(), RECORDS: {"species", "year", "month", "place", "radius", "detail", "page"},
          MUNICIPALITY: {"place"}, WEATHER: {"place", "days", "end"},
          CONDITIONS: {"place", "radius", "days", "end", "species", "page"},
          FORECAST: {"place", "species", "date", "radius"}, SEASONS: {"species"},
          OBSERVATIONS: {"place", "radius", "year", "month", "dates"}}
LOGIN_HELP = ("En Terminal del Mac, desde la carpeta RainmapperHA, ejecuta "
              ".venv/bin/python -B -m assistant.map.connect. No compartas credenciales en el chat.")
OBSERVATION_HELP = ("Para leer recuentos, revisa «Observation map access» en Rainmapper → Users "
                    "y guarda con «Save user». El rol free es compatible.")
OFFLINE = ("No se ha podido contactar con Rainmapper en HA por Tailscale. "
           "Consulta interrumpida. No equivale a cero registros. No uses resultados anteriores.")


class Unavailable(Exception):
    """Only these constant, non-sensitive messages may be shown in the chat."""


def homeassistant():
    """Resolve the single online HA peer on the Mac's private network."""
    try:
        output = subprocess.run(
            ["/usr/local/bin/tailscale", "status", "--json"], capture_output=True,
            check=True, timeout=3, stdin=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        raise Unavailable("No se pudo consultar Tailscale en el Mac.") from None
    status = json.loads(output.stdout)
    peers = [p for p in status["Peer"].values() if p["HostName"] == "homeassistant"]
    if status["BackendState"] != "Running" or len(peers) != 1 or not peers[0]["Online"]:
        raise Unavailable("Comprueba la conexión de Tailscale con Home Assistant.")
    peer = peers[0]
    ip, = [v for v in peer["TailscaleIPs"] if ipaddress.ip_address(v) in ipaddress.ip_network("100.64.0.0/10")]
    if not peer["ID"]:
        raise ValueError
    return peer["ID"], ip


def receive(response, limit):
    if response.status == 401:
        raise Unavailable("Sesión de Rainmapper no válida. " + LOGIN_HELP)
    if response.status == 403:
        raise Unavailable("Rainmapper no ha autorizado esta consulta.")
    if response.status != 200 or response.headers.get_content_type() != "application/json":
        raise Unavailable("Respuesta de Rainmapper no disponible.")
    if response.length is not None and response.length > limit:
        raise ValueError
    raw = response.read(limit + 1)
    if len(raw) > limit:
        raise ValueError
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError
    return data


def credentials(data, peer_id):
    if not peer_id or data["peer_id"] != peer_id:
        raise Unavailable("Ha cambiado el equipo de destino. Revisa la sesión en el Mac.")
    token, device = data["session_token"], data["device_id"]
    if not re.fullmatch(r"[\w-]{43}", token, re.ASCII) or not re.fullmatch(r"[\w-]{32}", device, re.ASCII):
        raise ValueError
    return {"Authorization": "Bearer " + token, "X-Rainmapper-Device": device}


@contextmanager
def session():
    try:
        fd = os.open(SESSION, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        raise Unavailable("Sin sesión de Rainmapper. " + LOGIN_HELP) from None
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if (info.st_uid != os.getuid() or not stat.S_ISREG(info.st_mode)
                or info.st_mode & 0o077 or info.st_size > 1024):
            raise Unavailable("Revisa la protección del archivo de sesión en el Mac.")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Unavailable("Ya hay una consulta en curso. Espera a que termine.") from None
        yield json.load(stream)


@contextmanager
def client():
    """One peer, device, deadline and lock for all reads in a tool call."""
    with session() as data:
        peer_id, ip = homeassistant()
        headers = credentials(data, peer_id)
        deadline = time.monotonic() + 8
        remaining = 3

        def get(path, **params):
            nonlocal remaining
            remaining -= 1
            timeout = deadline - time.monotonic()
            if remaining < 0 or path not in LIMITS or params.keys() - FIELDS[path]:
                raise ValueError
            if timeout <= 0:
                raise Unavailable(OFFLINE)
            query = urlencode(params)
            if len(query) > 512:
                raise ValueError
            connection = http.client.HTTPConnection(ip, 8099, timeout=min(timeout, 6))
            try:
                connection.request("GET", path + ("?" + query if query else ""), headers=headers)
                response = connection.getresponse()
                if response.status == 400 and path.startswith(BASE + "/read/"):
                    raw = response.read(513)
                    if len(raw) > 512:
                        raise ValueError
                    reason = json.loads(raw)["error"]
                    raise Unavailable({
                        "unknown_species": "Especie desconocida o ambigua. Contrasta el catálogo con especies() y pide confirmación si hay dudas.",
                        "no_records": "La especie no figura entre las observaciones disponibles.",
                        "unknown_place": "Municipio desconocido o ambiguo. Pide el nombre oficial o código IGN.",
                    }.get(reason, "Rainmapper no ha aceptado los filtros. Revisa los datos de la consulta."))
                if response.status == 403:
                    if path in (SPECIES, RECORDS, OBSERVATIONS):
                        raise Unavailable("Rainmapper ha denegado la lectura de observaciones. " + OBSERVATION_HELP)
                    if path == FORECAST:
                        raise Unavailable("Se necesitan Prediction access y Observation map access.")
                    if path == CONDITIONS:
                        raise Unavailable("Se necesitan Historical map access y Observation map access.")
                    if path == WEATHER and "end" in params:
                        raise Unavailable("Se necesita Historical map access para elegir fecha.")
                if response.status == 404 and path in (WEATHER, FORECAST, SEASONS, OBSERVATIONS, RECORDS, MUNICIPALITY, CONDITIONS):
                    raise Unavailable("Esta API de Rainmapper aún no ofrece la lectura solicitada.")
                if response.status == 409:
                    raise Unavailable("Las observaciones han cambiado. Repite la consulta.")
                if response.status == 429:
                    raise Unavailable("Ya hay una consulta en curso. Espera a que termine.")
                return receive(response, LIMITS[path])
            except (OSError, http.client.HTTPException):
                raise Unavailable(OFFLINE) from None
            finally:
                connection.close()
        yield get


def read(path):
    if path not in (STATUS, SPECIES):
        raise ValueError
    with client() as get:
        return get(path)


def permissions(data):
    if data.get("ok") is not True:
        raise ValueError
    user = data["user"]
    keys = ("can_use_prediction_map", "can_use_historical_map", "can_use_observations_map")
    if not isinstance(user, dict) or any(type(user.get(k)) is not bool for k in keys):
        raise ValueError
    return dict(zip(("mapa_prediccion", "historico", "observaciones"), (user[k] for k in keys)))


def counts(data):
    items = data["species"]
    if not isinstance(items, list) or len(items) > 128:
        raise ValueError
    result = []
    total = 0
    for species in items:
        name = species["name"]
        if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9 ._/-]{1,100}", name):
            raise ValueError
        n, favorable = species["count"], species["favorable_count"]
        if type(n) is not int or type(favorable) is not int or not 0 <= favorable <= n:
            raise ValueError
        total += n
        if total > 10000:
            raise ValueError
        result.append({"especie": name, "observaciones": n, "favorables": favorable})
    return {"total_observaciones": total, "especies": sorted(result, key=lambda x: -x["observaciones"])}


def consult(path):
    try:
        data = read(path)
        result = permissions(data) if path == STATUS else counts(data)
        return {"ok": True, "fuente": "Rainmapper", "predicciones_incluidas": False, **result}
    except Unavailable as exc:
        return {"ok": False, "error": str(exc)}
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError,
            subprocess.SubprocessError, http.client.HTTPException):
        return {"ok": False, "error": "No se pudo verificar la respuesta de Rainmapper. No hay datos."}
