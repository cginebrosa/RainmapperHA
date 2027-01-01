"""Read-only map assistant boundary. No model, personal data or network required."""
from concurrent.futures import ThreadPoolExecutor
import io
import json
import unittest
from unittest.mock import Mock, patch

from rainmapper_core import mushroom_map_assistant as api


class MapBridgeTests(unittest.TestCase):
    def setUp(self):
        self.channel = api.Channel()
        self.enterContext(patch.object(api, "channel", self.channel))
        self.enterContext(patch.dict(api.os.environ, RAINMAPPER_MAP_ASSISTANT_TOKEN="t"*43))
        self.user = {"username":"test", api.PERMISSION:True, api.reads.observations.PERMISSION:True, api.reads.sites.PERMISSION:True}
        self.handler = Mock(headers={}, wfile=io.BytesIO())
        self.handler.require_authentication.return_value = self.user
        self.handler.assistant_session.return_value = self.user.copy()
        self.handler.read_request_body.return_value = api.encode({"lang":"es","text":"¿Cuándo?"})

    def test_availability_is_read_only_and_rechecks_access(self):
        with patch.object(self.channel, "online", side_effect=[False, True]) as online:
            for expected in [False, True]:
                api.serve(self.handler, "warmup")
                status, body = self.handler.send_bytes.call_args.args[:2]
                self.assertEqual(status, 200)
                self.assertIs(json.loads(body)["online"], expected)
            for user, code in [({api.PERMISSION:False}, 403), (None, 401)]:
                self.handler.assistant_session.return_value = user
                api.serve(self.handler, "warmup")
                self.assertEqual(self.handler.send_bytes.call_args.args[0], code)
            self.assertEqual(online.call_count, 2)
        self.handler.require_authentication.assert_not_called()
        self.assertIsNone(self.channel.current)

    def test_denied_before_communication(self):
        self.handler.auth_credentials.return_value = ("invalid", "")
        api.serve(self.handler, "poll")
        self.assertEqual(self.handler.send_bytes.call_args.args[0], 403)
        self.user[api.PERMISSION] = False
        api.serve(self.handler, "interpret")
        self.assertEqual(self.handler.send_bytes.call_args.args[0], 403)
        with patch.object(api, "token", return_value=""):
            api.serve(self.handler, "interpret")
            self.assertEqual(self.handler.send_bytes.call_args.args[0], 404)
        self.handler.read_request_body.assert_not_called()

    def test_lost_poll_does_not_wait_for_inference(self):
        with patch.object(api, "ACCEPT_SECONDS", .05), ThreadPoolExecutor(1) as pool:
            poll = pool.submit(self.channel.poll, False)
            api.serve(self.handler, "interpret")
            turn = poll.result(timeout=1)
        self.assertEqual(self.handler.send_bytes.call_args.args[0], 503)
        self.assertIsNone(self.channel.current)
        with self.assertRaises(api.Failure) as failure:
            self.channel.exchange(turn.ticket, {"accepted":True})
        self.assertEqual(failure.exception.status, 409)

    def test_read_errors_preserve_only_known_reasons_and_release_the_turn(self):
        for code, reason, expected in [
                (400, "unknown_species", "unknown_species"), (400, "no_records", "no_records"),
                (400, "unknown_place", "unknown_place"), (400, "private", "invalid_parameters"),
                (403, "forbidden", "mapAccess"), (503, "source_unavailable", "source_unavailable")]:
            with self.subTest(reason=reason), ThreadPoolExecutor(1) as pool, \
                    patch.object(api.reads, "dispatch", return_value=(code, {"error":reason, "extra":"private"})):
                task = pool.submit(api.serve, self.handler, "interpret")
                turn = self.channel.poll(True)
                self.channel.exchange(turn.ticket, {"accepted":True})
                with self.assertRaises(api.Failure) as failure:
                    self.channel.exchange(turn.ticket, {"read":"records","params":{"species":"test"}})
                self.assertEqual(failure.exception.status, 409)
                task.result(timeout=1)
                status, body = self.handler.send_bytes.call_args.args[:2]
                details = {"species":"test"} if reason == "unknown_species" else {}
                self.assertEqual((status, json.loads(body)), (code, {"error":expected, **details}))
                self.assertIsNone(self.channel.current)

    def test_timeout_after_acceptance_is_not_an_offline_mac(self):
        for streamed in (False, True):
            with ThreadPoolExecutor(1) as pool, patch.object(api.reads, "dispatch", return_value=(200, {})):
                task = pool.submit(api.serve, self.handler, "interpret")
                turn = self.channel.poll(True)
                self.channel.exchange(turn.ticket, {"accepted":True})
                if streamed:
                    self.channel.exchange(turn.ticket, {"read":"observations","params":{}})
                    self.channel.exchange(turn.ticket, {"evidence":"2 registros"})
                self.channel.exchange(turn.ticket, {"error":"timeout"})
                task.result(timeout=1)
                if streamed:
                    result = json.loads(self.handler.wfile.getvalue().splitlines()[-1])
                    self.assertEqual(result["plan"]["args"]["texto"], "2 registros")
                else:
                    status, payload = self.handler.send_bytes.call_args.args[:2]
                    self.assertEqual((status, json.loads(payload)), (504, {"error":"timeout"}))

    def test_one_turn_and_revocation_after_evidence(self):
        with patch.object(api.reads, "dispatch", return_value=(200, {"registros":2})), ThreadPoolExecutor(1) as pool:
            task = pool.submit(api.serve, self.handler, "interpret")
            turn = self.channel.poll(True)
            self.assertNotIn(b"username", turn.body)
            with self.assertRaises(api.Failure) as busy:
                self.channel.start("interpret", b"")
            self.assertEqual(busy.exception.status, 429)
            self.channel.exchange(turn.ticket, {"accepted":True})
            reply = self.channel.exchange(turn.ticket, {"read":"records","params":{}})
            self.assertEqual(json.loads(reply), {"registros":2})
            self.channel.exchange(turn.ticket, {"evidence":"2 registros"})
            self.handler.assistant_session.return_value[api.reads.observations.PERMISSION] = False
            self.channel.exchange(turn.ticket, {"result":{"plan":{"tool":"lectura"}}})
            task.result(timeout=1)
        self.assertEqual([json.loads(r) for r in self.handler.wfile.getvalue().splitlines()],
                         [{"evidence":"2 registros"},{"error":"mapAccess"}])
        self.assertIsNone(self.channel.current)

    def test_origin_is_used_only_by_ha_for_authorized_observation_counts(self):
        point = [2.12,41.37]
        params = dict(year=2026, radius=100)
        rows = [dict(date="2026-09-10", species_id="a", abundance="normal", coordinates=c)
                for c in (point, [0,42], None)]
        snapshot = dict(records=dict(enumerate(rows)),names={"a":"Species"},abundance_favorable={"normal":True})
        query = api.urlencode(params)
        self.assertEqual(api.reads.dispatch("observations",query,self.user,False)[0],400)
        for invalid in ([True,42], [2,99], [1], None):
            self.assertEqual(api.reads.dispatch("observations",query,self.user,False,
                                                assistant=True,point=invalid)[0],400)
        self.handler.read_request_body.return_value = api.encode(dict(lang="es", text="100 km", point=point))
        with patch.object(api.reads.observations,"snapshot",return_value=snapshot), ThreadPoolExecutor(1) as pool:
            task = pool.submit(api.serve, self.handler, "interpret")
            turn = self.channel.poll(True)
            self.assertEqual(json.loads(turn.body), {"lang":"es","text":"100 km"})
            self.channel.exchange(turn.ticket, {"accepted":True})
            reply = self.channel.exchange(turn.ticket, {"read":"observations","params":params})
            self.channel.exchange(turn.ticket, {"result":{"plan":{"tool":"lectura"}}})
            task.result(timeout=1)
            self.assertEqual(json.loads(reply)["recuentos"], [["Species",1,1]])
            self.assertNotIn(b"41.37", reply)
            self.assertNotIn(b"2.12", reply)

    def test_map_does_not_apply_legacy_mcp_aliases(self):
        row = dict(species_id="boletus_edulis", scientific_name="Boletus edulis",
                   common_names=["Edulis"],phenology={"main_months":[],"secondary_months":[]})
        with patch.object(api.reads, "installed", return_value={"species_profiles":[row]}):
            for name in ("cep", "ceps"):
                with self.assertRaises(api.reads.Clarify):
                    api.reads.seasons(name,catalog_only=True)
                self.assertIn("boletus_edulis",api.reads.seasons(name)["perfiles"])
            row["common_names"] = ["Cep"]
            self.assertIn("boletus_edulis",api.reads.seasons("cep",catalog_only=True)["perfiles"])

    def test_findings_use_nearest_presence_in_each_area_and_respect_dates(self):
        def row(i, area, lon, abundance="normal", day="2026-10-15"):
            return dict(id=str(i), habitat={"area_id":area}, area=area,
                        coordinates=[lon,42], abundance=abundance, date=day)
        rows = [row(1,"A",2.3),row(2,"A",2.2),row(3,"B",2.1,"very_scarce"),
                row(4,"C",2.01,"absent"),row(5,"D",2.02,"pending"),row(6,None,2.1),
                row(7,"E",3.1),row(8,"F",2.02,day="2025-10-15"),row(9,"G",2,day="2026-11-15")]
        data = {"points":{"s":rows},"revision":"r","names":{"s":"test"}}
        params = dict(year=2026,month=10,species="test",radius=50,point=[2,42])
        with patch.object(api.reads, "seasons", return_value={"perfiles":{"s":[]}}), \
                patch.object(api.reads.observations, "snapshot", return_value=data):
            status, result = api.reads.findings(api.encode(params), self.user)
            self.assertEqual((status,result["zonas"],result["sin_zona"]), (200,2,1))
            self.assertEqual([r["id"] for r in result["puntos"]], ["3","2"])
            for changes in (dict(place="Vic"),dict(point=[True,42]),dict(point=[1,95]),dict(radius=201)):
                self.assertEqual(api.reads.findings(api.encode(params|changes), self.user)[0], 400)
            self.assertEqual(api.reads.findings(api.encode(params), {api.PERMISSION:True})[0], 403)
