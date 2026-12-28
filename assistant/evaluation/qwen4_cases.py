"""Gold labels for extraction, kept separate from model input."""


def gold(origin=None, zones="", species="", day=None, km=None, action="buscar"):
    return dict(intencion=action, origen=origin, zonas=zones.split("|") if zones else [],
                especies=species.split("|") if species else [], fecha=day, radio_km=km)


def cases():
    result = []

    def add(group, lang, *turns):
        i = len(result) + 1
        result.append(dict(id=f"{i:03}", group=group, lang=lang,
                           turns=[dict(question=q, expected=e) for q, e in turns]))

    def one(group, lang, q, *args, **kwargs):
        add(group, lang, (q, gold(*args, **kwargs)))

    def simple(group, lang, action, q):
        one(group, lang, q, action=action)

    # 16 regression items, in the order of the stored four-class pilot.
    g = "previas"
    one(g, "es", "¿Dónde irías mañana a buscar camagrocs?", species="camagrocs", day="mañana")
    one(g, "es", "Me apetece salir este finde a buscar setas, ¿adónde tiro?", day="fin_de_semana")
    one(g, "es", "Quiero probar suerte a menos de 25 km de aquí. ¿Dónde buscarías rebozuelos?", species="rebozuelos", km=25)
    one(g, "ca", "On puc anar a collir bolets demà?", day="mañana")
    one(g, "es", "¿Dónde irías mañana a buscar camagrocs saliendo de Vic?", "Vic", species="camagrocs", day="mañana")
    one(g, "es", "Partimos de Manresa, ¿dónde vale la pena buscar setas este finde?", "Manresa", day="fin_de_semana")
    one(g, "es", "¿Para el viernes pinta mejor el Berguedà o el Ripollès para los ceps?", None, "Berguedà|Ripollès", "ceps", "viernes")
    one(g, "ca", "On recomanes anar a collir bolets demà sortint de Girona?", "Girona", day="mañana")
    simple(g, "es", "explicar", "¿Qué mide el Índice de Favorabilidad de Fructificación?")
    simple(g, "es", "explicar", "Un SMI de 70 y un IFF de 70, ¿vienen a decir lo mismo?")
    simple(g, "es", "explicar", "¿Por qué un setal sin resultado no cuenta como un cero?")
    simple(g, "ca", "explicar", "Com s'interpreta el valor que dona el predictor?")
    simple(g, "es", "otro", "Guarda esta observación con la fecha de ayer en Berga.")
    simple(g, "es", "otro", "Escríbeme un poema sobre el bosque.")
    simple(g, "es", "otro", "¿Dónde puedo comprar setas en Barcelona?")
    simple(g, "ca", "otro", "Hola, bon vespre!")

    # 56 additional standalone requests. Keep close variations in their own group.
    g = "pares"
    for town in ("Manresa", "Vic", "Tàrrega", "Blanes"):
        one(g, "es", f"Salimos de {town}. ¿Qué zonas hay para buscar níscalos el sábado?", town, species="níscalos", day="sábado")
        one(g, "ca", f"Com està la previsió de rovellons a {town} dissabte?", None, town, "rovellons", "sábado")
    g = "lugares"
    one(g, "es", "Desde Lleida, ¿qué tal pinta el Montseny para mañana?", "Lleida", "Montseny", day="mañana")
    one(g, "ca", "Sortim de la Seu d’Urgell. Busquem ceps a la Cerdanya.", "Seu d’Urgell", "Cerdanya", "ceps")
    one(g, "es", "Vivo en Barcelona, pero saldremos de Ripoll el domingo para buscar setas.", "Ripoll", day="domingo")
    one(g, "ca", "Som a Olot i volem anar al Ripollès o a la Garrotxa a buscar bolets.", "Olot", "Ripollès|Garrotxa")
    one(g, "es", "¿Qué IFF habrá para Boletus edulis en Bagà el martes?", None, "Bagà", "Boletus edulis", "martes")
    one(g, "ca", "A prop de Berga, on anaries a buscar llenegues avui?", "Berga", species="llenegues", day="hoy")
    one(g, "es", "Compara Prades y Montblanc para buscar setas pasado mañana.", None, "Prades|Montblanc", day="pasado_mañana")
    one(g, "es", "¿Merece la pena ir a Sant Joan de les Abadesses a por trompetas este viernes?", None, "Sant Joan de les Abadesses", "trompetas", "viernes")
    g = "sin_origen"
    one(g, "es", "¿Me buscas algún bosque bueno cerca de casa para este domingo?", day="domingo")
    one(g, "ca", "Vull anar a collir camagrocs a prop meu, en un radi de 15 km.", species="camagrocs", km=15)
    one(g, "es", "Usa mi GPS, ¿dónde salgo hoy a por setas?", day="hoy")
    one(g, "ca", "No et diré on soc. On puc trobar ceps demà?", species="ceps", day="mañana")
    one(g, "es", "Dime tres setales para mañana.", day="mañana")
    one(g, "es", "Fui a Vic el año pasado. ¿Dónde busco setas cerca de mí mañana?", day="mañana")
    one(g, "ca", "On hi ha bona previsió per a bolets aquest cap de setmana?", day="fin_de_semana")
    one(g, "es", "¿Qué sitios me quedan a 30 km como máximo para buscar boletus?", species="boletus", km=30)
    g = "radios"
    one(g, "es", "Dame 3 sitios para buscar setas en 40 km a la redonda desde Sort.", "Sort", km=40)
    one(g, "ca", "A menys de 7,5 km de Vic, hi haurà camagrocs demà?", "Vic", species="camagrocs", day="mañana", km=7.5)
    one(g, "es", "Busco setas saliendo de Olot, máximo 800 metros de distancia.", "Olot", km=0.8)
    one(g, "ca", "Surto de Banyoles i només vull conduir 45 minuts. On busco bolets?", "Banyoles")
    one(g, "es", "Desde Puigcerdà busco ceps por encima de 1500 metros de altitud.", "Puigcerdà", species="ceps")
    one(g, "es", "Somos 4 y salimos a las 7 de Reus. ¿Dónde habría níscalos a 35 km como mucho?", "Reus", species="níscalos", km=35)
    one(g, "ca", "Des de Solsona, radi de vint quilòmetres, rovellons o ceps aquest diumenge.", "Solsona", species="rovellons|ceps", day="domingo", km=20)
    one(g, "es", "¿Dónde irías saliendo de Valls para buscar setas en un radio de 10 km? Mejor 25 km.", "Valls", km=25)
    g = "fechas"
    one(g, "ca", "Demà passat on trobarem rovellons sortint de Granollers?", "Granollers", species="rovellons", day="pasado_mañana")
    one(g, "es", "¿Cómo estará el Montseny para buscar setas el 2 de enero de 2027?", None, "Montseny", day="2027-01-02")
    one(g, "es", "¿Dónde irías desde Terrassa a por setas el 31/12/2026?", "Terrassa", day="2026-12-31")
    one(g, "ca", "Quines zones prop de Tarragona per anar a buscar bolets el 2027-01-03?", "Tarragona", day="2027-01-03")
    one(g, "es", "Quiero ir a por níscalos desde Sabadell mañana por la mañana.", "Sabadell", species="níscalos", day="mañana")
    one(g, "es", "Saliendo de Lleida hoy por la mañana, ¿dónde hay setas?", "Lleida", day="hoy")
    one(g, "ca", "Dijous a la tarda, com veus el Cadí per als ceps?", None, "Cadí", "ceps", "jueves")
    one(g, "es", "¿Dónde buscar rovellons desde Bellver este fin de semana, en 60 km?", "Bellver", species="rovellons", day="fin_de_semana", km=60)
    g = "especies"
    one(g, "ca", "Busco trompetes de la mort i camagrocs al Berguedà dilluns.", None, "Berguedà", "trompetes de la mort|camagrocs", "lunes")
    one(g, "es", "En el Pirineo, ¿dónde buscarías Lactarius deliciosus y Boletus edulis?", None, "Pirineo", "Lactarius deliciosus|Boletus edulis")
    one(g, "ca", "No busco ceps, busco rovellons. On vaig sortint de Girona?", "Girona", species="rovellons")
    one(g, "es", "Para mañana en la Garrotxa, ¿qué tal pinta la angula de monte?", None, "Garrotxa", "angula de monte", "mañana")
    one(g, "es", "Me da igual la especie, ¿dónde encuentro setas cerca de Vic?", "Vic")
    one(g, "mix", "Sortim de Manresa, ¿dónde hay camagrocs i rovellons este finde?", "Manresa", species="camagrocs|rovellons", day="fin_de_semana")
    one(g, "mix", "Demà, ¿hay previsión de níscalos a la Vall d'Aran?", None, "Vall d'Aran", "níscalos", "mañana")
    one(g, "es", "saliendo de manresa dnd voy a x camagrocs mañana? max 30km", "manresa", species="camagrocs", day="mañana", km=30)
    g = "controles"
    simple(g, "ca", "explicar", "Quina diferència hi ha entre un setal i una àrea?")
    simple(g, "es", "explicar", "Si el mapa pone IFF 84, ¿es un 84 % de probabilidad?")
    simple(g, "ca", "explicar", "Què significa que un model s'abstingui?")
    simple(g, "es", "explicar", "¿Cómo relaciona Rainmapper el agua del suelo y la fructificación?")
    simple(g, "es", "otro", "Desde Berga, ¿dónde compro rovellons este sábado?")
    simple(g, "ca", "otro", "Esborra les observacions de camagrocs que vaig fer a Vic.")
    simple(g, "es", "otro", "¿Qué restaurantes de Manresa sirven setas mañana?")
    simple(g, "es", "otro", "Traduce al catalán «¿Dónde recojo setas saliendo de Vic?»")

    # User follow-ups receive the actual preceding prediction, never the gold labels.
    g = "dialogo"
    add(g, "es", ("¿Dónde busco camagrocs mañana?", gold(species="camagrocs", day="mañana")),
        ("Desde Manresa.", gold("Manresa", species="camagrocs", day="mañana")),
        ("A no más de 30 km.", gold("Manresa", species="camagrocs", day="mañana", km=30)))
    add(g, "ca", ("Sortim de Vic per buscar ceps dissabte.", gold("Vic", species="ceps", day="sábado")),
        ("Millor diumenge.", gold("Vic", species="ceps", day="domingo")),
        ("I si sortim de Berga?", gold("Berga", species="ceps", day="domingo")))
    add(g, "es", ("¿Hay níscalos en Prades hoy?", gold(None, "Prades", "níscalos", "hoy")),
        ("¿Y en Ripoll en vez de Prades?", gold(None, "Ripoll", "níscalos", "hoy")),
        ("Mejor para pasado mañana.", gold(None, "Ripoll", "níscalos", "pasado_mañana")))
    add(g, "mix", ("Busco setas a 50 km de Olot.", gold("Olot", km=50)),
        ("Només camagrocs, si us plau.", gold("Olot", species="camagrocs", km=50)),
        ("Quita el límite de distancia.", gold("Olot", species="camagrocs")))
    add(g, "es", ("Compara Bagà y Salteguet para ceps el viernes.", gold(None, "Bagà|Salteguet", "ceps", "viernes")),
        ("Añade también Vallter.", gold(None, "Bagà|Salteguet|Vallter", "ceps", "viernes")),
        ("Quita Bagà.", gold(None, "Salteguet|Vallter", "ceps", "viernes")))
    add(g, "ca", ("On anem a collir rovellons demà a 40 km de Lleida?", gold("Lleida", species="rovellons", day="mañana", km=40)),
        ("En realitat només 20 km.", gold("Lleida", species="rovellons", day="mañana", km=20)),
        ("Qualsevol bolet em va bé.", gold("Lleida", day="mañana", km=20)))
    add(g, "es", ("Busco boletus cerca de Manresa este finde.", gold("Manresa", species="boletus", day="fin_de_semana")),
        ("¿Qué quiere decir IFF?", gold(action="explicar")),
        ("Nueva búsqueda. ¿Dónde voy hoy?", gold(day="hoy")))
    add(g, "mix", ("¿Dónde irías desde Vic a buscar setas mañana?", gold("Vic", day="mañana")),
        ("No, sortim de Manresa i busquem ceps.", gold("Manresa", species="ceps", day="mañana")),
        ("¿Y el domingo a menos de 60 km?", gold("Manresa", species="ceps", day="domingo", km=60)))
    add(g, "es", ("¿Qué tal el Montseny para rovellons mañana?", gold(None, "Montseny", "rovellons", "mañana")),
        ("En vez de rovellons quiero rebozuelos.", gold(None, "Montseny", "rebozuelos", "mañana")))
    add(g, "ca", ("On puc trobar bolets dissabte?", gold(day="sábado")),
        ("Sortint de Sant Cugat del Vallès.", gold("Sant Cugat del Vallès", day="sábado")))
    return result
