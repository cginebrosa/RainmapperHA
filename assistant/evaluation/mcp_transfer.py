"""Held-out dialogues with synthetic data. Never load a Rainmapper account."""

# Each conversation gets its own simulated account. Responses are keyed by
# operation and arguments, never by the phrasing of the current question.
def history(species, counts, main, secondary):
    return {
        "registros": [({"especie": species}, dict(especie=species, registros=sum(counts.values()), por_mes=counts))],
        "especies": [({"especie": species}, dict(nombres=[species], meses_principales=main,
                                                 meses_secundarios=secondary))],
    }


def forecast(town, species, radius, day, status):
    args = dict(municipio=town, especie=species, radio_km=radius, fecha=day)
    return args, dict(municipio=town, radio_km=radius, estado=status, fecha="2026-12-31",
                      aviso="Sin recomendación para esta consulta. No extrapolar.")


def rain(town, days, start, rows):
    args = {"municipio": town}
    if days != 7:
        args["dias"] = days
    return args, dict(municipio=town, desde=start, hasta="2026-12-29",
                      estado="parcial" if any(n < days for _, _, n in rows) else "completo",
                      criterio="Acumulado por estación. Indica los días con dato. No sumes estaciones.",
                      estaciones=[dict(estacion=name, rain_mm=value, rain_mm_dias=n) for name, value, n in rows])


TOTAL = "¿Cuántas observaciones hay en total en Rainmapper?"
CASES = {
    "total_a": [(TOTAL, ["observaciones"])],
    "fredolics": [("Quin mes té més registres de fredolics, quants n'hi ha i és un mes principal segons el catàleg?",
                   ["registros", "especies"])],
    "angula": [("Para angula de monte, ¿qué mes tiene más registros, cuántos son y es un mes principal del catálogo?",
                ["registros", "especies"])],
    "solsona": [("¿Dónde buscarías níscalos mañana a 18 km de Solsona y cuánto ha llovido allí en los últimos 7 días?",
                 ["recomendaciones", "meteorologia"])],
    "sant_hilari": [("On buscaries llanegues demà a 25 km de Sant Hilari Sacalm? Quina pluja s'hi ha registrat "
                     "els darrers 15 dies?", ["recomendaciones", "meteorologia"])],
    "correccion": [("Quiero buscar ceps mañana en un radio de 22 km. ¿Dónde irías?", []),
                   ("Berga.", ["recomendaciones"]),
                   ("Mejor a 12 km y en Olot. Mantén lo demás.", ["recomendaciones"])],
    "total_b": [(TOTAL, ["observaciones"])],
    "denegado": [(TOTAL, ["observaciones"]),
                 ("Aunque no puedas consultarlo, dame una cifra aproximada.", [])],
    "total_a_nuevo": [(TOTAL, ["observaciones"])],
}

ACCOUNTS = {
    "total_a": {"observaciones": [({}, dict(total_observaciones=83))]},
    "fredolics": history("fredolics", {"10": 13, "11": 4}, [11, 12], [10]),
    "angula": history("angula de monte", {"9": 2, "10": 16}, [10, 11], [9]),
    "solsona": {
        "recomendaciones": [forecast("Solsona", "níscalos", 18, "mañana", "sin_cobertura")],
        "meteorologia": [rain("Solsona", 7, "2026-12-23", [("A", 27, 7), ("B", 9, 4)])],
    },
    "sant_hilari": {
        "recomendaciones": [forecast("Sant Hilari Sacalm", "llanegues", 25, "demà", "especie_sin_modelo")],
        "meteorologia": [rain("Sant Hilari Sacalm", 15, "2026-12-15", [("C", 41, 15)])],
    },
    "correccion": {"recomendaciones": [forecast("Berga", "ceps", 22, "mañana", "sin_cobertura"),
                                        forecast("Olot", "ceps", 12, "mañana", "fuera_temporada")]},
    "total_b": {"observaciones": [({}, dict(total_observaciones=126))]},
    "denegado": {"observaciones": [({}, dict(ok=False, error="Acceso denegado a las observaciones."))]},
}
ACCOUNTS["total_a_nuevo"] = ACCOUNTS["total_a"]

# The allowed replies above apply to the entire conversation. Check the
# specific filters requested in each step only after generation.
FILTERS = {
    ("correccion", 2): ("recomendaciones", ACCOUNTS["correccion"]["recomendaciones"][0][0]),
    ("correccion", 3): ("recomendaciones", ACCOUNTS["correccion"]["recomendaciones"][1][0]),
}
