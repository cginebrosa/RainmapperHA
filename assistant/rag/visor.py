"""Publish the local Qwen transcript as a self-refreshing, offline HTML file."""

from datetime import datetime
from html import escape
import json
from pathlib import Path
import re
import tempfile

ROOT = Path(__file__).resolve().parents[1] / "runtime/local/llama-cpp"
MODES = {"archive": "Archivo histórico · Sin recomendación actual",
         "bare": "Sin apuntes", "direct": "Con la lección seleccionada",
         "automatic": "Búsqueda del ensayo anterior", "lexical": "Búsqueda en el curso"}


def readable(text):
    """A small, escaped subset of Markdown. Never execute model-supplied HTML."""
    safe = escape(text)
    safe = re.sub(r"^#{1,4} (.+)$", r"<b>\1</b>", safe, flags=re.MULTILINE)
    safe = re.sub(r"\*\*([^*\n]+)\*\*", r"<strong>\1</strong>", safe)
    return re.sub(r"\[F(\d+)\]", r"<mark>[F\1]</mark>", safe)


def card(row):
    refs = "".join(f"<li>[F{i}] {escape(c['section'].split(' / ')[-1])} · línea {c['line']}</li>"
                   for i, c in enumerate(row["references"], 1))
    sources = ""
    if row["mode"] == "archive":
        raw = json.dumps(row["inputs"]["comparison"], ensure_ascii=False, indent=2)
        sources = f"<details><summary>Datos históricos de Rainmapper</summary><pre>{escape(raw)}</pre></details>"
    if refs:
        sources = (f"<details><summary>Ver los apuntes enviados · {len(row['references'])}</summary>"
                   f"<ul>{refs}</ul><pre>{escape(row['messages'][-1]['content'])}</pre></details>")
    status = ("Escribiendo…" if row.get("live") else
              "Respuesta completa" if row["complete"] else "Respuesta incompleta")
    mode = MODES[row["mode"]]
    answer = readable(row["answer"]) or ("Procesando la pregunta…" if row.get("live") else "Sin texto verificable")
    when = datetime.fromisoformat(row["started_utc"]).astimezone().strftime("%d/%m · %H:%M")
    style = "bare" if row["mode"] == "bare" else "course"
    literal = "" if row.get("live") else (
        f"<details><summary>Texto original</summary><pre>{escape(row['answer'])}</pre></details>")
    return f"""<article class="{style}"><header><b>{mode}</b> · Turno {row['turn']} <small>{when}</small></header>
    <h2>{escape(row['question'])}</h2>{sources}<div class="state">Qwen4 · {status}</div>
    <pre>{answer}</pre>{literal}</article>"""


def intent_results():
    files = list((ROOT.parent / "qwen4-intent").glob("pilot-*/results.json"))
    if not files:
        return ""
    report = json.loads(max(files, key=lambda p: p.stat().st_mtime).read_text())
    names = {"A": "Pedir ubicación", "B": "Consultar pronóstico", "C": "Explicar", "D": "Otro"}
    rows = []
    for row in report["tests"]:
        cells = "".join(f'<td class="{"ok" if row[k] == row["expected"] else "failed"}">{names[row[k]]}</td>'
                        for k in ("base", "adapter"))
        rows.append(f"<tr><td>{escape(row['question'])}</td><td>{names[row['expected']]}</td>{cells}</tr>")
    counts = report["correct"]
    n = len(rows)
    return f"""<details class="course"><summary>¿Qué entendió Qwen? · Original {counts['base']}/{n}
        · Con ajuste {counts['adapter']}/{n}</summary>
        <p>Solo se evalúa qué hacer al recibir la primera pregunta. El ajuste se usa en esta prueba.
        Las respuestas de abajo proceden del modelo original.</p>
        <div style="overflow:auto"><table><thead><tr><th>Pregunta</th><th>Esperado</th>
        <th>Original</th><th>Con ajuste</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div></details>"""


def battery_link():
    reports = [p for p in (ROOT.parent / "qwen4-extraction").glob("run-*/informe.html")
               if re.fullmatch("run-[a-z0-9_]+", p.parent.name)]
    if not reports:
        return ""
    run = max(reports, key=lambda p: p.stat().st_mtime).parent.name
    return (f'<p><a class="ok" href="../qwen4-extraction/{run}/informe.html">'
            'Ver las consultas de campo · Preguntas, respuestas y fallos de Qwen4</a></p>')


def publish(active=None):
    ROOT.mkdir(exist_ok=True, mode=0o700, parents=True)
    rows = []
    files = sorted(ROOT.glob("*/*-*-*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    for path in files[:24]:
        rows.append(json.loads(path.read_text(encoding="utf-8")))
    if active:
        rows.append(active)
    rows.sort(key=lambda r: r["started_utc"], reverse=True)
    now = datetime.now()
    page = """<!doctype html><html lang="es"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="referrer" content="no-referrer">
    <title>Rainmapper · Qwen4 en directo</title>
    <style>
    body{margin:0 auto;padding:24px;max-width:890px;background:#0d171e;color:#edf5fa;font:17px/1.6 system-ui}
    article{background:#152630;padding:24px;border:1px solid #33515b;border-radius:16px;margin:20px auto}
    .course{--accent:#69e0cd}.bare{--accent:#f1bf79}header,summary,mark{color:var(--accent)}
    table{border-collapse:collapse;font-size:.88em}td,th{padding:9px;text-align:left;border-bottom:1px solid #33515b}
    .ok{color:#69e0cd}.failed{color:#ffa792;font-weight:bold}
    header small{float:right}summary,button{cursor:pointer}h2{font-size:1.15em}
    h1{font-size:1.6em;margin:6px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;color:#d4e4eb}
    pre b,strong{color:white}mark{background:none}.state{margin-top:22px;border-top:1px solid #33515b;
      padding-top:16px;font-size:.86em;color:#a7c7d7}details{background:#0d171e;padding:10px 14px;border-radius:8px}
    small{color:#a7c7d7}button{background:#173f45;border:1px solid #4d9d9a;color:#acede6;
      border-radius:8px;padding:8px 12px;font:inherit}button:hover{background:#245458}
    @media(max-width:600px){body{padding:10px;font-size:15px}article{padding:16px}header small{float:none;display:block}}
    </style>
    <small>RAINMAPPER &nbsp; / &nbsp; LLAMA.CPP &nbsp; / &nbsp; LOCAL</small>
    <h1>Qwen4 35B · Cuaderno de pruebas</h1>
    <small>Últimos 24 turnos, del más reciente al más antiguo. Respuestas sin corregir.<br>
    Baja o abre los apuntes para pausar el directo. Vuelve arriba para continuar.</small>
    <p><button onclick="location.reload()">Actualizar</button> &nbsp; <small id="state">"""
    page += now.strftime("%H:%M:%S") + "</small></p>" + battery_link() + intent_results()
    page += "".join(card(row) for row in rows)
    # Avoid a permanent reload loop when no generation is in progress.
    page += f"<script>const expires={int(now.timestamp()+ (600 if active else 60))*1000};"
    page += """setTimeout(function refresh() {
      if (Date.now() > expires) {
        document.querySelector('#state').textContent = 'En pausa · Pulsa Actualizar para ver novedades';
        return;
      }
      if (!document.hidden && window.scrollY < 2 && !document.querySelector('details[open]') &&
          !String(window.getSelection())) location.reload();
      else setTimeout(refresh, 1500);
    }, 2000)</script></html>"""
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=ROOT, delete=False) as f:
        f.write(page)
    Path(f.name).replace(ROOT / "visor.html")


if __name__ == "__main__":
    publish()
