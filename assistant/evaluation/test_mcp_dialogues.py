"""Offline checks. Run with the MCP interpreter from the project root."""
import asyncio
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import unittest
from unittest.mock import patch, Mock

from . import mcp_dialogues as bench, mcp_delivery as audit, mcp_transfer as transfer


def action(name, args="{}"):
    call = dict(type="function", id="tool-id", function=dict(name=bench.PREFIX + name, arguments=args))
    return dict(finish_reason="tool_calls", message=dict(role="assistant", content="", tool_calls=[call]))


STOP = dict(finish_reason="stop", message=dict(role="assistant", content="37"))


class Dialogues(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tools = asyncio.run(bench.definitions())

    def test_listing_and_guide_are_in_sync(self):
        self.assertEqual(asyncio.run(audit.published()), self.tools)
        guide = Path("docs/map-assistant/mcp-tools.md")
        self.assertEqual(guide.read_text(), bench.describe(self.tools, asyncio.run(bench.definitions(detailed=True))))
        self.assertEqual(len(self.tools), 8)
        props = [p for t in asyncio.run(bench.definitions(detailed=True)) for p in t["function"]["parameters"]["properties"].values()]
        self.assertEqual(len(props), 31)
        self.assertTrue(all(p["description"].strip() for p in props))

    def test_control_preserves_contract_and_does_not_mutate_catalog(self):
        intermediate = asyncio.run(bench.definitions(intermediate=True))
        short = asyncio.run(bench.definitions(short=True))
        detailed = asyncio.run(bench.definitions(detailed=True))
        for t, base, small, long in zip(deepcopy(intermediate), self.tools, short, detailed, strict=True):
            f = t["function"]
            self.assertEqual(small["function"]["description"], long["function"]["description"].splitlines()[0])
            self.assertEqual(f["parameters"], small["function"]["parameters"])
            self.assertEqual(f["parameters"], long["function"]["parameters"])
            for p in f["parameters"]["properties"].values():
                del p["description"]
            f["description"] = base["function"]["description"]
            self.assertEqual(t, base)
        self.assertEqual(self.tools, asyncio.run(bench.definitions()))

    def test_sequential_decisions_receive_only_previous_results(self):
        history = []
        args = json.dumps(bench.SPECIES)
        complete = Mock(side_effect=[action("especies", args), action("registros", args), STOP])
        self.assertEqual(bench.turn(history, self.tools, complete), (["especies", "registros"], None))
        self.assertEqual([m["role"] for m in history], ["assistant", "tool", "assistant", "tool", "assistant"])
        self.assertEqual(json.loads(history[3]["content"])["registros"], 9)
        self.assertEqual(history[3]["tool_call_id"], "tool-id")

    def test_invalid_or_unmatched_arguments_get_no_reply(self):
        for name, args in [("registros", '{}'), ("observaciones", '[]'), ("otra", '{}'),
                           ("meteorologia", '{"municipio":"Manresa","dias":true}'),
                           ("permisos", '{"otra":0}'), ("observaciones", '{'),
                           ("especies", '{"especie":"x","especie":"camagrocs"}')]:
            history = []
            result = bench.turn(history, self.tools, Mock(return_value=action(name, args)))
            self.assertEqual(result, ([], "unsupported call"))
            self.assertEqual(len(history), 1)

    def test_repetitions_and_incomplete_responses_stop(self):
        complete = Mock(return_value=action("observaciones"))
        self.assertEqual(bench.turn([], self.tools, complete), (["observaciones"], "repeated fixture"))
        clipped = dict(STOP, finish_reason="length")
        self.assertEqual(bench.turn([], self.tools, Mock(return_value=clipped)), ([], "invalid response"))

    def test_correct_number_without_evidence_fails_selection(self):
        output = StringIO()
        with patch.dict(bench.CASES, {"total": bench.CASES["total"]}, clear=True), patch("builtins.print"):
            bench.run(self.tools, Mock(return_value=STOP), output)
        self.assertFalse(json.loads(output.getvalue())["match"])

    def test_isolated_accounts_and_denial(self):
        requests = []

        def complete(messages, tools):
            if messages[-1]["role"] == "user":
                requests.append(deepcopy(messages))
                if len(messages) == 2:
                    return action("observaciones")
            return dict(STOP, message=dict(role="assistant", content="Respuesta de prueba"))

        cases = {k: transfer.CASES[k] for k in ("total_a", "total_b", "denegado", "total_a_nuevo")}
        out = StringIO()
        with patch("builtins.print"):
            bench.run(self.tools, complete, out, cases, transfer.ACCOUNTS, transfer.FILTERS)
        rows = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertEqual([len(req) for req in requests], [2, 2, 2, 6, 2])
        replies = [json.loads(m["content"]) for row in rows for m in row["messages"] if m["role"] == "tool"]
        self.assertEqual([item.get("total_observaciones") for item in replies], [83, 126, None, 83])
        self.assertFalse(replies[2]["ok"])
        self.assertEqual([len(r["generation_seconds"]) for r in rows], [2, 2, 2, 1, 2])
        self.assertTrue(all(row["match"] for row in rows))

    def test_correction_rejects_reuse_of_previous_filters(self):
        for last, valid in [(2, False), (3, True)]:
            calls = [action(name, json.dumps(args)) for name, args in
                     (transfer.FILTERS["correccion", i] for i in (2, last))]
            complete = Mock(side_effect=[STOP, calls[0], STOP, calls[1], STOP])
            out = StringIO()
            with patch("builtins.print"):
                bench.run(self.tools, complete, out, {"correccion": transfer.CASES["correccion"]},
                          transfer.ACCOUNTS, transfer.FILTERS)
            rows = [json.loads(line) for line in out.getvalue().splitlines()]
            self.assertEqual([row["match"] for row in rows], [True, True, valid])

    def test_rendered_template_must_include_every_tool_and_the_instructions(self):
        body = audit.payload(self.tools, "Manresa")
        lines = [json.dumps(tool) for tool in self.tools]
        for intro, block, valid in [(bench.INSTRUCTIONS, lines, True), ("", lines, False),
                                    (bench.INSTRUCTIONS, lines[:-1], False)]:
            prompt = intro + "<tools>\n" + "\n".join(block) + "\n</tools>"
            client = Mock()
            response = client.getresponse.return_value
            response.status = 200
            response.read.return_value = json.dumps({"prompt": prompt}).encode()
            if valid:
                self.assertEqual(audit.verify(client, body), len(prompt.encode()))
            else:
                with self.assertRaises(ValueError):
                    audit.verify(client, body)
            self.assertEqual(client.request.call_args.args[:2], ("POST", "/apply-template"))
        with self.assertRaises(ValueError):
            audit.verify(client, audit.payload(self.tools, "x" * 16385))

    def test_probe_changes_only_final_cues(self):
        a, b = [audit.probe(asyncio.run(bench.definitions(detailed=True)), i) for i in (0, 1)]
        for body, expected in [(a, ["LIMA", "PUMA"]), (b, ["PUMA", "LIMA"])]:
            for t, suffix in zip(body["tools"], expected, strict=True):
                fn = t["function"]
                self.assertTrue(fn["description"].endswith(suffix))
                fn["description"] = fn["description"][:-4]
        self.assertEqual(a, b)
