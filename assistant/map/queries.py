"""Bounded projections for Qwen. Never forward a raw API response to the model."""
from datetime import date, timedelta
import http.client
import json
import math
import re
import sqlite3
import subprocess

from rainmapper_core.mushroom_read_geometry import point
from rainmapper_core.mushroom_read_places import Clarify, key, valid_lookup
from rainmapper_core.mushroom_phenology import PRESENCE_ABUNDANCES, season_phase_for_months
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


def summary(municipio="", radio_km=0, anio=0, mes=0, fechas=False, *, reader=None, desde_punto=False):
    if type(desde_punto) is not bool or desde_punto and (reader is None or municipio):
        raise ValueError
    located = municipio or desde_punto
    base = {"fuente": api.SOURCE, "criterio": MEANING}
    if (type(anio) is not int or (anio and not 1900 <= anio <= 2100)
            or type(mes) is not int or not 0 <= mes <= 12 or type(radio_km) is not int
            or (not located and radio_km) or (located and not 1 <= radio_km <= 200)):
        raise Clarify("Indica municipio y radio de 1 a 200 km juntos, año y mes válidos, u omite esos filtros.")
    if type(fechas) is not bool:
        raise ValueError
    if reader is None and not (municipio or anio or mes or fechas):
        return {**base, **api.counts(api.read(api.SPECIES))}
    params = {k: v for k, v in (("year", anio), ("month", mes), ("radius", radio_km)) if v}
    if fechas:
        params["dates"] = 1
    data = report(api.OBSERVATIONS, municipio, reader=reader, **params)
    if (data["anio"], data["mes"], data["radio_km"]) != (anio, mes, radio_km):
        raise ValueError
    excluded = data["sin_posicion_excluidas"]
    if type(excluded) is not int or not 0 <= excluded <= 10000 or (not located and excluded):
        raise ValueError
    if located:
        base.update(centro="Punto elegido" if desde_punto else data["municipio"],
                    radio_km_linea_recta=radio_km, sin_posicion_excluidas=excluded)
    if anio:
        base["anio_filtrado"] = anio
    if mes:
        base["mes_filtrado"] = mes
    if fechas:
        days = data["fechas_recientes"]
        more, total = data["hay_mas_fechas"], data["total_observaciones"]
        if (type(more) is not bool or type(total) is not int or not isinstance(days, list)
                or not len(days) <= total <= 10000 or len(days) > 10 or bool(days) != bool(total)
                or more and (len(days) != 10 or total <= 10)):
            raise ValueError
        for i, value in enumerate(days):
            day = date.fromisoformat(value)
            if (value != day.isoformat() or i and value >= days[i-1]
                    or anio and day.year != anio or mes and day.month != mes):
                raise ValueError
        return dict(base, total_observaciones=total, fechas_recientes=days, hay_mas_fechas=more,
                    criterio="Días distintos con observaciones de cualquier especie, incluidas ausencias. No equivalen a visitas.")
    return {**base, **api.counts({"species": [dict(name=name, count=n, favorable_count=f)
                                              for name, n, f in data["recuentos"]]})}


def target_day(value, today):
    relative = {"hoy": 0, "avui": 0, "manana": 1, "dema": 1}.get(key(value))
    return today + timedelta(days=relative) if relative is not None else date.fromisoformat(value)


def seasons(especie="", mes=0, fecha=""):
    """Resolve the installation calendar without needing a prediction or a location."""
    if type(mes) is not int or not 0 <= mes <= 12 or (mes and fecha):
        raise Clarify("Indica un mes del 1 al 12 o una fecha, solo uno de los dos.")
    data = report(api.SEASONS, "", **({"species": especie} if especie else {}))
    result = {"fuente": f"Perfiles de temporada de {api.SOURCE}",
              "alcance": "Meses sin orden de preferencia. No indican presencia local, predicción ni comestibilidad."}
    if fecha:
        day = target_day(fecha, date.fromisoformat(data["hoy"]))
        result.update(fecha=day.isoformat(), zona_horaria=data["zona_horaria"])
        mes = day.month
    profiles = data["perfiles"]
    if not isinstance(profiles, dict) or not 1 <= len(profiles) <= 128:
        raise ValueError
    groups = {"main": "principal", "secondary": "secundaria", "unknown": "sin_calendario",
              "out_of_season": "fuera_de_temporada"}
    matches, names, common_names = [], [], []
    remaining = 7600
    if mes:
        result.update(mes=mes, principal=[], secundaria=[], sin_calendario=[])
    for sid, (name, common, main, secondary) in profiles.items():
        if (not re.fullmatch(r"[a-z][a-z0-9_]{0,95}", sid) or not isinstance(common, list)
                or any(not isinstance(ms, list) or len(ms) > 12 or
                       any(type(m) is not int or not 1 <= m <= 12 for m in ms) for ms in (main, secondary))):
            raise ValueError
        names.append(public_label(name))
        aliases = [public_label(c) for c in common]
        if not especie and not mes:
            remaining -= len(json.dumps([name, aliases], ensure_ascii=False).encode()) + 8
            if remaining < 0:
                raise ValueError
            common_names.append(aliases)
        if mes:
            phase = groups[season_phase_for_months(date(2000, mes, 1), main, secondary)]
        if especie:
            matches.append((sid, name, aliases, main, secondary, phase if mes else None))
        elif mes and phase != "fuera_de_temporada":
            result[phase].append({"especie": name, "nombre": aliases[0] if aliases else name})
    if not especie:
        if not mes:
            result.update(especies=names, nombres_comunes=common_names,
                          aviso="Nombres comunes en el mismo orden que las especies. Para temporadas consulta por mes o fecha.")
        return result
    if len(matches) != 1:
        raise Clarify("Especie desconocida o ambigua en Rainmapper. Pide el nombre concreto.")
    sid, name, aliases, main, secondary, phase = matches[0]
    for field in ("principal", "secundaria", "sin_calendario"):
        result.pop(field, None)
    result.update(especie=name, nombres=aliases, meses_principales=main, meses_secundarios=secondary)
    if mes:
        result["temporada"] = phase
    for field in ("hospedadores_principales", "bosques_principales"):
        if not isinstance(data[field], list) or len(data[field]) > 16:
            raise ValueError
        result[field] = [public_label(x) for x in data[field]]
    return result


def public_label(value):
    if not isinstance(value, str) or not re.fullmatch(r"[\w .,'’·/()ºª&+-]{1,128}", value):
        raise ValueError
    return value


def municipality(nombre):
    data = report(api.MUNICIPALITY, nombre)
    coordinates = point(data)
    if coordinates is None or data["fuente"] != "IGN":
        raise ValueError
    return {**coordinates, **{k: data[k] for k in ("municipio", "codigo_ign", "edicion", "fuente", "referencia")}}


def observation_result(category):
    if category in PRESENCE_ABUNDANCES:
        return "presencia"
    return "ausencia" if category == "absent" else "sin clasificar"


def monthly_results(result, data):
    totals = result["por_mes"]
    details = {m: {} for m in sorted(totals)}
    for label in ("presencias", "ausencias", "favorables"):
        monthly = data[label + "_por_mes"]
        if not isinstance(monthly, dict) or len(monthly) > 12:
            raise ValueError
        for key, n in monthly.items():
            if type(key) not in (str, int) or str(int(key)) != str(key):
                raise ValueError
            month = int(key)
            if type(n) is not int or not 0 < n <= totals.get(month, 0) or label in details[month]:
                raise ValueError
            details[month][label] = n
        if sum(row.setdefault(label, 0) for row in details.values()) != result[label]:
            raise ValueError
    for month, row in details.items():
        other = totals[month] - row["presencias"] - row["ausencias"]
        if other < 0:
            raise ValueError
        if other:
            row["sin_clasificar"] = other
        row["desfavorables"] = totals[month] - row["favorables"]
    return details


def records(especie, municipio="", radio_km=0, anio=0, mes=0, ficha=False, ultima=False, pagina=1, *, reader=None):
    """Use a single revision, with no transfer of private points."""
    if (type(ficha) is not bool or type(anio) is not int or (anio and not 1900 <= anio <= 2100)
            or type(mes) is not int or not 0 <= mes <= 12 or type(radio_km) is not int
            or (not municipio and radio_km) or (municipio and not 1 <= radio_km <= 200)):
        raise Clarify("Indica municipio y radio de 1 a 200 km juntos, año y mes válidos, u omite esos filtros.")
    if type(ultima) is not bool:
        raise ValueError
    if type(pagina) is not int or not 1 <= pagina <= 2000 or (pagina > 1 and (ultima or not ficha)):
        raise Clarify("Para pasar de página usa ficha=true y ultima=false.")
    params = {k: v for k, v in (("year", anio), ("month", mes), ("radius", radio_km), ("detail", int(ficha))) if v}
    if pagina > 1:
        params["page"] = pagina
    data = report(api.RECORDS, municipio, reader=reader, species=especie, **params)
    if (data["anio"], data["mes"], data["radio_km"]) != (anio, mes, radio_km):
        raise ValueError
    result = {"fuente": f"{api.SOURCE} · observaciones con posición", "especie": public_label(data["especie"]),
              "criterio": MEANING}
    for field in ("registros", "favorables", "sin_posicion_excluidas_antes_de_filtrar"):
        if type(data[field]) is not int or not 0 <= data[field] <= 10000:
            raise ValueError
        result[field] = data[field]
    count = result["registros"]
    offset = (pagina - 1) * 5
    expected = min(10 if pagina == 1 else 5, max(0, count - offset))
    if data.get("pagina", 1) != pagina or result["favorables"] > count or len(data["ultimas"]) != expected:
        raise ValueError
    if ficha and not ultima:
        result["pagina"] = pagina
        if pagina * 5 < count:
            result["siguiente_pagina"] = pagina + 1
        if offset and not expected:
            raise Clarify("No quedan más fichas con esos filtros.")
    for field, limit in (("por_mes", 12), ("por_anio", 201), ("abundancias", 64)):
        items = data[field]
        if (not isinstance(items, dict) or len(items) > limit or
                any(type(n) is not int or n <= 0 for n in items.values()) or sum(items.values()) != count):
            raise ValueError
        result[field] = {(public_label(k) if field == "abundancias" else int(k)): n for k, n in items.items()}
        if len(result[field]) != len(items):
            raise ValueError
    if (any(not 1 <= m <= 12 or mes and m != mes for m in result["por_mes"]) or
            any(not 1 <= y <= 9999 or anio and y != anio for y in result["por_anio"])):
        raise ValueError
    result["presencias"] = sum(n for k, n in result["abundancias"].items() if k in PRESENCE_ABUNDANCES)
    result["ausencias"] = result["abundancias"].get("absent", 0)
    result["desfavorables"] = count - result["favorables"]
    if any(k in data for k in ("presencias_por_mes", "ausencias_por_mes", "favorables_por_mes")):
        result["desglose_mensual"] = monthly_results(result, data)
    result["criterio"] = ("Resultado observado según abundancia. Muy escasa (very_scarce) es presencia, "
                          "absent es ausencia y pending queda sin clasificar. Favorable para recolección según "
                          "prediction_favorable del catálogo de Rainmapper. Son dos clasificaciones de los mismos "
                          "registros, no se suman entre sí. por_mes incluye todos los registros.")
    result["ultimas"] = []
    for row in data["ultimas"]:
        day = date.fromisoformat(row["fecha"])
        if (type(row["favorable"]) is not bool or row["abundancia"] not in result["abundancias"]
                or day.month not in result["por_mes"] or day.year not in result["por_anio"]):
            raise ValueError
        if (day.isoformat() != row["fecha"] or
                result["ultimas"] and row["fecha"] > result["ultimas"][-1]["fecha"]):
            raise ValueError
        result["ultimas"].append(dict(fecha=row["fecha"], abundancia=row["abundancia"],
                                      resultado=observation_result(row["abundancia"]), favorable=row["favorable"]))
    if municipio:
        result.update(centro=data["municipio"], radio_km_linea_recta=radio_km, referencia=data["referencia"])
    if anio:
        result["anio_filtrado"] = anio
    if mes:
        result["mes_filtrado"] = mes
    if count and ficha:
        if "fichas" in data:
            result["fichas"] = record_cards(data["fichas"], result["ultimas"])
            result["alcance_fichas"] = (
                "Hasta 5 fichas. Área guardada, no municipio. Solo campo se anotó in situ. GIS y zona son contexto. "
                "Hasta 3 nombres por lista. otros_registros comparte fecha y microárea con su ficha: misma salida. "
                "Distingue presencias de ausencias. Nulo = sin referencia. "
                "No cruces totales anuales y mensuales para deducir meses de un año.")
            if all("area" not in card for card in result["fichas"]):
                result["alcance_fichas"] = "Hasta 5 fichas. Distingue los datos de campo de los datos GIS."
        field = "habitat_del_primer_registro_mostrado"
        detail = data[field]
        altitude = detail["altitud_m"]
        if altitude is not None and (type(altitude) not in (int, float) or not -500 <= altitude <= 9000):
            raise ValueError
        result[field] = {"altitud_m": altitude}
        for label in ("hospedadores", "bosques"):
            if not isinstance(detail[label], list) or len(detail[label]) > 6:
                raise ValueError
            result[field][label] = [public_label(v) for v in detail[label]]
    if ultima:
        scope = {k: result[k] for k in ("fuente", "especie", "centro", "radio_km_linea_recta", "referencia",
                 "anio_filtrado", "mes_filtrado", "registros", "sin_posicion_excluidas_antes_de_filtrar") if k in result}
        card = None
        if count:
            first = result["fichas"][0] if ficha else result["ultimas"][0]
            card = {k: first[k] for k in ("fecha", "abundancia", "resultado", "favorable", "area", "altitud_m") if k in first}
        return dict(scope, ultima_observacion=card,
                    criterio="Observación, no visita. Área guardada, no municipio. Favorable indica interés para recolección según catálogo.")
    if pagina > 1:
        result.pop("ultimas")
    return result


def report(path, municipio, *, reader=None, **params):
    if not municipio and path not in (api.SEASONS, api.OBSERVATIONS, api.RECORDS, api.CONDITIONS, api.FORECAST):
        raise Clarify("Indica el municipio de referencia.")
    if municipio:
        params["place"] = municipio
    for field in ("place", "species"):
        if field in params and not valid_lookup(params[field]):
            raise Clarify("Indica el nombre o código de Rainmapper.")
    # Each endpoint authorizes the current session. A preflight would repeat
    # the device write and still could not guarantee access at read time.
    if reader is not None:
        data = reader(path, **params)
    else:
        with api.client() as get:
            data = get(path, **params)
    if (data["contrato"] != "map_read_v1" or data["consulta"] != path.rsplit("/", 1)[1]
            or not municipio and ("municipio" in data or "codigo_ign" in data)
            or (municipio and (not re.fullmatch(r"[0-9]{11}", data["codigo_ign"])
                                or key(municipio) not in (key(data["municipio"]), data["codigo_ign"])))):
        raise ValueError
    return data


def weather(municipio, dias=7, hasta=""):
    if type(dias) is not int or not 1 <= dias <= 60:
        raise Clarify("Indica un periodo de 1 a 60 días.")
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
        for field, measured in (("dias_con_lluvia", "rain_mm_dias"), ("dias_bajo_cero", "temp_min_c_dias")):
            if not station[measured]:
                if row[field] is not None:
                    raise ValueError
            elif type(row[field]) is not int or not 0 <= row[field] <= station[measured]:
                raise ValueError
            station[field] = row[field]
        last = row["ultima_lluvia"]
        if row["dias_con_lluvia"]:
            if not start <= date.fromisoformat(last) <= end:
                raise ValueError
        elif last is not None:
            raise ValueError
        station["ultima_lluvia"] = last
        result.append(station)
    return {"fuente": f"Estaciones de {api.SOURCE}", "municipio": data["municipio"],
            "estado": data["estado"], "desde": start.isoformat(), "hasta": end.isoformat(),
            "estaciones": result, "criterio": "Hasta cinco estaciones a 15 km de la referencia municipal. "
            "Lluvia > 0 mm y mínimas < 0 °C solo en días observados. No sumes estaciones ni rellenes huecos."}


def forecast(municipio="", radio_km=0, fecha="hoy", especie=""):
    check_scope(municipio, radio_km)
    day = {"hoy": "today", "avui": "today", "manana": "tomorrow", "dema": "tomorrow"}.get(key(fecha))
    params = {"date": day or date.fromisoformat(fecha).isoformat()}
    if municipio:
        params["radius"] = radio_km
    if especie:
        params["species"] = especie
    data = report(api.FORECAST, municipio, **params)
    status = data["estado"]
    today = date.fromisoformat(data["hoy"])
    expected = (today + timedelta(days=int(day == "tomorrow"))).isoformat() if day else params["date"]
    if data["radio_km"] != radio_km or data["fecha"] != expected:
        raise ValueError
    result = {"fuente": f"Predictor semanal de {api.SOURCE}", "municipio": data.get("municipio"),
              "fecha": date.fromisoformat(data["fecha"]).isoformat(), "radio_km": radio_km,
              "estado": status, "criterio": "Áreas por distancia recta al centroide. IFF de 0 a 100, "
              "no porcentaje de éxito. Respeta dictámenes y empates. Con cobertura parcial no hay ganador global."}
    if not municipio:
        result.pop("radio_km")
        result.pop("municipio")
        result["alcance"] = "Todas las áreas disponibles, sin radio."
        result["criterio"] = "IFF de 0 a 100, no porcentaje de éxito. Con cobertura parcial no hay ganador global."
    if especie:
        sid = data["especie_solicitada"]
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,95}", sid):
            raise ValueError
        result["especie_solicitada"] = sid
    if status != "sin_publicacion":
        for field in ("emision", "inicio", "fin"):
            result[field] = date.fromisoformat(data[field]).isoformat()
        if result["fin"] < result["inicio"]:
            raise ValueError
    if "desglose_dia" in data and "por_especie" not in data:
        raise ValueError
    if "por_especie" in data:
        summary = data["por_especie"]
        if not isinstance(summary, dict) or len(summary) > 128:
            raise ValueError
        totals = [0, 0, 0, 0]
        result["por_especie"] = {}
        for kind, (phase, *values) in summary.items():
            if (not re.fullmatch(r"[a-z][a-z0-9_]{0,95}", kind)
                    or (especie and kind != sid) or phase not in ("main", "secondary", "out_of_season")
                    or len(values) != 4 or any(type(n) is not int or not 0 <= n <= 512 for n in values)
                    or values[1] > values[0] or (phase == "out_of_season" and any(values))):
                raise ValueError
            totals = [a+b for a, b in zip(totals, values)]
            result["por_especie"][kind] = dict(temporada=phase, clasificadas=values[0], favorables=values[1],
                                                 abstenciones=values[2], sin_datos_o_geometria=values[3])
        if (sum(totals) - totals[1] > 512
                or totals != [data[k] for k in ("clasificadas", "favorables", "abstenciones", "sin_datos_o_geometria")]):
            raise ValueError
        result["unidad"] = "Pares especie-área solo de la fecha consultada. Inicio y fin delimitan la publicación."
        if "desglose_dia" in data:
            detail = data["desglose_dia"]
            pairs = (("inciertas", "desfavorables"), ("abstenciones_en_seleccion_de_modelo", "abstenciones_del_dictamen"),
                     ("sin_geometria", "sin_resultado"))
            if (not isinstance(detail, dict) or set(detail) != {key for pair in pairs for key in pair}
                    or any(type(n) is not int or n < 0 for n in detail.values())
                    or [detail[a]+detail[b] for a,b in pairs] != [totals[0]-totals[1], *totals[2:]]):
                raise ValueError
            result["desglose_dia"] = detail
    if status in ("caducado", "sin_publicacion", "fecha_sin_cobertura", "especie_sin_modelo",
                  "fuera_temporada", "sin_cobertura", "sin_candidatos", "abstencion"):
        result.pop("criterio")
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
                or not valid_distance(row["km"], radio_km)
                or not isinstance(row["motivos"], list) or len(row["motivos"]) > 3
                or (especie and row["especie"] != sid)):
            raise ValueError
        low, high = row["iff_min_max"]
        if (any(type(n) is not int for n in (low, high, row["puesto"]))
                or not 0 <= low <= high <= 100 or not 1 <= row["puesto"] <= 5):
            raise ValueError
        result["resultados"].append({k: public_label(row[k]) for k in ("area", "especie", "dictamen", "confianza")}
                                    | {"motivos": [public_label(v) for v in row["motivos"]],
                                       "puesto": row["puesto"], "km": row["km"], "iff_min_max": [low, high]})
    extra = data.get("otros_favorables", {})
    if not isinstance(extra, dict) or len(extra) > 5:
        raise ValueError
    for kind, (name, km, confidence, interval) in extra.items():
        counts = result["por_especie"][kind]
        low, high = interval
        if (not counts["favorables"] or any(r["especie"] == kind for r in result["resultados"])
                or not valid_distance(km, radio_km) or type(low) is not int or type(high) is not int
                or not 0 <= low <= high <= 100):
            raise ValueError
        counts["ejemplo_favorable_fuera_del_top_5"] = dict(
            area=public_label(name), km=km, confianza=public_label(confidence), iff_min_max=[low, high])
    return result


def check_scope(municipio, radio):
    if (type(radio) is not int or not 0 <= radio <= 200 or bool(municipio) != bool(radio)):
        raise Clarify("Indica municipio y radio de 1 a 200 km juntos, u omite ambos para todas las áreas.")


def valid_distance(value, radius):
    return value is None if not radius else type(value) in (float, int) and 0 <= value <= radius


def altitude(value):
    if value is not None and (type(value) not in (int, float) or not -500 <= value <= 9000):
        raise ValueError
    return value


def record_cards(cards, latest):
    if not isinstance(cards, list) or len(cards) != min(5, len(latest)):
        raise ValueError
    result = []
    for row, ref in zip(cards, latest):
        if row["fecha"] != ref["fecha"] or row["abundancia"] != ref["abundancia"]:
            raise ValueError
        area = row.get("area")
        card = dict(fecha=ref["fecha"], abundancia=ref["abundancia"], resultado=ref["resultado"],
                    favorable=ref["favorable"], altitud_m=altitude(row["altitud_m"]))
        if "area" in row:
            card["area"] = public_label(area) if area is not None else None
        elif any(k in row for k in ("otros_registros", "hay_mas_otros", "hospedadores_zona", "bosques_zona")):
            raise ValueError
        for group in ("hospedadores", "bosques"):
            for source in ("campo", "gis", "zona"):
                k = group + "_" + source
                if k in row:
                    if not isinstance(row[k], list) or len(row[k]) > 3:
                        raise ValueError
                    card[k] = [public_label(v) for v in row[k]]
        if "area" not in row:
            result.append(card)
            continue
        others = row["otros_registros"]
        if (area is None) != (others is None) or type(row["hay_mas_otros"]) is not bool:
            raise ValueError
        if others is not None:
            if not isinstance(others, list) or len(others) > 3:
                raise ValueError
            card["otros_registros"] = [dict(especie=public_label(name), abundancia=public_label(amount),
                                            resultado=observation_result(amount))
                                        for name, amount in others]
            if row["hay_mas_otros"]:
                card["hay_mas_otros"] = True
        result.append(card)
    return result


def checked_sample(row, start, end, days):
    if row is None:
        return None
    if not valid_distance(row["km_estacion"], 15):
        raise ValueError
    sample = dict(estacion=public_label(row["estacion"]), km_estacion=row["km_estacion"])
    for k, counter in (("lluvia_mm", "dias_con_dato_lluvia"), ("minima_c", "dias_minima_medidos")):
        v, n = row[k], row[counter]
        if (type(n) is not int or not 0 <= n <= days or (v is None) != (n == 0)
                or v is not None and (type(v) not in (float, int) or not math.isfinite(v))):
            raise ValueError
        sample[k], sample[counter] = v, n
    frost, last = row["dias_bajo_cero"], row["ultima_lluvia"]
    wet = row["dias_con_lluvia"]
    if (sample["lluvia_mm"] is not None and sample["lluvia_mm"] < 0
            or (wet is None) != (sample["dias_con_dato_lluvia"] == 0)
            or wet is not None and (type(wet) is not int or not 0 <= wet <= sample["dias_con_dato_lluvia"])
            or bool(wet) != bool(last)
            or last is not None and not start <= date.fromisoformat(last) <= end
            or (sample["dias_minima_medidos"] == 0) != (frost is None)
            or frost is not None and (type(frost) is not int or not 0 <= frost <= sample["dias_minima_medidos"])):
        raise ValueError
    return dict(sample, dias_bajo_cero=frost, dias_con_lluvia=wet, ultima_lluvia=last,
                cobertura="completa" if sample["dias_con_dato_lluvia"] == sample["dias_minima_medidos"] == days else "parcial")


def conditions(municipio="", radio_km=0, especie="", dias=15, hasta="", pagina=1, detalle=True, *, reader=None):
    check_scope(municipio, radio_km)
    if type(detalle) is not bool:
        raise ValueError
    if type(dias) is not int or not 1 <= dias <= 30 or type(pagina) is not int or not 1 <= pagina <= 999:
        raise Clarify("Usa entre 1 y 30 días y una página desde 1.")
    params = dict(days=dias, page=pagina)
    if municipio:
        params["radius"] = radio_km
    if especie:
        params["species"] = especie
    if hasta:
        params["end"] = date.fromisoformat(hasta).isoformat()
    data = report(api.CONDITIONS, municipio, reader=reader, **params)
    today = date.fromisoformat(data["hoy"])
    end = date.fromisoformat(data["hasta"])
    start = end - timedelta(days=dias - 1)
    if (end >= today or end != (date.fromisoformat(hasta) if hasta else today - timedelta(days=1))
            or start.isoformat() != data["desde"] or (end+timedelta(days=1)).isoformat() != data["temporada_en"]
            or data["radio_km"] != radio_km or data["pagina"] != pagina):
        raise ValueError
    result = dict(fuente=api.SOURCE, temporada_en=data["temporada_en"], desde=data["desde"], hasta=data["hasta"],
                  alcance="Áreas guardadas sin radio", pagina=pagina, por_especie={}, ejemplos=[],
                  criterio="Coinciden hospedador y bosque principales en una microárea. Se excluyen altitudes "
                           "incompatibles conocidas. Recuentos de hábitat, no de fructificación. Ejemplos sin "
                           "ranking predictivo. Meteo de estación cercana, no del setal. No afirmar presencia.")
    if municipio:
        result.update(alcance="Distancia recta al punto de referencia de cada microárea",
                      centro=public_label(data["municipio"]), radio_km=radio_km)
    for k in ("microareas", "sin_posicion", "habitat_incompleto", "con_coincidencias"):
        if type(data[k]) is not int or not 0 <= data[k] <= 2000:
            raise ValueError
        result[k] = data[k]
    total = result["con_coincidencias"]
    if total + result["habitat_incompleto"] > result["microareas"]:
        raise ValueError
    phases = {"main":"principal", "secondary":"secundaria", "out_of_season":"fuera", "unknown":"desconocida"}
    if len(data["resumen"]) > 32 or especie and len(data["resumen"]) != 1:
        raise ValueError
    for name, phase, count in data["resumen"]:
        if name in result["por_especie"] or count is not None and (type(count) is not int or not 0 <= count <= total):
            raise ValueError
        result["por_especie"][public_label(name)] = dict(temporada=phases[phase], microareas_compatibles=count)
    if len(data["ejemplos"]) != min(5, max(0, total - (pagina-1)*5)):
        raise ValueError
    for row in data["ejemplos"]:
        if (not valid_distance(row["km"], radio_km) or not 1 <= len(row["coincidencias"]) <= 8
                or len(row["altitud_m"]) != 2 or type(row["omitidas"]) is not int or not 0 <= row["omitidas"] <= 24):
            raise ValueError
        example = dict(area=public_label(row["area"]), altitud_m=[altitude(v) for v in row["altitud_m"]],
                       habitat={}, meteo=checked_sample(row["meteo"], start, end, dias))
        if municipio:
            example["km"] = row["km"]
        if row["omitidas"]:
            example["otras_especies_omitidas"] = row["omitidas"]
        for name, host, forest, overlap in row["coincidencias"]:
            if (not result["por_especie"][name]["microareas_compatibles"]
                    or overlap not in ("completa", "parcial", "desconocida")):
                raise ValueError
            example["habitat"][name] = [public_label(host), public_label(forest), "altitud " + overlap]
        result["ejemplos"].append(example)
    if total > pagina * 5:
        result["siguiente_pagina"] = pagina + 1
    if not detalle and pagina == 1:
        # A preview never advances the cursor past examples 3–5.
        result.pop("siguiente_pagina", None)
        result["ejemplos"] = result["ejemplos"][:2]
        result["dias_periodo"] = dias
        result["criterio"] = ("Solo hábitat compatible. No implica fructificación. Meteo de cada estación, "
                              "sin extrapolar. Indica días medidos sobre el periodo.")
        if total > 2:
            result["mas_ejemplos"] = "Usa detalle=true desde la página 1."
    return result
