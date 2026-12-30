"""Small authenticated GET projections. No broker, jobs, refreshes or model runs."""
from datetime import date, timedelta
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import threading
from urllib.parse import parse_qsl
import zlib

from rainmapper_core import mushroom_paths as paths
from rainmapper_core import mushroom_map_history as history
from rainmapper_core import mushroom_map_observations as observations
from rainmapper_core import mushroom_prediction_map as contract
from rainmapper_core.mushroom_read_places import Clarify, municipality

PREFIX = "/read/"
LIMIT = 8192
_lock = threading.Lock()
FIELDS = {"weather": {"place", "days", "end"}, "forecast": {"place", "radius", "species", "date"}}


def calendar():
    from rainmapper_core.mushroom_map_execution import load_config
    from rainmapper_core.mushroom_map_weather import map_today
    configured = os.environ.get("RAINMAPPER_PREDICTION_MAP_CONFIG")
    candidates = [Path(configured)] if configured else [
        paths.share_root() / "prediction-map/config.json", paths.geography_root() / "map-config.json"]
    config = next((load_config(p)[0] for p in candidates if p.is_file()), {})
    zone = config.get("calendar_timezone", "Europe/Madrid")
    return map_today(zone), zone


def parameters(action, query):
    if len(query) > 512:
        raise ValueError
    items = parse_qsl(query, strict_parsing=True, keep_blank_values=True, max_num_fields=4)
    params = dict(items)
    if (len(items) != len(params) or set(params) - FIELDS[action]
            or not re.fullmatch(r"[0-9]{11}", params.get("place", ""))):
        raise ValueError
    if action == "weather":
        if params.get("days") not in {"7", "15", "30", "60"}:
            raise ValueError
    else:
        if not re.fullmatch(r"[1-9][0-9]{0,2}", params.get("radius", "")) or int(params["radius"]) > 200:
            raise ValueError
        if "species" in params and not re.fullmatch(r"[a-z][a-z0-9_]{0,95}", params["species"]):
            raise ValueError
    for field in ("date", "end"):
        if field in params and not (field == "date" and params[field] in {"today", "tomorrow"}):
            if date.fromisoformat(params[field]).isoformat() != params[field]:
                raise ValueError
    return params


@lru_cache(maxsize=1)
def weather_reader(root, stations):
    from rainmapper_core.mushroom_map_weather import PointWeatherReader
    return PointWeatherReader(root, stations)


def weather(place, days, end):
    """Nearest stations only. Never count a missing day as dry or hide a gap."""
    reader = weather_reader(paths.weather_data_dir(), paths.share_root() / "stations.txt")
    from rainmapper_core.mushroom_observation_context import haversine_km
    reader._refresh()
    lat, lon = place["lat"], place["lon"]
    def distance(row):
        return haversine_km(lat, lon, row["lat"], row["lon"])
    closest = sorted(reader._nearby(lat, lon).items(), key=lambda item: distance(item[1]))[:5]
    start = end - timedelta(days=days - 1)
    stations, _, _ = reader._load(dict(closest), start, end, max_days=days)
    metrics = {"rain_mm": (0, math.inf, sum), "temp_min_c": (-math.inf, math.inf, min),
               "temp_max_c": (-math.inf, math.inf, max), "humidity_min_pct": (0, 100, min),
               "humidity_max_pct": (0, 100, max)}
    results = []
    for key, _ in closest:
        station = stations.get(key)
        if not station:
            continue
        km = haversine_km(lat, lon, station.lat, station.lon)
        if not math.isfinite(km) or km > 15:
            continue
        result = {"estacion": station.station_name[:96], "km": round(km, 2)}
        for name, (low, high, combine) in metrics.items():
            values = [getattr(row, name) for row in station.records_by_day.values()]
            valid = [n for n in values if n is not None and math.isfinite(n) and low <= n <= high]
            result[name] = round(combine(valid), 2) if valid else None
            result[name + "_dias"] = len(valid)
        if any(result[name] is not None for name in metrics):
            results.append(result)
    full = all(r[k+"_dias"] == days for r in results for k in metrics)
    return {"estado": "sin_datos" if not results else "completo" if full else "parcial",
            "desde": start.isoformat(), "hasta": end.isoformat(), "dias": days,
            "estaciones": sorted(results, key=lambda x: x["km"])}


def project(action, params):
    today, zone = calendar()
    place = municipality(params["place"])
    if action == "weather":
        end = date.fromisoformat(params["end"]) if "end" in params else today - timedelta(days=1)
        if end >= today or end.year < 2000:
            raise Clarify("Fecha fuera de rango")
        data = weather(place, int(params["days"]), end)
    else:
        from rainmapper_core.mushroom_read_forecast import forecast
        value = params.get("date", "today")
        target = (today + timedelta(days=int(value == "tomorrow")) if value in ("today", "tomorrow")
                  else date.fromisoformat(value))
        data = forecast(today, target, params.get("species"), place, int(params["radius"]))
        data.update(fecha=target.isoformat(), radio_km=int(params["radius"]))
    return {"contrato": "map_read_v1", "consulta": action, "zona_horaria": zone,
            "hoy": today.isoformat(), "municipio": place["municipio"], "codigo_ign": place["codigo_ign"],
            "edicion": place["edicion"], **data}


def dispatch(action, query, user, post):
    if action not in FIELDS:
        return 404, {"error": "not_found"}
    if post:
        return 405, {"error": "get_only"}
    try:
        params = parameters(action, query)
    except (ValueError, OverflowError):
        return 400, {"error": "invalid_parameters"}
    if action == "forecast":
        if not contract.can_access(user) or user.get(observations.PERMISSION) is not True:
            return 403, {"error": "forbidden"}
    elif "end" in params and user.get(history.PERMISSION) is not True:
        return 403, {"error": "forbidden"}
    if not _lock.acquire(blocking=False):
        return 429, {"error": "busy"}
    try:
        result = project(action, params)
        if len(json.dumps(result, allow_nan=False).encode()) > LIMIT:
            raise ValueError
        return 200, result
    except Clarify:
        return 400, {"error": "invalid_parameters"}
    except (ValueError, KeyError, TypeError, AttributeError, OSError, RuntimeError, OverflowError,
            sqlite3.Error, zlib.error, IndexError, RecursionError, ImportError):
        return 503, {"error": "source_unavailable"}
    finally:
        _lock.release()
