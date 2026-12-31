"""Ground the selected contrast. Qwen authors the question and field method."""
import json
import re

from assistant.map.interpret import normalized, unique

# The denominator is specific to the variable. Zero is a valid measurement.
METRICS = {
    "lluvia": ("lluvia_mm", "dias_con_dato_lluvia", "Lluvia acumulada", "mm"),
    "dias_lluvia": ("dias_con_lluvia", "dias_con_dato_lluvia", "Días con lluvia", "días"),
    "heladas": ("dias_bajo_cero", "dias_minima_medidos", "Días con mínima bajo cero", "días"),
}


def research_input(data, focus=None, *, alternative=False):
    rows = data["ejemplos"]
    if not 1 <= len(rows) <= 2:
        raise ValueError
    stations = [r["meteo"] for r in rows]
    metrics = []
    if len(stations) == 2 and all(stations) and stations[0]["estacion"] != stations[1]["estacion"]:
        a, b = stations
        metrics = [name for name, (value, days, _, _) in METRICS.items()
                   if (not focus or name == focus) and a[days] == b[days] and a[days] > 0
                   and a[value] is not None and b[value] is not None]
    props = {"indicador": {"type": "string", "enum": metrics or ["habitat"]},
             "pregunta": {"type": "string"}, "metodo": {"type": "string"}}
    if alternative:
        props["hipotesis"] = props.pop("pregunta")
        props["dato"] = props.pop("metodo")
    schema = dict(type="object", properties=props, required=list(props), additionalProperties=False)
    samples, habitats = [], []
    for row in rows:
        # Keep names of private places, stations, and coordinates out of the model.
        species, habitat = next(iter(row["habitat"].items()))
        # A host belongs to the habitat. Never present the two as competing sites.
        pair = (species, habitat[1], habitat[0])
        if pair not in habitats:
            habitats.append(pair)
        sample = {}
        for metric in metrics:
            key, days, _, _ = METRICS[metric]
            sample[key] = row["meteo"][key]
            sample[days] = row["meteo"][days]
        samples.append(sample)

    def describe(pair):
        species, forest, host = pair
        return f"{species} · {forest} con {host}"

    facts = dict(dias_periodo=data["dias_periodo"])
    if len(habitats) == 1:
        facts["habitat_unico"] = describe(habitats[0])
    else:
        for sample, pair in zip(samples, habitats, strict=True):
            sample["habitat"] = describe(pair)
    if metrics or len(habitats) > 1:
        facts["muestras"] = samples
    scope = ("Elige microambientes dentro del mismo hábitat." if len(habitats) == 1 else
             "Compara ambos hábitats sin renombrarlos ni atribuirles mediciones de estación.")
    choice = ("Elige un indicador." if metrics else
              "Solo hay datos de hábitat. Omite cualquier referencia al tiempo meteorológico.")
    facts["tarea"] = (f"En castellano. {scope} {choice} Pregunta por humedad o temperatura "
                      "del suelo aún desconocidas. Empieza por ¿Cómo o ¿Qué. Repite la variable en el método "
                      "y controla otra condición. Empieza por Mediría o Compararía. Sin cantidades ni pronósticos. "
                      "Hasta 18 palabras por frase.")
    if alternative:
        facts["tarea"] = (f"En castellano. {scope} {choice} Propón una explicación alternativa a la lluvia "
                          "para la humedad del suelo. Hipótesis en forma de pregunta ¿Podría ...? sobre "
                          "sombra, pendiente u hojarasca. Dato: empieza por Mediría, incluye la humedad y "
                          "el mismo factor para contrastarla. Sin cifras ni predicciones. Máximo 18 palabras por frase.")
    return facts, schema


def contrast(data, metric):
    if metric == "habitat":
        return ""
    value, days, label, unit = METRICS[metric]
    a, b = [row["meteo"] for row in data["ejemplos"]]
    # Compare observed totals only. Equal coverage does not imply matching dates.
    coverage = f"{a[days]}/{data['dias_periodo']} días medidos por estación"

    def reading(station):
        suffix = "día" if unit == "días" and station[value] == 1 else unit
        return f"{station['estacion']} {station[value]} {suffix}"

    return f"{label} ({coverage}) · {reading(a)} y {reading(b)}."


def field_idea(text, *, question, habitat_only):
    """Keep proposals separate from observations. Reject claims, links and new figures."""
    if not isinstance(text, str) or not 12 <= len(text) <= 190:
        return ""
    s = normalized(text)
    if habitat_only and re.search(r"\b(?:lluv\w*|llov\w*|precipitacion\w*|helad\w*|hielo|"
                                  r"nevad\w*|nieve|tormenta\w*|sequia\w*|bajo cero)\b", s):
        return ""
    pattern = (r"¿(?:que|como|donde|hay|existe|varia|cambia|influye|se|podria|puede|seria|cual|el|la|los|las)\b[a-z ,'-]+\?"
               if question else r"(?:mediria|compararia|observaria|revisaria|comprobaria|registraria|verificaria) [a-z ,'-]+\.?")
    if (not re.fullmatch(pattern, s) or not text.isprintable()
            or not re.search(r"\b(?:humedad|humedo\w*|agua|suelo\w*|sustrato\w*|mantillo|humus|musgo\w*|"
                             r"orientacion|exposicion|cobertura|aciculas|sombra\w*|pendiente|drenaje|hojarasca|"
                             r"temperatura\w*|dosel|pinar\w*|arbol\w*|vegetacion|bosque\w*|ladera\w*|micelio)\b", s)
            or re.search(r"\b(?:mejor\w*|peor\w*|favor\w*|garantiz\w*|segur\w*|comestibl\w*|toxic\w*|"
                         r"probab\w*|confirma\w*|demuestra\w*|hubo|llovio|registraron|produjo|sabemos|"
                         r"siempre|ya que|dado que|debido a|mas humedad|mayor humedad|mas seco\w*|other|"
                         r"otros (?:bosques|pinares)|otras masas|higrometro\w*|centimetros?|milimetros?)\b", s)):
        return ""
    return text if question or text.endswith(".") else text + "."


def research_note(answer, data, schema):
    result = json.loads(answer, object_pairs_hook=unique)
    props = schema["properties"]
    if (not isinstance(result, dict) or result.keys() != props.keys()
            or result["indicador"] not in props["indicador"]["enum"]):
        raise ValueError
    habitat_only = result["indicador"] == "habitat"
    if "hipotesis" in props:
        idea = field_idea(result["hipotesis"], question=True, habitat_only=habitat_only)
        test = field_idea(result["dato"], question=False, habitat_only=habitat_only)
        def factors(text):
            return set(re.findall(r"\b(sombra|pendiente|hojarasca)s?\b", normalized(text)))
        if (not normalized(idea).startswith("¿podria ") or not factors(idea) & factors(test)
                or "humedad" not in normalized(test) or not normalized(test).startswith("mediria ")
                or re.search(r"\b(?:tocando|tacto|palpando)\b", normalized(test))):
            raise ValueError
        return f"Hipótesis alternativa · {idea} Para comprobarla · {test}"
    question = field_idea(result["pregunta"], question=True, habitat_only=habitat_only)
    method = field_idea(result["metodo"], question=False, habitat_only=habitat_only)
    # A proxy such as the texture of leaf litter is not a moisture reading.
    variables = set(re.findall(r"\b(?:humedad|temperatura)\b", normalized(question)))
    if method and (not variables.issubset(re.findall(r"\w+", normalized(method)))
                   or re.search(r"\b(?:tocando|tacto|palpando)\b", normalized(method))):
        method = ""
    if not (question or method):
        raise ValueError
    comparison = contrast(data, result["indicador"])
    if not comparison:
        comparison = "No hay dos estaciones distintas con cobertura comparable para ese contraste."
    note = " ".join(part for part in (comparison, question, method) if part)
    if len(note) > 620:
        raise ValueError
    return note
