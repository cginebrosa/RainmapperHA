"""Read-only, dated demonstration of a two-area Rainmapper comparison."""

from contextlib import closing
from datetime import date
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3
import unicodedata
import zlib

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "docker-media/rainmapper/results/predictor-precompute"
CATALOG = ROOT / "docker-data/mushroom-data"
SYSTEM = (
    "Prueba histórica de Rainmapper con dos áreas. Contesta en español en tres frases. "
    "Indica fecha y especie. Usa exclusivamente la comparación adjunta como datos. "
    "Conserva las limitaciones y cualquier abstención. No extrapoles al presente ni a otras zonas. "
    "No conviertas el IFF en porcentaje de éxito. No inventes causas, distancias ni ubicaciones."
)


def words(text):
    normalized = unicodedata.normalize("NFKD", text.casefold())
    return " " + " ".join(re.findall("[a-z0-9]+", normalized.encode("ascii", "ignore").decode())) + " "


def resolve(question, species, areas, today):
    dates = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", question)
    if len(dates) != 1 or date.fromisoformat(dates[0]) >= today:
        raise ValueError("Solo se puede consultar una fecha histórica explícita AAAA-MM-DD")
    text = words(question)
    if any(words(w) in text for w in ("hoy", "mañana", "ahora", "avui", "demà")):
        raise ValueError("El archivo histórico no proporciona recomendaciones actuales")
    matches = [p for p in species if any(words(n).strip() and words(n) in text
               for n in [p["scientific_name"], *p["common_names"]])]
    locations = [(a["area_id"], a["name"]) for a in areas if words(a["name"]).strip()
                 and words(a["name"]) in text]
    if len(matches) != 1 or len(locations) != 2 or len(dict(locations)) != 2:
        raise ValueError("Para la prueba histórica indica una especie y dos áreas del catálogo local")
    return dates[0], matches[0], locations


def archive(day):
    path = ARCHIVE / "active.sqlite3"
    receipt = json.loads((ARCHIVE / "active-receipt.json").read_text())
    if path.stat().st_size != receipt["size_bytes"] or receipt["size_bytes"] > 128 * 1024**2:
        raise ValueError("Tamaño del archivo inesperado")
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024**2), b""):
            digest.update(block)
    if "sha256:" + digest.hexdigest() != receipt["file_sha256"]:
        raise ValueError("El archivo no coincide con su recibo")
    uri = path.resolve().as_uri() + "?mode=ro&immutable=1"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        meta = dict(db.execute("SELECT key, value FROM metadata"))
        identity = json.loads(meta["identity"])
        if meta["artifact_id"] != receipt["artifact_id"] or meta["publication_state"] != "complete":
            raise ValueError("Archivo sin publicación verificada")
        if not identity["coverage_start"] <= day <= identity["coverage_end"]:
            raise ValueError(f"Archivo local disponible del {identity['coverage_start']} al {identity['coverage_end']}")
        rows = db.execute("""SELECT payload_json FROM responses JOIN response_payloads USING(payload_key)
            WHERE json_extract(request_json,'$.view')='recommender'
            AND json_extract(request_json,'$.target_date')=? AND length(payload_json)<=8388608 LIMIT 2""",
                          (day,)).fetchall()
    if len(rows) != 1:
        raise ValueError("Falta una única respuesta histórica para esa fecha")
    decoder = zlib.decompressobj()
    raw = decoder.decompress(rows[0][0], 16 * 1024**2)
    if not decoder.eof or decoder.unused_data:
        raise ValueError("Respuesta comprimida incompatible")
    payload = json.loads(raw)
    if (payload["runtime_fingerprint"] != identity["runtime_fingerprint"] or
            payload["request"]["view"] != "recommender" or payload["request"]["target_date"] != day):
        raise ValueError("La respuesta no corresponde al archivo o fecha solicitados")
    return payload["data"]["species"], receipt["artifact_id"]


def comparison(day, profile, locations, species):
    entry = species.get(profile["species_id"])
    if not entry or entry["season_phase"] == "out_of_season":
        raise ValueError("Especie sin cobertura en el precálculo histórico para esa fecha")
    rows = []
    for key, name in locations:
        snapshot = entry["model_comparisons"].get(key, {}).get(day)
        if not snapshot or snapshot.get("area_id") != key or snapshot.get("target_date") != day:
            raise ValueError("Área sin cobertura comprobada para esa especie y fecha")
        interpretation = snapshot["operational_comparison"]["interpretation"]
        verdict = interpretation["verdict"]
        if verdict not in {"favorable", "uncertain", "unfavorable", "abstain"}:
            raise ValueError("Veredicto no reconocido")
        value = (interpretation.get("reference_range") or {}).get("midpoint")
        score = None
        if verdict != "abstain":
            if (not snapshot.get("available") or type(value) not in (int, float) or not 0 <= value <= 1):
                raise ValueError("Índice ausente o inválido")
            score = math.floor(value * 100 + .5)
        rows.append({"área": name, "veredicto": verdict, "IFF": score, "confianza": interpretation["confidence"],
                     "apoyo_estadístico": interpretation.get("statistical_support")})
    return {"fecha": day, "especie": profile["scientific_name"], "áreas": rows}


def historical(question):
    if "<|" in question or len(question) > 400:
        raise ValueError("Pregunta fuera de los límites de la prueba")
    species = json.loads((CATALOG / "mushroom_profiles.json").read_text())["species_profiles"]
    areas = json.loads((CATALOG / "mushroom_known_sites.json").read_text())["areas"]
    day, profile, locations = resolve(question, species, areas, date.today())
    data, artifact = archive(day)
    source = comparison(day, profile, locations, data)
    return SYSTEM + "\n" + json.dumps(source, ensure_ascii=False), {"artifact": artifact, "comparison": source}
