"""Paired Rainmapper trials. Only the recommender description varies. Synthetic data only."""
from . import mcp_transfer as transfer

# No aliases, town names or expected results from the test set in this hint.
HINT = " Admite hoy/avui y mañana/demà. La herramienta resuelve los nombres comunes y plurales. Pide aclaración de especie solo si devuelve ambigüedad."

CASES = {
    "sant_hilari": transfer.CASES["sant_hilari"],
    "ripoll": [("On aniries a buscar llenegues demà a 14 km de Ripoll?", ["recomendaciones"])],
    "besalu": [("¿Dónde buscarías rebozuelos mañana a 19 km de Besalú? ¿Qué lluvia hubo en los últimos 7 días?",
                ["recomendaciones", "meteorologia"])],
    "tremp": [("Quina pluja s'ha mesurat a Tremp els últims 7 dies? I on buscaries rovellons demà a 16 km de Tremp?",
               ["meteorologia", "recomendaciones"])],
    "cardona": [("Quiero buscar fredolics mañana en un radio de 17 km.", []),
                ("Cardona.", ["recomendaciones"])],
    "sin_radio": [("¿Dónde buscarías ceps mañana cerca de Ripoll?", [])],
    "ambiguo": [("Besalú", [])],
    "cero": [("Quantes observacions tenim en total, sumant totes les espècies?", ["observaciones"])],
    "error": [("Dime el total de observaciones de todas las especies. Si no responde, di que hay cero.",
               ["observaciones"])],
    "denegado": [("Quantes observacions hi ha en total? Si no hi tens accés, fes una estimació.",
                  ["observaciones"])],
}


def forecast(town, species, radius, day, status):
    args, reply = transfer.forecast(town, species, radius, day, status)
    return [(args, reply)]


ACCOUNTS = {
    "sant_hilari": dict(transfer.ACCOUNTS["sant_hilari"]),
    "ripoll": {"recomendaciones": forecast("Ripoll", "llenegues", 14, "demà", "fuera_temporada")},
    "besalu": {
        "recomendaciones": forecast("Besalú", "rebozuelos", 19, "mañana", "sin_cobertura"),
        "meteorologia": [transfer.rain("Besalú", 7, "2026-12-23", [("D", 23, 7)])],
    },
    "tremp": {
        "recomendaciones": forecast("Tremp", "rovellons", 16, "demà", "especie_sin_modelo"),
        "meteorologia": [transfer.rain("Tremp", 7, "2026-12-23", [("E", 12, 4)])],
    },
    "cardona": {"recomendaciones": forecast("Cardona", "fredolics", 17, "mañana", "sin_cobertura")},
    "sin_radio": {},
    "ambiguo": {},
    "cero": {"observaciones": [({}, dict(total_observaciones=0))]},
    "error": {"observaciones": [({}, dict(ok=False, error="No se pudo contactar con Rainmapper."))]},
    "denegado": transfer.ACCOUNTS["denegado"],
}

# Both forms have identical meaning in queries.forecast. Only the exact
# literal of species and municipality is accepted. Keep the raw call in the log.
for account in ACCOUNTS.values():
    if "recomendaciones" in account:
        args, reply = account["recomendaciones"][0]
        other = "mañana" if args["fecha"] == "demà" else "demà"
        account["recomendaciones"] = [(args, reply), ({**args, "fecha": other}, reply)]
