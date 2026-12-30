"""Bounded projections for Qwen. Never forward a raw API response to the model."""
from collections import Counter
from datetime import date, timedelta
import http.client
import json
import math
import re
import sqlite3
import subprocess

from rainmapper_core.mushroom_read_geometry import distance_m, point
from rainmapper_core.mushroom_read_places import Clarify, key, municipality
from . import catalog
from . import rainmapper_read as api

MEANING = ("Favorables = registros cuya abundancia está marcada como favorable en el catálogo. "
           "No indica condiciones óptimas, "
           "probabilidad, comestibilidad ni predicción. Los registros pueden incluir ausencias.")
HINT = "No hay datos verificables para esta consulta. No inventes resultados ni reutilices cifras anteriores."


def run(function, *args):
    try:
        payload = function(*args)
        result = {"ok": True, **payload}
        if len(json.dumps(result, ensure_ascii=False, allow_nan=False).encode()) > 8192:
            raise ValueError
        return result
    except (api.Unavailable, Clarify) as exc:
        return {"ok": False, "error": str(exc)}
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError, OverflowError,
            RuntimeError, sqlite3.Error, subprocess.SubprocessError, http.client.HTTPException):
        return {"ok": False, "error": HINT}


def summary():
    return {"fuente": "Rainmapper HA", "criterio": MEANING, **api.counts(api.read(api.SPECIES))}


def public_label(value):
    if not isinstance(value, str) or not re.fullmatch(r"[\w .,'’·/()ºª&+-]{1,128}", value):
        raise ValueError
    return value


def habitat(data, sid, oid, revision):
    row = data["observation"]
    if data["revision"] != revision or row["id"] != oid or row["species_id"] != sid:
        raise ValueError
    altitude = row.get("altitude_m")
    if altitude is not None and (type(altitude) not in (int, float) or not -500 <= altitude <= 9000):
        raise ValueError
    result = {"altitud_m": altitude}
    for field, label in (("hosts", "hospedadores"), ("forest", "bosques")):
        if not isinstance(row[field], list) or len(row[field]) > 16:
            raise ValueError
        result[label] = [public_label(v) for v in row[field][:6]]
    return result


def records(especie, municipio="", radio_km=0, anio=0, mes=0, ficha=False):
    """Filter only a complete page for one species. A third GET is optional."""
    if (type(ficha) is not bool or type(anio) is not int or (anio and not 1900 <= anio <= 2100)
            or type(mes) is not int or not 0 <= mes <= 12 or type(radio_km) is not int
            or (not municipio and radio_km) or (municipio and not 1 <= radio_km <= 200)):
        raise Clarify("Indica municipio y radio de 1 a 200 km juntos, año y mes válidos, u omite esos filtros.")
    origin = municipality(municipio) if municipio else None
    sid = catalog.resolve_species(especie)["species_id"]
    with api.client() as get:
        source = get(api.SPECIES)
        api.counts(source)
        rows = [s for s in source["species"] if s["id"] == sid]
        if not rows:
            raise Clarify("La especie no figura entre las observaciones disponibles.")
        row, = rows
        n = row["mapped_count"]
        if type(n) is not int or not 0 <= n <= row["count"]:
            raise ValueError
        if n > 200:
            raise Clarify("Esta especie supera una página de 200 puntos. Solo hay recuento global verificable.")
        rev = source["revision"]
        if not re.fullmatch(r"[a-f0-9]{24}", rev):
            raise ValueError
        page = get(api.POINTS, species_id=sid, revision=rev)
        if (page["revision"] != rev or page["next_offset"] is not None
                or not isinstance(page["points"], list) or len(page["points"]) != n):
            raise ValueError
        by_year, by_month, abundance = Counter(), Counter(), Counter()
        selected, seen = [], set()
        for oid, lon, lat, stamp, category in page["points"]:
            if oid in seen or not re.fullmatch(r"[-a-zA-Z0-9_.]{1,128}", oid):
                raise ValueError
            seen.add(oid)
            pos = point({"lat": lat, "lon": lon})
            if not pos:
                raise ValueError
            day = date.fromisoformat(stamp)
            km = distance_m(origin, pos)/1000 if origin else None
            if ((anio and day.year != anio) or (mes and day.month != mes)
                    or (km is not None and km > radio_km)):
                continue
            flag = source["abundance_favorable"][category]
            if type(flag) is not int or flag not in (0, 1):
                raise ValueError
            abundance[public_label(category)] += 1
            by_month[day.month] += 1
            by_year[day.year] += 1
            selected.append((day.isoformat(), oid, category, flag))
        selected.sort(reverse=True)
        result = {"fuente": "Rainmapper HA · observaciones con posición", "especie": row["name"],
                  "registros": len(selected), "favorables": sum(s[3] for s in selected),
                  "sin_posicion_excluidas_antes_de_filtrar": row["count"]-n, "criterio": MEANING,
                  "por_mes": dict(by_month), "por_anio": dict(by_year), "abundancias": dict(abundance),
                  "ultimas": [{"fecha": s[0], "abundancia": s[2], "favorable": bool(s[3])}
                              for s in selected[:10]]}
        if origin:
            result.update(centro=origin["municipio"], radio_km_linea_recta=radio_km,
                          referencia=origin["referencia"])
        if anio:
            result["anio_filtrado"] = anio
        if mes:
            result["mes_filtrado"] = mes
        if selected and ficha:
            oid = selected[0][1]
            detail = get(api.DETAIL, id=oid, revision=rev)
            if detail["observation"]["date"] != selected[0][0]:
                raise ValueError
            result["habitat_del_primer_registro_mostrado"] = habitat(detail, sid, oid, rev)
        return result


def report(path, municipio, **params):
    place = municipality(municipio)
    with api.client() as get:
        grants = api.permissions(get(api.STATUS))
        if path == api.FORECAST and not (grants["mapa_prediccion"] and grants["observaciones"]):
            raise Clarify("La cuenta requiere Prediction access y Observation map access. "
                          "El servidor también debe ofrecer la API de lectura del Predictor.")
        if path == api.WEATHER and "end" in params and not grants["historico"]:
            raise Clarify("Para fechas históricas se requiere Historical map access y la API de lectura meteorológica.")
        data = get(path, place=place["codigo_ign"], **params)
    if (data["contrato"] != "map_read_v1" or data["codigo_ign"] != place["codigo_ign"]
            or data["edicion"] != place["edicion"] or data["municipio"] != place["municipio"]
            or data["consulta"] != path.rsplit("/", 1)[1]):
        raise ValueError
    return data


def weather(municipio, dias=7, hasta=""):
    if type(dias) is not int or dias not in (7, 15, 30, 60):
        raise Clarify("Los periodos disponibles son 7, 15, 30 o 60 días.")
    params = {"days": dias}
    if hasta:
        params["end"] = date.fromisoformat(hasta).isoformat()
    data = report(api.WEATHER, municipio, **params)
    start, end = date.fromisoformat(data["desde"]), date.fromisoformat(data["hasta"])
    expected = date.fromisoformat(hasta) if hasta else date.fromisoformat(data["hoy"])-timedelta(days=1)
    if ((end-start).days != dias-1 or data["dias"] != dias or len(data["estaciones"]) > 5
            or end != expected or data["estado"] not in ("completo", "parcial", "sin_datos")
            or (data["estado"] == "sin_datos") != (not data["estaciones"])):
        raise ValueError
    result = []
    for row in data["estaciones"]:
        station = {"estacion": public_label(row["estacion"]), "km": row["km"]}
        if type(station["km"]) not in (int, float) or not 0 <= station["km"] <= 15:
            raise ValueError
        for metric in ("rain_mm", "temp_min_c", "temp_max_c", "humidity_min_pct", "humidity_max_pct"):
            value, count = row[metric], row[metric+"_dias"]
            if type(count) is not int or not 0 <= count <= dias or (value is None) != (count == 0):
                raise ValueError
            if value is not None and (type(value) not in (int, float) or not math.isfinite(value)):
                raise ValueError
            if value is not None and ((metric == "rain_mm" and value < 0)
                                      or (metric.startswith("humidity") and not 0 <= value <= 100)):
                raise ValueError
            if data["estado"] == "completo" and count != dias:
                raise ValueError
            station[metric], station[metric+"_dias"] = value, count
        result.append(station)
    return {"fuente": "Estaciones de Rainmapper HA", "municipio": data["municipio"],
            "estado": data["estado"], "desde": start.isoformat(), "hasta": end.isoformat(),
            "estaciones": result, "criterio": "Hasta cinco estaciones a 15 km de la referencia municipal. "
            "Acumulado de lluvia y extremos por estación. Indica los días con dato. No sumes estaciones."}


def forecast(municipio, radio_km, fecha, especie=""):
    if type(radio_km) is not int or not 1 <= radio_km <= 200:
        raise Clarify("Indica un radio en línea recta de 1 a 200 km.")
    day = {"hoy": "today", "avui": "today", "manana": "tomorrow", "dema": "tomorrow"}.get(key(fecha))
    params = {"radius": radio_km, "date": day or date.fromisoformat(fecha).isoformat()}
    if especie:
        params["species"] = catalog.resolve_species(especie)["species_id"]
    data = report(api.FORECAST, municipio, **params)
    status = data["estado"]
    today = date.fromisoformat(data["hoy"])
    expected = (today + timedelta(days=int(day == "tomorrow"))).isoformat() if day else params["date"]
    if data["radio_km"] != radio_km or data["fecha"] != expected:
        raise ValueError
    result = {"fuente": "Predictor semanal de Rainmapper HA", "municipio": data["municipio"],
              "fecha": date.fromisoformat(data["fecha"]).isoformat(), "radio_km": radio_km,
              "estado": status, "criterio": "Áreas por distancia recta al centroide. IFF de 0 a 100, "
              "no porcentaje de éxito. Respeta dictámenes y empates. Con cobertura parcial no hay ganador global."}
    if especie:
        result["especie_solicitada"] = params["species"]
    if status != "sin_publicacion":
        for field in ("emision", "inicio", "fin"):
            result[field] = date.fromisoformat(data[field]).isoformat()
        if result["fin"] < result["inicio"]:
            raise ValueError
    if status in ("caducado", "sin_publicacion", "fecha_sin_cobertura", "especie_sin_modelo",
                  "fuera_temporada", "sin_cobertura", "sin_candidatos", "abstencion"):
        return {**result, "aviso": "Sin recomendación para esta consulta. No extrapolar."}
    if (status not in ("parcial", "completo") or not 1 <= len(data["resultados"]) <= 5
            or not date.fromisoformat(data["inicio"]) <= today <= date.fromisoformat(expected) <= date.fromisoformat(data["fin"])):
        raise ValueError
    for field in ("clasificadas", "abstenciones", "sin_datos_o_geometria", "especies_fuera_temporada", "favorables"):
        if type(data[field]) is not int or not 0 <= data[field] <= 512:
            raise ValueError
        result[field] = data[field]
    if (type(data["empate_en_corte"]) is not bool or data["favorables"] > data["clasificadas"]
            or min(5, data["clasificadas"]) != len(data["resultados"])
            or (status == "parcial") != bool(data["sin_datos_o_geometria"])):
        raise ValueError
    result["empate_en_corte"] = data["empate_en_corte"]
    if not data["favorables"]:
        result["aviso"] = "Ninguna de las clasificadas es favorable. No recomendar una salida."
    result["resultados"] = []
    for row in data["resultados"]:
        if (row["dictamen"] not in ("favorable", "uncertain", "unfavorable")
                or type(row["km"]) not in (int, float) or not 0 <= row["km"] <= radio_km
                or not isinstance(row["motivos"], list) or len(row["motivos"]) > 3
                or (especie and row["especie"] != params["species"])):
            raise ValueError
        low, high = row["iff_min_max"]
        if (any(type(n) is not int for n in (low, high, row["puesto"]))
                or not 0 <= low <= high <= 100 or not 1 <= row["puesto"] <= 5):
            raise ValueError
        result["resultados"].append({k: public_label(row[k]) for k in ("area", "especie", "dictamen", "confianza")}
                                    | {"motivos": [public_label(v) for v in row["motivos"]],
                                       "puesto": row["puesto"], "km": row["km"], "iff_min_max": [low, high]})
    return result
