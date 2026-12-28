"""Audit and render a battery locally, independently of the model server."""

import argparse
import hashlib
from html import escape
import json
from pathlib import Path
import re
from statistics import median

from .qwen4_battery import FIELDS, norm, score, write

ROOT = Path(__file__).resolve().parents[1] / "runtime/local/qwen4-extraction"
LABELS = dict(intencion="Petición", origen="Salida", zonas="Destinos", especies="Especies",
              fecha="Fecha", radio_km="Radio")
GROUPS = dict(previas="Piloto", pares="Salida o destino", lugares="Lugares", sin_origen="Sin ubicación",
              radios="Distancias", fechas="Fechas", especies="Especies", controles="Otras peticiones",
              dialogo="Diálogos")
LANG = dict(es="Castellano", ca="Catalán", mix="Mixto")


def content(result, expected):
    # Secondary analysis. Strip just one Markdown envelope, never rewrite a value.
    match = re.fullmatch(r"\x60{3}(?:json)?[ \t]*\r?\n(.*)\r?\n\x60{3}", result["answer"].strip(),
                         flags=re.I | re.S)
    inner = result | {"answer": match.group(1)} if match else result
    return score(inner, expected), bool(match)


def action(values):
    if values.get("intencion") == "buscar":
        if "origen" not in values or "zonas" not in values:
            return None
        return "B" if values["origen"] or values["zonas"] else "A"
    return {"explicar": "C", "otro": "D"}.get(values.get("intencion"))


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def audit(dest):
    plan = read(dest / "plan.json")
    for filename, path in [("qwen4_battery.py", Path(__file__).with_name("qwen4_battery.py")),
                           ("llama_cpp.py", Path(__file__).parents[1] / "rag/llama_cpp.py")]:
        if plan["hashes"][filename] != hashlib.sha256(path.read_bytes()).hexdigest():
            raise ValueError(f"Ha cambiado {filename} desde la prueba")
    rows = []
    total = sum(len(c["turns"]) for c in plan["cases"])
    for case in plan["cases"]:
        history = [{"role": "system", "content": plan["prompt"]}]
        for i, t in enumerate(case["turns"], 1):
            ident = f"{case['id']}-{i}"
            path = dest / (ident + ".json")
            if not path.exists():
                break
            raw = read(path)
            history.append({"role": "user", "content": t["question"]})
            result, expected = raw["result"], t["expected"]
            if raw["messages"] != history or score(result, expected) != raw["score"]:
                raise ValueError(f"Historial o nota incorrectos en {ident}")
            analysis, fenced = content(result, expected)
            rows.append(dict(id=ident, conversation=case["id"], turn=i, group=case["group"],
                             lang=case["lang"], question=t["question"], expected=expected,
                             actual=analysis["values"], errors=analysis["errors"], ok=analysis["ok"],
                             schema=analysis["schema"], raw_schema=raw["score"]["schema"],
                             raw_ok=raw["score"]["ok"], fenced=fenced, complete=result["complete"],
                             answer=result["answer"], seconds=raw["seconds"],
                             route=analysis["schema"] and action(expected) == action(analysis["values"])))
            history.append({"role": "assistant", "content": result["answer"]})
    done = dest / "completed.json"
    complete = done.exists()
    if complete:
        final = read(done)
        if len(rows) != total or final["total"] != total or final["correct"] != sum(r["raw_ok"] for r in rows):
            raise ValueError("El resumen de ejecución no coincide con los turnos")
    return plan, rows, total, complete


def stats(rows):
    return dict(n=len(rows), **{k: sum(r[k] for r in rows)
                for k in ("ok", "complete", "schema", "fenced", "raw_schema", "raw_ok", "route")})


def summary(rows):
    splits = dict(nuevas=[r for r in rows if r["group"] != "previas"],
                  independientes=[r for r in rows if r["group"] != "previas" and r["turn"] == 1],
                  seguimiento=[r for r in rows if r["turn"] > 1],
                  manresa=[r for r in rows if "manresa" in norm(r["question"])])
    splits.update({key: [r for r in rows if r["group"] == key or r["lang"] == key]
                   for key in (*GROUPS, *LANG)})
    metrics = {}
    for k in FIELDS:
        populated = [r for r in rows if r["expected"][k]]
        metrics[k] = dict(correct=sum(k not in r["errors"] for r in rows),
                          present=len(populated), present_correct=sum(k not in r["errors"] for r in populated),
                          extra=sum(bool(r["actual"].get(k)) and not r["expected"][k] for r in rows))
    failed = {r["conversation"] for r in rows if not r["ok"]}
    n = len({r["conversation"] for r in rows})
    times = sorted(r["seconds"] for r in rows)
    weekdays = dict(zip("dilluns dimarts dimecres dijous divendres dissabte diumenge".split(),
                        "lunes martes miércoles jueves viernes sábado domingo".split()))
    equivalents = [r["id"] for r in rows if r["schema"] and r["errors"] == ["fecha"]
                   and r["actual"].get("fecha") in weekdays
                   and weekdays[r["actual"]["fecha"]] == r["expected"]["fecha"]]
    return dict(total=stats(rows), by_group={k: stats(v) for k, v in splits.items()},
                equivalent_weekday_only=equivalents,
                conversations=dict(n=n, ok=n-len(failed)), fields=metrics,
                seconds=dict(median=median(times), p95=times[(95*len(times)-1)//100], total=round(sum(times), 3))
                if rows else {}, failures=[r["id"] for r in rows if not r["ok"]])


def pretty(v):
    if isinstance(v, list):
        v = " · ".join(v)
    return escape(str(v)) if v is not None and v != "" else "—"


def card(r):
    status = "Acierto" if r["ok"] else "Revisar"
    css = "ok" if r["ok"] else "error"
    key = r["id"]
    details = []
    for k, label in LABELS.items():
        cell = "miss" if k in r["errors"] else ""
        value = pretty(r["actual"][k]) if k in r["actual"] else "Sin dato válido"
        details.append(f'<tr class="{cell}"><th>{label}</th><td>{pretty(r["expected"][k])}</td><td>{value}</td></tr>')
    errors = " · ".join(LABELS[k] for k in r["errors"])
    if not r["schema"]:
        errors += " · Formato"
    wrapper = "Bloque Markdown" if r["fenced"] else "Sin bloque Markdown"
    return f"""<details id="t{key}" class="{css}" data-group="{r['group']}" data-lang="{r['lang']}" data-errors="{' '.join(r['errors'])}">
    <summary><span class="badge">{status}</span> <small>{key} · {GROUPS[r['group']]} · {LANG[r['lang']]} · {r['seconds']:.1f} s</small>
    <div>{escape(r['question'])}</div><b>{errors}</b></summary>
    <table><thead><tr><th>Dato</th><th>Esperado</th><th>Leído por Qwen</th></tr></thead><tbody>{''.join(details)}</tbody></table>
    <p>Respuesta literal · {wrapper} · <a href="{key}.json">Mensajes y mediciones</a></p><pre>{escape(r['answer'])}</pre></details>"""


def addendum(dest):
    report = ""
    if (dest / "breves.json").exists():
        extra = read(dest / "breves.json")
        blocks = []
        for item in extra["rows"]:
            history = " · ".join(map(escape, item["history"]))
            status = "Exploratoria" if item["ok"] is None else ("Acierto" if item["ok"] else "Revisar")
            blocks.append(f'<p><strong>{status}</strong>{history}</p><pre>{escape(item["answer"])}</pre>')
        report += f"""<details class="info" id="breves"><summary>Si solo respondes «Manresa» o «Vic» ·
        {extra['correct']}/6 con pregunta previa</summary>
        <p>Prueba adicional con preguntas de aclaración simuladas. El último ejemplo carece de contexto
        y queda fuera de las notas.</p>{''.join(blocks)}</details>"""
    if (dest / "catalogos.json").exists():
        data = read(dest / "catalogos.json")
        parts = []
        for k in ("origen", "zonas", "especies"):
            group = data[k]
            unresolved = [pretty(h["text"]) for h in group["names"] if len(h["direct"]) != 1]
            parts.append(f'<p>{LABELS[k]} · {group["one"]}/{group["unique"]} con coincidencia única por nombre.'
                         f' Sin coincidencia única · {", ".join(unresolved) or "ninguno"}.</p>')
        report += f"""<details class="info"><summary>Coincidencias en los catálogos locales</summary>
        <p>Comprobación independiente sobre {data['n_places']} municipios y {data['n_profiles']} perfiles.
        Cuenta nombres distintos devueltos en búsquedas y normaliza tildes y artículos.
        Una región puede no ser un municipio y un nombre puede tener varios sentidos.
        Se necesitan más datos para elegir coordenadas o un setal.</p>{''.join(parts)}
        <p>Los posibles plurales figuran aparte en el <a href="catalogos.json">detalle del cruce</a>.</p></details>"""
    return report


def render(dest):
    plan, rows, total, complete = audit(dest)
    data = summary(rows)
    data.update(completed=complete, planned=total)
    write(dest / "summary.json", data)
    s = data["total"]
    split = data["by_group"]
    def opts(labels):
        return "".join(f'<option value="{k}">{v}</option>' for k, v in labels.items())
    items = "".join(card(r) for r in rows)
    counts = "".join(f'<div><strong>{a}/{b}</strong>{label}</div>' for label, a, b in [
        ("Consultas correctas", s["ok"], s["n"]), ("Turnos nuevos", split["nuevas"]["ok"], split["nuevas"]["n"]),
        ("Seguimientos", split["seguimiento"]["ok"], split["seguimiento"]["n"]),
        ("Mencionan Manresa", split["manresa"]["ok"], split["manresa"]["n"])])
    metrics = "".join(f'<tr><th>{LABELS[k]}</th><td>{m["correct"]}/{len(rows)}</td>'
                      f'<td>{m["present_correct"]}/{m["present"]}</td><td>{m["extra"]}</td></tr>'
                      for k, m in data["fields"].items())
    status = "Terminada" if complete else "En curso · actualiza la página para ver más"
    extra = len(data["equivalent_weekday_only"])
    comparison = ""
    if extra:
        comparison = (f"<p>En {extra} turnos el único fallo fue conservar un día de la semana en catalán. "
                      f"Si admitimos esos equivalentes, el resultado pasa a {s['ok']+extra}/{s['n']}. "
                      "Esta comprobación posterior mantiene la nota original.</p>")
    subtotals = "".join(f"<tr><th>{label}</th><td>{split[k]['ok']}/{split[k]['n']}</td></tr>"
                        for k, label in {**LANG, **GROUPS}.items())
    page = f"""<!doctype html><html lang="es"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Qwen4 · Consultas de campo</title>
    <style>{STYLE}</style><main><small>RAINMAPPER &nbsp; / &nbsp; QWEN4 ORIGINAL &nbsp; / &nbsp; {status} · {len(rows)}/{total}</small>
    <h1>¿Qué entendió Qwen?</h1>
    <section>{counts}</section>
    <p>Se comparan seis datos por turno. Se admite quitar un único bloque Markdown exterior.
    {s['fenced']} respuestas lo llevan. {s['raw_schema']} cumplen directamente la estructura JSON y {s['raw_ok']} además aciertan todos los datos.</p>
    {comparison}
    <p>La prueba mide cómo interpreta la pregunta. No resuelve coordenadas ni consulta predicciones.
    Los turnos consecutivos de un diálogo comparten historial. La etiqueta de idioma corresponde al diálogo.</p>
    <details class="info"><summary>Desglose y reglas de la prueba</summary>
    <table><thead><tr><th>Dato</th><th>Aciertos</th><th>Con dato esperado</th><th>Añadido donde faltaba</th></tr></thead>
    <tbody>{metrics}</tbody></table><table><thead><tr><th>Idioma o grupo</th><th>Aciertos</th></tr></thead>
    <tbody>{subtotals}</tbody></table>
    <p>Las 16 primeras preguntas proceden del piloto. Se toleran cambios de mayúsculas, tildes,
    artículos iniciales, tipo de apóstrofo y orden de listas. Los botones de cada turno permiten revisar el original.</p>
    <p><a href="plan.json">Plan y respuestas esperadas</a> · <a href="summary.json">Resultados</a></p>
    <pre>{escape(plan['prompt'])}</pre></details>{addendum(dest)}
    <h2>Preguntas y respuestas</h2>
    <nav><input type="search" id="search" placeholder="Buscar Manresa…" aria-label="Buscar en la pregunta">
    <select id="group" aria-label="Grupo"><option value="">Todos los grupos</option>{opts(GROUPS)}</select>
    <select id="lang" aria-label="Idioma"><option value="">Idiomas</option>{opts(LANG)}</select>
    <select id="field" aria-label="Campo incorrecto"><option value="">Cualquier campo</option>{opts(LABELS)}</select>
    <label><input id="bad" type="checkbox"> Solo fallos</label><small id="result"></small></nav>
    {items}</main><script>{SCRIPT}</script></html>"""
    tmp = dest / "informe.tmp"
    tmp.write_text(page, encoding="utf-8")
    tmp.replace(dest / "informe.html")
    return data


STYLE = """
*{box-sizing:border-box}body{background:#0b161d;color:#e7f2f7;font:16px/1.5 system-ui;margin:auto;max-width:970px;padding:26px}
section,nav{display:flex;flex-wrap:wrap;gap:12px;align-items:center}section div{flex:1;min-width:145px}
strong{font-size:1.75rem;color:#79e3cb;display:block;font-variant-numeric:tabular-nums}
section div,details,nav{background:#142731;border:1px solid #2e4653;padding:16px;border-radius:12px}
h1,h2{letter-spacing:-.03em}p,pre{color:#bfd1da}pre{white-space:pre-wrap;overflow-wrap:anywhere}
a,.ok .badge,.info summary{color:#79e3cb}.error .badge,b,.miss{color:#ffb394}small{color:#afc5d0}
details{margin:10px 0}summary{cursor:pointer}summary div{font-weight:550;margin-top:6px}
.badge{font-size:.9em;margin-right:10px}table{width:100%;margin-top:15px;border-collapse:collapse;table-layout:fixed}
th,td{text-align:left;padding:8px 4px;overflow-wrap:anywhere;border-bottom:1px solid #304753}
nav{position:sticky;top:0;background:#10212afa}select,input{font:inherit;background:#0b161d;color:inherit;
border:1px solid #507281;border-radius:6px;padding:6px;max-width:100%}input[type=search]{flex:1;min-width:130px}
@media(max-width:680px){body{padding:10px;font-size:14px}nav{position:static}section div{min-width:125px}}
"""
SCRIPT = """
const el = id => document.getElementById(id);
function filter() {
  let n=0;
  document.querySelectorAll('details[data-group]').forEach(row => {
    row.hidden = (el('bad').checked && row.classList.contains('ok')) ||
      ['group','lang'].some(k => el(k).value && row.dataset[k]!==el(k).value) ||
      (el('field').value && !row.dataset.errors.split(' ').includes(el('field').value)) ||
      !row.querySelector('summary div').textContent.toLowerCase().includes(el('search').value.toLowerCase());
    if(!row.hidden)n++;
  });
  el('result').textContent = n+' turnos';
}
document.querySelector('nav').addEventListener('input', filter);
filter();
const target=document.getElementById(location.hash.slice(1));
if(target && target.tagName==='DETAILS')target.open=true;
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    args = parser.parse_args()
    if not re.fullmatch("run-[a-z0-9_]+", args.run):
        parser.error("Identificador de prueba inválido")
    print(json.dumps(render(ROOT / args.run), ensure_ascii=False, indent=2))
