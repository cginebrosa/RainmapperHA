"""Offline checks for the field-query experiment."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from . import qwen4_battery as bench
from .qwen4_cases import cases, gold
from .qwen4_report import action, audit, content, render
from .qwen4_catalogs import indexes, check
from .qwen4_short import probes


def reply(obj):
    return {"answer": obj if isinstance(obj, str) else json.dumps(obj), "complete": True}


class BatteryTests(unittest.TestCase):
    def test_partition(self):
        plan = cases()
        self.assertEqual(len(plan), 82)
        turns = [t for c in plan for t in c["turns"]]
        self.assertEqual(len(turns), 100)
        self.assertEqual(len({t["question"] for t in turns}), 100)
        for t in turns:
            self.assertTrue(bench.score(reply(t["expected"]), t["expected"])["ok"])
        data = Path(__file__).parents[1] / "training/qwen4/intents.json"
        pilot = json.loads(data.read_text())
        self.assertEqual([(t["question"], action(t["expected"])) for t in turns[:16]],
                         [(q, k) for k, questions in pilot["test"].items() for q in questions])
        self.assertFalse({t["question"] for t in turns[16:]} &
                         {q for part in pilot.values() for group in part.values() for q in group})

    def test_single_envelope_only(self):
        obj = gold("Vic")
        text = "\x60"*3 + "json\n" + json.dumps(obj) + "\n" + "\x60"*3
        self.assertFalse(bench.score(reply(text), obj)["ok"])
        self.assertTrue(content(reply(text), obj)[0]["ok"])
        for bad in (text+text, text+" comentario", "Hola\n"+text):
            self.assertFalse(content(reply(bad), obj)[0]["ok"])

    def test_reject_invalid(self):
        obj = gold(km=1)
        for bad in [dict(obj, radio_km=True), dict(obj, extra=""), dict(obj, zonas=None),
                    dict(obj, origen=False), dict(obj, especies=[{}]), dict(obj, intencion="other"),
                    dict(obj, radio_km=float("nan")), dict(obj, radio_km=float("inf")), [], "hola",
                    json.dumps(obj)[:-1] + ', "origen":null}', '{"origen":"Vic"}']:
            self.assertFalse(bench.score(reply(bad), obj)["schema"])
        self.assertFalse(bench.score(reply(obj) | {"complete": False}, obj)["ok"])

    def test_fields(self):
        obj = gold("Vic", "BAGÀ|Olot", "Ceps", "sábado")
        self.assertTrue(bench.score(reply(gold("Vic", "Olot|Baga", "els ceps", "sabado")), obj)["ok"])
        actual = bench.score(reply(gold(None, "Vic", "ceps", "dissabte")), obj)
        self.assertEqual(actual["errors"], ["origen", "zonas", "fecha"])
        self.assertEqual(action(obj), action(actual["values"]))

    def test_ambiguity_and_plural(self):
        places, profiles = indexes([("1", "Olot"), ("2", "Olot")],
                                   [{"scientific_name": "A", "common_names": ["Rovelló"], "species_id": "a"}])
        row = dict(id="1", actual=gold("Olot", species="rovellons"), schema=True)
        stats = check([row, row], places, profiles)
        self.assertEqual(stats["origen"]["one"], 0)
        self.assertEqual(stats["especies"]["one"], 0)
        self.assertEqual(stats["especies"]["possible_plural"], 1)
        self.assertEqual(stats["especies"]["unique"], 1)

    def test_short(self):
        short = probes()
        self.assertEqual(sum(bool(t["expected"]) for t in short), 6)
        self.assertIsNone(short[-1]["expected"])
        for a, b in zip(short[:6:2], short[1:6:2]):
            self.assertEqual(a["history"][-1], b["history"][-1])
            self.assertEqual(a["expected"]["origen"], b["expected"]["zonas"][0])

    def test_resume_and_audit(self):
        temp_cases = cases()[-2:]
        fake = Mock(info={"model": "fake"})
        fake.request.return_value = []
        raw = "<script>bad()</script>"
        fake.answer.side_effect = [reply(raw), OSError("network")]
        with tempfile.TemporaryDirectory() as tmp, patch.object(bench, "cases", return_value=temp_cases), \
                patch("builtins.print"):
            root = Path(tmp)
            with self.assertRaises(OSError):
                bench.evaluate(fake, root, None)
            dest = next(root.iterdir())
            self.assertEqual(len(audit(dest)[1]), 1)
            fake.answer.side_effect = [reply(t["expected"]) for c in temp_cases for t in c["turns"]][1:]
            dest, results = bench.evaluate(fake, root, dest.name)
            bench.write(dest / "completed.json", results)
            self.assertEqual(fake.answer.call_count, 5)
            data = render(dest)
            self.assertEqual(data["total"]["ok"], 3)
            self.assertEqual(data["by_group"]["seguimiento"]["ok"], 2)
            page = (dest / "informe.html").read_text()
            self.assertNotIn(raw, page)
            self.assertIn("&lt;script&gt;bad()", page)
            self.assertIn(raw, (dest / "081-2.json").read_text())
            self.assertNotIn(raw, (dest / "082-1.json").read_text())
            fake.info = {"model": "other"}
            with self.assertRaises(ValueError):
                bench.evaluate(fake, root, dest.name)
            with self.assertRaises(ValueError):
                bench.evaluate(fake, root, "../run-escape")
