"""Offline tests of the native tool benchmark."""

from contextlib import redirect_stdout
from io import StringIO
import json
import unittest
from unittest.mock import patch

from . import map_turns
from .map_fields import compare, summarize
from .qwen4_cases import cases, gold


def search(**args):
    return {"tool": "buscar", "args": args}


class MapFieldsTests(unittest.TestCase):
    def test_role_and_extras(self):
        expected = gold(zones="Vic")
        self.assertEqual(compare(search(salida="Vic"), expected), ["origen", "zonas"])
        self.assertEqual(compare(search(destino="Vic", radio="30 km"), expected), ["radio_km"])
        self.assertEqual(compare(search(destino="Vic"), gold(zones="Vic|Berga")), ["zonas"])
        self.assertEqual(compare(search(especie="ceps"), gold(species="ceps|rovellons")), ["especies"])

    def test_equivalents(self):
        expected = gold("Seu d’Urgell", "Cerdanya", "ceps", "sábado", 7.5)
        plan = search(salida="la Seu d'Urgell", destino="la Cerdanya", especie="Ceps",
                      dia="dissabte", radio="7.5 km")
        self.assertEqual(compare(plan, expected), [])
        self.assertEqual(compare(search(especie="bolets", salida="aquí"), gold()), [])
        for value, label in [("demà passat", "pasado_mañana"), ("avui", "hoy"),
                             ("este finde", "fin_de_semana"), ("31/12/2026", "2026-12-31"),
                             ("2 de enero de 2027", "2027-01-02")]:
            self.assertEqual(compare(search(dia=value), gold(day=label)), [])

    def test_failed_calls_count(self):
        for plan in ({}, {"tool": "aclarar", "args": {"motivo": "ubicacion"}}):
            self.assertIn("intencion", compare(plan, gold()))
        rows = [(c, {}) for c in cases() if c["turns"][0]["expected"]["intencion"] == "buscar"]
        result = summarize(rows)
        self.assertEqual((result["exact"], result["total"]), (0, 66))
        for score in result["fields"].values():
            self.assertGreater(score["total"], 0)
            self.assertEqual(score["correct"], 0)

    def test_only_initial_searches_contribute_fields(self):
        samples = [
            dict(id="1", lang="ca", turns=[
                dict(question="Busco ceps demà", expected=gold(species="ceps", day="mañana")),
                dict(question="Des de Vic", expected=gold("Vic", species="ceps", day="mañana"))]),
            dict(id="2", lang="es", turns=[
                dict(question="¿Qué mide el IFF?", expected=gold(action="explicar"))]),
            dict(id="3", lang="es", turns=[
                dict(question="Busco ceps en Vic", expected=gold(zones="Vic", species="ceps"))]),
        ]
        replies = [search(especie="ceps", dia="demà"), search(salida="Vic"),
                   dict(tool="explicar", args={}), search(especie="ceps", salida="Vic")]
        out = StringIO()
        with patch.object(map_turns, "cases", return_value=samples), \
                patch.object(map_turns, "probes", return_value=[]), \
                patch.object(map_turns, "interpret", side_effect=replies), redirect_stdout(out):
            map_turns.run()
        result = json.loads(out.getvalue())
        self.assertEqual(result["main"]["intent"], 4)
        first = result["first_searches"]
        self.assertEqual((first["exact"], first["total"]), (1, 2))
        self.assertEqual(first["fields"]["especies"], dict(correct=2, total=2))
        self.assertEqual(first["fields"]["origen"], dict(correct=0, total=0))
        self.assertEqual(first["misses"], {"3": ["origen", "zonas"]})
        self.assertEqual(first["by_language"]["ca"], dict(exact=1, total=1))
