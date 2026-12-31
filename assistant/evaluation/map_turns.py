"""Exercise the map's native tools, without sending gold labels or storing text."""
from collections import Counter
import json
from statistics import median
import time

from assistant.map.interpret import interpret
from .map_fields import summarize
from .qwen4_cases import cases
from .qwen4_short import probes


def run():
    elapsed, sizes, failures = [], [], []
    counts = Counter()
    by_lang = {}
    first_searches = []
    actions = {"buscar": "buscar", "explicar": "explicar", "otro": "aclarar"}

    def turn(text, lang, phase, species=None, radius=30):
        data = dict(text=text, lang=lang, phase=phase, species=species, radius=radius, day=None,
                    zones=[round(radius*.4, 2), round(radius*.75, 2)] if phase == "results" else [], selected=0)
        start = time.monotonic()
        try:
            plan = interpret(data)
        except (ValueError, KeyError, TypeError, OSError):
            plan = {}
        elapsed.append(time.monotonic() - start)
        sizes.append((len(json.dumps(data, ensure_ascii=False).encode()), len(json.dumps(plan).encode())))
        return plan

    for case in cases():
        phase, species, radius = "start", None, 30
        for i, t in enumerate(case["turns"]):
            lang = case["lang"]
            row = by_lang.setdefault(lang, Counter())
            plan = turn(t["question"], "ca" if lang == "ca" else "es", phase, species, radius)
            expected = actions[t["expected"]["intencion"]]
            # Later turns describe deltas, whereas their labels describe cumulative state.
            if i == 0 and expected == "buscar":
                first_searches.append((case, plan))
            correct = plan.get("tool") == expected
            for tally in (counts, row):
                tally.update(total=1, valid=int(bool(plan)), intent=int(correct))
            if not correct:
                failures.append([case["id"], i + 1, expected, plan.get("tool")])
            # Minimal synthetic context from model output only. No Date/GPS or demo map.
            if plan.get("tool") == "buscar":
                args = plan["args"]
                if args.get("salida") or phase == "results":
                    phase = "results"
                else:
                    phase = "origin"
                if args.get("especie", "").lower() in ("camagrocs", "rovellons", "ceps"):
                    species = args["especie"].lower()
                km = args.get("radio", "").lower().removesuffix("km").strip()
                if km.isdecimal() and 1 <= int(km) <= 100:
                    radius = int(km)
            if counts["total"] % 10 == 0:
                print(counts, flush=True)

    short = []
    for case in probes()[:6]:
        question, prompt, city = case["history"]
        role = "area" if "zona" in prompt else "origin"
        lang = "ca" if question.startswith("On ") else "es"
        species = next(s for s in ("camagrocs", "rovellons", "ceps") if s in question)
        plan = turn(city, lang, role, species)
        key = "destino" if role == "area" else "salida"
        short.append(plan == {"tool": "buscar", "args": {key: city}})
    print(json.dumps(dict(main=counts, by_language=by_lang, misses=failures, short=short,
                          median_s=round(median(elapsed), 2), max_s=round(max(elapsed), 2),
                          max_bytes=list(map(max, zip(*sizes))),
                          first_searches=summarize(first_searches)), indent=2))


if __name__ == "__main__":
    run()
