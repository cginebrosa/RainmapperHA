"""Consult and test the Rainmapper course with an already running local llama.cpp."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import http.client
import json
import math
from pathlib import Path
import re
import sys
import tempfile
import time
import unicodedata

if __package__:
    from . import visor
else:
    import visor


LOCAL = Path(__file__).resolve().parents[1] / "runtime/local"
COURSE = LOCAL / "rag-expanded-20261019-r4"
RESULTS = LOCAL / "llama-cpp"
MODEL = "Qwen4-35B-A3B-GSQ-RCO-Q3_K-00001-of-00002.gguf"
# Pin the three inputs, never the historical model responses or review.
INPUTS = {
    "protocol.json": "a4744a9659da723a8659012ca1cc02dc8bc24198eff6c1a61d5ba8049339909d",
    "chunks.json": "9043eef64902f1c321fd187065c889bc51595ee50be8817fc32759512ba3cf40",
    "retrieval.json": "2434467b2c4ff7eb0ea21e2d511b75dd71d012f8e2e29e8e04a9edf2715d7d25",
}


def frozen(name):
    data = (COURSE / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != INPUTS[name]:
        raise ValueError(f"Ha cambiado el material de la revisión 4 en {name}")
    return json.loads(data)


class Llama:
    def __init__(self, port):
        # Direct loopback only. No environment proxies, redirects or LM Studio SDK.
        self.connection = http.client.HTTPConnection("127.0.0.1", port, timeout=600)
        if self.request("/health").get("status") != "ok":
            raise ValueError("llama.cpp aún no está listo")
        models = self.request("/v1/models")["data"]
        props = self.request("/props")
        if len(models) != 1 or Path(models[0]["id"]).name != MODEL or props["model_path"] != models[0]["id"]:
            raise ValueError(f"Se esperaba un solo modelo activo, {MODEL}")
        model = models[0]
        context = props["default_generation_settings"]["n_ctx"]
        if model["meta"]["n_ctx"] != context or self.request("/lora-adapters"):
            raise ValueError("Contexto incoherente o adaptadores presentes. Se requiere el original")
        self.info = {"model": model["id"], "build": props["build_info"], "context": context,
                     "quantization": model["meta"]["ftype"], "port": port}

    def request(self, path, body=None):
        data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
        self.connection.request("POST" if data else "GET", path, data, {"Content-Type": "application/json"})
        response = self.connection.getresponse()
        raw = response.read()
        if response.status != 200:
            raise ValueError(f"llama.cpp devolvió HTTP {response.status} en {path}")
        return json.loads(raw)

    def template(self, messages):
        body = {"messages": messages, "chat_template_kwargs": {"enable_thinking": False}}
        prompt = self.request("/apply-template", body)["prompt"]
        if not all(m["content"] in prompt for m in messages):
            raise ValueError("La plantilla cambió algún mensaje")
        return prompt

    def tokenize(self, text):
        return self.request("/tokenize", {"content": text, "add_special": True, "parse_special": True})["tokens"]

    def answer(self, messages, settings, show):
        prompt = self.template(messages)
        count = len(self.tokenize(prompt))
        if count + settings["max_tokens"] > self.info["context"]:
            raise ValueError("La conversación y la salida solicitada exceden el contexto disponible")
        body = dict(settings, model=self.info["model"], messages=messages, stream=True,
                    chat_template_kwargs={"enable_thinking": False}, stream_options={"include_usage": True})
        self.connection.request("POST", "/v1/chat/completions", json.dumps(body).encode(),
                                {"Content-Type": "application/json"})
        response = self.connection.getresponse()
        if response.status != 200:
            raise ValueError(f"llama.cpp devolvió HTTP {response.status} al generar")
        return read_stream(response, self.info["model"], count, show) | {
            "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest()}


def read_stream(response, model, count, show):
    answer, finish, usage = "", None, {}
    reasoning = truncated = done = False
    for line in response:
        if not line.startswith(b"data:"):
            continue
        data = line[5:].strip()
        if data == b"[DONE]":
            done = True
            continue
        event = json.loads(data)
        if event.get("model") != model or "error" in event:
            raise ValueError("Respuesta de llama.cpp inesperada o modelo incorrecto")
        usage = event.get("usage") or usage
        truncated |= bool(event.get("truncated"))
        for choice in event["choices"]:
            finish = choice.get("finish_reason") or finish
            message = choice["delta"]
            answer += message.get("content") or ""
            reasoning |= bool(message.get("reasoning_content") or message.get("reasoning") or "<think>" in answer)
            if not reasoning:
                show(answer)
    complete = (done and finish == "stop" and bool(answer.strip()) and not reasoning
                and not truncated and usage.get("prompt_tokens") == count)
    return {"answer": answer if not reasoning else "", "complete": complete, "reasoning": reasoning,
            "finish": finish, "usage": usage, "expected_tokens": count}


def terms(text):
    normal = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    stop = "que para por una uno las los del con como cual cuales donde cuando hay del sobre entre son tiene".split()
    return [word for word in re.findall("[a-z0-9]{3,}", normal) if word not in stop]


def search(chunks, question):
    """Local lexical search for new questions, independent of the frozen Nomic retrieval."""
    words = set(terms(question))
    docs = [Counter(terms(c["text"])) for c in chunks]
    frequency = Counter(word for doc in docs for word in doc)
    scores = []
    for doc, chunk in zip(docs, chunks):
        title = set(terms(chunk["metadata"]["section"].split(" / ")[-1]))
        scores.append(sum(math.log((len(docs) + 1) / frequency[w]) *
                          (doc[w] / (doc[w] + 1) + (w in title)) for w in words.intersection(doc)))
    ranked = sorted(zip(scores, chunks), key=lambda pair: pair[0], reverse=True)
    matches = [chunk for score, chunk in ranked if score > 0][:3]
    if not matches:
        raise ValueError("Sin coincidencias en las lecciones. Prueba con un término del curso")
    return matches


def context_message(chunks, question):
    # Same per-turn serialization as assistant/rag/pilot.py::context_message.
    if not chunks:
        return question
    sections = [f"[F{i}] {c['metadata']['source']}:{c['metadata']['line']}\n{c['text']}"
                for i, c in enumerate(chunks, 1)]
    return "Fragmentos de referencia del corpus:\n\n" + "\n\n".join(sections) + "\n\nPregunta: " + question


def dialogue(llama, protocol, case, mode, turns, limit, destination):
    settings = {k: protocol["generation"][k] for k in ("temperature", "top_p", "top_k", "min_p", "repeat_penalty")}
    settings["max_tokens"] = limit
    messages = [{"role": "system", "content": protocol["system"]}]
    for number, (question, chunks) in enumerate(turns, 1):
        messages.append({"role": "user", "content": context_message(chunks, question)})
        refs = [dict(id=c["id"], **c["metadata"]) for c in chunks]
        print(f"\n{case} · {mode} · {number}  {question}", flush=True)
        for i, ref in enumerate(refs, 1):
            print(f"[F{i}] {Path(ref['source']).name}:{ref['line']}", flush=True)
        row = {"server": llama.info, "settings": settings, "corpus": protocol["corpus_revision"],
               "inputs": protocol.get("inputs", INPUTS), "case": case, "mode": mode, "turn": number, "question": question,
               "references": refs, "messages": messages, "started_utc": datetime.now(timezone.utc).isoformat()}
        updated = 0

        def display(text):
            nonlocal updated
            now = time.monotonic()
            if now - updated >= 1:
                visor.publish(row | {"live": True, "answer": text})
                updated = now

        display("")
        try:
            result = llama.answer(messages, settings, display)
        except BaseException:
            visor.publish()
            raise
        with (destination / f"{case}-{mode}-{number}.json").open("x", encoding="utf-8") as file:
            json.dump(row | result, file, ensure_ascii=False, indent=2)
        visor.publish()
        if not result["complete"]:
            raise ValueError("Turno incompleto o entrada no verificada. Se ha guardado el diagnóstico")
        print(result["answer"], flush=True)
        messages.append({"role": "assistant", "content": result["answer"]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=9931)
    parser.add_argument("--max-tokens", type=int)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("status")
    battery = commands.add_parser("battery", help="Medir la comprensión de consultas de campo")
    battery.add_argument("--resume", metavar="RUN")
    commands.add_parser("check-practice", help="Verificar las conversaciones del tema 1 sin entrenar")
    commands.add_parser("replay", help="Comparar dos áreas del archivo histórico local").add_argument("question")
    ask = commands.add_parser("ask")
    ask.add_argument("question")
    ask.add_argument("--bare", action="store_true", help="Sin fragmentos del curso")
    exam = commands.add_parser("evaluate")
    exam.add_argument("case", help="Identificador del caso")
    exam.add_argument("--mode", choices=["bare", "direct", "automatic"], default="direct")
    args = parser.parse_args()
    if args.action == "battery":
        if args.max_tokens is not None:
            parser.error("La batería utiliza parámetros fijos")
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from assistant.evaluation.qwen4_battery import run
        run(Llama, LOCAL, args.port, args.resume)
        return
    protocol = frozen("protocol.json")
    chunks = frozen("chunks.json")
    cases = {case["id"]: case["questions"] for case in protocol["cases"]}
    limit = args.max_tokens if args.max_tokens is not None else protocol["generation"]["max_tokens"]
    if not 1 <= limit <= protocol["generation"]["max_tokens"]:
        parser.error("Límite fuera de rango")
    if args.action == "replay":
        if __package__:
            from .replay import historical
        else:
            from replay import historical
        system, evidence = historical(args.question)
        case, mode, turns = "replay", "archive", [(args.question, [])]
        protocol = dict(protocol, system=system, inputs=evidence, corpus_revision=None)
        print("Solo archivo histórico ·", evidence["comparison"], flush=True)
    elif args.action == "evaluate":
        if args.case not in cases:
            parser.error("Casos disponibles " + ", ".join(cases))
        case, mode = args.case, args.mode
        retrieval = frozen("retrieval.json")[case]
        turns = [(q, [] if mode == "bare" else retrieval[i][mode]["chunks"]) for i, q in enumerate(cases[case])]
    elif args.action == "ask":
        if not args.question.strip():
            parser.error("La pregunta está vacía")
        case, mode = "ask", "bare" if args.bare else "lexical"
        turns = [(args.question, [] if args.bare else search(chunks, args.question))]

    llama = Llama(args.port)
    try:
        if args.action == "check-practice":
            if __package__:
                from .check_practice import check
            else:
                from check_practice import check
            check(llama, Path(__file__).resolve().parents[2])
            return
        if args.action == "status":
            frozen("retrieval.json")
            print(json.dumps(llama.info | {"course": protocol["corpus_revision"], "chunks": len(chunks),
                                          "cases": list(cases)}, ensure_ascii=False, indent=2))
            return
        RESULTS.mkdir(exist_ok=True, mode=0o700)
        destination = Path(tempfile.mkdtemp(prefix=case + "-", dir=RESULTS))
        print(destination, flush=True)
        dialogue(llama, protocol, case, mode, turns, limit, destination)
    finally:
        llama.connection.close()


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, http.client.HTTPException) as exc:
        sys.exit(f"Rainmapper · llama.cpp · {exc}")
