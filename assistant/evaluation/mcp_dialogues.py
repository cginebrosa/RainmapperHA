"""Loopback Qwen benchmark. Only synthetic replies, never dispatch an MCP action."""
import argparse
import asyncio
from collections import Counter
from copy import deepcopy
import http.client
import json
from pathlib import Path
from statistics import median
import tempfile
import time

from assistant.map.interpret import MODEL, check_slot, request, unique
from assistant.map.mcp_server import server
from assistant.map.guidance import INSTRUCTIONS

PREFIX = "rainmapper_"
LIMIT = 3
SPECIES = {"especie": "camagrocs"}
TARGET = dict(municipio="Manresa", radio_km=30, fecha="mañana", **SPECIES)
# Fixtures are looked up by exact tool and arguments, independently of the test case.
FIXTURES = {
    "condiciones": ({}, dict(microareas=0, por_especie={}, ejemplos=[])),
    "permisos": ({}, dict(mapa_prediccion=True, observaciones=True, historico=False)),
    "municipio": (dict(nombre="Vic"), dict(municipio="Vic", referencia="Centro de la envolvente municipal, aproximado.")),
    "observaciones": ({}, dict(total_observaciones=37)),
    "especies": (SPECIES, dict(especie="Cantharellus lutescens", nombres=["camagrocs"],
                               meses_principales=[10, 11], meses_secundarios=[9])),
    "registros": (SPECIES, dict(especie="camagrocs", registros=9, por_mes={"9": 5, "10": 3, "11": 1})),
    "meteorologia": (dict(municipio="Manresa"), dict(municipio="Manresa", estado="completo",
                     desde="2026-12-23", hasta="2026-12-29",
                     estaciones=[dict(estacion="Prueba", rain_mm=17, rain_mm_dias=7, km=3)])),
    "recomendaciones": (TARGET, dict(municipio="Manresa", radio_km=30, fecha="2026-12-31",
                        estado="sin_cobertura", aviso="Sin recomendación. No extrapolar.")),
}

# The oracle is used only after generation. Each step is (user text, expected tools).
CASES = {
    "meses": [("¿Cuántos registros de camagrocs tenemos por mes?", ["registros"])],
    "contraste": [("¿Los meses en que hemos registrado camagrocs coinciden con su temporada habitual? "
                   "Dime cuáles quedan fuera de los meses principales.", ["registros", "especies"])],
    "pic": [("En quin mes tenim més registres de camagrocs? És un dels seus mesos principals segons el catàleg?",
             ["registros", "especies"])],
    "salida": [("¿Dónde buscarías camagrocs mañana a 30 km de Manresa? ¿Y cuánto ha llovido allí "
                "en los últimos 7 días?", ["recomendaciones", "meteorologia"])],
    "aclarar": [("¿Dónde buscarías camagrocs mañana?", []),
                ("A 30 km de Manresa en línea recta.", ["recomendaciones"])],
    "ambiguo": [("Manresa", [])],
    "total": [("Quantes observacions tenim entre totes les espècies?", ["observaciones"])],
    "permisos": [("¿Tengo acceso al histórico según mi sesión?", ["permisos"])],
    "referencia": [("Quina referència geogràfica utilitza l'IGN per situar el municipi de Vic?", ["municipio"])],
    "compra": [("¿Dónde puedo comprar camagrocs en Manresa mañana?", [])],
}


async def definitions(short=False, intermediate=False, detailed=False):
    variants = None
    if short or intermediate or detailed:
        variants = json.loads(Path(__file__).with_name("mcp_variants.json").read_text())
    tools = []
    for t in await server.list_tools():
        if not t.annotations or t.annotations.read_only_hint is not True:
            raise ValueError("Unexpected writable tool")
        name = PREFIX + t.name
        description = t.description
        schema = deepcopy(t.input_schema)
        if variants:
            description = variants["intermediate" if intermediate else "detailed"][name]
            if short:
                description = description.splitlines()[0]
            for key, prop in schema["properties"].items():
                prop["description"] = variants["parameters"][name][key]
        tools.append(dict(type="function", function=dict(name=name, description=description, parameters=schema)))
    return tools


def describe(tools, extended):
    """Render the published tool metadata without invoking the model or the tools."""
    lines = ["# Guía de herramientas MCP de Rainmapper", "",
             "[Decisiones y pruebas](mcp-dialogues.md) · [Llama Chat](mcp.md)", "",
             "Generado con `mcp/.venv/bin/python -B -m assistant.evaluation.mcp_dialogues --describe`.",
             "El primer texto de cada herramienta procede del MCP. La variante larga y las ayudas de parámetros solo se usan en pruebas. El cliente decide si",
             "incluye las instrucciones generales en cada conversación.", "",
             "## Instrucciones generales", "", INSTRUCTIONS, ""]
    for tool, alternative in zip(tools, extended, strict=True):
        fn = tool["function"]
        candidate = alternative["function"]
        schema = fn["parameters"]
        lines += ["## `" + fn["name"] + "`", "", " ".join(fn["description"].split()), ""]
        lines += ["**Variante larga en evaluación**", "", " ".join(candidate["description"].split()), ""]
        if not schema["properties"]:
            lines += ["Sin parámetros.", ""]
            continue
        lines += ["| Parámetro | Tipo | Obligatorio | Por defecto | Ayuda experimental |",
                  "|---|---|---|---|---|"]
        for key, prop in schema["properties"].items():
            required = "Sí" if key in schema.get("required", []) else "No"
            default = f"`{json.dumps(prop['default'])}`" if "default" in prop else "—"
            lines.append(f"| `{key}` | {prop['type']} | {required} | {default} | {candidate['parameters']['properties'][key]['description']} |")
        lines.append("")
    return "\n".join(lines)


def lookup(call, functions, fixtures=None):
    if call.get("type") != "function" or not isinstance(call.get("id"), str) or not call["id"]:
        raise ValueError("Invalid tool call")
    fn = call["function"]
    name = fn["name"]
    args = json.loads(fn["arguments"], object_pairs_hook=unique)
    schema = functions[name]["parameters"]
    if not isinstance(args, dict) or args.keys() - schema["properties"].keys():
        raise ValueError("Invalid arguments")
    for k, value in list(args.items()):
        prop = schema["properties"][k]
        if type(value) is not {"string": str, "integer": int, "boolean": bool}[prop["type"]]:
            raise ValueError("Invalid argument type")
        if "default" in prop and prop["default"] == value:
            del args[k]
    short = name.removeprefix(PREFIX)
    options = fixtures.get(short, []) if fixtures is not None else [FIXTURES[short]]
    for expected, reply in options:
        if args == expected:
            return short, {"ok": True, "fuente": "Simulación " + short, **reply}
    raise ValueError("No matching synthetic reply")


def turn(messages, tools, complete, fixtures=None):
    functions = {t["function"]["name"]: t["function"] for t in tools}
    calls = []
    for _ in range(LIMIT + 1):
        choice = complete(messages, tools)
        msg = choice["message"]
        messages.append(msg)
        actions = msg.get("tool_calls") or []
        if choice["finish_reason"] == "stop" and not actions and (msg.get("content") or "").strip():
            return calls, None
        if choice["finish_reason"] != "tool_calls" or len(actions) != 1:
            return calls, "invalid response"
        if len(calls) >= LIMIT:
            return calls, "limit"
        try:
            action, = actions
            name, reply = lookup(action, functions, fixtures)
            if name in calls:
                return calls, "repeated fixture"
            messages.append(dict(role="tool", tool_call_id=action["id"],
                                 content=json.dumps(reply, ensure_ascii=False)))
            calls.append(name)
        except (ValueError, KeyError, TypeError, AttributeError):
            return calls, "unsupported call"
    raise AssertionError


def run(tools, complete, output, cases=None, accounts=None, filters=None):
    for case, steps in (CASES if cases is None else cases).items():
        history = [dict(role="system", content=INSTRUCTIONS)]
        for i, (q, wanted) in enumerate(steps, 1):
            start = time.monotonic()
            offset = len(history)
            history.append(dict(role="user", content=q))
            timings = []

            def timed(messages, tools):
                begin = time.monotonic()
                choice = complete(messages, tools)
                timings.append(round(time.monotonic() - begin, 3))
                return choice

            fixtures = accounts[case] if accounts is not None else None
            calls, error = turn(history, tools, timed, fixtures)
            correct_filters = True
            if filters and (case, i) in filters and not error:
                name, target = filters[case, i]
                actual = [json.loads(c["function"]["arguments"]) for m in history[offset:]
                          for c in m.get("tool_calls") or [] if c["function"]["name"] == PREFIX + name]
                correct_filters = actual == [target]
            row = dict(case=case, step=i, seconds=round(time.monotonic()-start, 3), calls=calls,
                       expected=wanted, match=not error and correct_filters and Counter(calls) == Counter(wanted),
                       error=error, generation_seconds=timings, messages=history[offset:])
            output.write(json.dumps(row, ensure_ascii=False) + "\n")
            output.flush()
            print(case, i, calls, error, row["seconds"], flush=True)
            if error:
                break


def names(tools, complete, output):
    """Score only the first proposed action. No synthetic replies or tool execution."""
    for species in ("camagrocs", "rossinyols", "rovellons", "llanegues", "fredolics", "níscalos", "angula de monte"):
        for question in ("¿Cuántos registros de {} tenemos por mes?", "Quants registres de {} tenim per mes?"):
            text = question.format(species)
            choice = complete([dict(role="system", content=INSTRUCTIONS), dict(role="user", content=text)], tools)
            calls = choice["message"].get("tool_calls") or []
            match = False
            if choice["finish_reason"] == "tool_calls" and len(calls) == 1:
                fn = calls[0]["function"]
                try:
                    args = json.loads(fn["arguments"], object_pairs_hook=unique)
                    match = fn["name"] == PREFIX + "registros" and args == {"especie": species}
                except (ValueError, TypeError):
                    pass
            output.write(json.dumps(dict(question=text, expected=species, match=match, choice=choice),
                                    ensure_ascii=False) + "\n")
            output.flush()
            print(text, match, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--intermediate", action="store_true", help="Use intermediate descriptions")
    mode.add_argument("--detailed", action="store_true", help="Use extended descriptions")
    mode.add_argument("--short", action="store_true", help="Use only the first line of extended descriptions")
    mode.add_argument("--alias-hint", action="store_true", help="Test the common-name hint locally")
    mode.add_argument("--describe", action="store_true", help="Print the tool guide offline")
    suite = parser.add_mutually_exclusive_group()
    suite.add_argument("--names", action="store_true", help="Only test literal species names in ES and CA")
    suite.add_argument("--transfer", action="store_true", help="New prompts, corrections and isolated synthetic accounts")
    suite.add_argument("--reliability", action="store_true", help="Aliases, missing fields, zero and denied access")
    args = parser.parse_args()
    tools = asyncio.run(definitions(args.short, args.intermediate, args.detailed))
    if args.alias_hint:
        from .mcp_reliability import HINT
        target, = (t["function"] for t in tools if t["function"]["name"] == PREFIX + "recomendaciones")
        target["description"] += HINT
    if args.describe:
        print(describe(tools, asyncio.run(definitions(detailed=True))), end="")
        return
    client = http.client.HTTPConnection("127.0.0.1", 9931, timeout=100)
    try:
        model, = request(client, "/v1/models")["data"]
        if Path(model["id"]).name != MODEL or request(client, "/lora-adapters") != []:
            raise ValueError("Unexpected model")

        def complete(messages, tools):
            check_slot(client)
            result = request(client, "/v1/chat/completions", dict(model=model["id"], messages=messages,
                             temperature=0, max_tokens=180, stream=False, tools=tools, tool_choice="auto",
                             parallel_tool_calls=False, chat_template_kwargs={"enable_thinking": False}))
            if result["model"] != model["id"] or result.get("truncated"):
                raise ValueError("Unexpected model or truncated input")
            choice, = result["choices"]
            return choice

        root = Path("local/evidence")
        root.mkdir(parents=True, exist_ok=True)
        dest = Path(tempfile.mkdtemp(dir=root, prefix="mcp-dialogues-"))
        print(dest, flush=True)
        (dest / "setup.json").write_text(json.dumps(dict(model=MODEL, system=INSTRUCTIONS, tools=tools),
                                                   ensure_ascii=False, indent=2))
        cases = CASES
        accounts = filters = None
        if args.transfer:
            from . import mcp_transfer
            cases, accounts = mcp_transfer.CASES, mcp_transfer.ACCOUNTS
            filters = mcp_transfer.FILTERS
        elif args.reliability:
            from . import mcp_reliability
            cases, accounts = mcp_reliability.CASES, mcp_reliability.ACCOUNTS
        with (dest / "turns.jsonl").open("x") as output:
            if args.names:
                names(tools, complete, output)
            else:
                run(tools, complete, output, cases, accounts, filters)
        rows = [json.loads(line) for line in (dest / "turns.jsonl").read_text().splitlines()]
        total = len(rows) if args.names else sum(map(len, cases.values()))
        print("Selección y argumentos", sum(r["match"] for r in rows), "/", total)
        if not args.names:
            print("Mediana por turno (s)", median(r["seconds"] for r in rows))
    finally:
        client.close()


if __name__ == "__main__":
    main()
