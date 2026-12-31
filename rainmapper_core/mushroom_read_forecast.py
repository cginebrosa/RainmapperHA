"""Read a single sealed recommender day. Never run a model or submit a job."""
from datetime import date
import hashlib
import json
import math
import re
import zlib

from rainmapper_core import mushroom_paths as paths
from rainmapper_core import mushroom_map_known_sites as sites
from rainmapper_core import mushroom_predictor_precompute as weekly
from rainmapper_core import mushroom_predictor_runtime as runtime
from rainmapper_core.mushroom_read_geometry import centroid, distance_m

MAX_PAIRS = 512
MAX_COMPRESSED = 2 * 1024**2
MAX_EXPANDED = 8 * 1024**2


def fingerprint():
    # default_publication_path prepares a directory. Only read an existing publication.
    path = paths.predictor_runtime_archive_preferred_dir() / "published-runtime.json"
    if path.stat().st_size > 2 * 1024**2:
        raise ValueError
    return runtime.load_published_manifest_metadata(path)["fingerprint"]


def read_day(reader, target):
    """Same canonical entry as the Predictor, with a preflight and bounded inflation."""
    ident = reader.identity
    request = weekly._batch_request(ident, view="recommender",
                                    species_id=ident.trained_species_ids[0], target_date=target)
    row = reader.connection.execute(
        "SELECT request_json, payload_key, payload_json FROM responses "
        "JOIN response_payloads USING(payload_key) WHERE request_key=? "
        "AND length(payload_json)<=? AND length(request_json)<=16384",
        (weekly._request_key(request), MAX_COMPRESSED)).fetchone()
    if not row or json.loads(row[0]) != request:
        raise ValueError
    stream = zlib.decompressobj()
    raw = stream.decompress(row[2], MAX_EXPANDED + 1)
    if (len(raw) > MAX_EXPANDED or not stream.eof or stream.unused_data
            or row[1] != "sha256:" + hashlib.sha256(raw).hexdigest()):
        raise ValueError
    result = json.loads(raw)
    if result["request"] != request or result["runtime_fingerprint"] != ident.runtime_fingerprint:
        raise ValueError
    species = result["data"]["species"]
    if set(species) != set(ident.trained_species_ids):
        raise ValueError
    pairs = sum(len(v["areas"]) for v in species.values())
    if pairs > MAX_PAIRS or pairs != dict(ident.expected_counts)["areas"]:
        raise ValueError
    for v in species.values():
        areas = v["areas"]
        if len(set(areas)) != len(areas) or set(v["model_comparisons"]).difference(areas):
            raise ValueError
    return species


def private_areas():
    # Only the existing permission-filtered overlay. Exclude micro-areas and archived rows.
    features = json.loads(sites.response())["features"]
    return {f["id"].removeprefix("area:"): f for f in features if f["properties"]["kind"] == "area"}


def rank(species, target, sid, origin, radius, areas, *, destinations=False):
    """Project the operational interpretation, mirroring the Predictor's sort key."""
    order = {"favorable": 5, "uncertain": 4, "unfavorable": 1}
    rows, skipped, abstain, eligible, outside = [], 0, 0, 0, 0
    geometry = reliability = uncertain = favorable = 0
    distances, summary = {}, {}
    for kind, data in species.items():
        if sid and kind != sid:
            continue
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,95}", kind):
            raise ValueError
        # Per species: phase, classified areas, favorable areas, abstentions, missing.
        counts = [data["season_phase"], 0, 0, 0, 0]
        summary[kind] = counts
        if data["season_phase"] == "out_of_season":
            outside += 1
            continue
        if data["season_phase"] not in ("main", "secondary"):
            raise ValueError
        for aid in data["areas"]:
            area = areas.get(aid)
            if not area:
                geometry += 1
                skipped += 1
                counts[4] += 1
                continue
            if aid not in distances:
                point = centroid(area["geometry"])[0] if origin else None
                distances[aid] = distance_m(origin, point) / 1000 if origin and point else None
            km = distances[aid]
            if origin and km is None:
                geometry += 1
                skipped += 1
                counts[4] += 1
                continue
            if origin and km > radius:
                continue
            eligible += 1
            value = data["model_comparisons"].get(aid, {}).get(target)
            if value and (value.get("target_date", target) != target or value.get("area_id", aid) != aid):
                raise ValueError
            if not value or value.get("available") is False:
                # Selection can abstain before an operational interpretation exists.
                if value and value.get("reason") == "reliability_selection_abstained":
                    reliability += 1
                    abstain += 1
                    counts[3] += 1
                    continue
                skipped += 1
                counts[4] += 1
                continue
            interpretation = value.get("operational_comparison", value).get("interpretation")
            if not interpretation:
                skipped += 1
                counts[4] += 1
                continue
            verdict = interpretation["verdict"]
            if verdict == "abstain":
                abstain += 1
                counts[3] += 1
                continue
            interval = interpretation["reference_range"]
            low, mid, high = (interval[k] for k in ("min", "midpoint", "max"))
            if (verdict not in order or any(type(x) not in (int, float) for x in (low, mid, high))
                    or not 0 <= low <= mid <= high <= 1):
                raise ValueError
            reasons = interpretation.get("reason_codes", [])
            confidence = interpretation.get("confidence", "unknown")
            if (not isinstance(reasons, list) or not all(re.fullmatch(r"[a-z0-9_]{1,96}", v)
                    for v in [kind, confidence, *reasons[:3]])):
                raise ValueError
            counts[1] += 1
            counts[2] += int(verdict == "favorable")
            favorable += verdict == "favorable"
            uncertain += verdict == "uncertain"
            rows.append(((order[verdict], mid), {
                "area": area["properties"]["name"], "especie": kind, "km": round(km, 2) if origin else None,
                "dictamen": verdict, "confianza": confidence, "motivos": reasons[:3],
                "iff_min_max": [math.floor(x*100 + .5) for x in (low, high)],
            }, aid))
    rows.sort(key=lambda r: r[0], reverse=True)
    visible = []
    for i, (score, row, aid) in enumerate(rows[:5]):
        tied = i > 0 and rows[i-1][0] == score
        visible.append({**row, "puesto": visible[-1]["puesto"] if tied else i+1})
        if destinations and row["dictamen"] == "favorable":
            from rainmapper_core.mushroom_read_geometry import map_reference
            visible[-1]["point"] = map_reference(areas[aid])
    # Keep the original ranking and its ties. Include one example for a species
    # whose favorable areas would otherwise all disappear at the top-five cut.
    seen = {row["especie"] for row in visible}
    extra = {}
    for _, row, _ in rows[5:]:
        if row["dictamen"] != "favorable" or len(extra) == 5:
            break
        kind = row["especie"]
        if kind not in seen:
            extra[kind] = [row["area"], row["km"], row["confianza"], row["iff_min_max"]]
            seen.add(kind)
    status = ("fuera_temporada" if outside and (sid or outside == len(species)) else
              "sin_cobertura" if not rows and skipped else "sin_candidatos" if not eligible else
              "abstencion" if not rows else "parcial" if skipped else "completo")
    return {"estado": status, "resultados": visible, "clasificadas": len(rows), "por_especie": summary,
            "otros_favorables": extra, "abstenciones": abstain, "sin_datos_o_geometria": skipped,
            "especies_fuera_temporada": outside,
            "empate_en_corte": len(rows) > 5 and rows[4][0] == rows[5][0],
            "favorables": favorable,
            # One breakdown for the requested date, including rows beyond the map cut.
            "desglose_dia": dict(inciertas=uncertain, desfavorables=len(rows)-favorable-uncertain,
                                 abstenciones_en_seleccion_de_modelo=reliability,
                                 abstenciones_del_dictamen=abstain-reliability,
                                 sin_geometria=geometry, sin_resultado=skipped-geometry)}


def forecast(today: date, target: date, sid, origin, radius, *, destinations=False):
    path = paths.mushroom_predictor_precompute_artifact_path()
    if not path.is_file():
        return {"estado": "sin_publicacion"}
    stamp = path.stat()
    with weekly.ArtifactReader(path, expected_identity=None, validate_context=False) as reader:
        ident = reader.identity
        info = {"emision": ident.issue_date, "inicio": ident.coverage_start, "fin": ident.coverage_end}
        if (ident.model_selection_policy == weekly.LEGACY_WEEKLY_MODEL_SELECTION
                or not ident.coverage_start <= today.isoformat() <= ident.coverage_end):
            return {**info, "estado": "caducado"}
        if not today.isoformat() <= target.isoformat() <= ident.coverage_end:
            return {**info, "estado": "fecha_sin_cobertura"}
        if fingerprint() != ident.runtime_fingerprint:
            return {**info, "estado": "caducado"}
        if sid and sid not in ident.trained_species_ids:
            return {**info, "estado": "especie_sin_modelo"}
        if (len(ident.trained_species_ids) > 128 or dict(ident.expected_counts)["areas"] > MAX_PAIRS):
            raise ValueError
        if sum(len(kind) + 40 for kind in ident.trained_species_ids if not sid or sid == kind) > 4096:
            raise ValueError
        data = read_day(reader, target.isoformat())
        result = rank(data, target.isoformat(), sid, origin, radius, private_areas(), destinations=destinations)
        current = path.stat()
        if (stamp.st_ino, stamp.st_mtime_ns) != (current.st_ino, current.st_mtime_ns):
            raise ValueError
        return {**info, **result}
