"""Small ES/CA projection for the simulator. No HTTP, HA session or model prose."""
import json
import re

from jsonschema import Draft202012Validator

from assistant.map.interpret import normalized, normalized_km, KM
from .mcp_dialogues import PREFIX, lookup

QUESTIONS = {
    "municipio": ("¿Qué municipio?", "Quin municipi?"),
    "radio_km": ("¿Qué radio en km?", "Quin radi en km?"),
    "fecha": ("¿Para qué fecha?", "Per a quina data?"),
    "especie": ("¿Qué especie?", "Quina espècie?"),
    "intencion": ("¿Qué quieres consultar?", "Què vols consultar?"),
}
STATES = {
    "sin_cobertura": ("Sin cobertura", "Sense cobertura"),
    "especie_sin_modelo": ("Sin modelo para la especie", "Sense model per a l'espècie"),
    "fuera_temporada": ("Fuera de temporada", "Fora de temporada"),
    "sin_publicacion": ("Sin publicación", "Sense publicació"),
    "fecha_sin_cobertura": ("Fecha sin cobertura", "Data sense cobertura"),
    "abstencion": ("El Predictor se abstiene", "El Predictor s'absté"),
    "sin_candidatos": ("Sin candidatos", "Sense candidats"),
    "caducado": ("Predicción caducada", "Predicció caducada"),
}


class UnsupportedField(ValueError):
    """Ask the user instead of reading with an unsupported argument."""


def literal(value, text):
    return bool(any(c.isalnum() for c in value) and re.search(r"(?<!\w)" + re.escape(normalized(value)) + r"(?!\w)", text))


def checked(plan, schema, questions):
    """Check proposed arguments against user turns. Never infer a tool from text."""
    if not Draft202012Validator(schema).is_valid(plan):
        raise ValueError("schema")
    names = {p["tool"] for p in plan}
    if names & {"preguntar", "fuera"} and len(names) != 1:
        raise ValueError("mixed actions")
    text = normalized(" ".join(questions))
    km = KM.findall(normalized_km(text))
    actions = []
    for action in plan:
        args = action.copy()
        name = args.pop("tool")
        for key in ("especie", "nombre", "municipio", "hasta"):
            if key in args and not literal(args[key], text):
                if key in ("especie", "municipio", "nombre"):
                    raise UnsupportedField("municipio" if key == "nombre" else key)
                raise ValueError("unsupported " + key)
        if "radio_km" in args and (not km or str(args["radio_km"]) != km[-1] or not 1 <= args["radio_km"] <= 200):
            raise UnsupportedField("radio_km")
        if "fecha" in args:
            day = normalized(args["fecha"])
            translations = {"dema": "mañana", "manana": "mañana", "avui": "hoy", "hoy": "hoy"}
            date = translations.get(day, day)
            choices = [k for k, v in translations.items() if v == date]
            if not choices and re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
                choices = [date]
            if not any(literal(x, text) for x in choices):
                raise UnsupportedField("fecha")
            args["fecha"] = date
        default, limit = (15, 30) if name == "condiciones" else (7, 60)
        if "dias" in args:
            periods = re.findall(r"(?<![\w.,+-])(\d+)\s*(?:dias?|dies|days?)\b", text)
            if (not 1 <= args["dias"] <= limit or
                    (periods and str(args["dias"]) != periods[-1]) or
                    (not periods and args["dias"] != default)):
                raise ValueError("unsupported period")
        if name in ("condiciones", "recomendaciones") and ("municipio" in args) != ("radio_km" in args):
            raise UnsupportedField("municipio" if "radio_km" in args else "radio_km")
        if (name, args) in actions:
            raise ValueError("duplicate")
        actions.append((name, args))
    return actions


def render(actions, functions, account, language):
    """Only exact simulated tool replies can supply facts. Never use an expected answer here."""
    ca = {"es": 0, "ca": 1}[language]
    cards = {}
    replies = {}
    for name, args in actions:
        if name == "preguntar":
            cards[args["campo"]] = QUESTIONS[args["campo"]][ca]
            continue
        if name == "fuera":
            cards[name] = ("No puedo atender esa petición.", "No puc atendre aquesta petició.")[ca]
            continue
        if name in cards:
            raise ValueError("unsupported repeated read")
        call = dict(type="function", id=name, function=dict(name=PREFIX+name, arguments=json.dumps(args)))
        _, data = lookup(call, functions, account)
        replies[name] = data
        prefix = ("Simulació" if ca else "Simulación") + " · " + name + " · "
        if data["ok"] is False:
            if data["error"].startswith("Acceso denegado"):
                value = ("Acceso denegado.", "Accés denegat.")[ca]
            else:
                value = ("Consulta fallida. Sin datos verificables.", "Consulta fallida. Sense dades verificables.")[ca]
        elif data["ok"] is not True:
            raise ValueError("invalid result")
        elif name == "observaciones":
            value = str(data["total_observaciones"]) + (" observacions" if ca else " observaciones")
            if "fechas_recientes" in data:
                value += (" · Dates amb registres, incloses absències " if ca else
                          " · Fechas con registros, incluidas ausencias ") + ", ".join(data["fechas_recientes"])
                if data["hay_mas_fechas"]:
                    value += " · Hi ha més dates" if ca else " · Hay más fechas"
        elif name == "permisos":
            labels = {"historico": ("Histórico", "Històric"), "observaciones": ("Observaciones", "Observacions"),
                      "mapa_prediccion": ("Predicción", "Predicció")}
            value = " · ".join(f"{label[ca]} {'sí' if data[k] else 'no'}" for k, label in labels.items())
        elif name == "municipio":
            value = data["municipio"] + " · " + data["referencia"]
        elif name == "meteorologia":
            value = f"{data['municipio']} · {data['desde']} – {data['hasta']} · {data['estado']}"
            for station in data["estaciones"]:
                value += f" · {station['estacion']} {station['rain_mm']} mm ({station['rain_mm_dias']} "
                value += "dies amb dades)" if ca else "días con datos)"
        elif name == "condiciones":
            value = f"{data['desde']} – {data['hasta']} · " + ("Hàbitat compatible" if ca else "Hábitat compatible")
            value += f" · {data['con_coincidencias']}/{data['microareas']}"
            for row in data["ejemplos"]:
                value += " · " + row["area"]
                for species, details in row["habitat"].items():
                    value += " · " + species + " · " + ", ".join(details)
                sample = row["meteo"]
                if sample is None:
                    value += " · Sense estació" if ca else " · Sin estación"
                    continue
                value += " · " + sample["estacion"] + " · " + sample["cobertura"]
                if sample["lluvia_mm"] is not None:
                    value += f" · {sample['lluvia_mm']} mm ({sample['dias_con_dato_lluvia']} "
                    value += "dies amb dades)" if ca else "días con datos)"
                if sample["dias_bajo_cero"] is not None:
                    value += f" · <0 °C {sample['dias_bajo_cero']}/{sample['dias_minima_medidos']}"
            value += " · Presència sense confirmar" if ca else " · Presencia sin confirmar"
        elif name == "recomendaciones":
            value = (f"{data['municipio']} · {data['fecha']} · {data['radio_km']} km" if args.get("municipio")
                     else data["fecha"] + (" · Sense radi" if ca else " · Sin radio"))
            if args.get("especie"):
                value += " · " + args["especie"]
            if data["estado"] in STATES:
                value += " · " + STATES[data["estado"]][ca]
            elif data["estado"] in ("parcial", "completo"):
                if data["estado"] == "parcial":
                    value += (" · Cobertura parcial. Sin ganador global.", " · Cobertura parcial. Sense guanyador global.")[ca]
                if not data["favorables"]:
                    value += (" · Ninguna zona favorable.", " · Cap zona favorable.")[ca]
                else:
                    for row in data["resultados"]:
                        if row["dictamen"] == "favorable":
                            distance = f", {row['km']} km" if row.get("km") is not None else ""
                            value += f" · {row['area']} ({row['especie']}{distance})"
            else:
                raise ValueError("unsupported forecast")
        elif name == "especies":
            value = ", ".join(data["nombres"]) + (" · Principals " if ca else " · Principales ")
            value += str(data["meses_principales"]) + (" · Secundaris " if ca else " · Secundarios ")
            value += str(data["meses_secundarios"])
        elif name == "registros":
            value = f"{data['especie']} · {data['registros']}" + (" registres" if ca else " registros")
            counts = {} if "ultima_observacion" in data else data["por_mes"]
            if data.get("ultima_observacion"):
                last = data["ultima_observacion"]
                value += (" · Última observació " if ca else " · Última observación ") + last["fecha"]
                value += " · " + last["abundancia"]
            if counts:
                value += (" · Mes → registres " if ca else " · Mes → registros ")
                value += ", ".join(f"{m} → {n}" for m, n in counts.items())
                peak = max(counts.values())
                value += (" · Màxim " if ca else " · Máximo ") + ", ".join(m for m in counts if counts[m] == peak)
                value += f" ({peak})"
        else:
            raise ValueError("missing projection")
        cards[name] = prefix + value
    if {"registros", "especies"} <= replies.keys() and all(d["ok"] for d in replies.values()):
        record = replies["registros"]
        profile = replies["especies"]
        if "por_mes" in record and record["especie"] in profile["nombres"]:
            outside = sorted(int(m) for m in record["por_mes"] if int(m) not in profile["meses_principales"])
            cards["registros"] += (" · Fora dels mesos principals " if ca else " · Fuera de los meses principales ")
            cards["registros"] += str(outside)
    return cards
