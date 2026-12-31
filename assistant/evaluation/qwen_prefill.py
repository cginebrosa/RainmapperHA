"""Mide la entrada de Qwen en el Mac. No inicia ni detiene servicios."""

import argparse
import http.client
import json
import random
import re
import subprocess
import time

from assistant.map.llama_chat import GGUF


def request(path, payload=None):
    connection = http.client.HTTPConnection("127.0.0.1", 9931, timeout=600)
    try:
        if payload is None:
            connection.request("GET", path)
        else:
            connection.request("POST", path, json.dumps(payload), {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            raise RuntimeError(f"{path} HTTP {response.status}")
        yield from response
    finally:
        connection.close()


def read_json(path, payload=None):
    return json.loads(b"".join(request(path, payload)))


def memory():
    stats = subprocess.check_output(["vm_stat"], text=True)
    page_size = int(re.search(r"page size of (\d+)", stats)[1])
    return {
        label: int(re.search(label + r":\s+(\d+)", stats)[1]) * page_size // 1048576
        for label in ("Swapins", "Swapouts", "Pages occupied by compressor")
    }


def corpus():
    rng = random.Random(101)
    lines = ["Documento sintético sobre observaciones de bosques, lluvia y altitud."]
    for index in range(440):
        tree = rng.choice(["abedules", "pinos", "robles", "abetos", "encinas", "hayas"])
        lines.append(
            f"Zona {index}: bosque de {tree} a {rng.randrange(500, 1800)} metros. "
            f"En los últimos quince días se midieron {rng.randrange(10, 55)} mm de precipitación "
            f"y {rng.randrange(5)} heladas. Cobertura de la estación parcial.\n"
        )
    return read_json("/tokenize", {"content": "".join(lines), "add_special": False})["tokens"]


def measure(tokens, size, warm, extra=0):
    slot, = read_json("/slots")
    if slot["is_processing"]:
        raise RuntimeError("Qwen ocupado")
    # Marcador estable por tamaño. Cambiar solo el último token en la segunda pasada.
    marker = {1000: 57, 4000: 58, 10000: 59, 2000: 60, 256: 62}[size]
    prompt = [marker, *tokens[1:size - 1], 13 if warm else 220]
    if extra:
        prompt.extend(tokens[size:size + extra - 1])
        prompt.append(13)
    if len(prompt) != size + extra:
        raise RuntimeError("Corpus insuficiente")
    payload = dict(prompt=prompt, stream=True, return_tokens=True, n_predict=32,
                   temperature=0, seed=42, ignore_eos=True, cache_prompt=warm)
    before = memory()
    first = None
    start = time.monotonic()
    for line in request("/completion", payload):
        if not line.startswith(b"data: "):
            continue
        event = json.loads(line[6:])
        if first is None and event.get("tokens"):
            first = time.monotonic() - start
        if event.get("stop"):
            break
    else:
        raise RuntimeError("Respuesta incompleta")
    total = time.monotonic() - start
    timing = event["timings"]
    if first is None or timing["predicted_n"] != 32:
        raise RuntimeError("Generación incompleta")
    if not warm and (timing["cache_n"] or timing["prompt_n"] != size):
        raise RuntimeError("La primera pasada reutilizó tokens")
    return dict(size=len(prompt), warm=warm, ttft_s=round(first, 3), total_s=round(total, 3),
                **timing, before_mib=before, after_mib=memory())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extend", action="store_true", help="Añadir 100 y después otros 300 tokens")
    parser.add_argument("--sizes", nargs="+", type=int, choices=[256, 1000, 2000, 4000, 10000],
                        default=[1000, 4000, 10000])
    args = parser.parse_args()
    props = read_json("/props")
    if props["model_path"] != str(GGUF) or props["total_slots"] != 1:
        raise SystemExit("Modelo o número de ranuras distinto del perfil de Cherry")
    tokens = corpus()
    for size in args.sizes:
        for warm in (False, True):
            print(json.dumps(measure(tokens, size, warm)), flush=True)
        if args.extend:
            continued = tokens.copy()
            for extra in (100, 400):
                print(json.dumps(measure(continued, size, True, extra)), flush=True)
                continued[size + extra - 1] = 13


if __name__ == "__main__":
    main()
