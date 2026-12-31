"""Loopback benchmark. Two independent synthetic clients, never dispatch an MCP action."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
import http.client
import json
from pathlib import Path
import tempfile
import time

from .mcp_plan import connect, contract, definitions, decide, request, score, REVIEW
from .mcp_cases import acceptance


def main():
    monitor, model = connect()
    slots = request(monitor, "/slots")
    if len(slots) not in (1, 2) or any(s["is_processing"] for s in slots):
        raise ValueError("Check existing server activity")
    tools = asyncio.run(definitions())
    functions = {t["function"]["name"]: t["function"] for t in tools}
    config = contract(tools)
    trials = {t.case: t for t in acceptance()}
    Path("local/evidence").mkdir(exist_ok=True, parents=True)
    path = Path(tempfile.mkdtemp(dir="local/evidence", prefix="mcp-slots-"))
    print(path, flush=True)
    (path/"setup.json").write_text(json.dumps(dict(model=model, contract=config, review=REVIEW,
        contexts=[s["n_ctx"] for s in slots], build=request(monitor, "/props").get("build_info"))))

    def run(key, start):
        trial = trials[key]
        messages = [dict(role="user", content=trial.turns[0][0])]
        # Fresh connection per request so a previously idle client cannot reuse a closed socket.
        client = http.client.HTTPConnection("127.0.0.1", 9931, timeout=100)
        try:
            row = decide(client, model, config, messages)
        finally:
            client.close()
        row.update(score(row, trial, 1, config, functions))
        return dict(case=key, total=round(time.monotonic()-start, 3), **row)

    batches = [("E", "perm0"), ("months1",), ("Berga",), ("Banyoles",), ("A",),
               ("A", "B"), ("months0", "months4"), ("Tona", "Calaf"), ("Terrassa", "Banyoles"),
               ("C", "A"), ("Navàs", "Berga"), ("months6", "months7"), ("Roses", "Súria")]
    try:
        with ThreadPoolExecutor(max_workers=2) as pool, (path/"turns.jsonl").open("x") as out:
            for index, batch in enumerate(batches):
                if any(s["is_processing"] for s in request(monitor, "/slots")):
                    raise ValueError("Server busy")
                start = time.monotonic()
                tasks = [pool.submit(run, key, start) for key in batch]
                peak = 0
                while not all(t.done() for t in tasks):
                    peak = max(peak, sum(s["is_processing"] for s in request(monitor, "/slots")))
                    time.sleep(.1)
                rows = [t.result() for t in tasks]
                elapsed = max(row["total"] for row in rows)
                rec = dict(warmup=index == 0, seconds=elapsed, peak=peak, rows=rows)
                out.write(json.dumps(rec, ensure_ascii=False)+"\n")
                out.flush()
                print(batch, elapsed, peak, [r["match"] for r in rows], flush=True)
    finally:
        monitor.close()


if __name__ == "__main__":
    main()
