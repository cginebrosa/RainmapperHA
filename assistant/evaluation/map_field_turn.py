"""One isolated ES browser test turn. Never link the test account to an HA request."""
import asyncio
import http.client
import json
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from assistant.map import interpret as local
from .field_research import research_input, research_note

READS = {
    "ultima_observacion": "Última salida o registro pasado de una especie. Copia la especie literal.",
    "fechas": "Fechas de salidas u observaciones pasadas de cualquier especie.",
    "condiciones": "Hábitat y meteo recientes sin Predictor. Omite especie para todas en temporada.",
}


def field_tool(name):
    result = local.tool(name, READS[name] + " Solo filtros explícitos. Copia nombres literales.")
    schema = result["function"]["parameters"]
    props = schema["properties"]
    props.update(municipio={"type": "string"}, radio_km={"type": "integer"})
    if name != "fechas":
        props["especie"] = {"type": "string"}
    if name == "ultima_observacion":
        schema["required"] = ["especie"]
    props["dias" if name == "condiciones" else "anio"] = {"type": "integer"}
    return result


def map_records_tool():
    tool = local.tool("mostrar_registros", "Ver observaciones en el mapa. Copia la especie y el mes literales. "
                      "Solo año y radio explícitos. Omite campos ausentes.")
    schema = tool["function"]["parameters"]
    schema["properties"] = dict(especie={"type":"string"}, mes={"type":"string"}, anio={"type":"integer"},
                                municipio={"type":"string"}, radio_km={"type":"integer"})
    schema["required"] = ["especie"]
    return tool


def field_tools():
    from copy import deepcopy
    tools = deepcopy(local.TOOLS)
    search = next(t["function"] for t in tools if t["function"]["name"] == "buscar")
    search["parameters"]["properties"]["todas"] = {
        "type":"boolean", "description":"true para consultar el Predictor sin restringir la especie."}
    return [map_records_tool()] + [field_tool(k) for k in READS] + tools


FIELD_TOOLS = field_tools()
PROMPT = local.PROMPT + """
Para mostrar observaciones de una especie usa mostrar_registros en cualquier idioma.
Separa especie, mes en su idioma y año. Si falta año omítelo. Nunca inventes fechas.
Para consultas de datos tienen prioridad las herramientas siguientes sobre buscar.
Para predicciones usa buscar. Si preguntan qué especies, usa todas=true y omite especie.
Si piden condiciones, fructificación, hábitat o dicen «sin Predictor», usa siempre condiciones.
Para todas las setas en temporada omite especie. Copia municipio y especie literalmente.
Los km son radio_km, omite dias salvo que indiquen días. Para la última salida por una especie
usa ultima_observacion. Para fechas de salidas sin especie usa fechas. Omite filtros ausentes.
Tras recibir datos, no llames más herramientas. El usuario ya ve las mediciones.
Para registros o fechas, destaca la más reciente en AAAA-MM-DD y su alcance en dos frases breves.
Para resultados del Predictor, orienta una salida en dos frases sencillas usando solo esos datos.
Prioriza qué especies tienen zonas favorables. Evita tecnicismos y listas de cifras.
Los recuentos son de pares especie-área del día mostrado. Abstención significa que no hay dictamen.
Si mencionas la fecha usa AAAA-MM-DD. Evita inferir presencia o causas que no figuren en los datos.
Para condiciones responde solo con JSON. Elige un indicador y plantea una pregunta abierta de campo
y una forma concreta de investigarla, sin afirmar resultados ni presuponer diferencias.
No hagas un resumen ni predigas presencia."""
PAST = re.compile(r"\b(?:salidas|ultima salida|observacion(?:es)?|registros?)\b")
FIELD = re.compile(r"\b(?:condiciones|fructificacion|sin predictor|habitat)\b")


def suggest_species(species, profiles, aliases=None):
    """Ask the local model for one catalog group, never for a replacement query."""
    groups = [(sid, scientific, names) for sid, (scientific, names, _, _) in profiles.items() if names]
    if not groups:
        return None
    lines = []
    budget = 2048
    for i, (sid, _, names) in enumerate(groups, 1):
        known = {name.casefold() for name in names}
        hints = [name for name in (aliases or {}).get(sid, ()) if name.casefold() not in known]
        line = str(i) + ": " + ", ".join([*names, *hints])
        budget -= len(line.encode()) + 1
        if budget < 0:
            return None  # Do not silently drop potentially competing names.
        lines.append(line)
    instruction = (
        "Propón un nombre de este catálogo para que el usuario confirme su dictado. Compara el nombre "
        "completo con cada sinónimo por sonido y escritura. Prefiere la variante más cercana sin añadir "
        "calificativos. Devuelve en JSON el número del grupo o 0 si no se parece o hay empate.\n"
        + "\n".join(lines) + "\nNombre dictado: " + json.dumps(species, ensure_ascii=False))
    messages = [{"role": "system", "content": PROMPT}, {"role": "user", "content": instruction}]
    schema = {"type": "object", "properties": {"grupo": {"type": "integer", "minimum": 0,
                                                        "maximum": len(groups)}},
              "required": ["grupo"], "additionalProperties": False}
    choice = json.loads(local.generate(messages, FIELD_TOOLS, explain=True, schema=schema),
                        object_pairs_hook=local.unique)
    if not isinstance(choice, dict) or set(choice) != {"grupo"}:
        return None
    index = choice["grupo"]
    if type(index) is not int or not 1 <= index <= len(groups):
        return None
    _, scientific, names = groups[index-1]
    return {"scientific": scientific, "names": names[:2]}


def filters(name, args, text):
    """Refuse extra arguments, missing units and changes of scope before any read."""
    mapping = name == "mostrar_registros"
    fields = (map_records_tool() if mapping else field_tool(name))["function"]["parameters"]
    if not isinstance(args, dict) or set(args) - fields["properties"].keys() or not set(fields["required"]) <= args.keys():
        raise ValueError
    s = local.normalized_km(text)
    if mapping:
        if re.search(r"\b(?:no|nunca|mai|not|never|don't|borra|esborra|delete|excepto|entre|semana|ayer|pasad[oa])\b", s):
            raise ValueError
    elif re.search(r"\b(?:no|nunca|ni|borra|escribe|manana|ayer|pasad[oa]|semana|mes|entre|excepto|"
                 r"enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\b", s):
        raise ValueError
    if name == "condiciones":
        if not FIELD.search(s) or PAST.search(s) or ("predictor" in s and "sin predictor" not in s):
            raise ValueError
    elif not mapping and (not PAST.search(s) or FIELD.search(s)):
        raise ValueError
    for key, value in args.items():
        if key == "mes":
            # The viewer checks the month against the original text using Intl.
            if not isinstance(value, str) or not value.isalpha() or len(value) > 18:
                raise ValueError
            continue
        if fields["properties"][key]["type"] == "string":
            if (not isinstance(value, str) or not 1 <= len(value) <= 64 or not any(c.isalpha() for c in value)
                    or not re.search(r"(?<!\w)" + re.escape(local.normalized(value)) + r"(?!\w)", s)):
                raise ValueError
        elif type(value) is not int:
            raise ValueError
    if ("municipio" in args) != ("radio_km" in args) or not 1 <= args.get("radio_km", 1) <= 200:
        raise ValueError
    if local.KM.findall(s) != ([str(args["radio_km"])] if "radio_km" in args else []):
        raise ValueError
    if mapping:
        numbers = re.findall(r"\b\d+\b", s)
        if (not 1900 <= args.get("anio", 2000) <= 2100 or
                sorted(numbers) != sorted(str(args[k]) for k in ("anio", "radio_km") if k in args)):
            raise ValueError
        return name, args
    if "municipio" not in args and re.search(r"\b(?:cerca|alrededor|desde|km|en (?!temporada|\d{4}\b|los ultimos))", s):
        raise ValueError
    periods = re.findall(r"(?<![\w.,+-])(\d+)\s*dias?\b", s)
    if not periods and re.search(r"\bdias?\b", s.replace("dias con lluvia", "")):
        raise ValueError
    if periods != ([str(args["dias"])] if "dias" in args else []) or not 1 <= args.get("dias", 1) <= 30:
        raise ValueError
    years = re.findall(r"\b\d{4}\b", s)
    if "este ano" in s:
        if years or name == "condiciones":
            raise ValueError
        current = datetime.now(ZoneInfo("Europe/Madrid")).year
        years = [str(current)]
        args.setdefault("anio", current)
    if years != ([str(args["anio"])] if "anio" in args else []) or not 1900 <= args.get("anio", 2000) <= 2100:
        raise ValueError
    if name == "ultima_observacion" and not re.search(r"\b(?:ultim[oa]|mas reciente)\b", s):
        raise ValueError
    if "especie" not in args:
        if name == "condiciones" and not re.search(r"\b(?:setas|especies) (?:que estan )?de temporada\b", s):
            raise ValueError
        if re.search(r"\b(?:por|camagrocs?|rovellon(?:es|s)?|ceps?)\b", s):
            raise ValueError
        if name == "fechas" and re.search(r"\b(?:salidas|observaciones|registros) de (?!\d{4}\b)", s):
            raise ValueError
    if name == "ultima_observacion":
        return "registros", dict(args, ultima=True)
    if name == "fechas":
        return "observaciones", dict(args, fechas=True)
    return name, args


def project(name, data):
    if data["ok"] is not True:
        return "No he podido verificar la consulta. Revisa la especie, el municipio y el radio."
    scope = (f"{data['centro']} · {data.get('radio_km', data.get('radio_km_linea_recta'))} km en línea recta"
             if "centro" in data else "Sin filtro geográfico")
    if "anio_filtrado" in data:
        scope += f" · {data['anio_filtrado']}"
    if name == "registros":
        last = data["ultima_observacion"]
        prefix = f"{data['especie']} · {scope}. "
        if last is None:
            return prefix + "Sin observaciones con posición para esos filtros."
        return (prefix + f"Última observación con posición el {last['fecha']}. "
                f"Abundancia registrada «{last['abundancia']}». "
                "El registro puede indicar ausencia. No acredita una salida.")
    if name == "observaciones":
        dates = ", ".join(data["fechas_recientes"]) or "ninguna"
        more = " Hay fechas anteriores." if data["hay_mas_fechas"] else ""
        return (f"{scope} · {data['total_observaciones']} observaciones de cualquier especie, incluidas ausencias. "
                f"Fechas recientes con registros (no equivalen a visitas) · {dates}.{more}")
    species = data["por_especie"]
    target = next(iter(species)) if len(species) == 1 else "Especies de temporada"
    lines = [f"{target} · {scope} · {data['desde']} a {data['hasta']}.",
             f"Hábitat compatible en {data['con_coincidencias']} de {data['microareas']} microáreas. "
             f"Hábitat incompleto en {data['habitat_incompleto']}. Sin Predictor. "
             "La compatibilidad no confirma fructificación. Datos de estación solo para los ejemplos."]
    for row in data["ejemplos"]:
        species, details = next(iter(row["habitat"].items()))
        area = row["area"] + (f" ({row['km']} km)" if "km" in row else "")
        sample = row["meteo"]
        parts = [area, species, ", ".join(details)]
        if sample is None:
            parts.append("sin estación")
        else:
            parts.extend([sample["estacion"], "cobertura " + sample["cobertura"]])
            if sample["lluvia_mm"] is not None:
                parts.append(f"{sample['lluvia_mm']} mm en {sample['dias_con_dato_lluvia']}/{data['dias_periodo']} días medidos"
                             f" ({sample['dias_con_lluvia']} con lluvia)")
            if sample["dias_bajo_cero"] is not None:
                parts.append(f"mínima bajo cero {sample['dias_bajo_cero']}/{sample['dias_minima_medidos']} días medidos")
        lines.append(" · ".join(parts) + ".")
    return " ".join(lines)


def check_prose(answer, payload, name, data):
    numbers = r"\d{4}-\d{2}-\d{2}|-?\d+(?:[.,]\d+)?"
    supplied = set(re.findall(numbers, payload))
    if any(n.replace(",", ".") not in supplied for n in re.findall(numbers, answer)):
        raise ValueError
    if name == "registros" and data["ultima_observacion"]["fecha"] not in answer:
        raise ValueError
    if name == "observaciones" and data["fechas_recientes"][0] not in answer:
        raise ValueError


def forecast_note(data, timings=None):
    """Interpret one authenticated daily read. Never send pins, place labels or account data."""
    facts = {k: data[k] for k in ("fecha", "estado", "especie_solicitada", "temporada", "radio_km",
             "clasificadas", "desglose_dia", "especies_fuera_temporada") if k in data}
    # Zero is the API sentinel for an unrestricted search, not a distance.
    if facts.get("radio_km") == 0:
        del facts["radio_km"]
        facts["alcance"] = "Todas las áreas disponibles, sin filtro geográfico"
    if "clasificadas" in facts:
        facts["favorables"] = data["favorables"]
    if data.get("en_temporada"):
        facts["en_temporada"] = data["en_temporada"]
        facts["columnas"] = ["fase", "clasificadas", "favorables", "abstenciones", "sin_datos_o_geometria"]
    payload = json.dumps(facts, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    if len(payload.encode()) > 1800:
        raise ValueError
    schema = {"type":"object", "properties":{"interpretacion":{"type":"string"}},
              "required":["interpretacion"], "additionalProperties":False}
    messages = [{"role":"system", "content":PROMPT},
                {"role":"user", "content":"¿Qué se puede concluir para una salida según el Predictor?"},
                {"role":"assistant", "content":"", "tool_calls":[{"id":"forecast", "type":"function",
                 "function":{"name":"buscar", "arguments":json.dumps({"dia":data["fecha"]})}}]},
                {"role":"tool", "tool_call_id":"forecast", "content":payload}]
    raw = local.generate(messages, FIELD_TOOLS, explain=True, timings=timings, schema=schema)
    answer = json.loads(raw, object_pairs_hook=local.unique)["interpretacion"]
    if not isinstance(answer, str) or not 0 < len(answer.strip()) <= 620 or re.search(r"[<>]|https?://", answer):
        raise ValueError
    check_prose(answer, payload, "forecast", data)
    return answer.strip()


def explain(messages, raw, name, data, timings=None, *, focus=None, alternative=False):
    # Give the model observations, not the preformatted fallback or a suggested conclusion.
    facts = {k: data[k] for k in ("especie", "centro", "radio_km_linea_recta", "radio_km", "anio_filtrado",
             "total_observaciones", "fechas_recientes", "desde", "hasta", "dias_periodo") if k in data}
    schema = None
    if name == "condiciones":
        facts, schema = research_input(data, focus, alternative=alternative)
    if name == "registros":
        facts["ultima_observacion"] = {k: data["ultima_observacion"][k] for k in ("fecha", "abundancia")}
        facts["limite"] = "Registro con posición. No se registran visitas. No deduzcas la zona ni el número de personas."
    if name == "observaciones":
        facts["tres_fechas_mas_recientes"] = facts.pop("fechas_recientes")[:3]
        facts["limite"] = "Puede incluir ausencias, no sabemos si las hay. Las observaciones no equivalen a salidas."
    payload = json.dumps(facts, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    if len(payload.encode()) > 1800:
        raise ValueError
    answer = local.generate([*messages, {"role":"assistant", "tool_calls":[raw], "content":""},
        {"role":"tool", "tool_call_id":raw["id"], "content":payload}], FIELD_TOOLS, explain=True, timings=timings, schema=schema)
    if not 0 < len(answer) <= 620 or re.search(r"[<>]|https?://", answer):
        raise ValueError
    if schema:
        return research_note(answer, data, schema)
    check_prose(answer, payload, name, data)
    return answer


def interpret(data, *, timings=None, progress=None, reader=None):
    # Keep optional follow-up instructions out of the tool selection prompt.
    suffix = " ¿Otra hipótesis?"
    alternative = isinstance(data, dict) and isinstance(data.get("text"), str) and data["text"].endswith(suffix)
    if alternative:
        data = dict(data, text=data["text"][:-len(suffix)])
        if not FIELD.search(local.normalized(data["text"])):
            raise ValueError
    messages = local.prepare(data)
    messages[0]["content"] = PROMPT
    text = data["text"]
    s = local.normalized(text)
    raw = local.generate(messages, FIELD_TOOLS, timings=timings)
    name = raw["function"]["name"]
    if name == "buscar":
        args = json.loads(raw["function"]["arguments"], object_pairs_hook=local.unique)
        if isinstance(args, dict) and "todas" in args:
            all_species = args.pop("todas")
            if type(all_species) is not bool or (all_species and "especie" in args):
                raise ValueError
            call = dict(raw, function=dict(raw["function"], arguments=json.dumps(args)))
            plan = local.validate(call, text)
            if all_species and plan["tool"] == "buscar":
                plan["args"]["todas"] = True
            return plan
    if name == "mostrar_registros":
        try:
            if raw["type"] != "function" or data["phase"] != "start":
                raise ValueError
            args = json.loads(raw["function"]["arguments"], object_pairs_hook=local.unique)
            name, args = filters(name, args, text)
            # Only propose filters. The signed-in map handles the actual read.
            return {"tool": name, "args": args}
        except (TypeError, ValueError, KeyError):
            return {"tool": "aclarar", "args": {"motivo": "filtros"}}
    if name == "aclarar" or not (PAST.search(s) or FIELD.search(s)):
        return local.validate(raw, text)
    if (data["phase"] != "start" or data["lang"] != "es"
            or name not in READS or raw["type"] != "function"):
        raise ValueError
    args = json.loads(raw["function"]["arguments"], object_pairs_hook=local.unique)
    name, args = filters(name, args, text)
    if reader is not None:
        result = reader(name, args)
    else:
        # Isolated benchmark only. Never start it for a browser session.
        from .map_read_local import local_api, call
        with local_api():
            result = asyncio.run(call(name, **args))
    message = project(name, result)
    if not 0 < len(message) <= 1100:
        raise ValueError
    plan = {"tool": "lectura", "args": {"texto": message}}
    if (result["ok"] is not True or name == "registros" and result["ultima_observacion"] is None
            or name == "observaciones" and not result["total_observaciones"]
            or name == "condiciones" and not result["ejemplos"]):
        return plan
    focus = None
    if name == "registros":
        plan["args"]["registro"] = {k:v for k,v in args.items() if k != "ultima"}
    if name == "condiciones":
        # Return only the validated literal filters, never the prior evidence or tool output.
        plan["args"]["consulta"] = args
        if "heladas" in s and "lluvia" not in s:
            focus = "heladas"
        elif "lluvia" in s and "heladas" not in s:
            focus = "dias_lluvia" if "dias con lluvia" in s else "lluvia"
    if progress:
        progress(message)
    try:
        stats = {} if timings is not None else None
        plan["args"]["analisis"] = explain(messages, raw, name, result, stats, focus=focus, alternative=alternative)
        if timings is not None:
            timings["explanation"] = stats
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError):
        pass  # The verified reading remains available if prose is unavailable.
    return plan


if __name__ == "__main__":
    def report(text):
        print(json.dumps({"evidence":text}, ensure_ascii=False), flush=True)

    local.main(lambda data: interpret(data, progress=report), FIELD_TOOLS, PROMPT)
