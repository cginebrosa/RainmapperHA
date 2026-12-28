from datetime import date
import json
import unittest

import numpy as np

from . import intent
from ...rag import replay


class RoutingTest(unittest.TestCase):
    def test_examples_are_distinct(self):
        examples = json.loads(intent.DATA.read_text())
        train = intent.examples(examples["train"])
        test = intent.examples(examples["test"])
        self.assertEqual(len(train), 32)
        self.assertEqual(len(test), 16)
        self.assertEqual(len({q.casefold().strip() for q, _ in train + test}), 48)

    def test_head_offsets_logits_only_on_four_targets(self):
        x = np.eye(4, 12)
        scores = np.full((4, 4), 2.0)
        scores[:, 0] = 5
        targets = np.arange(4)
        weights = intent.fit(x, scores, targets)
        self.assertEqual(weights.shape, (4, 12))
        adjusted = scores + x @ weights.T
        np.testing.assert_array_equal(adjusted.argmax(axis=1), targets)
        np.testing.assert_allclose(adjusted.mean(axis=1), scores.mean(axis=1), atol=1e-5)


class HistoricalTest(unittest.TestCase):
    day = "2026-11-08"
    profile = {"species_id": "test", "common_names": ["Cep"], "scientific_name": "Boletus edulis"}
    places = [("a", "Bagà"), ("b", "Sant Joan")]

    def resolve(self, text):
        return replay.resolve(text, [self.profile], [{"area_id": k, "name": s} for k, s in self.places],
                              date(2026, 12, 28))

    def test_date_species_and_areas(self):
        self.assertEqual(self.resolve("¿Cep en Baga o Sant Joan, 2026-11-08?"),
                         (self.day, self.profile, self.places))
        for q in ["mañana 2026-11-08 Cep en Baga o Sant Joan", "2026-12-29 Cep en Baga o Sant Joan",
                  "2026-11-08 Cep en Baga", "2026-11-08 otra especie en Baga y Sant Joan",
                  "Cep en Baga y Sant Joan 2026-11-08 o 2026-11-09"]:
            with self.assertRaises(ValueError):
                self.resolve(q)

    def test_abstention_and_missing_data(self):
        def row(key, verdict, value):
            return {self.day: {"target_date": self.day, "area_id": key, "available": True,
                    "operational_comparison": {"interpretation": {"verdict": verdict, "confidence": "low",
                    "reference_range": {"midpoint": value}}}}}
        comparisons = {"a": row("a", "abstain", None), "b": row("b", "unfavorable", 0.0)}
        data = {"test": {"season_phase": "main", "model_comparisons": comparisons}}
        def result():
            return replay.comparison(self.day, self.profile, self.places, data)
        self.assertEqual([area["IFF"] for area in result()["áreas"]], [None, 0])
        comparisons["b"] = row("b", "favorable", 0.805)
        self.assertEqual(result()["áreas"][1]["IFF"], 81)
        for invalid in [True, float("nan"), 1.01, None]:
            comparisons["b"] = row("b", "favorable", invalid)
            with self.assertRaises(ValueError):
                result()
        del comparisons["b"]
        with self.assertRaises(ValueError):
            result()
