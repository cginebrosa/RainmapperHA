"""Frozen, sequential field-query benchmark. No tools, training or live Rainmapper data."""

from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import tempfile
import time
import unicodedata

from .qwen4_cases import cases, gold


PROMPT = """Eres el intérprete de consultas sobre setas de Rainmapper. Devuelve únicamente un objeto JSON válido con estas seis claves, sin comentarios. Nunca ejecutes la petición.
- "intencion" vale "buscar" si se pide planear una salida, encontrar setas, comparar lugares o consultar previsiones, "explicar" para conceptos del mapa o predictor y "otro" para el resto, incluidas compras, restaurantes, traducciones y acciones sobre datos. Para explicar y otro deja los demás campos vacíos (null o listas vacías).
- "origen" es el nombre del lugar de salida indicado, de la posición actual nombrada o del centro de cercanía o radio. null si falta. Aquí, casa y GPS no aportan un nombre. No deduzcas la posición de visitas pasadas.
- "zonas" es la lista de destinos o áreas que se quieren consultar o comparar. Una consulta en un sitio no lo convierte en origen. Puede haber origen y destinos distintos.
- "especies" es la lista de especies pedidas por su nombre literal, sin traducir ni incluir genéricos como setas o bolets. Conserva los nombres de lugares y especies en el idioma original. Usa [] si faltan.
- "fecha" vale "hoy", "mañana", "pasado_mañana", "fin_de_semana", un día de la semana en castellano en minúsculas o YYYY-MM-DD para fecha completa. null si falta.
- "radio_km" es el límite de distancia en km como número, convirtiendo metros si corresponde. Ignora altitud, horarios y duración. null si falta.
Acepta castellano y catalán. En continuaciones devuelve el estado entero, conserva lo vigente, aplica cambios, descartes y negaciones. Reinicia al comenzar otra búsqueda. Nunca inventes datos."""
SETTINGS = dict(temperature=0, top_k=0, top_p=1, min_p=0, repeat_penalty=1, max_tokens=160)
FIELDS = tuple(gold())


def norm(s):
    s = unicodedata.normalize("NFD", s.casefold().replace("’", "'"))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"^(?:(?:el|la|los|las|els|les) |l')", "", " ".join(s.split()))


def valid(k, v):
    if k == "intencion":
        return v in ("buscar", "explicar", "otro")
    if k in ("zonas", "especies"):
        return isinstance(v, list) and all(isinstance(s, str) and norm(s) for s in v)
    if v is None:
        return True
    if k == "radio_km":
        return type(v) in (float, int) and 0 < v < 1e308 and math.isfinite(v)
    return isinstance(v, str) and bool(norm(v))


def canonical(k, v):
    if isinstance(v, list):
        return sorted(map(norm, v))
    if k in ("fecha", "origen") and v is not None:
        return norm(v)
    return v


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Claves repetidas")
    return obj


def score(result, expected):
    def invalid(_):
        raise ValueError("Número inválido")
    try:
        obj = json.loads(result["answer"], object_pairs_hook=unique, parse_constant=invalid)
    except (ValueError, RecursionError):
        obj = None
    parsed = result["complete"] and isinstance(obj, dict)
    usable = {k: v for k, v in obj.items() if k in expected and valid(k, v)} if parsed else {}
    schema = parsed and set(obj) == set(usable) == set(FIELDS)
    errors = [k for k in FIELDS if k not in usable or canonical(k, usable[k]) != canonical(k, expected[k])]
    return dict(parsed=parsed, schema=schema, values=usable, errors=errors,
                ok=schema and not errors)


def write(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def now():
    return datetime.now(timezone.utc).isoformat()


def evaluate(client, root, resume):
    plan = dict(cases=cases(), prompt=PROMPT, settings=SETTINGS, model=client.info,
                hashes={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
                        (Path(__file__), Path(__file__).parents[1] / "rag/llama_cpp.py")})
    root.mkdir(exist_ok=True, parents=True, mode=0o700)
    if resume:
        if not re.fullmatch("run-[a-z0-9_]+", resume):
            raise ValueError("Identificador de prueba inválido")
        dest = root / resume
        if json.loads((dest / "plan.json").read_text()) != plan:
            raise ValueError("La prueba, el cliente o el modelo ha cambiado")
    else:
        dest = Path(tempfile.mkdtemp(prefix="run-", dir=root))
        write(dest / "plan.json", plan)
    print(dest, flush=True)
    total = correct = 0
    for case in plan["cases"]:
        messages = [{"role": "system", "content": PROMPT}]
        for i, t in enumerate(case["turns"], 1):
            messages.append({"role": "user", "content": t["question"]})
            path = dest / f"{case['id']}-{i}.json"
            if path.exists():
                row = json.loads(path.read_text())
                result = row["result"]
                if row["messages"] != messages or row["score"] != score(result, t["expected"]):
                    raise ValueError(f"Historial inconsistente en {path}")
            else:
                if client.request("/lora-adapters"):
                    raise ValueError("Adaptador inesperado")
                start = time.monotonic()
                result = client.answer(messages, SETTINGS, lambda _: None)
                row = dict(messages=messages, result=result, score=score(result, t["expected"]),
                           seconds=round(time.monotonic()-start, 3), finished=now())
                write(path, row)
            messages.append({"role": "assistant", "content": result["answer"]})
            total += 1
            correct += int(row["score"]["ok"])
            print(path.stem, f"{correct}/{total}", row["score"]["errors"], result["answer"][:300], flush=True)
    return dest, dict(total=total, correct=correct, finished=now())


def run(factory, local, port, resume):
    client = factory(port)
    try:
        dest, summary = evaluate(client, local / "qwen4-extraction", resume)
    finally:
        client.connection.close()
    check = factory(port)
    try:
        if check.info != client.info:
            raise ValueError("Ha cambiado el servidor")
        write(dest / "completed.json", summary)
    finally:
        check.connection.close()
