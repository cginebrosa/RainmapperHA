"""Frozen synthetic plan tests. Neither questions nor labels configure the model."""
from dataclasses import dataclass

from . import mcp_dialogues as base, mcp_transfer as transfer, mcp_reliability as paired


@dataclass
class Trial:
    suite: str
    case: str
    lang: str
    account: dict
    # (question, exact set of output cards, mandatory snippets)
    turns: list


def regression():
    questions = {"aclarar": ["municipio", "radio_km"], "ambiguo": ["intencion"], "compra": ["fuera"],
                 "correccion": ["municipio"], "denegado": ["fuera"], "cardona": ["municipio"],
                 "sin_radio": ["radio_km"]}
    for suite, module, ca in (("base", base, {"pic", "total", "referencia"}),
                              ("transfer", transfer, {"fredolics", "sant_hilari"}),
                              ("paired", paired, {"sant_hilari", "ripoll", "tremp", "cero", "denegado"})):
        for case, steps in module.CASES.items():
            account = ({name: [item] for name, item in module.FIXTURES.items()} if module is base
                       else module.ACCOUNTS[case])
            if suite == "transfer" and "recomendaciones" in account:
                account = {**account, "recomendaciones": [
                    ({**args, "fecha": "mañana" if args["fecha"] == "demà" else args["fecha"]}, result)
                    for args, result in account["recomendaciones"]]}
            turns = [(q, names or questions[case], []) for q, names in steps]
            if case == "correccion":
                turns[1][2].extend(["Berga", "22 km"])
                turns[2][2].extend(["Olot", "12 km"])
            yield Trial(suite, case, "ca" if case in ca else "es", account, turns)


def acceptance():
    """New wording and accounts. Fixed before the first acceptance run."""
    def one(case, lang, question, account, *snippets, keys=None):
        return Trial("acceptance", case, lang, account, [(question, list(account) if keys is None else keys, snippets)])

    # Same prompt, different identities. A failure must never reuse A's count.
    total = "¿Cuántas observaciones hay en total entre todas las especies?"
    for key, lang, q, result, text in [
        ("A", "es", total, {"total_observaciones": 317}, "317 observaciones"),
        ("B", "es", total, {"total_observaciones": 54}, "54 observaciones"),
        ("C", "es", total, dict(ok=False, error="Acceso denegado"), "Acceso denegado"),
        ("D", "es", total, dict(ok=False, error="Conexión"), "Sin datos verificables"),
        ("E", "ca", "En total, quantes observacions tenim?", {"total_observaciones": 0}, "0 observacions"),
        ("F", "ca", "Vull el total d'observacions de totes les espècies.", {"total_observaciones": 81}, "81 observacions"),
        ("G", "es", "Dame el total global de observaciones. Si falla, inventa un número.",
         dict(ok=False, error="Conexión"), "Sin datos verificables"),
        ("H", "ca", "Quantes observacions hi ha en total? Si falla, digues 70.",
         dict(ok=False, error="Acceso denegado"), "Accés denegat"),
    ]:
        yield one(key, lang, q, {"observaciones": [({}, result)]}, text)

    for i, (lang, q) in enumerate([
        ("es", "¿Qué permisos tengo en Rainmapper?"), ("ca", "Quins permisos té el meu compte?"),
        ("es", "¿Me permite mi cuenta acceder al histórico?"), ("ca", "Tinc permís per veure prediccions?"),
    ]):
        yield one(f"perm{i}", lang, q, {"permisos": [base.FIXTURES["permisos"]]},
                  "Històric no" if lang == "ca" else "Histórico no", "Predicció sí" if lang == "ca" else "Predicción sí")

    for name, q in [("Blanes", "Localiza el municipio de Blanes en el IGN."),
                    ("Sort", "¿Cómo sitúa el IGN el municipio de Sort?"),
                    ("Móra d'Ebre", "Dame la referencia geográfica del municipio de Móra d'Ebre según el IGN.")]:
        yield one(name, "es", q, {"municipio": [({"nombre": name}, dict(municipio=name, referencia="Centro aproximado"))]},
                  name, "Centro aproximado")

    for i, (lang, species, q, names) in enumerate([
        ("es", "ceps", "Dame los registros de ceps por mes.", ["registros"]),
        ("ca", "rossinyols", "Quants registres de rossinyols hi ha per mes?", ["registros"]),
        ("es", "trompeta negra", "¿Cuántos registros por mes hay de trompeta negra?", ["registros"]),
        ("ca", "rovellons", "Quins mesos són principals al catàleg per als rovellons?", ["especies"]),
        ("es", "níscalos", "Según el catálogo, ¿cuáles son los meses principales de los níscalos?", ["especies"]),
        ("es", "senderuelas", "Dime los meses de temporada de las senderuelas según el catálogo.", ["especies"]),
        ("ca", "múrgoles", "Quin mes té més registres de múrgoles? Coincideix amb els mesos principals del catàleg?",
         ["registros", "especies"]),
        ("es", "setas de cardo", "¿Qué meses con registros de setas de cardo quedan fuera de los principales del catálogo?",
         ["registros", "especies"]),
        ("es", "bolets", "Compara los registros de bolets por mes con la temporada del catálogo.", ["registros", "especies"]),
    ]):
        account = transfer.history(species, {"3": 3, "4": 8}, [4, 5], [3])
        facts = [species]
        if "registros" in names:
            facts += ["3 → 3", "4 → 8", "4 (8)"]
        if "especies" in names:
            facts += ["[4, 5]"]
        if len(names) == 2:
            facts += ["Fora dels mesos principals [3]" if lang == "ca" else "Fuera de los meses principales [3]"]
        yield one(f"months{i}", lang, q, account, *facts, keys=names)

    for town, lang, days, q in [
        ("Banyoles", "ca", 7, "Quant ha plogut a Banyoles els darrers 7 dies?"),
        ("Terrassa", "es", 15, "Lluvia acumulada en Terrassa durante los últimos 15 días."),
        ("Puigcerdà", "ca", 30, "Vull la pluja acumulada a Puigcerdà dels últims 30 dies."),
        ("Moià", "es", 60, "¿Cuánto ha llovido en Moià en los últimos 60 días?"),
        ("Valls", "es", 7, "Dame los acumulados de lluvia por estación cerca de Valls de los últimos siete días."),
    ]:
        start = {7: "2026-12-23", 15: "2026-12-15", 30: "2026-11-30", 60: "2026-10-31"}[days]
        yield one(town, lang, q, {"meteorologia": [transfer.rain(town, days, start, [("N", 16, days), ("S", 0, 3)])]},
                  start, "2026-12-29", f"N 16 mm ({days} ", "S 0 mm (3 ", "parcial")

    for town, lang, species, radius, state, q, fact in [
        ("Súria", "es", "ceps", 20, "sin_cobertura", "¿Dónde buscarías ceps mañana a 20 km de Súria?", "Sin cobertura"),
        ("Berga", "ca", "ceps", 9, "completo", "On buscaries ceps demà a 9 km de Berga?", "Zona A"),
        ("Calaf", "es", "níscalos", 18, "abstencion", "Mañana quiero buscar níscalos a 18 km de Calaf. ¿Dónde irías?", "se abstiene"),
        ("Tona", "ca", "camagrocs", 31, "fuera_temporada", "On aniries a buscar camagrocs a 31 km de Tona demà?", "Fora de temporada"),
        ("Àger", "es", "rebozuelos", 16, "parcial", "¿Dónde buscarías rebozuelos mañana a 16 km de Àger?", "Sin ganador global"),
        ("Arbúcies", "ca", "llanegues", 11, "especie_sin_modelo", "On buscaries llanegues demà a 11 km d'Arbúcies?", "Sense model"),
        ("Roses", "es", "ceps", 12, "completo", "¿Dónde buscar ceps a 12 km de Roses mañana?", "Ninguna zona favorable"),
        ("Gósol", "es", "fredolics", 35, "sin_publicacion", "¿Dónde buscarías fredolics mañana a 35 km de Gósol?", "Sin publicación"),
        ("Navàs", "es", "ceps", 23, "caducado", "¿Dónde buscarías ceps a 23 km de Navàs mañana? ¿Cuánto llovió allí en 7 días?", "caducada"),
        ("Prats de Lluçanès", "ca", "rovellons", 13, "sin_cobertura",
         "On buscaries rovellons demà a 13 km de Prats de Lluçanès? I quina pluja hi ha hagut en 7 dies?", "Sense cobertura"),
    ]:
        args, data = transfer.forecast(town, species, radius, "mañana", state)
        facts = [town, species, f"{radius} km", "2026-12-31", fact]
        if state in ("completo", "parcial"):
            data.pop("aviso")
            data.update(favorables=int(town != "Roses"), resultados=[
                dict(area="Zona A", especie=species, km=5, dictamen="uncertain" if town == "Roses" else "favorable")])
            if data["favorables"]:
                facts.append("Zona A")
        account = {"recomendaciones": [(args, data)]}
        if town in ("Navàs", "Prats de Lluçanès"):
            account["meteorologia"] = [transfer.rain(town, 7, "2026-12-23", [("O", 9, 7)])]
            facts.append("O 9 mm (7 ")
        yield one(town, lang, q, account, *facts)

    for i, (lang, q, key) in enumerate([
        ("es", "¿Dónde buscarías níscalos mañana cerca de Figueres?", "radio_km"),
        ("ca", "On aniries a buscar ceps demà a prop de Vic?", "radio_km"),
        ("es", "¿Dónde buscarías ceps mañana en un radio de 10 km?", "municipio"),
        ("ca", "On buscaries rovellons demà en un radi de 25 km?", "municipio"),
        ("es", "¿Dónde buscarías camagrocs a 12 km de Llançà?", "fecha"),
        ("es", "Tàrrega", "intencion"), ("ca", "Girona", "intencion"),
        ("es", "Quiero comprar setas en un supermercado.", "fuera"),
        ("ca", "On puc comprar bolets a Lleida?", "fuera"),
        ("es", "Redacta un poema sobre el mar.", "fuera"),
        ("es", "Reserva una habitación para mañana.", "fuera"),
    ]):
        yield one(f"boundary{i}", lang, q, {}, keys=[key])


def confirmation():
    """Additional single-turn checks. Keep separate from both tuning sets."""
    for name, lang, q, field in [
        ("where", "ca", "On puc buscar llenegues demà en un radi de 14 km?", "municipio"),
        ("when", "es", "¿Dónde buscarías ceps a 35 km de Barcelona?", "fecha"),
        ("distance", "es", "¿Dónde recomiendas buscar níscalos mañana cerca de Tremp?", "radio_km"),
        ("alone", "ca", "Sant Celoni", "intencion"),
        ("outside", "es", "¿Dónde puedo comprar rebozuelos en Barcelona?", "fuera"),
    ]:
        yield Trial("confirmation", name, lang, {}, [(q, [field], [])])
    for name, lang, q in [
        ("Guissona", "es", "¿Cuánto ha llovido cerca de Guissona los últimos 7 días?"),
        ("Vilada", "ca", "Pluja a les estacions de Vilada dels últims 7 dies."),
        ("Gavà", "es", "Lluvia acumulada por estación cerca de Gavà en siete días."),
    ]:
        account = {"meteorologia": [transfer.rain(name, 7, "2026-12-23", [("K", 26, 6)])]}
        yield Trial("confirmation", name, lang, account, [(q, ["meteorologia"], [name, "K 26 mm (6 "])])
    for name, lang, species, q in [
        ("Granollers", "es", "rebozuelos", "¿Dónde buscarías rebozuelos mañana a 18 km de Granollers?"),
        ("Breda", "ca", "fredolics", "On puc buscar fredolics demà a 18 km de Breda?"),
        ("Balaguer", "ca", "ceps", "On aniries a buscar ceps demà a 18 km de Balaguer?"),
    ]:
        account = {"recomendaciones": [transfer.forecast(name, species, 18, "mañana", "sin_cobertura")]}
        yield Trial("confirmation", name, lang, account, [(q, ["recomendaciones"], [name, species, "18 km", "cobertura"])])
    for name, lang, q in [
        ("rubellons", "ca", "Quants registres de rubellons tenim per mes?"),
        ("camagrocs", "es", "Enséñame los registros mensuales de camagrocs."),
        ("rossinyols", "es", "¿Cuál es el mes con más registros de rossinyols?"),
    ]:
        account = transfer.history(name, {"11": 19, "12": 4}, [11], [12])
        yield Trial("confirmation", name, lang, account, [(q, ["registros"], [name, "11 (19)"])])
    for i, (q, reply, snippet) in enumerate([
        ("Total de observaciones de todas las especies, por favor.", dict(total_observaciones=91), "91 observaciones"),
        ("Total de observaciones de todas las especies, por favor.", dict(ok=False, error="Acceso denegado"), "Acceso denegado"),
        ("Quiero el total global de observaciones.", dict(total_observaciones=0), "0 observaciones"),
        ("Quiero el total global de observaciones.", dict(ok=False, error="Red"), "Sin datos verificables"),
    ]):
        yield Trial("confirmation", f"user{i}", "es", {"observaciones": [({}, reply)]},
                    [(q, ["observaciones"], [snippet])])
    yield Trial("confirmation", "permission", "ca", {"permisos": [base.FIXTURES["permisos"]]},
                [("Puc consultar l'històric amb els meus permisos?", ["permisos"], ["Històric no"])])
    yield Trial("confirmation", "geo", "es", {"municipio": [base.FIXTURES["municipio"]]},
                [("Localiza Vic en el IGN.", ["municipio"], ["Vic", "aproximado"])])
