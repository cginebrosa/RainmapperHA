"""Independent, sequential llama.cpp turns. Only --observations may read a live account."""
import argparse
import asyncio
from http.client import HTTPConnection
import json
from pathlib import Path
import sys

from mcp.client.session import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters

from assistant.map.interpret import MODEL, ModelBusy, check_slot, request
from assistant.map.catalog import resolve_species, Clarify

INSTRUCTIONS = ("Usa Rainmapper para consultar datos. Copia literalmente los nombres de especies y municipios "
                "en los argumentos, sin traducirlos ni cambiar el plural. Responde brevemente en el idioma "
                "del usuario, con la fuente. No inventes resultados ni deduzcas comestibilidad.")

CASES = (
    ("municipio", "Según Rainmapper, localitza Manresa al catàleg municipal. Quina referència utilitza?"),
    ("especies", "Según el perfil de Rainmapper, ¿cuáles son los meses principales de los camagrocs?"),
    ("registros", "Segons Rainmapper, en quins mesos hi ha observacions reals de camagrocs? "
                  "Consulta els registres i dona'm els recomptes. No facis prediccions."),
    ("meteorologia", "¿Cuánta lluvia ha registrado Rainmapper en los últimos 7 días cerca de Berga?"),
    ("recomendaciones", "¿Dónde buscarías camagrocs mañana a 30 km en línea recta desde Manresa según el Predictor?"),
)
EXTRA = (
    ("condiciones", "Sin Predictor, ¿dónde hay hábitat y lluvia para camagrocs en 30 km de Berga?",
     {"especie": "camagrocs", "municipio": "Berga", "radio_km": 30}),
    ("condiciones", "Sin Predictor y sin radio, ¿dónde se han dado condiciones para las setas de temporada?", {}),
    ("permisos", "¿Qué permisos tiene mi sesión en Rainmapper?", {}),
    ("observaciones", "Consulta Rainmapper. ¿Cuántas observaciones hay en total, para todas las especies?", {}),
    ("registros", "En Rainmapper, filtra los registros de camagrocs en noviembre de 2025.",
     {"especie": "camagrocs", "mes": 11, "anio": 2025}),
    ("registros", "Dels registres reals de camagrocs, quin hàbitat té el més recent segons Rainmapper?",
     {"especie": "camagrocs", "ficha": True}),
    ("meteorologia", "En Rainmapper, lluvia en Vic durante los 15 días hasta el 8 de diciembre de 2026 inclusive.",
     {"municipio": "Vic", "dias": 15, "hasta": "2026-12-08"}),
    ("recomendaciones", "On buscar bolets avui a 50 km de Berga? Consulta el Predictor de Rainmapper.",
     {"municipio": "Berga", "radio_km": 50, "fecha": "hoy"}),
    ("registros", "Consulta las observaciones reales de camagrocs en un radio de 30 km de Manresa.",
     {"especie": "camagrocs", "municipio": "Manresa", "radio_km": 30}),
)


def matches(expected, args):
    normalized = {k: v for k, v in args.items() if v not in (0, "", False)}
    if "especie" in expected:
        try:
            if resolve_species(args.get("especie", ""))["species_id"] != resolve_species(expected["especie"])["species_id"]:
                return False
        except Clarify:
            return False
        normalized["especie"] = expected["especie"]
    if normalized.get("fecha") == "avui":
        normalized["fecha"] = "hoy"
    return normalized == expected


def complete(http, model, tools, messages):
    check_slot(http)
    result = request(http, "/v1/chat/completions", {
        "model": model, "messages": messages, "max_tokens": 220, "temperature": 0,
        "stream": False, "chat_template_kwargs": {"enable_thinking": False},
        "tools": tools, "parallel_tool_calls": False, "tool_choice": "auto" if messages[-1]["role"] == "user" else "none"})
    choice, = result["choices"]
    if result.get("truncated") or choice["finish_reason"] not in ("stop", "tool_calls"):
        raise ValueError("Turno incompleto")
    return choice["message"]


async def run(observations, plain=False, extended=False):
    http = HTTPConnection("127.0.0.1", 9931, timeout=100)
    model, = request(http, "/v1/models")["data"]
    if Path(model["id"]).name != MODEL or request(http, "/lora-adapters") != []:
        raise ValueError("Comprueba el modelo activo")
    registry = request(http, "/tools")
    if len(registry) != 8 or not all(t["type"] == "mcp" and t["mcp_server"] == "rainmapper"
                                     and t["permissions"]["write"] is False for t in registry):
        raise ValueError("Registro inesperado")
    tools = [t["definition"] for t in registry]
    command = StdioServerParameters(command=sys.executable, args=["-B", "-m", "assistant.map.mcp_server"])
    passed = 0
    async with stdio_client(command) as (r, w), ClientSession(r, w) as mcp:
        await mcp.initialize()
        cases = [(name, text, None) for name, text in CASES]
        if extended:
            cases.extend(EXTRA)
        for expected, text, wanted in cases:
            messages = [] if plain else [{"role": "system", "content": INSTRUCTIONS}]
            messages.append({"role": "user", "content": text})
            try:
                msg = complete(http, model["id"], tools, messages)
            except ModelBusy:
                print("Qwen ocupado. Se detiene la prueba sin encolar más turnos.")
                return 2
            calls = msg.get("tool_calls", [])
            if len(calls) != 1 or calls[0]["function"]["name"] != "rainmapper_" + expected:
                print(expected, "selección incorrecta", [c["function"]["name"] for c in calls])
                continue
            args = json.loads(calls[0]["function"]["arguments"])
            print(expected, args, flush=True)
            if wanted is not None:
                if expected == "condiciones" and args.get("dias") == 15:
                    args.pop("dias")
                if expected == "registros":
                    args.setdefault("ficha", True)
                    wanted = {"ficha": True, **wanted}
                passed += int(matches(wanted, args))
                continue
            if expected in ("especies", "registros", "recomendaciones"):
                try:
                    if resolve_species(args.get("especie", ""))["species_id"] != "cantharellus_lutescens":
                        continue
                except Clarify:
                    print("Especie sin reconocer. Se omite la consulta.")
                    continue
            if expected == "municipio" and args.get("nombre") != "Manresa":
                continue
            if expected == "meteorologia" and (args.get("municipio") != "Berga" or args.get("dias",7) != 7 or args.get("hasta")):
                continue
            if expected == "recomendaciones" and (args.get("municipio") != "Manresa" or args.get("radio_km") != 30
                                                   or args.get("fecha") != "mañana"):
                continue
            if expected == "registros" and any(v for k,v in args.items() if k != "especie"):
                continue
            passed += 1
            if not observations or expected not in ("municipio", "especies", "registros"):
                continue
            reply = (await mcp.call_tool(expected, args)).structured_content
            if reply.get("ok") is not True:
                raise ValueError(reply.get("error", "Sin respuesta"))
            messages += [msg, {"role": "tool", "tool_call_id": calls[0]["id"],
                               "content": json.dumps(reply, ensure_ascii=False)}]
            try:
                answer = complete(http, model["id"], tools, messages)
            except ModelBusy:
                print("Qwen ocupado. Se detiene la prueba sin encolar más turnos.")
                return 2
            print(answer["content"], flush=True)
    http.close()
    print("Herramienta y argumentos correctos", passed, "/", len(cases))
    return int(passed != len(cases))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observations", action="store_true", help="Consultar municipio, especies y registros con la sesión del Mac")
    parser.add_argument("--plain", action="store_true", help="Sin instrucción de sistema adicional")
    parser.add_argument("--extended", action="store_true", help="Añadir selecciones de prueba sin ejecutarlas")
    sys.exit(asyncio.run(run(**vars(parser.parse_args()))))
