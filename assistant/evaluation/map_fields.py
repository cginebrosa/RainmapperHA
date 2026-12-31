"""Score validated search arguments on the first turn, before map resolution."""

import re

from .qwen4_battery import canonical, norm


_DAYS = dict(zip("dilluns dimarts dimecres dijous divendres dissabte diumenge".split(),
                 "lunes martes miércoles jueves viernes sábado domingo".split()))
_DAYS.update({"avui": "hoy", "dema": "mañana", "dema passat": "pasado_mañana",
              "pasado manana": "pasado_mañana", "manana por la manana": "mañana",
              "hoy por la manana": "hoy", "dijous a la tarda": "jueves",
              "finde": "fin_de_semana", "fin de semana": "fin_de_semana",
              "cap de setmana": "fin_de_semana"})
_MONTHS = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()


def day(value):
    if not value:
        return None
    text = re.sub(r"^(este|aquest) ", "", norm(value))
    if match := re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", text):
        d, m, y = match.groups()
        return f"{y}-{m.zfill(2)}-{d.zfill(2)}"
    match = re.fullmatch(r"(\d{1,2}) de (\w+) de (\d{4})", text)
    if match and match[2] in _MONTHS:
        return f"{match[3]}-{_MONTHS.index(match[2]) + 1:02d}-{match[1].zfill(2)}"
    return _DAYS.get(text, text)


def compare(plan, expected):
    """Return mismatches, including extra filters. Never infer missing data from gold."""
    if expected["intencion"] != "buscar":
        raise ValueError("Search expected")
    if plan.get("tool") != "buscar":
        return ["intencion"] + [k for k, v in expected.items() if k != "intencion" and v]
    args = plan["args"]
    species = args.get("especie", "")
    origin = args.get("salida")
    if origin and norm(origin) in {"aqui", "gps", "mi gps", "casa", "mi casa", "prop meu",
                                   "cerca de mi", "mi ubicacion", "meva ubicacio"}:
        origin = None
    actual = dict(origen=origin, zonas=[args["destino"]] if "destino" in args else [],
                  especies=[] if norm(species) in {"", "setas", "bolets"} else [species],
                  fecha=day(args.get("dia")),
                  radio_km=float(args["radio"].removesuffix(" km")) if "radio" in args else None)
    return [k for k, value in actual.items() if canonical(k, value) != canonical(k, expected[k])]


def summarize(searches):
    """Include failed and redirected first requests in each required field's denominator."""
    rows = [(case, compare(plan, case["turns"][0]["expected"])) for case, plan in searches]
    fields = {}
    for key in ("origen", "zonas", "especies", "fecha", "radio_km"):
        requested = [errors for case, errors in rows if case["turns"][0]["expected"][key]]
        fields[key] = dict(correct=sum(key not in errors for errors in requested), total=len(requested))
    languages = {}
    for lang in sorted({case["lang"] for case, _ in rows}):
        subset = [errors for case, errors in rows if case["lang"] == lang]
        languages[lang] = dict(exact=subset.count([]), total=len(subset))
    return dict(exact=sum(not errors for _, errors in rows), total=len(rows), fields=fields,
                by_language=languages, misses={case["id"]: errors for case, errors in rows if errors})
