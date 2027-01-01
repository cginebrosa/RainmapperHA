"""Small, read-only field evidence. No prediction, scoring or search by private coordinates."""
from collections import defaultdict
from itertools import islice
from datetime import timedelta
from heapq import nsmallest
import json
import math
import re

from rainmapper_core.mushroom_phenology import season_phase_for_months
from rainmapper_core.mushroom_read_geometry import distance_m, point

PAGE = 5


def station_label(value):
    # Some station owners use an email address as their display name.
    if isinstance(value, str) and re.fullmatch(r"[\w .,'’·/()ºª&+-]{1,96}", value):
        return value
    return "Estación cercana"


def reserve(remaining, row):
    remaining -= len(json.dumps(row, allow_nan=False)) + 2
    if remaining < 0:
        raise ValueError
    return remaining


def labels(data, group, ids):
    return [data["labels"][group][k]["es"] for k in ids if k in data["labels"][group]]


def record_details(data, latest, place, radius, remaining, *, include_sites=False):
    """Same date and same saved micro-area are evidence of coincidence only."""
    selected = [data["records"][oid] for _, oid, *_ in latest[:PAGE]]
    by_site = defaultdict(list)
    for i, row in enumerate(selected):
        if include_sites and row.get("habitat"):
            by_site[row["date"], id(row["habitat"])].append(i)
    others = [[] for _ in selected]
    truncated = [False] * len(selected)
    for row in data["records"].values() if by_site else ():
        indices = by_site.get((row["date"], id(row.get("habitat"))))
        if not indices or not row["coordinates"]:
            continue
        lon, lat = row["coordinates"]
        if place and distance_m(place, dict(lat=lat, lon=lon)) > radius * 1000:
            continue
        for i in indices:
            if row["species_id"] == selected[i]["species_id"]:
                continue
            if len(others[i]) == 3:
                truncated[i] = True
                continue
            others[i].append([data["names"][row["species_id"]], row["abundance"]])

    cards = []
    for i, row in enumerate(selected):
        site = row.get("habitat") if include_sites else None
        card = dict(fecha=row["date"], altitud_m=row["altitude_m"], abundancia=row["abundance"])
        if include_sites:
            card.update(area=site["area"] if site else None, otros_registros=others[i] if site else None,
                        hay_mas_otros=truncated[i])
        for field, table, title in (("hosts", "host_taxa", "hospedadores"), ("forest", "forest_types", "bosques")):
            for gis, suffix in ((False, "_campo"), (True, "_gis")):
                ids = [v for j, v in enumerate(row[field]) if (j in row["gis"][field]) == gis]
                if ids:
                    card[title + suffix] = labels(data, table, ids[:3])
        if site:
            card.update(hospedadores_zona=labels(data, "host_taxa", site["hosts"][:3]),
                        bosques_zona=labels(data, "forest_types", site["forest"][:3]))
        remaining = reserve(remaining, card)
        cards.append(card)
    return dict(fichas=cards)


def matches(profile, sites):
    """Exact primary affinities in the SAME micro-area. Never mix neighbouring habitats."""
    eco = profile.get("ecology") or {}
    hosts, forests = ({x["id"] for x in eco.get(field, ()) if x["relationship"] == "primary"}
                      for field in ("host_affinities", "forest_type_affinities"))
    if not hosts or not forests:
        return None
    topo = profile.get("topography") or {}
    low, high = topo.get("altitude_min_m"), topo.get("altitude_max_m")
    found = 0
    for candidate in sites:
        _, site, evidence, _ = candidate
        host = next((v for v in site["hosts"] if v in hosts), None)
        forest = next((v for v in site["forest"] if v in forests), None)
        if not host or not forest:
            continue
        a, b = site["low"], site["high"]
        if a is not None and b is not None and a > b:
            raise ValueError
        if ((a is not None and high is not None and a > high) or
                (b is not None and low is not None and b < low)):
            continue
        overlap = ("desconocida" if None in (a, b, low, high) else
                   "completa" if low <= a and b <= high else "parcial")
        found += 1
        if len(evidence) < 8:
            evidence.append((profile["scientific_name"], host, forest, overlap))
        else:
            candidate[3] += 1
    return found


def weather_samples(reader, points, start, end, days):
    """At most five stations per visible point, one filtered scan per partition."""
    reader._refresh()
    nearby, groups = {}, []
    for p in points:
        if p is None:
            groups.append([])
            continue
        candidates = reader._nearby(p["lat"], p["lon"])
        keys = nsmallest(5, candidates, key=lambda k: distance_m(p, candidates[k]))
        groups.append(keys)
        nearby.update((k, candidates[k]) for k in keys)
    if not nearby:
        return [None] * len(points)
    stations, _, _ = reader._load(nearby, start, end, max_days=days)
    samples = []
    for p, keys in zip(points, groups):
        choices = []
        for k in keys:
            station = stations.get(k)
            if station is None:
                continue
            km = distance_m(p, dict(lat=station.lat, lon=station.lon)) / 1000
            if not 0 <= km <= 15:
                continue
            rows = station.records_by_day
            rain = [(d, v.rain_mm) for d, v in rows.items()
                    if v.rain_mm is not None and math.isfinite(v.rain_mm) and v.rain_mm >= 0]
            temps = [v.temp_min_c for v in rows.values()
                     if v.temp_min_c is not None and math.isfinite(v.temp_min_c)]
            if not rain and not temps:
                continue
            latest = max((d for d, value in rain if value > 0), default=None)
            sample = dict(estacion=station_label(station.station_name), km_estacion=round(km, 2),
                          lluvia_mm=round(sum(v for _, v in rain), 2) if rain else None,
                          dias_con_dato_lluvia=len(rain), ultima_lluvia=str(latest) if latest else None,
                          dias_con_lluvia=sum(v > 0 for _, v in rain) if rain else None,
                          minima_c=min(temps, default=None), dias_minima_medidos=len(temps),
                          dias_bajo_cero=sum(t < 0 for t in temps) if temps else None)
            choices.append((min(len(rain), len(temps)), -km, sample))
        samples.append(max(choices, key=lambda x: x[:2])[2] if choices else None)
    return samples


def conditions(data, profiles, end, days, sid, place, radius, page, reader, remaining, *, destinations=False):
    if not 1 <= len(profiles) <= 128 or len(data["habitats"]) > 2000:
        raise ValueError
    start = end - timedelta(days=days - 1)
    target = end + timedelta(days=1)
    sites, missing = [], 0
    for site in data["habitats"].values():
        p = point(site["point"])
        if place and not p:
            missing += 1
            continue
        km = distance_m(place, p) / 1000 if place else None
        if not place or km <= radius:
            sites.append([km, site, [], 0])
    sites.sort(key=lambda pair: (pair[0], pair[1]["area"].casefold()))
    summary = []
    for profile in profiles:
        if sid and profile["species_id"] != sid:
            continue
        phenology = profile["phenology"]
        phase = season_phase_for_months(target, phenology["main_months"], phenology["secondary_months"])
        if not sid and phase not in ("main", "secondary"):
            continue
        if len(summary) >= 32:
            raise ValueError
        row = [profile["scientific_name"], phase, matches(profile, sites)]
        remaining = reserve(remaining, row)
        summary.append(row)
    if sid and not summary:
        raise ValueError
    # One station summary per site, even when several species match.
    ordered = (row for row in sites if row[2])
    examples = []
    points = []
    for km, site, evidence, omitted in islice(ordered, (page-1)*PAGE, page*PAGE):
        if destinations:
            p = point(site["point"])
            if p:
                marker = dict(area=site["area"], especie=evidence[0][0], point=[p["lon"], p["lat"]])
                remaining = reserve(remaining, marker)
                examples.append(marker)
            continue
        example = dict(area=site["area"], km=round(km, 2) if place else None,
                             altitud_m=[site["low"], site["high"]], coincidencias=[
                                 [name, labels(data, "host_taxa", [host])[0],
                                  labels(data, "forest_types", [forest])[0], overlap]
                                 for name, host, forest, overlap in evidence],
                             omitidas=omitted)
        remaining = reserve(remaining, example)
        examples.append(example)
        points.append(point(site["point"]))
    if destinations:
        return dict(desde=start.isoformat(), hasta=end.isoformat(), con_coincidencias=sum(bool(s[2]) for s in sites),
                    ejemplos=examples)
    if examples:
        for item, sample in zip(examples, weather_samples(reader, points, start, end, days), strict=True):
            remaining = reserve(remaining, {"meteo": sample})
            item["meteo"] = sample
    return dict(temporada_en=target.isoformat(), desde=start.isoformat(), hasta=end.isoformat(),
                radio_km=radius, pagina=page, microareas=len(sites), sin_posicion=missing,
                habitat_incompleto=sum(not s["hosts"] or not s["forest"] for _, s, _, _ in sites),
                con_coincidencias=sum(bool(e) for _, _, e, _ in sites),
                resumen=summary, ejemplos=examples)
