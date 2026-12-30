"""Local-only checks against Rainmapper's actual HTTP dispatch and a synthetic account."""
from datetime import date
from email.message import Message
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from assistant.map import connect, queries, rainmapper_read as api
from rainmapper_core import mushroom_map_read as reads, mushroom_read_forecast as weekly
from rainmapper_core import mushroom_map_observations as observations
from tests import test_mushroom_prediction_map as routes


class ReadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        routes.PredictionMapRouteTests.setUpClass()
        cls.web = routes.PredictionMapRouteTests.web

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.devices = {}
        self.user = {"username": "unit", "password": "pbkdf2_sha256$test",
                     "can_use_observations_map": "true", "can_use_prediction_map": "false"}
        self.enterContext(patch.object(api, "SESSION", root / "session.json"))
        self.enterContext(patch.object(api, "homeassistant", return_value=("ha", "127.0.0.1")))
        self.enterContext(patch.object(self.web, "read_users", return_value={"unit": self.user}))
        self.enterContext(patch.object(self.web, "read_devices", return_value=self.devices))
        self.writes = self.enterContext(patch.object(self.web, "write_devices"))
        self.enterContext(patch.object(self.web, "verify_password", return_value=True))
        self.http = self.enterContext(patch.object(api.http.client, "HTTPConnection")).return_value
        self.http.request.side_effect = self.dispatch
        self.enterContext(patch.object(observations, "_cache", None))
        self.enterContext(patch.object(observations.mushroom_paths, "mushroom_data_dir", return_value=root))
        self.enterContext(patch.object(observations.mushroom_known_sites, "persistent_path", return_value=root/"sites.json"))
        row = dict(observation_id="oid", species_id="sp", observer={"name": "private name"},
                   location={"lat": 41, "lon": 2}, observed_at="2026-01-01")
        (root/"mushroom_observations.json").write_text(json.dumps({"observations": [row]}))
        self.routes = []

    def dispatch(self, method, path, body="", headers=None):
        self.routes.append((method, path))
        handler = self.web.RainmapperHandler.__new__(self.web.RainmapperHandler)
        handler.path, handler.command = path, method
        handler.server = SimpleNamespace(rainmapper_listener_role="web")
        handler.headers = {**headers, "Content-Length": str(len(body))}
        handler.rfile = io.BytesIO(body.encode())

        def respond(status, raw, mime, *args):
            response = SimpleNamespace(headers=Message(), status=status, length=len(raw), read=io.BytesIO(raw).read)
            response.headers["Content-Type"] = mime
            self.http.getresponse.return_value = response

        handler.send_bytes = respond
        if method == "POST":
            self.assertEqual(path, "/auth/login")
            handler.do_POST()
        else:
            self.assertEqual(method, "GET")
            self.assertIn(path.split("?", 1)[0], api.LIMITS)
            handler.do_GET()

    def enroll(self):
        with patch("builtins.input", return_value="unit"), patch("getpass.getpass", return_value="fake"), patch("builtins.print"):
            connect.connect()
        self.assertEqual(api.SESSION.stat().st_mode & 0o777, 0o600)
        self.assertEqual(set(json.loads(api.SESSION.read_bytes())), {"device_id", "session_token", "peer_id"})
        self.assertEqual(len(self.devices), 1)

    def test_one_login_then_only_two_get_routes_and_no_private_fields(self):
        self.enroll()
        with patch("builtins.input", side_effect=AssertionError), patch("builtins.print"):
            connect.connect()
        self.assertEqual(api.consult(api.SPECIES), {
            "ok": True, "fuente": "Rainmapper", "predicciones_incluidas": False, "total_observaciones": 1,
            "especies": [{"especie": "sp", "observaciones": 1, "favorables": 0}],
        })
        self.assertEqual(self.routes, [("POST", "/auth/login"), ("GET", api.STATUS),
                                      ("GET", api.STATUS), ("GET", api.SPECIES)])
        self.assertEqual(self.writes.call_count, 4)  # enrollment and last_seen_at for each GET

    def test_free_session_reports_missing_grant_and_recovers_without_login(self):
        self.user.update(role="free", can_use_observations_map="false", name="private", email="private@example.org")
        self.enroll()
        self.assertEqual(api.STATUS, "/auth/session")
        self.assertEqual(api.consult(api.STATUS), {
            "ok": True, "fuente": "Rainmapper", "predicciones_incluidas": False,
            "mapa_prediccion": False, "historico": False, "observaciones": False,
        })
        self.assertIn("Observation map access", api.consult(api.SPECIES)["error"])
        with patch("builtins.input", side_effect=AssertionError), patch("builtins.print") as output:
            connect.connect()
            output.assert_any_call(api.OBSERVATION_HELP)
        self.user["can_use_observations_map"] = "true"
        self.assertTrue(api.consult(api.STATUS)["observaciones"])
        self.assertTrue(api.consult(api.SPECIES)["ok"])
        self.assertEqual(self.routes.count(("POST", "/auth/login")), 1)

    def test_permissions_reject_incomplete_or_unverified_sessions(self):
        for data in ({"ok": False, "user": self.user}, {"ok": True, "user": {}},
                     {"ok": True, "user": self.user}, {"ok": True, "user": None}):
            with self.assertRaises(ValueError):
                api.permissions(data)

    def test_revocation_and_denials_do_not_replay_results(self):
        self.enroll()
        self.assertTrue(api.consult(api.SPECIES)["ok"])
        self.user["can_use_observations_map"] = "false"
        self.assertFalse(api.consult(api.SPECIES)["ok"])
        self.devices.clear()
        self.assertFalse(api.consult(api.STATUS)["ok"])
        self.assertEqual(sum(m == "POST" for m, _ in self.routes), 1)

    def test_closed_when_missing_busy_misconfigured_or_wrong_peer(self):
        self.assertFalse(api.consult(api.STATUS)["ok"])
        self.http.request.assert_not_called()
        self.enroll()
        self.http.request.reset_mock()
        with api.session():
            self.assertFalse(api.consult(api.STATUS)["ok"])
        with patch.object(api, "homeassistant", return_value=("other", "127.0.0.1")):
            self.assertFalse(api.consult(api.STATUS)["ok"])
        for path in (api.BASE + "/queries", api.BASE + "/observations/points", "/auth/login", "https://example.org"):
            self.assertFalse(api.consult(path)["ok"])
        api.SESSION.chmod(0o644)
        self.assertFalse(api.consult(api.STATUS)["ok"])
        self.http.request.assert_not_called()

    def test_invalid_or_excessive_response(self):
        for status, length, mime in [(302, 1, "application/json"), (200, 4097, "application/json"),
                                     (200, 1, "text/html")]:
            response = SimpleNamespace(status=status, headers=Message(), length=length)
            response.headers["Content-Type"] = mime
            with self.assertRaises((api.Unavailable, ValueError)):
                api.receive(response, 4096)
        for row in [dict(name="x", count=0, favorable_count=1), dict(name="x", count=True, favorable_count=1),
                    dict(name="x\nprivate", count=1, favorable_count=1)]:
            with self.assertRaises(ValueError):
                api.counts({"species": [row]})

    def test_records_filtered_detail_and_revocation(self):
        root = api.SESSION.parent
        base = dict(species_id="cantharellus_lutescens", flush_abundance="scarce",
                    observer={"name": "private name"}, altitude={"meters": 530},
                    observed_at="2025-11-10", location={"lat": 41.0001, "lon": 2},
                    site_context={"observed_host_ids": ["pinus"]})
        rows = [dict(base, observation_id="secret0"),
                dict(base, observation_id="secret1", location={"lat": 42, "lon": 2}),
                dict(base, observation_id="secret2", observed_at="2025-10-10"),
                dict(base, observation_id="secret3", location={})]
        (root/"mushroom_observations.json").write_text(json.dumps({"observations": rows}))
        (root/"mushroom_reference_catalogs.json").write_text(json.dumps({"catalogs": {
            "observation_flush_abundance": [{"id": "scarce", "prediction_favorable": 1}]}}))
        self.enroll()
        origin = dict(municipio="Centro", lat=41, lon=2, referencia="IGN")
        with patch.object(queries, "municipality", return_value=origin):
            payload = queries.records("camagrocs", "Centro", 10, 2025, 11, True)
        self.assertEqual(self.routes[-3][1], api.SPECIES)
        self.assertTrue(self.routes[-2][1].startswith(api.POINTS+"?"))
        self.assertTrue(self.routes[-1][1].startswith(api.DETAIL+"?"))
        self.assertEqual(payload["favorables"], 1)
        self.assertEqual(payload["sin_posicion_excluidas_antes_de_filtrar"], 1)
        self.assertEqual(payload["por_mes"], {11: 1})
        self.assertEqual(payload["habitat_del_primer_registro_mostrado"]["hospedadores"], ["pinus"])
        self.assertNotRegex(json.dumps(payload), "secret|private|41.0001|coordinates|observer|has_photo")
        self.assertEqual(queries.records("camagroc", anio=2024)["registros"], 0)
        self.user["can_use_observations_map"] = "false"
        self.assertFalse(queries.run(queries.records, "camagrocs")["ok"])

    def test_typed_queries_use_authorized_handler_and_recheck_grants(self):
        self.enroll()
        place = dict(municipio="Centro", codigo_ign="01234567890", edicion="2026")
        self.enterContext(patch.object(queries, "municipality", return_value=place))
        self.enterContext(patch.object(reads, "municipality", return_value=place))
        self.enterContext(patch.object(reads, "calendar", return_value=(date(2026, 12, 9), "Europe/Madrid")))
        weather = self.enterContext(patch.object(reads, "weather", return_value={
            "desde": "2026-12-02", "hasta": "2026-12-08", "estaciones": [], "estado": "sin_datos", "dias": 7}))
        forecast = self.enterContext(patch.object(weekly, "forecast", return_value={"estado": "sin_publicacion"}))
        self.assertIn("Prediction access", queries.run(queries.forecast, "Centro", 10, "hoy")["error"])
        self.assertIn("Historical", queries.run(queries.weather, "Centro", 7, "2026-12-08")["error"])
        weather.assert_not_called()
        forecast.assert_not_called()
        self.assertEqual(queries.weather("Centro")["estado"], "sin_datos")
        self.user.update(can_use_prediction_map="true", can_use_historical_map="true")
        self.assertEqual(queries.weather("Centro", 7, "2026-12-08")["estaciones"], [])
        self.assertEqual(queries.forecast("Centro", 30, "demà", "camagrocs")["estado"], "sin_publicacion")
        forecast.assert_called_once_with(date(2026, 12, 9), date(2026, 12, 10), "cantharellus_lutescens", place, 30)
        self.user.update(can_use_observations_map="false")
        self.assertFalse(queries.run(queries.forecast, "Centro", 30, "mañana")["ok"])
        self.assertEqual(self.routes[-1], ("GET", api.STATUS))

    def test_request_budget_unknown_parameter_and_old_version(self):
        self.enroll()
        with api.client() as get:
            for _ in range(3):
                get(api.STATUS)
            with self.assertRaises(ValueError):
                get(api.STATUS)
        with api.client() as get, self.assertRaises(ValueError):
            get(api.WEATHER, url="http://invalid")
        self.http.request.side_effect = None
        self.http.getresponse.return_value = SimpleNamespace(status=404)
        with api.client() as get, self.assertRaisesRegex(api.Unavailable, "aún no ofrece"):
            get(api.WEATHER, days=7)

    def test_timeout_does_not_mean_no_observations(self):
        self.enroll()
        self.http.request.reset_mock()
        self.http.request.side_effect = TimeoutError("do not expose")
        self.assertEqual(queries.run(queries.records, "camagrocs"), {"ok": False, "error": api.OFFLINE})
        self.http.request.assert_called_once()
        self.http.request.side_effect = self.dispatch
        self.assertTrue(api.consult(api.STATUS)["ok"])
