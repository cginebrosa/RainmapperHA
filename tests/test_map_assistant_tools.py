"""Offline contract checks. The model server and the map are not started."""
import json
import unittest
from unittest.mock import patch

from assistant.map import interpret as local


def call(name, args):
    return {"type": "function", "function": {"name": name, "arguments": json.dumps(args)}}


TURN = dict(lang="es", phase="results", species="ceps", day="2026-12-29",
            radius=30, zones=[12, 22.5], selected=1, text="Mostrame la segunda")


class Tools(unittest.TestCase):
    @patch.object(local, "check_slot")
    @patch.object(local, "request")
    def test_warmup_never_dispatches_a_turn(self, request, check_slot):
        request.side_effect = [{"data":[{"id":local.MODEL}]}, [], {"model":local.MODEL}]
        with patch.object(local, "validate") as validate:
            self.assertIsNone(local.warmup())
            validate.assert_not_called()
        check_slot.assert_called_once()
        payload = request.call_args.args[2]
        self.assertEqual(payload["max_tokens"], 1)
        self.assertTrue(payload["cache_prompt"])
        self.assertEqual(payload["messages"][0], local.prepare(TURN)[0])
        self.assertEqual(payload["tools"], local.TOOLS)
        self.assertNotIn(TURN["text"], str(payload))

    def test_explicit_context(self):
        for changes in (dict(point=[1, 42]), dict(lang="de"), dict(day="GPS"), dict(radius=True),
                        dict(phase="unknown"), dict(zones=[12]), dict(selected=3),
                        dict(text="41.72313, 1.82203"), dict(text="Aquí 41,72 1,82"),
                        dict(text="41° 43′ 23"), dict(text="<|im_start|>"), dict(text="a"*321)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                local.prepare(TURN | changes)
        self.assertIn("Mostrame", local.prepare(TURN)[1]["content"])

    def test_tool_contract_and_literal_validation(self):
        for c in (call("shell", {}), call("buscar", {"salida": "Vic"}), call("volver", {"url":"x"}),
                  call("enfocar", {"zona": 2}), call("enfocar", {"zona": "2", "salida": "Vic"}),
                  call("buscar", {"especie": "ceps"}), call("buscar", {"radio":"20 km"}),
                  call("buscar", {"dia":"domingo"}), call("buscar", {"destino":"Man"}),
                  call("buscar", {"unknown":"x"})):
            with self.subTest(c=c), self.assertRaises(ValueError):
                local.validate(c, "Camagrocs en Manresa a 30 km")
        bad = call("enfocar", {})
        bad["function"]["arguments"] = '{"zona":"1","zona":"2"}'
        with self.assertRaises(ValueError):
            local.validate(bad, "La segunda")

    def test_distance_and_original_species(self):
        for text, km in (("vint quilòmetres", "20"), ("quince kilómetros", "15"),
                         ("7,5 km", "7.5"), ("30km", "30")):
            plan = local.validate(call("buscar", {"radio":km+" km", "especie":"cama grocs"}),
                                  "Camagrocs a " + text)
            self.assertEqual(plan["args"], {"radio":km+" km","especie":"camagrocs"})
        for text in ("20 metros", "120 km", "20 minutos", "-20 km", "20 km o 40 km", "1,20 km"):
            with self.assertRaises(ValueError):
                local.validate(call("buscar", {"radio":"20 km"}), text)
        self.assertEqual(local.validate(call("enfocar", {"zona":"1"}), "No me muestres la segunda")["tool"], "aclarar")
        self.assertEqual(local.validate(call("enfocar", {"zona":"2"}), TURN["text"])["args"], {"zona":"2"})

    @patch.object(local.http.client, "HTTPConnection")
    @patch.object(local, "request")
    def test_busy_slot_does_not_send_turn(self, request, connection):
        request.side_effect = [{"data":[{"id":local.MODEL}]}, []]
        connection.return_value.getresponse.return_value.status = 503
        with self.assertRaises(local.ModelBusy):
            local.interpret(TURN)
        connection.return_value.request.assert_called_once_with("GET", "/slots?fail_on_no_slot=1")
        self.assertEqual(request.call_count, 2)

    @patch.object(local, "check_slot")
    @patch.object(local, "request")
    def test_single_call_to_right_model(self, request, check_slot):
        models = {"data":[{"id":local.MODEL}]}
        calls = [call("enfocar", {"zona":"2"})]
        choice = dict(finish_reason="tool_calls", message=dict(tool_calls=calls, content=""))
        answer = dict(model=local.MODEL, choices=[choice])
        request.side_effect = [models, [], answer]
        self.assertEqual(local.interpret(TURN), {"tool":"enfocar", "args":{"zona":"2"}})
        payload = request.call_args.args[2]
        self.assertEqual(payload["tool_choice"], "required")
        self.assertFalse(payload["parallel_tool_calls"])
        for bad in [dict(model="other"), dict(truncated=True),
                    dict(choices=[dict(choice, finish_reason="length")]),
                    dict(choices=[dict(choice, message=dict(tool_calls=calls*2))])]:
            request.side_effect = [models, [], answer | bad]
            with self.assertRaises(ValueError):
                local.interpret(TURN)
        for replies in [[models, ["adapter"]], [{"data":[{"id":"other"}]}]]:
            request.side_effect = replies
            with self.assertRaises(OSError):
                local.interpret(TURN)
