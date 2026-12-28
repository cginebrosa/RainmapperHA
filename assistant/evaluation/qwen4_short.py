"""Independent one-word replies to simulated clarification questions."""

import argparse
from pathlib import Path
import re
import tempfile
import time

from assistant.rag.llama_cpp import Llama
from .qwen4_battery import PROMPT, SETTINGS, gold, write
from .qwen4_report import ROOT, content, audit, render


def probes():
    variants = [
        ("¿Dónde busco camagrocs mañana?", "¿Desde dónde sales?", "¿En qué zona quieres buscar?", "Manresa", "camagrocs"),
        ("On busquem rovellons demà?", "D'on sortiu?", "A quina zona voleu buscar?", "Manresa", "rovellons"),
        ("¿Dónde busco ceps mañana?", "¿Desde dónde salimos?", "¿En qué zona quieres buscar?", "Vic", "ceps"),
    ]
    rows = []
    for q, orig, dest, city, species in variants:
        for question, answer in ((orig, gold(city, species=species, day="mañana")),
                                 (dest, gold(None, city, species, "mañana"))):
            rows.append(dict(history=[q, question, city], expected=answer))
    # With no previous question there is no single correct role.
    rows.append(dict(history=["Manresa"], expected=None))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    args = parser.parse_args()
    if not re.fullmatch("run-[a-z0-9_]+", args.run):
        parser.error("Identificador de prueba inválido")
    main_run = ROOT / args.run
    previous, _, _, done = audit(main_run)
    if not done or (main_run / "breves.json").exists():
        parser.error("Se requiere una batería terminada sin suplemento")
    client = Llama(9931)
    try:
        if previous["model"] != client.info or previous["prompt"] != PROMPT or previous["settings"] != SETTINGS:
            raise ValueError("El modelo o los parámetros han cambiado")
        ROOT.mkdir(exist_ok=True, parents=True, mode=0o700)
        dest = Path(tempfile.mkdtemp(prefix="breves-", dir=ROOT))
        plan = dict(cases=probes(), model=client.info, system=PROMPT, settings=SETTINGS)
        write(dest / "plan.json", plan)
        print(dest, flush=True)
        rows = []
        for i, t in enumerate(plan["cases"], 1):
            messages = [{"role": "system", "content": PROMPT}]
            messages += [dict(role="assistant" if j % 2 else "user", content=part)
                         for j, part in enumerate(t["history"])]
            if client.request("/lora-adapters"):
                raise ValueError("Adaptador inesperado")
            start = time.monotonic()
            result = client.answer(messages, SETTINGS, lambda _: None)
            analysis = content(result, t["expected"])[0] if t["expected"] else None
            write(dest / f"{i}.json", dict(messages=messages, result=result, analysis=analysis,
                                           seconds=round(time.monotonic() - start, 3)))
            rows.append(dict(history=t["history"], answer=result["answer"], complete=result["complete"],
                             ok=analysis["ok"] if analysis else None))
            print(i, result["answer"], flush=True)
        write(main_run / "breves.json", dict(rows=rows, correct=sum(r["ok"] is True for r in rows),
                                            source=dest.name))
        render(main_run)
    finally:
        client.connection.close()


if __name__ == "__main__":
    main()
