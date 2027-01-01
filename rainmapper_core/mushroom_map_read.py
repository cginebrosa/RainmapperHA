"""Small authenticated GET projections. No broker, jobs, refreshes or model runs."""
from datetime import date, timedelta
from functools import lru_cache
import json
from heapq import nlargest
from collections import Counter
import math
import os
from pathlib import Path
import re
import sqlite3
import threading
from urllib.parse import parse_qsl
import zlib

from rainmapper_core import mushroom_paths as paths
from rainmapper_core import mushroom_map_known_sites as sites
from rainmapper_core import mushroom_map_history as history
from rainmapper_core import mushroom_map_observations as observations
from rainmapper_core import mushroom_prediction_map as contract
from rainmapper_core.mushroom_read_places import Clarify, key, valid_lookup, municipality
from rainmapper_core.mushroom_read_geometry import distance_m
from rainmapper_core.mushroom_phenology import PRESENCE_ABUNDANCES

PREFIX = "/read/"
LIMIT = 8192
_lock = threading.Lock()
FIELDS = {"weather": {"place", "days", "end"}, "forecast": {"place", "radius", "species", "date"},
          "conditions": {"place", "radius", "species", "days", "page", "end"},
          "seasons": {"species"}, "municipality": {"place"},
          "records": {"place", "radius", "species", "year", "month", "detail", "page"},
          "observations": {"place", "radius", "year", "month", "dates"}}


def calendar():
    from rainmapper_core.mushroom_map_execution import load_config
    from rainmapper_core.mushroom_map_weather import map_today
    configured = os.environ.get("RAINMAPPER_PREDICTION_MAP_CONFIG")
    candidates = [Path(configured)] if configured else [
        paths.share_root() / "prediction-map/config.json", paths.geography_root() / "map-config.json"]
    config = next((load_config(p)[0] for p in candidates if p.is_file()), {})
    zone = config.get("calendar_timezone", "Europe/Madrid")
    return map_today(zone), zone


def private_origin(point):
    if (not isinstance(point, list) or len(point) != 2 or
            any(type(v) not in (int,float) or not abs(v) <= bound for v,bound in zip(point,(180,85)))):
        raise ValueError
    return {"lon":point[0], "lat":point[1]}


def parameters(action, query, *, point=None):
    if len(query) > 512:
        raise ValueError
    items = parse_qsl(query, strict_parsing=True, keep_blank_values=True, max_num_fields=len(FIELDS[action]))
    params = dict(items)
    if len(items) != len(params) or set(params) - FIELDS[action]:
        raise ValueError
    for field in ("species", "place"):
        if field in params and not valid_lookup(params[field]):
            raise ValueError
    if action == "seasons":
        return params
    if action == "records" and ("species" not in params or params.get("detail", "1") != "1"):
        raise ValueError
    if action == "records" and "page" in params:
        page = params["page"]
        if not re.fullmatch(r"[1-9][0-9]{0,3}", page) or int(page) > (observations.MAX_RECORDS + 4) // 5:
            raise ValueError
    if action in ("observations", "records"):
        if params.get("dates", "1") != "1":
            raise ValueError
        if action == "observations" and "radius" in params and "place" not in params and point is not None:
            params["_origin"] = private_origin(point)
        elif ("place" in params) != ("radius" in params):
            raise ValueError
        if "year" in params and not re.fullmatch(r"(?:19[0-9]{2}|20[0-9]{2}|2100)", params["year"]):
            raise ValueError
        if "month" in params and not re.fullmatch(r"(?:[1-9]|1[0-2])", params["month"]):
            raise ValueError
        if "radius" not in params:
            return params
    if action == "conditions":
        if (not re.fullmatch(r"(?:[1-9]|[12][0-9]|30)", params.get("days", ""))
                or not re.fullmatch(r"[1-9][0-9]{0,2}", params.get("page", "1"))):
            raise ValueError
    global_search = action in ("conditions", "forecast") and not params.get("place") and "radius" not in params
    if not params.get("place") and "_origin" not in params and not global_search:
        raise ValueError
    if action == "municipality":
        return params
    if action == "weather":
        if not re.fullmatch(r"(?:[1-9]|[1-5][0-9]|60)", params.get("days", "")):
            raise ValueError
    elif not global_search:
        if not re.fullmatch(r"[1-9][0-9]{0,2}", params.get("radius", "")) or int(params["radius"]) > 200:
            raise ValueError
    for field in ("date", "end"):
        if field in params and not (field == "date" and params[field] in {"today", "tomorrow"}):
            if date.fromisoformat(params[field]).isoformat() != params[field]:
                raise ValueError
    return params


# Spelling hints only. A matching installation profile is mandatory.
ALIASES = {
    "cantharellus_lutescens": ("camagroc", "camagrocs", "angula de monte", "craterellus lutescens"),
    "cantharellus_cibarius_sl": ("cantharellus cibarius", "rossinyols", "rebozuelos"),
    "lactarius_deliciosus": ("rovelló", "rovellons", "rovellones", "níscalos"),
    "craterellus_cornucopioides": ("trompetas negras", "trompeta de los muertos", "trompetas de los muertos"),
    "boletus_edulis": ("cep", "ceps"),
    "hygrophorus_latitabundus": ("llanegues", "llenegues"),
    "tricholoma_terreum": ("fredolics",),
}


def installed(name):
    # The generic path helpers can fall back to the image's initial data.
    with paths.mushroom_data_file(name).open("rb") as stream:
        raw = stream.read(512 * 1024 + 1)
    if len(raw) > 512 * 1024:
        raise ValueError
    return json.loads(raw)


def seasons(species="", *, habitat=False, catalog_only=False):
    """Only fields from the installation. Resolve one species before reading habitat."""
    profiles = installed("mushroom_profiles.json")["species_profiles"]
    target = key(species) if species else None
    if not isinstance(profiles, list) or not 1 <= len(profiles) <= 128:
        raise ValueError
    rows = {}
    remaining = LIMIT - 512
    for profile in profiles:
        sid = profile["species_id"]
        name, common = profile["scientific_name"], profile["common_names"]
        main, secondary = (profile["phenology"][key] for key in ("main_months", "secondary_months"))
        if (not re.fullmatch(r"[a-z][a-z0-9_]{0,95}", sid) or sid in rows
                or not isinstance(common, list) or len(common) > 16
                or any(not isinstance(s, str) or not 1 <= len(s) <= 100 for s in [name, *common])
                or any(not isinstance(ms, list) or len(ms) > 12 or
                       any(type(m) is not int or not 1 <= m <= 12 for m in ms) for ms in (main, secondary))):
            raise ValueError
        row = [name, common, main, secondary]
        remaining -= len(json.dumps({sid: row}).encode())
        if remaining < 0:
            raise ValueError
        rows[sid] = row
    if not target:
        return {"perfiles": rows}
    matches = [sid for sid, (name, common, _, _) in rows.items()
               if target in map(key, (sid, name, *common))]
    if not matches and not catalog_only:
        # Backwards compatibility for the separate MCP read API.
        matches = [sid for sid in rows if target in map(key, ALIASES.get(sid, ()))]
    if len(matches) != 1:
        raise Clarify("unknown_species")
    sid, = matches
    result = {"perfiles": {sid: rows[sid]}}
    if habitat:
        ecology = next(p for p in profiles if p["species_id"] == sid).get("ecology", {})
        catalogs = installed("mushroom_reference_catalogs.json")["catalogs"]
        for field, table, label in (("host_affinities", "host_taxa", "hospedadores_principales"),
                                    ("forest_type_affinities", "forest_types", "bosques_principales")):
            ids = {x["id"] for x in ecology.get(field, []) if x.get("relationship") == "primary"}
            if len(ids) > 16:
                raise ValueError
            labels = {}
            for entry in catalogs.get(table, []):
                if entry["id"] in ids:
                    value = entry.get("scientific_name") or observations._label(entry)["es"]
                    if not isinstance(value, str) or not 1 <= len(value) <= 100:
                        raise ValueError
                    remaining -= len(json.dumps(value)) + 2
                    if remaining < 0:
                        raise ValueError
                    labels[entry["id"]] = value
            if ids != labels.keys():
                raise ValueError
            result[label] = list(labels.values())
    return result


def records(params, place, *, destinations=False, catalog_only=False, include_sites=False):
    """Only the separate, permission-checked viewer request may receive points."""
    sid, = seasons(params["species"], catalog_only=catalog_only)["perfiles"]
    data = observations.snapshot()
    if sid not in data["counts"]:
        raise Clarify("no_records")
    year, month, radius = (int(params.get(k, 0)) for k in ("year", "month", "radius"))
    points = data["points"].get(sid, [])
    page = int(params.get("page", 1))
    offset = 5 * (page - 1)
    # Keep the existing first-page heap. Later pages reuse a snapshot-local
    # ordering of references, independent of filters. Never copy whole records.
    if offset:
        ordered = data.setdefault("assistant_order", {})
        if sid not in ordered:
            ordered[sid] = sorted(points, key=lambda row: (row["date"], row["id"]), reverse=True)
        points = ordered[sid]
    years, months, abundance = Counter(), Counter(), Counter()
    presence, absence = Counter(), Counter()
    favorable = Counter()

    def selected():
        nonlocal count
        for row in points:
            day = date.fromisoformat(row["date"])
            if (year and day.year != year) or (month and day.month != month):
                continue
            if place:
                lon, lat = row["coordinates"]
                if distance_m(place, {"lat": lat, "lon": lon}) > radius * 1000:
                    continue
            count += 1
            on_page = not offset or offset < count <= offset + 5
            if destinations:
                if on_page:
                    yield day.isoformat(), row["id"]
                continue
            category = row["abundance"]
            flag = data["abundance_favorable"][category]
            years[day.year] += 1
            months[day.month] += 1
            abundance[category] += 1
            if category in PRESENCE_ABUNDANCES:
                presence[day.month] += 1
            elif category == "absent":
                absence[day.month] += 1
            if len(years) > 201 or len(abundance) > 64:
                raise ValueError
            if flag:
                favorable[day.month] += 1
            if on_page:
                yield day.isoformat(), row["id"], category, bool(flag)

    count = 0
    latest = nlargest(5 if destinations else 10, selected())
    if destinations:
        return dict(especie=data["names"][sid], revision=data["revision"], registros=count, pagina=page,
                    puntos=[dict(id=oid, fecha=d, point=data["records"][oid]["coordinates"],
                                 **({"area": data["records"][oid]["area"]} if include_sites else {}))
                            for d, oid, *_ in latest[:5]])
    result = dict(especie=data["names"][sid], registros=count, pagina=page, favorables=sum(favorable.values()),
                  favorables_por_mes=favorable,
                  sin_posicion_excluidas_antes_de_filtrar=data["counts"][sid]-len(points),
                  por_mes=months, presencias_por_mes=presence, ausencias_por_mes=absence,
                  por_anio=years, abundancias=abundance,
                  anio=year, mes=month, radio_km=radius,
                  ultimas=[dict(fecha=d, abundancia=c, favorable=f) for d, _, c, f in latest])
    if latest and "detail" in params:
        from rainmapper_core.mushroom_read_field import record_details
        row = data["records"][latest[0][1]]
        detail = {"altitud_m": row["altitude_m"]}
        for field, group, label in (("hosts", "host_taxa", "hospedadores"), ("forest", "forest_types", "bosques")):
            detail[label] = [data["labels"][group].get(k, {}).get("es") or k for k in row[field][:6]]
        result["habitat_del_primer_registro_mostrado"] = detail
        result.update(record_details(data, latest, place, radius, LIMIT - 768 - len(json.dumps(result)),
                                     include_sites=include_sites))
    return result


def observation_counts(params, place):
    """One pass over the existing observation cache. Never transport points."""
    data = observations.snapshot()
    year, month, radius = (int(params.get(k, 0)) for k in ("year", "month", "radius"))
    counts = {}
    dates_only = "dates" in params
    latest = set()
    more = False
    total = 0
    excluded = 0
    remaining = LIMIT - 768
    for row in data["records"].values():
        day = date.fromisoformat(row["date"])
        if (year and day.year != year) or (month and day.month != month):
            continue
        if place:
            if not row["coordinates"]:
                excluded += 1
                continue
            lon, lat = row["coordinates"]
            if distance_m(place, {"lat": lat, "lon": lon}) > radius * 1000:
                continue
        if dates_only:
            total += 1
            latest.add(day)
            if len(latest) > 10:
                more = True
                latest.remove(min(latest))
            continue
        sid = row["species_id"]
        if sid not in counts:
            name = data["names"].get(sid, sid)
            remaining -= len(json.dumps([name, 10000, 10000]).encode()) + 2
            if remaining < 0:
                raise ValueError
            counts[sid] = [name, 0, 0]
        counts[sid][1] += 1
        counts[sid][2] += data["abundance_favorable"].get(row["abundance"], 0)
    scope = dict(sin_posicion_excluidas=excluded, anio=year, mes=month, radio_km=radius)
    if dates_only:
        # Ten ISO days and one flag, independent of the number of species and records.
        return dict(scope, total_observaciones=total, hay_mas_fechas=more,
                    fechas_recientes=[d.isoformat() for d in sorted(latest, reverse=True)])
    return dict(scope, recuentos=list(counts.values()))


@lru_cache(maxsize=1)
def weather_reader(root, stations):
    from rainmapper_core.mushroom_map_weather import PointWeatherReader
    return PointWeatherReader(root, stations)


def weather(place, days, end):
    """Nearest stations only. Never count a missing day as dry or hide a gap."""
    from rainmapper_core.mushroom_read_field import station_label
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
        result = {"estacion": station_label(station.station_name), "km": round(km, 2)}
        for name, (low, high, combine) in metrics.items():
            values = [getattr(row, name) for row in station.records_by_day.values()]
            valid = [n for n in values if n is not None and math.isfinite(n) and low <= n <= high]
            result[name] = round(combine(valid), 2) if valid else None
            result[name + "_dias"] = len(valid)
        rainy = [day for day, row in station.records_by_day.items()
                 if row.rain_mm is not None and math.isfinite(row.rain_mm) and row.rain_mm > 0]
        result["dias_con_lluvia"] = len(rainy) if result["rain_mm_dias"] else None
        result["ultima_lluvia"] = str(max(rainy)) if rainy else None
        result["dias_bajo_cero"] = (
            sum(row.temp_min_c is not None and math.isfinite(row.temp_min_c) and row.temp_min_c < 0
                for row in station.records_by_day.values()) if result["temp_min_c_dias"] else None
        )
        if any(result[name] is not None for name in metrics):
            results.append(result)
    full = all(r[k+"_dias"] == days for r in results for k in metrics)
    return {"estado": "sin_datos" if not results else "completo" if full else "parcial",
            "desde": start.isoformat(), "hasta": end.isoformat(), "dias": days,
            "estaciones": sorted(results, key=lambda x: x["km"])}


def project(action, params, *, destinations=False, catalog_only=False, include_sites=False):
    today, zone = calendar()
    meta = {"contrato": "map_read_v1", "consulta": action, "zona_horaria": zone, "hoy": today.isoformat()}
    if action == "site":
        from rainmapper_core.mushroom_read_geometry import map_reference
        target = key(params["place"])
        found = [f for f in json.loads(sites.response())["features"]
                 if f["properties"]["name"] and len(f["properties"]["name"]) <= 128
                 and key(f["properties"]["name"]) == target]
        if not found:
            # A public municipal reference is never a recorded or predicted site.
            place = municipality(params["place"])
            return {**meta, "puntos": [dict(area=place["municipio"], tipo="municipio",
                                             point=[place["lon"], place["lat"]])]}
        if len(found) != 1:
            raise Clarify("municipio o zona ambiguos")
        feature, = found
        props = feature["properties"]
        return {**meta, "puntos": [dict(area=props["name"], tipo=props["kind"], point=map_reference(feature))]}
    if action == "seasons":
        return {**meta, **seasons(params.get("species", ""), habitat=True, catalog_only=catalog_only)}
    place = municipality(params["place"]) if "place" in params else None
    if place:
        meta.update(municipio=place["municipio"], codigo_ign=place["codigo_ign"], edicion=place["edicion"])
    if action == "municipality":
        return {**meta, **place}
    if action == "records":
        data = records(params, place, destinations=destinations, catalog_only=catalog_only, include_sites=include_sites)
        if place:
            data["referencia"] = place["referencia"]
    elif action == "observations":
        data = observation_counts(params, place or params.get("_origin"))
    elif action == "conditions":
        from rainmapper_core.mushroom_read_field import conditions
        end = date.fromisoformat(params["end"]) if "end" in params else today - timedelta(days=1)
        if end >= today or end.year < 2000:
            raise Clarify("Fecha fuera de rango")
        species = params.get("species")
        sid = next(iter(seasons(species, catalog_only=catalog_only)["perfiles"])) if species else None
        data = conditions(observations.snapshot(), installed("mushroom_profiles.json")["species_profiles"],
                          end, int(params["days"]), sid, place, int(params.get("radius", 0)),
                          int(params.get("page", 1)), None if destinations else weather_reader(
                              paths.weather_data_dir(), paths.share_root() / "stations.txt"),
                          LIMIT - 512 - len(json.dumps(meta)), destinations=destinations)
    elif action == "weather":
        end = date.fromisoformat(params["end"]) if "end" in params else today - timedelta(days=1)
        if end >= today or end.year < 2000:
            raise Clarify("Fecha fuera de rango")
        data = weather(place, int(params["days"]), end)
    else:
        from rainmapper_core.mushroom_read_forecast import forecast
        value = params.get("date", "today")
        target = (today + timedelta(days=int(value == "tomorrow")) if value in ("today", "tomorrow")
                  else date.fromisoformat(value))
        sid = next(iter(seasons(params["species"], catalog_only=catalog_only)["perfiles"])) if "species" in params else None
        args = today, target, sid, place, int(params.get("radius", 0))
        data = forecast(*args, destinations=True) if destinations else forecast(*args)
        if destinations:
            facts = {k: data[k] for k in ("clasificadas", "desglose_dia", "especies_fuera_temporada") if k in data}
            if sid and sid in data.get("por_especie", {}):
                facts["temporada"] = data["por_especie"][sid][0]
            elif not sid and "por_especie" in data:
                # Already bounded by forecast's species budget. Keep the compact tuples.
                facts["en_temporada"] = {key: counts for key, counts in data["por_especie"].items()
                                         if counts[0] != "out_of_season"}
            data = dict(**facts, estado=data["estado"], favorables=data.get("favorables", 0),
                        puntos=[dict(area=r["area"], especie=r["especie"], point=r["point"])
                                for r in data.get("resultados", []) if r.get("point")])
        if sid:
            data["especie_solicitada"] = sid
        data.update(fecha=target.isoformat(), radio_km=int(params.get("radius", 0)))
    return {**meta, **data}


def findings(body, user):
    """Five areas with recorded presence. Keep one reference per area, never a copy of the points."""
    if (user.get("can_use_map_assistant") is not True or user.get(observations.PERMISSION) is not True
            or user.get(sites.PERMISSION) is not True):
        return 403, {"error":"forbidden"}
    if not _lock.acquire(blocking=False):
        return 429, {"error":"busy"}
    try:
        params = json.loads(body)
        if (not isinstance(params, dict) or set(params) - {"species","year","month","point","place","radius"}
                or not valid_lookup(params.get("species"))):
            raise ValueError
        year, month = params.get("year"), params.get("month")
        for value, high, low in ((year,2100,1900), (month,12,1)):
            if value is not None and (type(value) is not int or not low <= value <= high):
                raise ValueError
        origin = None
        if "point" in params:
            if "place" in params:
                raise ValueError
            origin = private_origin(params["point"])
        elif "place" in params:
            if not valid_lookup(params["place"]) or "radius" not in params:
                raise ValueError
            origin = municipality(params["place"])
        radius = params.get("radius")
        if radius is not None and (not origin or type(radius) is not int or not 1 <= radius <= 200):
            raise ValueError
        sid, = seasons(params["species"], catalog_only=True)["perfiles"]
        data = observations.snapshot()
        groups = {}
        unassigned = 0
        for row in data["points"].get(sid, ()):
            if row["abundance"] not in PRESENCE_ABUNDANCES:
                continue
            day = date.fromisoformat(row["date"])
            if year and day.year != year or month and day.month != month:
                continue
            lon, lat = row["coordinates"]
            distance = distance_m(origin, {"lon":lon, "lat":lat}) if origin else 0
            if radius and distance > radius * 1000:
                continue
            area = (row.get("habitat") or {}).get("area_id")
            if not area:
                unassigned += 1
                continue
            rank = (distance, -day.toordinal(), row["id"])
            if area not in groups or rank < groups[area][0]:
                groups[area] = (rank, row)
        from heapq import nsmallest
        rows = [dict(id=r["id"], area=r["area"], fecha=r["date"], point=r["coordinates"],
                     distancia_km=round(rank[0]/1000, 1) if origin else None)
                for rank, r in nsmallest(5, groups.values(), key=lambda item:item[0])]
        result = dict(consulta="findings", puntos=rows, revision=data["revision"], zonas=len(groups),
                      sin_zona=unassigned, especie=data["names"].get(sid, params["species"]))
        if len(json.dumps(result).encode()) > LIMIT:
            raise ValueError
        return 200, result
    except Clarify as exc:
        return 400, {"error":"unknown_species" if str(exc) == "unknown_species" else "unknown_place"}
    except (ValueError, KeyError, TypeError, RecursionError, OverflowError):
        return 400, {"error":"invalid_parameters"}
    except (OSError, sqlite3.Error):
        return 503, {"error":"source_unavailable"}
    finally:
        _lock.release()


def read_error(code, payload, params):
    """Return only public reasons and the bounded lookup needed for confirmation."""
    if code == 503:
        return {"error":"source_unavailable"}
    if "radius" in params and "place" not in params and payload.get("error") == "invalid_parameters":
        return {"error":"need_point"}
    reason = payload.get("error")
    species = params.get("species")
    if reason == "unknown_species" and valid_lookup(species) and len(species) <= 64:
        return {"error":reason, "species":species}
    return {"error":reason if reason in ("unknown_species","no_records","unknown_place") else "invalid_parameters"}


def dispatch(action, query, user, post, *, assistant=False, point=None):
    destinations = action in {"map-records", "map-forecast", "map-conditions", "map-site"}
    if destinations:
        if user.get("can_use_map_assistant") is not True:
            return 403, {"error": "forbidden"}
        action = action.removeprefix("map-")
    if action not in FIELDS and not (destinations and action == "site"):
        return 404, {"error": "not_found"}
    if post:
        return 405, {"error": "get_only"}
    try:
        params = parameters("municipality" if action == "site" else action, query,
                            point=point if assistant else None)
    except (ValueError, OverflowError):
        return 400, {"error": "invalid_parameters"}
    include_sites = user.get(sites.PERMISSION) is True
    if action in ("forecast", "conditions", "site") and not include_sites:
        return 403, {"error": "forbidden"}
    if action == "forecast":
        if not contract.can_access(user) or user.get(observations.PERMISSION) is not True:
            return 403, {"error": "forbidden"}
    elif action == "conditions":
        if user.get(observations.PERMISSION) is not True or user.get(history.PERMISSION) is not True:
            return 403, {"error": "forbidden"}
    elif action in ("observations", "records", "site") and user.get(observations.PERMISSION) is not True:
        return 403, {"error": "forbidden"}
    elif "end" in params and user.get(history.PERMISSION) is not True:
        return 403, {"error": "forbidden"}
    if not _lock.acquire(blocking=False):
        return 429, {"error": "busy"}
    try:
        result = project(action, params, destinations=destinations, catalog_only=assistant or destinations,
                         include_sites=include_sites)
        if len(json.dumps(result, allow_nan=False).encode()) > LIMIT:
            raise ValueError
        return 200, result
    except Clarify as exc:
        reason = str(exc)
        return 400, {"error": reason if reason in ("unknown_species", "no_records") else
                     "unknown_place" if "municipio" in reason.lower() else "invalid_parameters"}
    except (ValueError, KeyError, TypeError, AttributeError, OSError, RuntimeError, OverflowError,
            sqlite3.Error, zlib.error, IndexError, RecursionError, ImportError):
        return 503, {"error": "source_unavailable"}
    finally:
        _lock.release()
