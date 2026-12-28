"""Optional offline check of literal names against two local snapshots. No map queries."""

import argparse
from collections import defaultdict
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3

from .qwen4_battery import norm, write
from .qwen4_report import ROOT, audit, render


REPO = Path(__file__).resolve().parents[2]
TOWNS = REPO / "docker-media/rainmapper/geography/mushroom-map-GIS/ign-municipios/prepared/municipalities-2026-08-10.gpkg"
SPECIES = REPO / "docker-data/mushroom-data/mushroom_profiles.json"


def indexes(towns, profiles):
    municipalities, names = defaultdict(set), defaultdict(set)
    for code, name in towns:
        if name:
            municipalities[norm(name)].add(code)
    for p in profiles:
        for name in [p["scientific_name"], *p["common_names"]]:
            if name:
                names[norm(name)].add(p["species_id"])
    return municipalities, names


def check(rows, places, species):
    def match(key, index, plural):
        hits = {}
        for r in rows:
            if not r["schema"] or r["actual"]["intencion"] != "buscar":
                continue
            values = r["actual"][key]
            for token in values if isinstance(values, list) else [values]:
                if not token:
                    continue
                name = norm(token)
                if name not in hits:
                    direct = index.get(name, set())
                    suggestions = set()
                    # Diagnostic only. Do not select any of these ids automatically.
                    if plural and not direct:
                        for suffix in ("s", "es", "ns"):
                            if name.endswith(suffix):
                                suggestions.update(index.get(name[:-len(suffix)], set()))
                    hits[name] = dict(text=token, direct=sorted(direct), candidates=sorted(suggestions), ids=[])
                hits[name]["ids"].append(r["id"])
        return dict(names=list(hits.values()), unique=len(hits),
                    one=sum(len(h["direct"]) == 1 for h in hits.values()),
                    possible_plural=sum(len(h["candidates"]) == 1 for h in hits.values()))

    return dict(origen=match("origen", places, False), zonas=match("zonas", places, False),
                especies=match("especies", species, True))


def inspect(dest, towns=TOWNS, species=SPECIES):
    _, rows, _, done = audit(dest)
    if not done:
        raise ValueError("Termina primero la prueba")
    profiles = json.loads(species.read_text(encoding="utf-8"))["species_profiles"]
    with closing(sqlite3.connect(towns.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        places, names = indexes(db.execute("SELECT national_code, name FROM municipalities"), profiles)
    findings = check(rows, places, names)
    data = dict(sources=[towns.name, species.name], n_places=sum(map(len, places.values())),
                n_profiles=len(profiles), **findings)
    write(dest / "catalogos.json", data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    args = parser.parse_args()
    if not re.fullmatch("run-[a-z0-9_]+", args.run):
        parser.error("Identificador de prueba inválido")
    dest = ROOT / args.run
    data = inspect(dest)
    render(dest)
    print(dest / "catalogos.json")
