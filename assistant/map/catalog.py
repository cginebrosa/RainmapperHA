"""Public reference data on the Mac. No downloaded lookups or private HA snapshots."""
import json
from pathlib import Path

from rainmapper_core.mushroom_read_places import Clarify, key

REFERENCE = Path(__file__).resolve().parents[2] / "mushroom-data"
ALIASES = {
    "cantharellus_lutescens": ("camagroc", "camagrocs", "angula de monte", "craterellus lutescens"),
    "cantharellus_cibarius_sl": ("cantharellus cibarius", "rossinyols", "rebozuelos"),
    "lactarius_deliciosus": ("rovelló", "rovellons", "níscalos"),
    "boletus_edulis": ("cep", "ceps"),
    "hygrophorus_latitabundus": ("llanegues", "llenegues"),
    "tricholoma_terreum": ("fredolics",),
}


def reference(name):
    with (REFERENCE / name).open("rb") as stream:
        raw = stream.read(512 * 1024 + 1)
        if len(raw) > 512 * 1024:
            raise ValueError
        return json.loads(raw)


def resolve_species(name):
    target = key(name)
    matches = []
    for row in reference("mushroom_profiles.json")["species_profiles"]:
        sid = row["species_id"]
        names = [sid, row["scientific_name"], *row["common_names"], *ALIASES.get(sid, ())]
        if target in map(key, names):
            matches.append(row)
    if len(matches) != 1:
        raise Clarify("Especie desconocida o ambigua. Consulta el catálogo y pide el nombre concreto.")
    return matches[0]


def profile(name):
    result = {"fuente": "Perfiles de referencia del repositorio Rainmapper (Mac)",
              "alcance": "Orientación ecológica, sin datos de comestibilidad ni predicciones."}
    if not name:
        rows = reference("mushroom_profiles.json")["species_profiles"]
        if len(rows) > 128:
            raise ValueError
        result["especies"] = [s["scientific_name"] for s in rows]
        return result
    row = resolve_species(name)
    ecology = row["ecology"]
    catalogs = reference("mushroom_reference_catalogs.json")["catalogs"]

    def labels(field, table):
        wanted = {r["id"] for r in ecology[field] if r.get("relationship") == "primary"}
        return [(r.get("scientific_name") or r.get("label", {}).get("es")
                 or r["common_names"]["es"][0]) for r in catalogs[table]
                if r["id"] in wanted][:12]

    return {**result, "especie": row["scientific_name"],
            "nombres": list(dict.fromkeys([*row["common_names"], *ALIASES.get(row["species_id"], ())])),
            "meses_principales": row["phenology"]["main_months"],
            "meses_secundarios": row["phenology"]["secondary_months"],
            "hospedadores_principales": labels("host_affinities", "host_taxa"),
            "bosques_principales": labels("forest_type_affinities", "forest_types")}
