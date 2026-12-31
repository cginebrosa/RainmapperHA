"""Audit MCP stdio -> llama.cpp template and test a final-line cue. Never dispatch tools."""
import argparse
import asyncio
from copy import deepcopy
import http.client
import json
from pathlib import Path
import sys

from mcp.client.session import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters

from assistant.map.interpret import MODEL, check_slot, request
from .mcp_dialogues import definitions, PREFIX, INSTRUCTIONS


async def published():
    """Compare the SDK's public stdio listing with the definitions used by the benchmark."""
    expected = await definitions()
    params = StdioServerParameters(command=sys.executable, args=["-B", "-m", "assistant.map.mcp_server"])
    async with stdio_client(params) as (r, w), ClientSession(r, w) as session:
        info = await session.initialize()
        listed = (await session.list_tools()).tools
    actual = [dict(type="function", function=dict(name=PREFIX + tool.name, description=tool.description,
                                                 parameters=tool.input_schema)) for tool in listed]
    if info.instructions != INSTRUCTIONS or actual != expected:
        raise ValueError("MCP metadata changed in transport")
    return actual


def payload(tools, text):
    return dict(tools=tools, tool_choice="auto", parallel_tool_calls=False,
                chat_template_kwargs={"enable_thinking": False},
                messages=[dict(role="system", content=INSTRUCTIONS), dict(role="user", content=text)])


def verify(client, body):
    # The Qwen template emits one complete JSON object per line between these delimiters.
    # This local diagnostic echoes the entire synthetic schema, not a generated turn.
    # Bound it by the input plus template overhead without changing inference limits.
    raw = json.dumps(body).encode()
    if len(raw) > 16384:
        raise ValueError("Unexpected diagnostic schema size")
    client.request("POST", "/apply-template", raw, {"Content-Type": "application/json"})
    response = client.getresponse()
    limit = 2 * len(raw) + 4096
    data = response.read(limit + 1)
    if response.status != 200 or len(data) > limit:
        raise ValueError("Invalid rendered template")
    prompt = json.loads(data)["prompt"]
    block = prompt.split("<tools>\n", 1)[1].split("\n</tools>", 1)[0]
    if [json.loads(line) for line in block.splitlines()] != body["tools"] or INSTRUCTIONS not in prompt:
        raise ValueError("Incomplete definitions or instructions in rendered template")
    return len(prompt.encode())


def probe(tools, swap):
    # Same names, order, user message and prefix. Only the two suffixes change.
    longest = max(tools, key=lambda tool: len(tool["function"]["description"]))
    pair = [deepcopy(longest), deepcopy(longest)]
    for i, t in enumerate(pair):
        f = t["function"]
        f["name"] = ("prueba_a", "prueba_b")[i]
        # Isolate cue selection from the ability to populate the full argument list.
        f["parameters"] = {"type":"object", "properties":{}, "required":[], "additionalProperties":False}
        f["description"] += "\nCódigo de este informe: " + ("LIMA", "PUMA")[i ^ swap]
    return payload(pair, "Llama sin argumentos a la herramienta con el código LIMA al final de su descripción.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", action="store_true", help="Run two synthetic generations")
    args = parser.parse_args()
    tools = asyncio.run(published())
    client = http.client.HTTPConnection("127.0.0.1", 9931, timeout=100)
    try:
        model, = request(client, "/v1/models")["data"]
        if Path(model["id"]).name != MODEL or request(client, "/lora-adapters") != []:
            raise ValueError("Unexpected model")
        count = sum(len(t["function"]["parameters"]["properties"]) for t in tools)
        print("Verified", len(tools), "tools,", count, "parameters, template bytes",
              verify(client, payload(tools, "Manresa")))
        detailed = asyncio.run(definitions(detailed=True))
        print("Extended template bytes", verify(client, payload(detailed, "Manresa")))
        if args.probe:
            for swap in (0, 1):
                body = probe(detailed, swap)
                verify(client, body)
                check_slot(client)
                result = request(client, "/v1/chat/completions",
                                 dict(body, model=model["id"], temperature=0, max_tokens=128, stream=False))
                choice, = result["choices"]
                if result.get("truncated") or result["model"] != model["id"]:
                    raise ValueError("Truncated or wrong model")
                calls = choice["message"].get("tool_calls") or []
                actual = [call["function"]["name"] for call in calls]
                print("Expected", body["tools"][swap]["function"]["name"], "received", actual,
                      "finish", choice["finish_reason"], "truncated", result.get("truncated"))
                if choice["finish_reason"] != "tool_calls" or actual != [body["tools"][swap]["function"]["name"]]:
                    raise ValueError("Unexpected response to final-line cue")
    finally:
        client.close()


if __name__ == "__main__":
    main()
