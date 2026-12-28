"""Verify Tema 1 examples with the active Qwen tokenizer, without fitting any weights."""

import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


REVISION = "c20d3c6dab09f8a4db1584af8de763dca92bad21"
LESSON = "assistant/corpus/rainmapper/practicas/tema-01-v4"


def measurements(llama, messages):
    if not messages or len(messages) % 2:
        raise ValueError("Conversación incompleta")
    for i, message in enumerate(messages):
        if (message["role"] != ("user", "assistant")[i % 2] or not message["content"].strip()
                or "<|" in message["content"]):
            raise ValueError("Mensaje inesperado")
    prefix = llama.template(messages[:-1])
    # A trailing user message makes the server close the previous assistant turn.
    # Discard the probe before tokenization and never export it as training data.
    full = llama.template(messages + [{"role": "user", "content": "[siguiente turno]"}])
    end = prefix + messages[-1]["content"] + "<|im_end|>"
    if not full.startswith(end + "\n<|im_start|>user\n"):
        raise ValueError("La plantilla difiere entre generación y respuesta de ejemplo")
    before = llama.tokenize(prefix)
    tokens = llama.tokenize(end)
    if tokens[:len(before)] != before or len(tokens) <= len(before) or len(tokens) > llama.info["context"]:
        raise ValueError("Límite de respuesta o tamaño de secuencia incompatible")
    return {"tokens": len(tokens), "last_answer_with_end": len(tokens) - len(before)}


def check(llama, root):
    report = {"revision": REVISION, "lesson": LESSON, "server": llama.info, "splits": {}}
    sources = {}
    seen = set()
    for split in ("train", "valid"):
        raw = subprocess.check_output(["git", "show", f"{REVISION}:{LESSON}/{split}.jsonl"], cwd=root)
        rows = [json.loads(line) for line in raw.splitlines()]
        prompts = {json.dumps(row["messages"][:-1], sort_keys=True) for row in rows}
        if not rows or seen & prompts:
            raise ValueError("Conjunto vacío o conversaciones compartidas entre particiones")
        seen.update(prompts)
        stats = {}
        for row in rows:
            if row["id"] in stats:
                raise ValueError("Identificador de ejemplo repetido")
            try:
                stats[row["id"]] = measurements(llama, row["messages"])
            except ValueError as exc:
                raise ValueError(f"{split} · {row['id']} · {exc}") from exc
        summary = {"count": len(rows), "sha256": hashlib.sha256(raw).hexdigest(),
                   "max_tokens": max(item["tokens"] for item in stats.values())}
        print(split, summary, flush=True)
        report["splits"][split] = dict(summary, measurements=stats)
        sources[split] = rows

    dest = Path(tempfile.mkdtemp(prefix="qwen4-tema01-", dir=root / "assistant/runtime/local"))
    for split, rows in sources.items():
        with (dest / f"{split}.jsonl").open("x", encoding="utf-8") as file:
            for row in rows:
                print(json.dumps({"messages": row["messages"]}, ensure_ascii=False), file=file)
    (dest / "check.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(dest)
