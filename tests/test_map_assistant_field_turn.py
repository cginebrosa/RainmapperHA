"""Offline tests for the isolated ES evidence and interpretation preview."""
from contextlib import nullcontext
import json
import unittest
from unittest.mock import patch

from assistant.evaluation import map_field_turn as field, map_read_local as fixture


class FieldTurn(unittest.TestCase):
    def test_incomplete_search_asks_before_reading_without_inventing_a_radius(self):
        data = dict(lang="es", phase="start", species=None, day=None, radius=30,
                    zones=[], selected=0)
        def turn(name, text, **args):
            raw = dict(type="function", function=dict(name=name, arguments=json.dumps(args)))
            with patch.object(field.local, "generate", return_value=raw):
                return field.interpret(dict(data,text=text),reader=self.fail)

        for name in ("mostrar_registros","zonas_hallazgos","historial","ultima_observacion",
                     "observaciones","condiciones"):
            species = {} if name == "observaciones" else {"especie":"edulis"}
            text = "Sightings around Vic" if not species else "edulis around Vic"
            self.assertEqual(turn(name,text,municipio="Vic",**species),
                             {"tool":"aclarar","args":{"motivo":"radio","municipio":"Vic"}})
        text = "observaciones de rovellon cerca de solsona"
        args = dict(especie="rovellon",municipio="Solsona")
        self.assertEqual(turn("mostrar_registros",text,**args)["args"]["motivo"],"radio")
        self.assertEqual(turn("mostrar_registros",text,**args,radio_km=30)["args"]["motivo"],"filtros")
        self.assertEqual(turn("mostrar_registros",text+" — 20 km",**args,radio_km=20),
                         {"tool":"mostrar_registros","args":dict(args,radio_km=20)})
        self.assertEqual(turn("observaciones","observaciones a 20 km",radio_km=20),
                         {"tool":"aclarar","args":{"motivo":"centro"}})
        for question in ("Quin municipi?", "<script>?", "https://example.org?", "x"*181+"?"):
            plan = turn("aclarar","On?",motivo="ambiguo",pregunta=question)
            self.assertEqual("pregunta" in plan["args"], question == "Quin municipi?")

    def test_paging_needs_an_open_list_and_never_uses_model_filters(self):
        data = dict(lang="es", phase="start", species=None, day=None, radius=30,
                    zones=[], selected=0, text="Muéstrame las 5 siguientes")
        raw = dict(type="function", function=dict(name="paginar", arguments='{"direccion":"siguiente"}'))
        with patch.object(field.local,"generate",return_value=raw) as gen:
            with self.assertRaises(ValueError):
                field.interpret(data,reader=self.fail)
            self.assertEqual(field.interpret(dict(data,recordPage=1),reader=self.fail),
                             {"tool":"paginar","args":{"direccion":"siguiente"}})
            self.assertIn("página 1", gen.call_args.args[0][-1]["content"])
            raw["function"]["arguments"] = '{"direccion":"siguiente","especie":"ceps"}'
            with self.assertRaises(ValueError):
                field.interpret(dict(data,recordPage=1),reader=self.fail)

    def test_history_sends_only_aggregates_and_preserves_evidence_when_offline(self):
        data = dict(lang="es", phase="start", species=None, day=None, radius=30,
                    zones=[], selected=0, text="¿En qué meses se suelen coger los rovellons?")
        result = dict(ok=True, especie="Sp", registros=2, presencias=1, ausencias=1, favorables=0, desfavorables=2,
                      abundancias={"absent":1,"very_scarce":1}, fichas=[{"area":"privada"}],
                      desglose_mensual={"9":dict(presencias=1,ausencias=1,favorables=0,desfavorables=2)})
        raw = dict(type="function",id="h",function=dict(name="historial",arguments='{"especie":"rovellons"}'))
        def reader(name, args):
            self.assertEqual((name,args),("registros",{"especie":"rovellons"}))
            return result
        events = []
        with patch.object(field.local,"generate",side_effect=[raw,field.local.ModelBusy()]) as gen:
            plan = field.interpret(data,reader=reader,progress=events.append)
            self.assertEqual(events,[plan["args"]["texto"]])
            self.assertIn("septiembre 1/1",events[0])
            self.assertNotIn("privada",gen.call_args.args[0][-1]["content"])
            self.assertNotIn("analisis",plan["args"])

    def test_forecast_scope_distinguishes_unrestricted_from_local_radius(self):
        data = dict(fecha="2027-01-01", estado="abstencion")
        with patch.object(field.local, "generate", return_value='{"interpretacion":"Sin recomendación."}') as model:
            for radius, scope in [(0, {"alcance":"Todas las áreas disponibles, sin filtro geográfico"}),
                                  (30, {"radio_km":30})]:
                field.forecast_note(dict(data, radio_km=radius))
                facts = json.loads(model.call_args.args[0][-1]["content"])
                self.assertEqual(facts, {**data, **scope})

    def test_forecast_note_keeps_coordinates_and_user_text_out_of_model(self):
        data = dict(fecha="2027-01-01", estado="abstencion", clasificadas=0, favorables=0,
                    puntos=[{"area":"privada", "point":[1,2]}], usuario="privado",
                    desglose_dia={"abstenciones_en_seleccion_de_modelo":5})
        with patch.object(field.local,"generate",return_value='{"interpretacion":"Sin recomendación."}') as model:
            self.assertEqual(field.forecast_note(data), "Sin recomendación.")
            facts = json.loads(model.call_args.args[0][-1]["content"])
            self.assertEqual(facts, {k:v for k,v in data.items() if k not in ("puntos","usuario")})
            model.return_value = '{"interpretacion":"Hay 7 zonas."}'
            with self.assertRaises(ValueError):
                field.forecast_note(data)

    def test_model_uses_installed_names_and_scientific_names_only(self):
        catalog = {"one": ["Scientific name", ["A", "B"], [], []]}
        with patch.object(field.local, "generate", return_value='{"grupo":1}') as model:
            suggestion = field.suggest_species("sound", catalog)
        prompt = model.call_args.args[0][-1]["content"]
        self.assertIn("1: Scientific name, A, B\n", prompt)
        self.assertNotIn("Missing", prompt)
        self.assertEqual(suggestion["names"], ["A", "B"])

    def test_suggest_only_installed_groups_and_allow_abstention(self):
        catalog = {"one": ["Scientific name", ["A", "B"], [], []],
                   "two": ["Other name", [], [], []]}
        with patch.object(field.local, "generate", return_value='{"grupo":1}') as model:
            self.assertEqual(field.suggest_species("sound", catalog),
                             {"scientific":"Scientific name", "names":["A","B"]})
            for value in [0, -1, 3, True, "1"]:
                model.return_value = json.dumps({"grupo":value})
                self.assertIsNone(field.suggest_species("sound", catalog))
            model.reset_mock()
            self.assertIsNone(field.suggest_species("sound", {}))
            large = {i: ["Species", ["X"*100]*16, [], []] for i in range(2)}
            self.assertIsNone(field.suggest_species("sound", large))
            model.assert_not_called()

    def test_question_and_catalog_are_interpreted_by_model(self):
        catalog = {"one": ["Hygrophorus latitabundus", ["Llanega negra"], [], []],
                   "two": ["Lepista nuda", [], [], []]}
        with patch.object(field.local, "generate", return_value='{"grupo":1}') as gen:
            self.assertEqual(field.suggest_species("Llanegas", catalog)["scientific"], "Hygrophorus latitabundus")
            prompt = gen.call_args.args[0][-1]["content"]
            self.assertIn("Llanegas", prompt)
            self.assertIn("Hygrophorus latitabundus, Llanega negra", prompt)
            self.assertIn("Lepista nuda", prompt)

    def test_compact_json_counts_are_not_decimal_numbers(self):
        payload = '{"recuentos":[["Boletus aereus",40,24]]}'
        field.check_prose("40 registros, 24 favorables",payload,"observaciones",{})
        with self.assertRaises(ValueError):
            field.check_prose("40,24 registros",payload,"observaciones",{})

    def test_shared_genus_cannot_be_silently_narrowed_by_a_suggestion(self):
        catalog = {"one": ["Genus first", [], [], []], "two": ["Genus second", [], [], []]}
        with patch.object(field.local, "generate", return_value='{"grupo":1}'):
            self.assertIsNone(field.suggest_species("genus", catalog))
            self.assertEqual(field.suggest_species("first", catalog)["scientific"], "Genus first")

    def test_model_selects_observations_without_a_species(self):
        args = dict(anio=2026, desde_punto=True, radio_km=100)
        data = dict(lang="es", phase="start", species=None, day=None, radius=30, zones=[], selected=0)
        raw = dict(id="o", type="function", function=dict(name="consultar",
                   arguments=json.dumps(dict(accion="observaciones", **args))))
        def read(name, filters):
            self.assertEqual((name,filters),("observaciones", args))
            return dict(ok=True, total_observaciones=2, criterio="Incluye ausencias", anio_filtrado=2026,
                        centro="Punto elegido", radio_km_linea_recta=100,
                        especies=[dict(especie="Boletus edulis", observaciones=2, favorables=1)])
        for query in ("observaciones de cualquier especie", "obserrvaciones", "veces que he ido a por setas",
                      "les excursions que vam fer", "our field trips"):
            text = query+" del año 2026 en un radio de 100 kilómetros desde mi ubicación."
            with patch.object(field.local,"generate",side_effect=[raw,"Hay 2 observaciones."]) as gen:
                plan = field.interpret(dict(data,text=text),reader=read)
                self.assertEqual(gen.call_args_list[0].args[0][-1]["content"], text)
                self.assertEqual(plan["args"]["analisis"], "Hay 2 observaciones.")
                self.assertEqual(gen.call_args.args[0][-2]["tool_calls"], [raw])
                self.assertEqual(json.loads(gen.call_args.args[0][-1]["content"])["recuentos"],
                                 [["Boletus edulis",2,1]])
        for bad in (dict(especie="setas"),dict(fechas=1),dict(anio=2025),dict(desde_punto=False),
                    dict(radio_km=5),dict(point=[1,42]),dict(municipio="Barcelona")):
            with self.assertRaises(ValueError):
                field.filters("observaciones",args|bad,text)

    def test_map_plan_requires_literal_filters_before_the_viewer_reads(self):
        data = dict(lang="es", phase="start", species=None, day=None, radius=30,
                    zones=[], selected=0, text="Muestra rovellons en noviembre de 2026 a 30 km de Berga")
        args = dict(especie="rovellons", mes="noviembre", anio=2026, radio_km=30, municipio="Berga")
        def plan(values):
            raw = dict(type="function", function=dict(name="consultar",
                       arguments=json.dumps(dict(accion="mostrar_registros", **values))))
            with patch.object(field.local, "generate", return_value=raw) as gen:
                result = field.interpret(data, reader=self.fail)
                gen.assert_called_once()
                return result
        self.assertEqual(plan(args), {"tool":"mostrar_registros","args":args})
        for bad in [dict(args, anio=2025), dict(args, municipio="Vic"), dict(args, radio_km=10),
                    dict(args, especie="rovellon"), dict(args, lat=42), dict(args, mes=11),
                    dict(especie="rovellons", mes="noviembre")]:
            self.assertEqual(plan(bad), {"tool":"aclarar","args":{"motivo":"filtros"}})

    def test_compact_map_controls_cannot_dispatch_reads(self):
        data = dict(lang="es", phase="start", species=None, day=None, radius=30,
                    zones=[], selected=0, text="Acerca el mapa")
        def turn(**args):
            raw = dict(type="function", function=dict(name="mapa", arguments=json.dumps(args)))
            with patch.object(field.local, "generate", return_value=raw):
                return field.interpret(data, reader=self.fail)
        self.assertEqual(turn(accion="zoom", direccion="acercar"),
                         {"tool":"zoom", "args":{"direccion":"acercar"}})
        with self.assertRaises(ValueError):
            turn(accion="observaciones")
        with self.assertRaises(ValueError):
            turn(accion="zoom", direccion="acercar", modo="leer")

    def test_optional_hypothesis_needs_matching_measurement(self):
        data = self.samples()
        _, schema = field.research_input(data, alternative=True)
        note = dict(indicador="lluvia", hipotesis="¿Podría la sombra conservar la humedad del suelo?",
                    dato="Mediría la humedad del suelo al sol y a la sombra.")
        self.assertIn("Para comprobarla", field.research_note(json.dumps(note), data, schema))
        for test in ("Mediría la humedad según la pendiente.", "Mediría la sombra del bosque."):
            with self.assertRaises(ValueError):
                field.research_note(json.dumps(dict(note, dato=test)), data, schema)

    def test_scope_and_units(self):
        question = "¿Dónde hay condiciones para camagrocs en 30 km de Berga sin Predictor?"
        args = dict(municipio="Berga", radio_km=30, especie="camagrocs")
        self.assertEqual(field.filters("condiciones", args, question), ("condiciones", args))
        for bad in [dict(args, dias=30), dict(args, municipio="Vic"), dict(args, radio_km=True),
                    dict(args, especie="ceps"), dict(especie="camagrocs"), dict(args, extra=0)]:
            with self.assertRaises(ValueError):
                field.filters("condiciones", bad, question)
        for text in ["Salidas en enero", "Salidas en 2025", "Salidas cerca de Berga",
                     "No busques salidas", "Salidas hace dos días"]:
            with self.assertRaises(ValueError):
                field.filters("observaciones", {}, text)

    def test_model_sees_facts_only_after_verified_read(self):
        data = dict(lang="es", phase="start", species=None, day=None, radius=30,
                    zones=[], selected=0, text="Última salida por rovellones")
        raw = dict(type="function", id="call1", function=dict(name="ultima_observacion",
                   arguments=json.dumps(dict(especie="rovellones"))))
        result = dict(ok=True, especie="Lactarius deliciosus",
                      ultima_observacion=dict(fecha="2026-11-29", abundancia="0", area="Privada"))
        with (patch.object(fixture, "local_api", nullcontext),
              patch("assistant.map.mcp_server", create=True),
              patch.object(fixture, "call") as call, patch.object(field.local, "generate") as gen):
            events = []
            call.return_value = result
            prose = "El 2026-11-29 hay una anotación que podría ser de ausencia."
            gen.side_effect = [raw, prose]
            plan = field.interpret(data, progress=events.append)
            call.assert_awaited_once_with("registros", especie="rovellones", ultima=True)
            self.assertEqual(plan["args"], dict(texto=events[0], analisis=prose, registro=dict(especie="rovellones")))
            payload = gen.call_args.args[0][-1]["content"]
            self.assertNotIn("Privada", payload)
            self.assertNotIn(events[0], payload)
            self.assertTrue(gen.call_args.kwargs["explain"])
            for bad in ["Última el 2026-12-01", "El 2026-11-29 hubo 99 visitas.", field.local.ModelBusy()]:
                gen.side_effect = [raw, bad]
                self.assertEqual(field.interpret(data)["args"], dict(texto=events[0], registro=dict(especie="rovellones")))
            for no_data in [dict(ok=False), dict(result, ultima_observacion=None)]:
                gen.side_effect = [raw]
                call.return_value = no_data
                self.assertNotIn("analisis", field.interpret(data)["args"])
            call.reset_mock()
            gen.side_effect = [raw]
            with self.assertRaises(ValueError):
                field.interpret(dict(data, text="Última salida por ceps"))
            call.assert_not_awaited()

    def samples(self):
        def row(label, rain, wet, frost):
            return dict(area="Área privada", habitat={"Especie":["Pino", "Pinar", "cota"]},
                        meteo=dict(estacion=label, dias_con_dato_lluvia=6, dias_minima_medidos=5,
                                   lluvia_mm=rain, dias_con_lluvia=wet, dias_bajo_cero=frost))
        return dict(ejemplos=[row("Norte", 0, 0, 1), row("Sur", 8.5, 2, 0)], dias_periodo=7)

    def test_follow_up_needs_new_read_and_loses_scope_on_denial(self):
        data = dict(lang="es", phase="start", species=None, day=None, radius=30,
                    zones=[], selected=0, text="¿Qué condiciones de heladas hay para camagrocs "
                    "a 30 km de Berga en los últimos 7 días sin Predictor?")
        args = dict(municipio="Berga", especie="camagrocs", radio_km=30, dias=7)
        raw = dict(type="function", id="call1", function=dict(name="condiciones", arguments=json.dumps(args)))
        result = dict(self.samples(), ok=True, centro="Berga", radio_km=30, por_especie={"Especie":{}},
                      con_coincidencias=2, microareas=3, habitat_incompleto=1,
                      desde="2026-12-24", hasta="2026-12-30")
        for row in result["ejemplos"]:
            row["meteo"]["cobertura"] = "parcial"
        with (patch.object(fixture, "local_api", nullcontext),
              patch("assistant.map.mcp_server", create=True),
              patch.object(fixture, "call", side_effect=[result,dict(ok=False)]) as call,
              patch.object(field.local, "generate", side_effect=[raw,raw]) as gen,
              patch.object(field,"explain",return_value="Análisis") as explain):
            events = []
            first = field.interpret(data, progress=events.append)
            self.assertEqual(first["args"]["consulta"],args)
            self.assertEqual(explain.call_args.kwargs["focus"],"heladas")
            denied = field.interpret(data, progress=events.append)
            self.assertEqual(set(denied["args"]),{"texto"})
            self.assertNotIn("Berga",denied["args"]["texto"])
            self.assertEqual(len(events),1)
            self.assertEqual(gen.call_count,2)
            self.assertEqual(call.await_count,2)
            call.assert_awaited_with("condiciones", **args)
            explain.assert_called_once()

    def test_model_selects_metric_but_never_supplies_measurements(self):
        d = self.samples()
        note = dict(indicador="lluvia", pregunta="¿Cambia la humedad del suelo bajo los pinos?",
                    metodo="Mediría la humedad del suelo a la misma profundidad.")
        with patch.object(field.local, "generate", return_value=json.dumps(note)) as gen:
            answer = field.explain([], {"id":"call1"}, "condiciones", d)
        self.assertIn("6/7 días medidos", answer)
        self.assertIn("Norte 0 mm y Sur 8.5 mm", answer)
        self.assertIn(note["pregunta"], answer)
        self.assertIn(note["metodo"], answer)
        payload = gen.call_args.args[0][-1]["content"]
        self.assertNotIn("Norte", payload)
        self.assertNotIn("privada", payload)
        self.assertLessEqual(len(payload.encode()), 1800)
        schema = gen.call_args.kwargs["schema"]
        note["indicador"] = "heladas"
        colder = field.research_note(json.dumps(note), d, schema)
        self.assertIn("5/7 días", colder)
        self.assertIn("Norte 1 día y Sur 0 días", colder)

    def test_missing_shared_and_mismatched_weather(self):
        self.assertEqual(field.research_input(self.samples(), "heladas")[1]["properties"]["indicador"]["enum"],
                         ["heladas"])
        self.assertEqual(field.research_input(self.samples(), "dias_lluvia")[1]["properties"]["indicador"]["enum"],
                         ["dias_lluvia"])
        for kind in ("missing","shared","one","uneven","unmeasured"):
            d = self.samples()
            a, b = d["ejemplos"]
            if kind == "missing":
                b["meteo"] = None
            elif kind == "shared":
                b["meteo"] = a["meteo"]
            elif kind == "one":
                d["ejemplos"].pop()
            elif kind == "unmeasured":
                for row in (a,b):
                    row["meteo"].update(dias_con_dato_lluvia=0, dias_minima_medidos=0,
                                        lluvia_mm=None, dias_con_lluvia=None, dias_bajo_cero=None)
            else:
                b["meteo"].update(dias_con_dato_lluvia=4, dias_minima_medidos=3)
            facts, schema = field.research_input(d)
            self.assertEqual(schema["properties"]["indicador"]["enum"], ["habitat"])
            self.assertNotIn("lluvia_mm", str(facts))
            note = dict(indicador="habitat", pregunta="¿Qué cobertura tiene el suelo?",
                        metodo="Compararía la cobertura de musgo.")
            self.assertIn("No hay dos estaciones",field.research_note(json.dumps(note),d,schema))
            with self.assertRaises(ValueError):
                field.research_note(json.dumps(dict(note,indicador="heladas")),d,schema)
        d = self.samples()
        d["ejemplos"][1]["meteo"]["dias_con_dato_lluvia"] = 4
        self.assertEqual(field.research_input(d)[1]["properties"]["indicador"]["enum"], ["heladas"])

    def test_single_site_question_cannot_assume_recent_rain(self):
        d = self.samples()
        d["ejemplos"].pop()
        _, schema = field.research_input(d)
        note = dict(indicador="habitat", pregunta="¿Cómo está el suelo del pinar tras las lluvias recientes?",
                    metodo="Compararía la humedad bajo copa y en los claros.")
        reply = field.research_note(json.dumps(note), d, schema)
        self.assertNotIn(note["pregunta"], reply)
        self.assertIn(note["metodo"], reply)
        with self.assertRaises(ValueError):
            field.research_note(json.dumps(dict(note, metodo="Mediría la temperatura del suelo tras las heladas.")), d, schema)

    def test_keep_question_when_method_does_not_measure_requested_variable(self):
        d = self.samples()
        _, schema = field.research_input(d)
        question = "¿Qué humedad tiene la hojarasca del suelo en cada hábitat?"
        for method in ("Mediría el peso y la textura de la hojarasca superior.",
                       "Mediría la humedad tocando la hojarasca.",
                       "Compararía la temperatura del suelo."):
            note = dict(indicador="lluvia", pregunta=question, metodo=method)
            reply = field.research_note(json.dumps(note), d, schema)
            self.assertIn(question, reply)
            self.assertNotIn(method, reply)

    def test_tree_and_forest_belong_to_one_habitat(self):
        d = self.samples()
        facts, _ = field.research_input(d)
        self.assertEqual(facts["habitat_unico"],"Especie · Pinar con Pino")
        self.assertTrue(all("habitat" not in row for row in facts["muestras"]))
        d["ejemplos"][1]["habitat"] = {"Otra":["Haya","Hayedo","cota"]}
        facts, _ = field.research_input(d)
        self.assertNotIn("habitat_unico",facts)
        self.assertEqual(facts["muestras"][1]["habitat"],"Otra · Hayedo con Haya")

    def test_discard_claims_independently_of_field_proposals(self):
        d = self.samples()
        _, schema = field.research_input(d)
        idea = "Comprobaría la humedad del suelo en ambas zonas."
        for claim in ["Las mejores señales son de Berga.", "Son las muestras más completas.",
                      "Hubo heladas tras la lluvia.", "Sin heladas fuertes.",
                      "Más lluvia acumulada favorece la fructificación.",
                      "Muestran humedad parecida.", "¿Qué pasó tras los 3 días de lluvia?",
                      "¿Cómo afecta al suelo dado que hubo heladas fuertes?"]:
            note = dict(indicador="lluvia", pregunta=claim, metodo=idea)
            reply = field.research_note(json.dumps(note), d, schema)
            self.assertNotIn(claim, reply)
            self.assertIn(idea, reply)
            with self.assertRaises(ValueError):
                field.research_note(json.dumps(dict(note,metodo=claim)), d, schema)
        for malformed in ["no", "[]", '{"pregunta":"a","pregunta":"b"}',
                          json.dumps(dict(note,indicador="mejor")), json.dumps(dict(note,extra=1))]:
            with self.assertRaises(ValueError):
                field.research_note(malformed, d, schema)

    def test_structured_research_does_not_dispatch_tools(self):
        schema = field.research_input(self.samples())[1]
        completion = dict(model=field.local.MODEL, choices=[dict(finish_reason="stop",message=dict(content="{}"))])
        with patch.object(field.local, "check_slot"), patch.object(field.local, "request") as post:
            post.side_effect = [{"data":[{"id":field.local.MODEL}]}, [], completion]
            self.assertEqual(field.local.generate([], field.FIELD_TOOLS, explain=True, schema=schema),"{}")
        body = post.call_args.args[2]
        self.assertEqual(body["tool_choice"],"none")
        self.assertEqual(body["response_format"]["json_schema"]["schema"],schema)
        self.assertEqual(body["tools"],field.FIELD_TOOLS)
