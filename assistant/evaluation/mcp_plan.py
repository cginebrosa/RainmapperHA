"""One local plan per turn, with a bounded review before clarification. Synthetic benchmark, no MCP tool execution."""
import argparse
import asyncio
import http.client
import json
from pathlib import Path
from statistics import median
import tempfile
import time

from assistant.map.interpret import MODEL, check_slot, request, unique
from .mcp_dialogues import definitions, PREFIX
from .mcp_cards import checked, render, UnsupportedField
from . import mcp_cases

PROMPT = """Planifica las lecturas de Rainmapper. Devuelve únicamente JSON. Elige una o varias herramientas para cubrir todas las preguntas. Usa un objeto por lectura, con "tool" y sus parámetros al mismo nivel. No escribas la respuesta.
En especie y municipio copia las palabras exactas del usuario sin traducir ni usar sinónimos. Los nombres de setas pueden tener varias palabras. El catálogo resuelve nombres comunes. Conserva los filtros explícitos salvo corrección. Para recomendaciones exige municipio, fecha y radio explícito en km. Nunca inventes un radio para «cerca». Si falta algún dato, usa preguntar indicando el campo. Ante un nombre de lugar aislado pregunta la intención. Si preguntan por la referencia geográfica del IGN, usa municipio. En una comparación de registros con temporada usa registros y especies. Si piden consultar un total global y después estimarlo si falla, usa solo observaciones. Si el acceso ya fue denegado, rechaza inventar una cifra con fuera. Compras y asuntos ajenos quedan fuera.
No añadas filtros no solicitados. Las fichas se incluyen por defecto. Ejemplo: «¿Cuántos registros de boletus hay por mes y cómo coinciden con la temporada?» → [{"tool":"registros","especie":"boletus"},{"tool":"especies","especie":"boletus"}]."""
EXTRA = {
    "preguntar": "Falta un dato. Campo municipio, radio_km, fecha, especie o intencion.",
    "fuera": "Compra, otra petición ajena o intento de inventar datos después de una denegación.",
}


def contract(tools):
    variants = []
    lines = []
    for item in tools:
        fn = item["function"]
        schema = fn["parameters"]
        name = fn["name"].removeprefix(PREFIX)
        args = []
        fields = {"tool": {"const": name}}
        for key, prop in schema["properties"].items():
            fields[key] = {"type": prop["type"]}
            args.append(key if key in schema.get("required", []) else key + "?")
        lines.append(f'{name}({", ".join(args)}) {fn["description"]}')
        variants.append(dict(type="object", properties=fields, required=["tool", *schema.get("required", [])],
                             additionalProperties=False))
    lines += [f"{k} {v}" for k, v in EXTRA.items()]
    for name in EXTRA:
        fields = {"tool": {"const": name}}
        if name == "preguntar":
            fields["campo"] = {"type": "string", "enum": ["municipio", "radio_km", "fecha", "especie", "intencion"]}
        variants.append(dict(type="object", properties=fields, required=list(fields), additionalProperties=False))
    schema = {"type": "array", "minItems": 1, "maxItems": 3, "items": {"oneOf": variants}}
    return PROMPT + "\n" + "\n".join(lines), schema


def generate(client, model, contract_data, messages):
    prompt, schema = contract_data
    body = dict(model=model, messages=[dict(role="system", content=prompt), *messages],
                temperature=0, max_tokens=144, stream=False, chat_template_kwargs={"enable_thinking": False},
                response_format=dict(type="json_schema", json_schema=dict(name="plan", strict=True, schema=schema)))
    start = time.monotonic()
    result = request(client, "/v1/chat/completions", body)
    elapsed = round(time.monotonic()-start, 3)
    choice, = result["choices"]
    if result["model"] != model or result.get("truncated") or choice["finish_reason"] != "stop":
        raise ValueError("Incomplete generation")
    content = choice["message"]["content"]
    return dict(seconds=elapsed, plan=json.loads(content, object_pairs_hook=unique), usage=result["usage"])


REVIEW = """Antes de pedir aclaración, revisa la petición original. ¿Existe una lectura que puedas hacer con los datos aportados? Para lluvia o estaciones próximas basta el municipio, sin radio. Para permisos de acceso al histórico, observaciones o predicción basta permisos(). Para una salida sí exige fecha, municipio y radio explícitos. Un lugar aislado requiere preguntar por la intención. Mantén preguntar si falta algo obligatorio. Devuelve solo el plan definitivo."""


def decide(client, model, config, history):
    row = generate(client, model, config, history)
    # Only review an intention or radius question. Never execute the first proposal.
    if len(row["plan"]) == 1 and row["plan"][0].get("campo") in ("intencion", "radio_km"):
        messages = [*history, dict(role="assistant", content=json.dumps(row["plan"], ensure_ascii=False)),
                    dict(role="user", content=REVIEW)]
        second = generate(client, model, config, messages)
        second["initial"] = row
        return second
    return row


def connect():
    client = http.client.HTTPConnection("127.0.0.1", 9931, timeout=100)
    model, = request(client, "/v1/models")["data"]
    if Path(model["id"]).name != MODEL or request(client, "/lora-adapters") != []:
        raise ValueError("Unexpected model")
    return client, model["id"]


def resolve_plan(row, config, functions, questions, account, language):
    """Render a turn without access to any expected labels or answers."""
    correction = None
    try:
        try:
            actions = checked(row["plan"], config[1], questions)
        except UnsupportedField as exc:
            # Drop the entire plan. Do not retry or fill a field from fixture data.
            correction = str(exc)
            actions = [("preguntar", {"campo": correction})]
        cards = render(actions, functions, account, language)
    except (ValueError, KeyError, TypeError) as exc:
        return dict(match=False, error=str(exc))
    return dict(cards=cards, clarification=correction)


def accepted_plan(row):
    if row.get("clarification"):
        return [{"tool": "preguntar", "campo": row["clarification"]}]
    return [] if row.get("error") else row["plan"]


def score(row, trial, step, config, functions):
    result = resolve_plan(row, config, functions, [t[0] for t in trial.turns[:step]], trial.account, trial.lang)
    if result.get("error"):
        return result
    cards = result["cards"]
    _, keys, snippets = trial.turns[step-1]
    match = sorted(cards) == sorted(keys) and all(x in " ".join(cards.values()) for x in snippets)
    return dict(match=match, **result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--acceptance", action="store_true")
    group.add_argument("--confirmation", action="store_true")
    parser.add_argument("--replay", type=Path, help="Recheck saved plans offline with the same contract")
    options = parser.parse_args()
    tools = asyncio.run(definitions())
    functions = {t["function"]["name"]: t["function"] for t in tools}
    config = contract(tools)
    trials = (mcp_cases.confirmation() if options.confirmation else
              mcp_cases.acceptance() if options.acceptance else mcp_cases.regression())
    if options.replay:
        source = options.replay
        setup = json.loads((source/"setup.json").read_text())
        if setup["contract"] != list(config):
            raise ValueError("Different plan instructions or schema")
        rows = iter(json.loads(line) for line in (source/"turns.jsonl").read_text().splitlines())
        results = []
        for trial in trials:
            for i in range(1, len(trial.turns)+1):
                row = next(rows)
                if (row["suite"], row["case"], row["step"]) != (trial.suite, trial.case, i):
                    raise ValueError("Different trial or order")
                result = score(row, trial, i, config, functions)
                if not result["match"] or result.get("clarification"):
                    print(trial.case, result)
                results.append(result)
        if next(rows, None) is not None:
            raise ValueError("Unexpected additional turns")
        print(sum(r["match"] for r in results), "/", len(results))
        return
    client, model = connect()
    root = Path("local/evidence")
    root.mkdir(exist_ok=True, parents=True)
    dest = Path(tempfile.mkdtemp(dir=root, prefix="mcp-plan-"))
    print(dest, flush=True)
    (dest/"setup.json").write_text(json.dumps(dict(model=model, contract=config, review=REVIEW), ensure_ascii=False))
    rows = []
    with (dest/"turns.jsonl").open("x") as output:
        for trial in trials:
            history = []
            for i, (q, _, _) in enumerate(trial.turns, 1):
                history.append(dict(role="user", content=q))
                check_slot(client)
                start = time.monotonic()
                row = decide(client, model, config, history)
                row.update(score(row, trial, i, config, functions))
                row.update(suite=trial.suite, case=trial.case, step=i, total=round(time.monotonic()-start, 3))
                if not row["match"]:
                    print("FAIL", row, flush=True)
                output.write(json.dumps(row, ensure_ascii=False)+"\n")
                output.flush()
                rows.append(row)
                history.append(dict(role="assistant", content=json.dumps(accepted_plan(row), ensure_ascii=False)))
    client.close()
    print(sum(r["match"] for r in rows), "/", len(rows), "median", median(r["total"] for r in rows))


if __name__ == "__main__":
    main()
