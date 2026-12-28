"""Fit a restricted rank-4 GGUF output adapter for the first turn only."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from assistant.rag.llama_cpp import Llama, LOCAL


DATA = Path(__file__).with_name("intents.json")
WORK = LOCAL / "qwen4-intent"
LABELS = "ABCD"
PROMPT = ("Rainmapper. Clasifica una pregunta sin historial ni GPS. "
          "A: pedir ubicación para recomendar setales. B: consultar pronóstico con lugar. "
          "C: explicar conceptos del proyecto. D: otro. Solo una letra.")
N_DIM = 2048


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def examples(split):
    if set(split) != set(LABELS) or not all(split.values()):
        raise ValueError("Missing classes")
    return [(question, i) for i, key in enumerate(LABELS) for question in split[key]]


def tokenize(llama, question):
    if not question.strip() or "<|" in question or len(question) > 400:
        raise ValueError("Invalid input")
    messages = [{"role": "system", "content": PROMPT}, {"role": "user", "content": question}]
    tokens = llama.tokenize(llama.template(messages))
    if not 0 < len(tokens) <= 192:
        raise ValueError("Input outside the experiment's token budget")
    return tokens


def fit(features, scores, targets):
    # Ridge regression of the four residual logits, with a fixed one-hot B.
    # Scale relative to the training set only. No test inputs in the solve.
    x = np.asarray(features, dtype=np.float64)
    desired = (np.eye(4)[targets] - 0.25) * 12.0
    residual = desired - (scores - scores.mean(axis=1, keepdims=True))
    kernel = x @ x.T
    regularizer = np.trace(kernel) / len(x) * 0.003
    weights = np.linalg.solve(kernel + regularizer * np.eye(len(x)), residual).T @ x
    if not np.all(np.isfinite(weights)):
        raise ValueError("Non-finite adapter")
    return weights.astype(np.float32)


class Probe:
    def __init__(self, path, model):
        self.proc = subprocess.Popen([WORK / "probe", model, path], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, text=True)
        if self.proc.stdout.readline().strip() != "ready":
            raise RuntimeError("Unable to load model")

    def command(self, data):
        print(data, file=self.proc.stdin, flush=True)
        return self.proc.stdout.readline().strip()

    def attach(self, weights=None):
        instruction = "-2" if weights is None else "-1 " + " ".join(map(str, weights.flatten()))
        if self.command(instruction) != "attached":
            raise RuntimeError("Adapter activation failed")

    def measure(self, tokens):
        row = np.fromstring(self.command(" ".join(map(str, [len(tokens), *tokens]))), sep=" ")
        if row.shape != (4 + N_DIM,) or not np.isfinite(row).all():
            raise ValueError("Missing scores or invalid feature vector")
        return row[:4], row[4:]

    def close(self):
        self.proc.stdin.close()
        self.proc.stdout.close()
        if self.proc.wait(timeout=45) != 0:
            raise RuntimeError("libllama exited with error")


def save(path, data):
    with path.open("x", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2, allow_nan=False)


def train(info, splits, tokens):
    start = time.monotonic()
    run = Path(tempfile.mkdtemp(prefix="pilot-", dir=WORK))
    path = run / "intent.gguf"
    print(run, flush=True)
    records = {"server": info, "prompt": PROMPT, "dataset": sha(DATA), "binary": sha(WORK / "probe"),
               "algorithm": sha(Path(__file__)), "token_ids": tokens, "rank": 4,
               "scope": "experimental output.weight, forced choice ABCD, no tool execution"}
    save(run / "inputs.json", records)
    probe = Probe(path, info["model"])
    try:
        train_rows = []
        for i, token_ids in enumerate(tokens["train"], 1):
            train_rows.append(probe.measure(token_ids))
            if i % 4 == 0:
                print("train", i, round(time.monotonic() - start, 1), flush=True)
        scores, features = map(np.array, zip(*train_rows))
        targets = np.array([label for _, label in splits["train"]])
        weights = fit(features, scores, targets)
        np.savez(run / "training.npz", scores=scores, features=features, targets=targets, weights=weights)
        expected = scores + features @ weights.T
        print("training fit", int(sum(expected.argmax(1) == targets)), "/", len(targets), flush=True)
        probe.attach(weights)
        # Verify the exported GGUF against the computed shift on two training prompts.
        for index in (0, len(train_rows) - 1):
            actual, _ = probe.measure(tokens["train"][index])
            if not np.allclose(actual, expected[index], atol=0.05, rtol=0.003):
                raise ValueError(f"GGUF activation mismatch: {actual} vs {expected[index]}")
        print("GGUF verified", sha(path), flush=True)
    finally:
        probe.close()

    # New process and untouched examples. Reload the serialized GGUF from disk.
    probe = Probe(path, info["model"])
    try:
        baseline = [probe.measure(ids)[0] for ids in tokens["test"]]
        print("baseline complete", len(baseline), flush=True)
        probe.attach()
        results = []
        for (question, label), ids, before in zip(splits["test"], tokens["test"], baseline):
            after, state = probe.measure(ids)
            if not np.allclose(after, before + weights @ state, atol=0.05, rtol=0.003):
                raise ValueError("Reload mismatch")
            row = {"question": question, "expected": LABELS[label], "base": LABELS[before.argmax()],
                   "adapter": LABELS[after.argmax()], "base_scores": before.tolist(),
                   "adapter_scores": after.tolist()}
            results.append(row)
            print(row["base"], row["adapter"], row["expected"], question, flush=True)
        counts = {key: sum(r[key] == r["expected"] for r in results) for key in ("base", "adapter")}
        save(run / "results.json", {"sha256": sha(path), "tests": results, "correct": counts,
                                    "wall_seconds": time.monotonic() - start})
        print(counts, len(results))
    finally:
        probe.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=9931)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--train", action="store_true")
    group.add_argument("--ask", help="Classify one request without executing any action")
    parser.add_argument("--run", type=Path)
    args = parser.parse_args()
    if bool(args.run) != (args.ask is not None):
        parser.error("--ask requires --run, --train always uses a new directory")
    llama = Llama(args.port)
    try:
        if args.train:
            splits = {key: examples(value) for key, value in json.loads(DATA.read_text()).items()}
            counts = Counter(q.strip().casefold() for rows in splits.values() for q, _ in rows)
            if max(counts.values()) != 1:
                raise ValueError("Duplicate prompt")
            tokens = {key: [tokenize(llama, q) for q, _ in rows] for key, rows in splits.items()}
        else:
            ids = tokenize(llama, args.ask)
    finally:
        llama.connection.close()
    if args.train:
        train(llama.info, splits, tokens)
        return
    path = args.run / "intent.gguf"
    saved = json.loads((args.run / "inputs.json").read_text())
    report = json.loads((args.run / "results.json").read_text())
    if (saved["server"] != llama.info or saved["prompt"] != PROMPT or report["sha256"] != sha(path)):
        raise ValueError("Changed model, template or adapter")
    probe = Probe(path, llama.info["model"])
    try:
        probe.attach()
        print(LABELS[probe.measure(ids)[0].argmax()])
    finally:
        probe.close()


if __name__ == "__main__":
    main()
