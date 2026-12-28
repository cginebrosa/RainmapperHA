"""Offline tests. No local server, model or historical course required."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

from . import llama_cpp as llm
from . import visor
from .check_practice import measurements


def stream(events):
    return [b"data: " + json.dumps(dict(model="model", **event)).encode() for event in events]


class RainmapperTests(unittest.TestCase):
    def test_select_and_format(self):
        source = {"text": "El índice del suelo", "metadata": {"source": "curso.md", "line": 7,
                                                                "section": "Agua / Índice"}}
        self.assertEqual(llm.search([source], "¿Qué indice?"), [source])
        self.assertEqual(llm.context_message([source], "Pregunta"),
                         "Fragmentos de referencia del corpus:\n\n[F1] curso.md:7\nEl índice del suelo\n\nPregunta: Pregunta")
        self.assertEqual(llm.context_message([], "Pregunta"), "Pregunta")
        with self.assertRaises(ValueError):
            llm.search([source], "satelital")

    def test_only_the_expected_model(self):
        with patch.object(llm.Llama, "request", side_effect=[
                {"status": "ok"}, {"data": [{"id": "otro.gguf"}]}, {"model_path": "otro.gguf"}]):
            with self.assertRaises(ValueError):
                llm.Llama(9931)

    def test_invalid_frozen_input(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(llm, "COURSE", Path(temp)):
            (Path(temp) / "chunks.json").write_text("[]")
            with self.assertRaisesRegex(ValueError, "cambiado"):
                llm.frozen("chunks.json")

    def test_stream_and_missing_end_or_usage(self):
        events = stream([{"choices": [{"delta": {"content": "Sí"}}]},
                         {"choices": [{"delta": {"content": "."}, "finish_reason": "stop"}]},
                         {"choices": [], "usage": {"prompt_tokens": 40}}])
        chunks = []
        end = [b"data: [DONE]"]
        row = llm.read_stream(events + end, "model", 40, chunks.append)
        self.assertEqual(chunks, ["Sí", "Sí."])
        self.assertTrue(row["complete"])
        for bad in [events, events[:-1] + end]:
            self.assertFalse(llm.read_stream(bad, "model", 40, chunks.append)["complete"])
        self.assertFalse(llm.read_stream(events + end, "model", 41, chunks.append)["complete"])
        with self.assertRaises(ValueError):
            llm.read_stream(events, "different", 40, chunks.append)

    def test_avoid_reasoning_and_truncation(self):
        for delta in [{"reasoning_content": "private"}, {"content": "short"}]:
            chunks = []
            events = stream([{"choices": [{"delta": delta, "finish_reason": "length"}],
                              "usage": {"prompt_tokens": 1}}])
            row = llm.read_stream(events + [b"data: [DONE]"], "model", 1, chunks.append)
            self.assertFalse(row["complete"])
            self.assertNotIn("private", str(row) + str(chunks))

    def test_messages_and_new_directory(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(visor, "ROOT", Path(temp)):
            dest = Path(temp) / "run"
            dest.mkdir()
            client = Mock(info={"context": 1000})
            client.answer.return_value = {"answer": "Respuesta <script>bad()</script>", "complete": True}
            config = {"corpus_revision": "demo", "system": "Instrucciones",
                      "generation": dict(temperature=0, top_p=1, top_k=0, min_p=0, repeat_penalty=1)}
            with patch("builtins.print"):
                llm.dialogue(client, config, "test", "bare", [("Pregunta", []), ("¿Otra?", [])], 80, dest)
            row = json.loads((dest / "test-bare-2.json").read_text())
            self.assertEqual(row["messages"][-2]["content"], client.answer.return_value["answer"])
            self.assertEqual(len(row["messages"]), 4)
            page = (Path(temp) / "visor.html").read_text()
            self.assertNotIn("<script>bad()", page)
            self.assertIn("&lt;script&gt;bad()", page)
            self.assertEqual(page.count("<article "), 2)

    def test_training_boundary(self):
        client = Mock(info={"context": 42})
        messages = [{"role": "user", "content": "A"}, {"role": "assistant", "content": "B"}]
        client.template.side_effect = ["A", "AB<|im_end|>\n<|im_start|>user\n..."] * 2
        client.tokenize.side_effect = [[1], [1, 2, 3], [1], [4, 2, 3]]
        self.assertEqual(measurements(client, messages), {"tokens": 3, "last_answer_with_end": 2})
        with self.assertRaises(ValueError):
            measurements(client, messages)
