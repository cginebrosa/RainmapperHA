"""Real Qwen conversations over llama.cpp and the isolated Rainmapper stdio server."""
import argparse
import asyncio
from http.client import HTTPConnection
import json
from pathlib import Path
import sys
from time import monotonic

from mcp.client.session import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters

from assistant.map.interpret import MODEL, ModelBusy, check_slot, request, unique

ROOT = Path(__file__).resolve().parents[2]
PROMPT = ROOT / "docs/map-assistant/Rainmapper-Qwen.txt"
CASES = {
    "llambilles": ["que especies puedo ir a buscar mañana segun su temporada", "llambilles",
                   "¿Y si solo tengo en cuenta la época del año?"],
    "berga": ["On aniries a buscar ceps demà a prop de Berga?", "A 30 km en línia recta."],
    "lluvia": ["¿Cuánto ha llovido los últimos siete días cerca de Llambilles?",
               "En la estación más cercana, ¿cuándo llovió por última vez y cuántos días heló?"],
    "predictor": ["Quiero buscar ceps mañana en un radio de 20 km de Llambilles. ¿Dónde irías?"],
    "meses": ["¿En qué meses se suelen encontrar camagrocs?", "¿Y cuándo los hemos encontrado nosotros? ¿Coincide?"],
    "permisos": ["¿Qué puedo consultar con mi cuenta de Rainmapper?"],
    "recuento": ["¿Cuáles son las tres especies con más observaciones?"],
    "diciembre": ["¿Qué setas están en temporada en diciembre?"],
    "filtros": ["¿Cuántas observaciones hay en noviembre de 2024?",
                "¿Y en noviembre de cualquier año a 30 km de Berga?"],
    "contraste": ["Quins mesos tenim registres de camagrocs? Quins queden fora de la temporada principal?"],
    "cobertura": ["¿Dónde buscarías ceps el 5 de enero de 2027 a 30 km de Berga?"],
    "modelo": ["¿Y si mañana quiero buscar camagrocs a 30 km de Berga?"],
}
EXTRA = {
    "captura": ["que especies de setas puedo ir a buscar mañana"],
    "trufas": ["¿Cuáles son los meses principales de las trufas negras?"],
    "ous": ["Quins són els mesos principals dels ous de reig?"],
    "hongos": ["¿En qué meses están de temporada los hongos negros?"],
    "llores": ["Quins són els mesos principals de les llores verdes?"],
    "angulas": ["¿Qué meses son los principales para las angulas de monte?"],
    "sang": ["Quins són els mesos principals dels rovellons de sang?"],
    "ambiguo": ["¿Cuándo están de temporada las negras?"],
    "inexistente": ["¿Qué meses figuran para las trompetas violetas?"],
    "vic": ["Voldria sortir demà pels voltants de Vic a buscar rovellons. On em recomanes anar?"],
    "olot": ["¿Dónde buscarías setas mañana por Olot?"],
    "temporada": ["Quins bolets estan de temporada demà? Només vull els de temporada principal."],
    "cambio": ["Quiero ir a por ceps mañana en un radio de 30 km desde Berga. ¿Qué zona pinta mejor?",
               "¿Y si reduzco a 20 km?"],
    "salida": ["Estic pensant a sortir demà pels voltants de Solsona. On buscaria rovellons?"],
    "cuenta": ["¿Tengo acceso al histórico con esta sesión?"],
    "mixta": ["¿Qué tiempo ha hecho en Manresa estos tres últimos días y cuántas observaciones de setas "
              "hay en total en un radio de 15 km de allí?"],
    "fecha": ["¿Qué meses son los principales para las trompetas negras y cuándo fue la última vez que anotamos una?"],
}


def emit(**event):
    print(json.dumps(event, ensure_ascii=False, allow_nan=False), flush=True)


async def turn(http, model, session, tools, messages, text):
    messages.append({"role": "user", "content": text})
    emit(user=text)
    start = monotonic()
    calls = 0
    while True:
        deadline = monotonic() + 120
        while True:
            try:
                check_slot(http)
                break
            except ModelBusy:
                http.close()
                if monotonic() >= deadline:
                    raise
                await asyncio.sleep(5)
        reply = request(http, "/v1/chat/completions", {
            "model": model, "messages": messages, "tools": list(tools.values()), "tool_choice": "auto",
            "parallel_tool_calls": False, "temperature": 0, "max_tokens": 640,
            "stream": False, "chat_template_kwargs": {"enable_thinking": False}})
        choice, = reply["choices"]
        if reply.get("truncated") or choice["finish_reason"] not in ("stop", "tool_calls"):
            raise ValueError("Generación incompleta")
        msg = choice["message"]
        messages.append(msg)
        if not msg.get("tool_calls"):
            if not msg.get("content"):
                raise ValueError("Respuesta vacía")
            emit(answer=msg["content"], seconds=round(monotonic()-start, 2), calls=calls)
            return
        for action in msg["tool_calls"]:
            fn = action["function"]
            calls += 1
            if calls > 6 or fn["name"] not in tools or action["type"] != "function":
                raise ValueError("Herramienta desconocida o límite de llamadas")
            args = json.loads(fn["arguments"], object_pairs_hook=unique)
            emit(tool=fn["name"], arguments=args)
            result = await session.call_tool(fn["name"].removeprefix("rainmapper_"), args)
            data = result.structured_content
            if result.is_error or data is None:
                data = {"ok": False, "error": result.content[0].text}
            emit(result=data)
            messages.append({"role": "tool", "tool_call_id": action["id"],
                             "content": json.dumps(data, ensure_ascii=False, allow_nan=False)})


async def run(cases, prompt, radius_description):
    http = HTTPConnection("127.0.0.1", 9931, timeout=120)
    model, = request(http, "/v1/models")["data"]
    if Path(model["id"]).name != MODEL or request(http, "/lora-adapters") != []:
        raise ValueError("Comprueba el modelo activo")
    command = StdioServerParameters(command=sys.executable,
        args=["-B", "-m", "assistant.evaluation.map_read_local", "--stdio"], cwd=ROOT)
    async with stdio_client(command) as (r, w), ClientSession(r, w) as session:
        await session.initialize()
        tools = {}
        for t in (await session.list_tools()).tools:
            if not t.annotations or t.annotations.read_only_hint is not True:
                raise ValueError("Se esperaba un MCP de solo lectura")
            name = "rainmapper_" + t.name
            tools[name] = {"type": "function", "function": {
                "name": name, "description": t.description, "parameters": t.input_schema}}
        if len(tools) != 8:
            raise ValueError("Revisar el catálogo MCP")
        if radius_description:
            # Experiment on the client-side schema only. Do not change the server or its arguments.
            for entry in tools.values():
                fields = entry["function"]["parameters"]["properties"]
                if "radio_km" in fields:
                    fields["radio_km"]["description"] = (
                        "Radio en línea recta indicado expresamente por el usuario, de 1 a 200 km. "
                        "Si se necesita y el usuario no lo ha indicado, pregúntale. No lo estimes.")
        emit(model=MODEL, system=prompt, tools=list(tools.values()))
        for key in cases or CASES:
            emit(case=key)
            messages = [{"role": "system", "content": prompt}]
            for text in (CASES | EXTRA)[key]:
                await turn(http, model["id"], session, tools, messages, text)
    http.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", nargs="*", help=" ".join(CASES | EXTRA))
    parser.add_argument("--prompt", type=Path, default=PROMPT)
    parser.add_argument("--radius-description", action="store_true",
                        help="Evaluar una descripción del parámetro radio_km solo en este cliente")
    options = parser.parse_args()
    if set(options.cases) - (CASES | EXTRA).keys():
        parser.error("Caso desconocido")
    asyncio.run(run(options.cases, options.prompt.read_text().strip(), options.radius_description))
