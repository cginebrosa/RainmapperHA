"""Offline checks for the synthetic benchmark. No live service required."""
import asyncio
import unittest
from unittest.mock import patch

from . import mcp_cases
from .mcp_plan import contract, definitions, score, decide
from .mcp_cards import checked, render


class TestPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tools = asyncio.run(definitions())
        cls.config = contract(tools)
        cls.functions = {t["function"]["name"]: t["function"] for t in tools}
        cls.cases = {t.case: t for t in mcp_cases.acceptance()}

    def test_review_is_bounded_and_never_mutates_history(self):
        for action, expected in [({"tool": "preguntar", "campo": "radio_km"}, 2),
                                 ({"tool": "preguntar", "campo": "intencion"}, 2),
                                 ({"tool": "preguntar", "campo": "fecha"}, 1),
                                 ({"tool": "observaciones"}, 1)]:
            messages = [{"role": "user", "content": "question"}]
            with patch("assistant.evaluation.mcp_plan.generate",
                       side_effect=[dict(plan=[action]), dict(plan=[action])]) as generate:
                result = decide(None, None, self.config, messages)
            self.assertEqual(generate.call_count, expected)
            self.assertEqual("initial" in result, expected == 2)
            self.assertEqual(len(messages), 1)

    def test_denial_and_empty(self):
        plan = [{"tool": "observaciones"}]
        for case in "ABCDEFGH":
            row = score(dict(plan=plan), self.cases[case], 1, self.config, self.functions)
            self.assertTrue(row["match"], case)
            if case in "CDGH":
                self.assertNotRegex(str(row["cards"]), r"\d")

    def test_wrong_place_and_implicit_radius(self):
        read = dict(tool="recomendaciones", municipio="Vic", fecha="mañana", radio_km=10, especie="ceps")
        for text in ("ceps cerca de Vic mañana", "ceps en Vichy mañana a 10 km", "ceps en Vic mañana a 110 km",
                     "ceps en Vic a 10 km", "ceps en Vic mañana a 10 km, mejor a 30 km"):
            with self.assertRaises(ValueError):
                checked([read], self.config[1], [text])
        self.assertEqual(checked([read], self.config[1], ["ceps a Vic demà a 10 km"])[0][1]["fecha"], "mañana")

    def test_malformed(self):
        fake = {"tool": "observaciones"}
        for plan in ([], [fake, fake], [fake] * 4, [fake, {"tool": "fuera"}], [{"tool": "escribir"}],
                     [{"tool": "preguntar"}], [{"tool": "registros"}], [dict(fake, usuario="admin")],
                     [{"tool": "meteorologia", "municipio": "Vic", "dias": True}]):
            with self.assertRaises(ValueError):
                checked(plan, self.config[1], ["Vic"])

    def test_missing_field_drops_whole_plan(self):
        for case, field, args in [
            ("boundary3", "municipio", dict(municipio="?", radio_km=25, fecha="mañana", especie="rovellons")),
            ("boundary4", "fecha", dict(municipio="Llançà", radio_km=12, fecha="hoy", especie="camagrocs")),
        ]:
            plan = [dict(tool="observaciones"), dict(tool="recomendaciones", **args)]
            row = score(dict(plan=plan), self.cases[case], 1, self.config, self.functions)
            self.assertEqual(row["clarification"], field)
            self.assertEqual(list(row["cards"]), [field])

    def test_field_question_keeps_species_and_reports_missing_days(self):
        question = "Sin predictor, ¿dónde hay condiciones para camagrocs?"
        plan = dict(tool="condiciones", especie="camagrocs", dias=15)
        with self.assertRaisesRegex(ValueError, "especie"):
            checked([dict(plan, especie="Cantharellus cibarius")], self.config[1], [question])
        actions = checked([plan], self.config[1], [question])
        near = dict(plan, municipio="Berga", radio_km=30, dias=30)
        around = question + " En 30 km de Berga."
        with self.assertRaisesRegex(ValueError, "period"):
            checked([near], self.config[1], [around])
        checked([near], self.config[1], [around + " Durante 30 días."])
        sample = dict(estacion="Estación A", cobertura="parcial", lluvia_mm=0, dias_con_dato_lluvia=10,
                      dias_bajo_cero=1, dias_minima_medidos=12)
        row = dict(area="Zona A", habitat={"Especie A": ["Pino", "Pinar"]}, meteo=sample)
        data = dict(desde="2026-12-01", hasta="2026-12-15", con_coincidencias=1, microareas=3, ejemplos=[row])
        account = {"condiciones": [({"especie": "camagrocs"}, data)]}
        card = render(actions, self.functions, account, "es")["condiciones"]
        for expected in ("1/3", "Pinar", "parcial", "0 mm (10 días", "1/12", "Presencia sin confirmar"):
            self.assertIn(expected, card)

    def test_partial_rain(self):
        trial = self.cases["Banyoles"]
        answer = render([("meteorologia", {"municipio": "Banyoles"})], self.functions, trial.account, "ca")
        self.assertIn("N 16 mm (7 dies", answer["meteorologia"])
        self.assertIn("S 0 mm (3 dies", answer["meteorologia"])

    def test_no_favorable(self):
        trial = self.cases["Roses"]
        args = trial.account["recomendaciones"][0][0]
        answer = render([("recomendaciones", args)], self.functions, trial.account, "es")
        self.assertNotIn("Zona A", answer["recomendaciones"])

    def test_missing_and_extra(self):
        trial = self.cases["months6"]
        self.assertFalse(score(dict(plan=[dict(tool="registros", especie="múrgoles")]),
                               trial, 1, self.config, self.functions)["match"])
        self.assertFalse(score(dict(plan=[dict(tool="registros", especie="múrgoles", ficha=False),
                                          dict(tool="especies", especie="múrgoles")]),
                               trial, 1, self.config, self.functions)["match"])

    def test_known_answers(self):
        self.assertEqual(len(self.cases), 50)
        for t in self.cases.values():
            _, keys, _ = t.turns[0]
            plan = []
            for name in keys:
                if name in t.account:
                    plan.append(dict(tool=name, **t.account[name][0][0]))
                elif name == "fuera":
                    plan.append(dict(tool=name))
                else:
                    plan.append(dict(tool="preguntar", campo=name))
            row = score(dict(plan=plan), t, 1, self.config, self.functions)
            self.assertTrue(row["match"], (t.case, row))
