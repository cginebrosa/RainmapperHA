"""Contract and real handler dispatch tests, without user data, GIS or jobs."""

from __future__ import annotations

import importlib.util
import io
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from rainmapper_core import mushroom_prediction_map as contract

ROOT = Path(__file__).resolve().parents[1]


def request(**changes):
    return {"contract": contract.CONTRACT_ID, "request_id": "test_request_0001",
            "point": {"lat": 42.0, "lon": 1.9}, "start_date": "2026-09-12",
            "horizon_days": 7, "history_days": 30, "species_ids": [], **changes}


class PredictionMapContractTests(unittest.TestCase):
    def test_observation_trace_request_is_bounded(self):
        value = request(observation_id='obs-a', species_ids=['amanita_caesarea'])
        self.assertEqual(contract.parse_request(json.dumps(value).encode())['observation_id'], 'obs-a')
        for species in ([], ['amanita_caesarea', 'lactarius_deliciosus']):
            parsed = contract.parse_request(json.dumps({**value, 'species_ids':species}).encode())
            self.assertEqual(parsed['species_ids'], species)
            self.assertEqual(parsed['observation_id'], 'obs-a')
        for changes in ({'observation_id':''}, {'observation_id':'x'*257}, {'observation_id':['x']}):
            with self.assertRaises(ValueError):
                contract.parse_request(json.dumps({**value, **changes}).encode())

    def test_model_error_is_bounded_and_cannot_accompany_predictions(self):
        req = request()
        result = contract.prediction_result(req)
        result.update(execution={'mode': 'local'}, model_status='unavailable', model_error='quality_read_limit')
        contract.validate_result(result, req)
        for value in ('/private/exception', 'x'*5000, {}, None):
            with self.subTest(value=str(value)[:40]), self.assertRaisesRegex(ValueError, 'invalid_result_model_error'):
                contract.validate_result({**result, 'model_error': value}, req)
        with self.assertRaisesRegex(ValueError, 'invalid_result_model_error'):
            contract.validate_result({**result, 'species': [{'probabilities': [.9]}]}, req)

    def test_calendar_timezone_is_validated_and_bound_to_response(self):
        for zone in ('Europe/Madrid','Atlantic/Canary','UTC'):
            req=contract.parse_request(json.dumps(request(calendar_timezone=zone)).encode())
            result=contract.demo_result(req)
            result['execution']={'mode':'local'}
            contract.validate_result(result,req)
            result['calendar_timezone']='Pacific/Honolulu'
            with self.assertRaisesRegex(ValueError,'invalid_result_calendar_timezone'):
                contract.validate_result(result,req)
        for zone in (None,True,{},'', 'x'*65, '../UTC','/etc/passwd','Not/AZone'):
            with self.subTest(zone=zone),self.assertRaisesRegex(ValueError,'invalid_calendar_timezone'):
                contract.parse_request(json.dumps(request(calendar_timezone=zone)).encode())

    def test_valid_request_does_not_create_an_area(self):
        parsed = contract.parse_request(json.dumps(request()).encode())
        self.assertEqual(parsed, request())
        self.assertNotIn("area_id", parsed)

    def test_reject_invalid_or_unbounded_inputs(self):
        cases = [
            {"horizon_days": 15}, {"horizon_days": True}, {"history_days": 365},
            {"start_date": "2026-02-30"}, {"start_date": "20260912"},
            {"point": {"lat": float("nan"), "lon": 0}},
            {"point": {"lat": 10 ** 500, "lon": 0}},
            {"point": {"lat": True, "lon": 0}},
            {"point": {"lat": 91, "lon": 0}},
            {"point": {"lat": 40, "lon": 181}},
            {"point": {"lat": 40, "lon": 1, "url": "file:///private"}},
            {"species_ids": ["a"] * 33}, {"species_ids": ["a", "a"]},
            {"species_ids": ["../../file"]}, {"request_id": "<script>"},
            {"contract": "area_predictor_v1"}, {"area_id": "existing_site"},
            {"execution":"automatic"}, {"execution":True},
        ]
        for changes in cases:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                contract.parse_request(json.dumps(request(**changes)).encode())
        for raw in (b"{", b"null", b"[]", b"\xff", b" " * (contract.MAX_REQUEST_BYTES + 1)):
            with self.subTest(raw=raw[:10]), self.assertRaises(ValueError):
                contract.parse_request(raw)

    def test_demo_is_small_explicit_and_preserves_missing_values(self):
        result = contract.demo_result(request())
        self.assertEqual(result["data_mode"], "simulation")
        self.assertFalse(result["provenance"]["scientifically_validated"])
        self.assertEqual(len(result["dates"]), 7)
        self.assertIsNone(result["species"][1]["probabilities"][2])
        self.assertEqual(result["species"][2]["status"], "no_model")
        self.assertLess(len(contract.encode_result(result)), 2048)
        self.assertNotIn("forecast", result)

    def test_individual_permission_is_explicit_for_every_role(self):
        self.assertFalse(contract.can_access(None))
        for role in ("free", "basic", "pro", "admin"):
            for value in (None, False, "true", 1):
                self.assertFalse(contract.can_access({"role": role, contract.PERMISSION: value}))
            self.assertTrue(contract.can_access({"role": role, contract.PERMISSION: True}))


class PredictionMapRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("prediction_map_web_test", ROOT / "rainmapper-app/app/web_server.py")
        cls.web = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.web)
        cls.web.MAPLIBRE_VIEWER_ASSETS_PATH = ROOT / "rainmapper_core/viewers/maplibre-viewer"

    def handler(self, path, *, user=None, body=None):
        handler = self.web.RainmapperHandler.__new__(self.web.RainmapperHandler)
        handler.path = path
        handler.server = SimpleNamespace(rainmapper_listener_role="web")
        handler.authenticated_user = mock.Mock(return_value=user)
        handler.send_bytes = mock.Mock()
        raw = json.dumps(body).encode() if body is not None else b""
        handler.headers = {"Content-Length": str(len(raw))}
        handler.rfile = io.BytesIO(raw)
        handler.command = "POST" if body is not None else "GET"
        return handler

    def response(self, handler):
        args = handler.send_bytes.call_args.args
        return args[0], json.loads(args[1])

    def test_wait_only_after_authorization_and_rechecks_after_waking(self):
        from rainmapper_core.mushroom_map_queries import QueryBroker
        broker = QueryBroker()
        self.addCleanup(broker.close)
        broker.worker_poll("worker-A")
        key = broker.submit("alice", request(execution="worker"))["query_id"]
        url = contract.API_PATH + "/queries/" + key
        user = {"username": "alice", contract.PERMISSION: True}
        with mock.patch.object(self.web.mushroom_prediction_map_ui, "_broker", broker), \
             mock.patch.object(broker, "wait_for_result", return_value=True) as wait:
            legacy = self.handler(url, user=user)
            legacy.do_GET()
            self.assertEqual(self.response(legacy)[0], 202)
            other = self.handler(url+"?wait=1", user={**user, "username": "bob"})
            other.do_GET()
            self.assertEqual(self.response(other)[0], 404)
            wait.assert_not_called()
            revoked = self.handler(url+"?wait=1", user=user)
            changed = dict(user)
            revoked.authenticated_user.return_value = changed
            def revoke(*args):
                changed[contract.PERMISSION] = False
                return True
            wait.side_effect = revoke
            revoked.do_GET()
            wait.assert_called_once_with("alice", key)
            self.assertEqual(self.response(revoked)[0], 403)

    def test_history_permission_defaults_off_and_independent_routes(self):
        from rainmapper_core import mushroom_map_history as history
        from tests.test_mushroom_map_history import request as history_request
        from rainmapper_core.mushroom_map_queries import QueryBroker
        for role in ('free','basic','pro','admin'):
            self.assertFalse(self.web.user_auth_payload({'role':role,'username':'test'})[history.PERMISSION])
            self.assertEqual(self.web.default_user_permission(role,history.PERMISSION),'false')
        isolated=QueryBroker()
        isolated.local_ready=True
        ui=self.web.mushroom_prediction_map_ui
        with mock.patch.object(ui,'_broker',isolated):
            user={'username':'test',contract.PERMISSION:True}
            denied=self.handler(contract.API_PATH+'/queries',user=user,body=history_request())
            denied.do_POST();self.assertEqual(self.response(denied)[0],403)
            user={**user,history.PERMISSION:True}
            allowed=self.handler(contract.API_PATH+'/queries',user=user,body=history_request())
            allowed.do_POST();code,body=self.response(allowed);self.assertEqual(code,202)
            status=self.handler(contract.API_PATH+'/queries/'+body['query_id'],user={**user,history.PERMISSION:False})
            status.do_GET();self.assertEqual(self.response(status)[0],403)
            only_history=self.handler(contract.API_PATH+'/capabilities',user={'username':'test',history.PERMISSION:True})
            only_history.do_GET();code,body=self.response(only_history)
            self.assertEqual(code,200);self.assertTrue(body[history.PERMISSION]);self.assertFalse(body[contract.PERMISSION])

    def test_observations_permission_gates_every_read_and_defaults_off(self):
        import mushroom_prediction_map_ui as ui
        from rainmapper_core import mushroom_map_observations as overlay
        for role in ('admin','pro','basic','free'):
            self.assertFalse(self.web.user_auth_payload({'username':'test','role':role})[overlay.PERMISSION])
        with mock.patch.object(overlay,'response',return_value={'species':[]}) as read, \
                mock.patch.object(overlay,'photo',return_value=b'jpeg') as photo:
            for action in ('species','points','detail','photo'):
                path=contract.API_PATH+'/observations/'+action
                for user in (None,{'username':'test','role':'admin'}, {'username':'test',contract.PERMISSION:True}):
                    handler=self.handler(path,user=user);handler.do_GET()
                    self.assertIn(self.response(handler)[0],(401,403))
                read.assert_not_called()
                photo.assert_not_called()
            handler=self.handler(contract.API_PATH+'/observations/points?species_id=sp&revision=rev',user={'username':'test',overlay.PERMISSION:True})
            handler.do_GET();self.assertEqual(self.response(handler)[0],200)
            read.assert_called_once_with('points',{'species_id':'sp','revision':'rev'},owner=None,include_sites=False)
            handler=self.handler(contract.API_PATH+'/observations/photo?id=o&revision=rev&size=thumb',user={'username':'test',overlay.PERMISSION:True})
            handler.do_GET()
            photo.assert_called_once_with({'id':'o','revision':'rev','size':'thumb'},owner=None)
            self.assertEqual(handler.send_bytes.call_args.args[2],'image/jpeg')
            self.assertIn('private, no-store',handler.send_bytes.call_args.args[3]['Cache-Control'])
        with mock.patch.object(ui,'broker') as broker:
            handler=self.handler(contract.API_PATH+'/capabilities',user={'username':'test',overlay.PERMISSION:True})
            handler.do_GET();self.assertTrue(self.response(handler)[1][overlay.PERMISSION]);broker.assert_not_called()

    def test_known_sites_requires_independent_permission_and_never_creates_jobs(self):
        from rainmapper_core import mushroom_map_known_sites as overlay
        import mushroom_prediction_map_ui as ui
        path = contract.API_PATH + '/known-sites'
        with mock.patch.object(overlay, 'response', return_value=b'{"type":"FeatureCollection","features":[]}') as read, \
                mock.patch.object(ui, 'broker') as broker:
            for user in (None, {'username':'test','role':'admin'}, {'username':'test',contract.PERMISSION:True},
                         {'username':'test','can_use_observations_map':True}, {'username':'test',overlay.PERMISSION:False}):
                handler = self.handler(path, user=user); handler.do_GET()
                self.assertIn(self.response(handler)[0], (401, 403))
            read.assert_not_called()
            user = {'username':'test',overlay.PERMISSION:True}
            handler = self.handler(path, user=user); handler.do_GET()
            self.assertEqual(self.response(handler)[0], 200)
            self.assertIn('private, no-store', handler.send_bytes.call_args.args[3]['Cache-Control'])
            read.assert_called_once_with()
            handler = self.handler(path, user=user, body={}); handler.do_POST()
            self.assertEqual(self.response(handler)[0], 405)
            broker.assert_not_called()

    def test_observations_mobile_setting_defaults_off(self):
        import os
        for configured in ('false','true'):
            with mock.patch.dict(os.environ,{'RAINMAPPER_MAPLIBRE_OBSERVATIONS_MOBILE_ENABLED':configured}):
                handler=self.handler('/protected/maplibre/config.js',user={'username':'test'})
                handler.do_GET()
                self.assertIn(('"observationsMobileEnabled": '+configured).encode(),handler.send_bytes.call_args.args[1])

    def test_assistant_assets_only_in_explicit_local_demo(self):
        import os
        for version, flag, allowed in (("local-ha-ui", "false", False), ("0.2.343", "true", False),
                                       ("local-ha-ui", "true", True)):
            with mock.patch.dict(os.environ, RAINMAPPER_APP_VERSION=version, RAINMAPPER_MAP_ASSISTANT_DEMO=flag):
                for prefix in ("/protected/maplibre/", contract.VIEWER_PATH + "/"):
                    config = self.handler(prefix + "config.js")
                    config.do_GET()
                    data = config.send_bytes.call_args.args[1]
                    self.assertEqual(b'"assistantDemo": true' in data, allowed)
                    self.assertNotIn(b'assistantLocalVoice', data)
                    self.assertNotIn(b'assistantLocalQwen', data)
                    for asset in ("assistant.js", "assistant.css", "assistant-demo.js",
                                  "assistant-labels.js", "assistant-voice.js", "assistant-places.js", "assistant-private.js"):
                        handler = self.handler(prefix + asset)
                        handler.do_GET()
                        self.assertEqual(handler.send_bytes.call_args.args[0],
                                         200 if allowed and asset != "assistant-private.js" else 404)

    def test_assistant_capabilities_are_separate_from_map_data(self):
        import mushroom_prediction_map_ui as ui
        key = "can_use_map_assistant"
        user = {"username": "unit", key: True}
        with mock.patch.object(ui, "broker") as broker:
            handler = self.handler(contract.API_PATH + "/capabilities", user=user)
            handler.do_GET()
            status, payload = self.response(handler)
            self.assertEqual(status, 200)
            self.assertTrue(payload[key])
            for other in (contract.PERMISSION, "can_use_historical_map", "can_use_observations_map"):
                self.assertFalse(payload[other])
            for action in ("/known-sites", "/observations/species", "/queries/123"):
                handler = self.handler(contract.API_PATH + action, user=user)
                handler.do_GET()
                self.assertEqual(self.response(handler)[0], 403)
            handler = self.handler(contract.API_PATH + "/queries", user=user, body=request())
            handler.do_POST()
            self.assertEqual(self.response(handler)[0], 403)
            broker.assert_not_called()
        for other in (contract.PERMISSION, "can_use_historical_map", "can_use_observations_map"):
            handler = self.handler(contract.API_PATH + "/capabilities", user={other: True, key: "true"})
            handler.do_GET()
            self.assertFalse(self.response(handler)[1][key])

    def test_only_permitted_viewer_opens_map_activity_window(self):
        from rainmapper_core.mushroom_map_queries import QueryBroker, MAP_IDLE_CAPABILITY
        from rainmapper_core import mushroom_map_observations as observations
        ui = self.web.mushroom_prediction_map_ui
        isolated = QueryBroker()
        isolated.worker_poll("worker-A", capabilities=[MAP_IDLE_CAPABILITY])
        with mock.patch.object(ui, "_broker", None):
            self.assertFalse(ui.map_idle_heartbeat("worker-A"))
            self.assertIsNone(ui._broker)
        with mock.patch.object(ui, "_broker", isolated):
            for user in (None, {"role":"free"}, {"username":"test", observations.PERMISSION:True},
                         {"username":"test", "can_use_map_assistant":True}):
                self.handler(contract.API_PATH + "/capabilities", user=user).do_GET()
                self.assertTrue(ui.map_idle_heartbeat("worker-A"))
            self.handler(contract.API_PATH + "/capabilities", user={"username":"test", contract.PERMISSION:True}).do_GET()
            self.assertFalse(ui.map_idle_heartbeat("worker-A"))

    def test_capabilities_authorization_and_revocation(self):
        for user, status in ((None, 401), ({"role": "free", contract.PERMISSION: True}, 200),
                             ({"role": "admin"}, 403),
                             ({"role": "admin", contract.PERMISSION: True}, 200)):
            with self.subTest(user=user):
                handler = self.handler(contract.API_PATH + "/capabilities", user=user)
                handler.do_GET()
                self.assertEqual(self.response(handler)[0], status)
        handler.authenticated_user.return_value = {"role": "free"}
        handler.do_GET()
        self.assertEqual(self.response(handler)[0], 403)

    def test_demo_and_real_endpoint_never_launch_jobs(self):
        with mock.patch.object(self.web.mushroom_worker_jobs, "create_predictor_job") as launch:
            demo = self.handler(contract.API_PATH + "/demo", user={"username": "test", "role": "admin", contract.PERMISSION: True}, body=request())
            demo.do_POST()
            self.assertEqual(self.response(demo)[1]["data_mode"], "simulation")
            self.assertIn("no-store", demo.send_bytes.call_args.args[3]["Cache-Control"])
            real = self.handler(contract.API_PATH + "/queries", user={"username": "test", "role": "admin", contract.PERMISSION: True}, body=request())
            real.do_POST()
            self.assertEqual(self.response(real)[0], 503)
            launch.assert_not_called()

    def test_demo_checks_auth_and_rejects_oversize_before_reading(self):
        handler = self.handler(contract.API_PATH + "/demo", body=request())
        handler.do_POST()
        self.assertEqual(self.response(handler)[0], 401)
        handler = self.handler(contract.API_PATH + "/demo", user={"username": "test", "role": "admin", contract.PERMISSION: True}, body=request())
        handler.headers["Content-Length"] = str(contract.MAX_REQUEST_BYTES + 1)
        handler.do_POST()
        self.assertEqual(self.response(handler)[0], 413)
        self.assertEqual(handler.rfile.tell(), 0)

    def test_training_membership_requires_observations_permission(self):
        user = {'username':'test', contract.PERMISSION: True}
        payload = request(observation_id='obs-a', species_ids=['demo_a'])
        handler = self.handler(contract.API_PATH+'/demo', user=user, body=payload)
        handler.do_POST()
        self.assertEqual(self.response(handler)[0], 403)
        from rainmapper_core import mushroom_map_observations
        user[mushroom_map_observations.PERMISSION] = True
        handler = self.handler(contract.API_PATH+'/demo', user=user, body=payload)
        handler.do_POST()
        self.assertEqual(self.response(handler)[0], 200)

    def test_both_routes_compose_the_same_unified_map(self):
        bare = self.handler(contract.VIEWER_PATH)
        bare.redirect_to = mock.Mock()
        bare.do_GET()
        bare.redirect_to.assert_called_once_with("/protected/maplibre/index.html")
        old = self.handler("/protected/maplibre/index.html")
        old.do_GET()
        new = self.handler(contract.VIEWER_PATH + "/index.html")
        new.do_GET()
        old_html = old.send_bytes.call_args.args[1].decode()
        new_html = new.send_bytes.call_args.args[1].decode()
        extension = '<script src="prediction-bootstrap.js"></script>\n'
        self.assertIn(extension, old_html)
        self.assertEqual(new_html, old_html)

    def test_weather_data_remains_available_without_prediction_permission(self):
        handler = self.handler(contract.VIEWER_PATH + "/data/07d.geojson", user={"role": "free"})
        handler.serve_static_file = mock.Mock()
        handler.do_GET()
        handler.serve_static_file.assert_called_once()
        for suffix in ("/../config.yaml", "/prediction-mode.js/../secret"):
            handler = self.handler(contract.VIEWER_PATH + suffix)
            handler.do_GET()
            self.assertEqual(handler.send_bytes.call_args.args[0], 400)

    def test_no_new_endpoints_on_worker_listener(self):
        handler = self.handler(contract.API_PATH + "/demo", user={"username": "test", "role": "admin", contract.PERMISSION: True}, body=request())
        handler.server.rainmapper_listener_role = "worker"
        handler.do_POST()
        self.assertEqual(self.response(handler)[0], 404)

    def test_report_worker_route_requires_auth_and_small_payload(self):
        from rainmapper_core.mushroom_map_queries import QueryBroker, WORKER_PATH
        body = {"protocol":"map_report_v1","worker_id":"worker-test","action":"poll"}
        handler = self.handler(WORKER_PATH,body=body)
        handler.server.rainmapper_listener_role = "worker"
        handler.auth_credentials = mock.Mock(return_value=("isolated-token",""))
        with mock.patch.object(self.web,"mushroom_worker_api_enabled",return_value=True), \
             mock.patch.object(self.web,"authenticate_mushroom_worker",return_value=False):
            handler.do_POST()
        self.assertEqual(self.response(handler)[0],403)
        isolated = QueryBroker()
        with mock.patch.object(self.web.mushroom_prediction_map_ui,"_broker",isolated), \
             mock.patch.object(self.web,"mushroom_worker_api_enabled",return_value=True), \
             mock.patch.object(self.web,"authenticate_mushroom_worker",return_value=True):
            handler.do_POST()
        self.assertEqual(self.response(handler),(200,{"query":None}))
        handler = self.handler(WORKER_PATH,body={**body,"action":"busy"})
        handler.server.rainmapper_listener_role = "worker"
        handler.auth_credentials = mock.Mock(return_value=("isolated-token",""))
        with mock.patch.object(self.web.mushroom_prediction_map_ui,"_broker",isolated), \
             mock.patch.object(self.web,"mushroom_worker_api_enabled",return_value=True), \
             mock.patch.object(self.web,"authenticate_mushroom_worker",return_value=True):
            handler.do_POST()
        self.assertEqual(self.response(handler),(200,{"query":None}))
        self.assertFalse(isolated.capabilities()["worker"])
        self.assertTrue(isolated.workers)
        oversized = self.handler(WORKER_PATH,body=body)
        oversized.server.rainmapper_listener_role = "worker"
        oversized.headers["Content-Length"] = str(contract.MAX_RESULT_BYTES+4097)
        oversized.do_POST()
        self.assertEqual(self.response(oversized)[0],413)
        self.assertEqual(oversized.rfile.tell(),0)

    def test_all_ui_labels_are_available_in_three_languages(self):
        labels = json.loads((ROOT / "mushroom-data/mushroom_labels.json").read_text())
        selected = {k: v for k, v in labels.items() if k.startswith("ui.prediction_map_")}
        self.assertTrue(selected)
        for key, translations in selected.items():
            self.assertEqual(set(translations), {"en", "es", "ca"}, key)
            self.assertTrue(all(translations.values()), key)

    def test_geography_requires_matching_ready_version_and_busy_still_receives_reference(self):
        from rainmapper_core.mushroom_map_queries import QueryBroker, WORKER_PATH
        publication, geography = mock.Mock(), mock.Mock()
        publication.reference.return_value = {'fingerprint': 'sha256:'+'a'*64}
        geography.reference.return_value = {'fingerprint': 'sha256:'+'b'*64}
        geography.lookup.return_value = {'manifest': {'files': []}}
        isolated = QueryBroker(publication=publication, geography=geography)
        self.addCleanup(isolated.close)
        ui = self.web.mushroom_prediction_map_ui
        def call(action, authorized=True, **fields):
            handler = self.handler(WORKER_PATH, body={'protocol': 'map_report_v1',
                'worker_id': 'worker-test', 'action': action, **fields})
            handler.auth_credentials = mock.Mock(return_value=('test-token', ''))
            with mock.patch.object(ui, '_broker', isolated):
                ui.serve_worker_api(handler, lambda worker_id, token: authorized)
            return self.response(handler)
        private, public = publication.reference.return_value, geography.reference.return_value
        self.assertEqual(call('geography_manifest', False, **public)[0], 403)
        geography.lookup.assert_not_called()
        self.assertEqual(call('geography_manifest', **public)[0], 200)
        self.assertEqual(call('busy')[1]['geography'], public)
        self.assertFalse(isolated.capabilities()['worker'])
        call('poll', ready_fingerprint=private['fingerprint'])
        self.assertFalse(isolated.capabilities()['worker'])
        call('poll', ready_fingerprint=private['fingerprint'], ready_geography=public['fingerprint'])
        self.assertTrue(isolated.capabilities()['worker'])
        call('busy', ready_fingerprint=private['fingerprint'], ready_geography=public['fingerprint'])
        self.assertTrue(isolated.capabilities()['worker'])
        geography.reference.return_value = {'fingerprint': 'sha256:'+'c'*64}
        call('poll', ready_fingerprint=private['fingerprint'], ready_geography=public['fingerprint'])
        self.assertFalse(isolated.capabilities()['worker'])

    def test_history_reports_publication_and_sync_reasons_until_worker_is_ready(self):
        from rainmapper_core import mushroom_map_history as history
        from rainmapper_core.mushroom_map_queries import QueryBroker, WORKER_PATH, QueryError
        publication, geography = mock.Mock(), mock.Mock()
        ref, geo = {'fingerprint': 'sha256:'+'a'*64}, {'fingerprint': 'sha256:'+'b'*64}
        publication.reference.return_value, geography.reference.return_value = ref, geo
        isolated = QueryBroker(publication=publication, geography=geography)
        self.addCleanup(isolated.close)
        ui = self.web.mushroom_prediction_map_ui
        req = dict(contract=history.CONTRACT, request_id='history_reason_test', execution='worker',
            start_date='2025-09-15', period='07d.geojson', offset=0, bounds=[1.,41.,3.,43.], calendar_timezone='Europe/Madrid')
        def poll(**fields):
            handler = self.handler(WORKER_PATH, body={'protocol':'map_report_v1',
                'worker_id':'worker-test', 'action':'poll', 'capabilities':[history.CAPABILITY], **fields})
            handler.auth_credentials = mock.Mock(return_value=('test-token',''))
            with mock.patch.object(ui, '_broker', isolated):
                ui.serve_worker_api(handler, lambda *_: True)
            self.assertEqual(self.response(handler)[0], 200)
        ready = dict(ready_fingerprint=ref['fingerprint'], ready_geography=geo['fingerprint'])
        publication.reference.side_effect = QueryError('map_data_not_ready', 503)
        poll(**ready)
        with self.assertRaisesRegex(QueryError, 'map_data_updating'):
            isolated.submit('alice', req)
        publication.reference.side_effect = None
        poll(ready_fingerprint=None, ready_geography=geo['fingerprint'])
        with self.assertRaisesRegex(QueryError, 'map_data_syncing'):
            isolated.submit('alice', req)
        geography.reference.side_effect = QueryError('map_data_not_ready', 503)
        poll(**ready)
        with self.assertRaisesRegex(QueryError, 'map_data_updating'):
            isolated.submit('alice', req)
        geography.reference.side_effect = None
        poll(ready_fingerprint=ref['fingerprint'], ready_geography=None)
        with self.assertRaisesRegex(QueryError, 'map_data_syncing'):
            isolated.submit('alice', req)
        self.assertEqual(len(isolated.queries), 0)
        poll(**ready)
        self.assertEqual(isolated.submit('alice', req)['state'], 'queued')

    def test_private_runtime_requires_auth_and_matching_ready_reference(self):
        from rainmapper_core.mushroom_map_queries import QueryBroker, WORKER_PATH, QueryError
        publication = mock.Mock()
        publication.reference.return_value = {'fingerprint':'sha256:'+'a'*64}
        publication.lookup.return_value = {'manifest':{'files':[]}}
        isolated = QueryBroker(publication=publication)
        ui = self.web.mushroom_prediction_map_ui
        def call(action, authorized=True, **fields):
            body={'protocol':'map_report_v1','worker_id':'worker-test','action':action,**fields}
            handler=self.handler(WORKER_PATH,body=body)
            handler.auth_credentials=mock.Mock(return_value=('test-token',''))
            with mock.patch.object(ui,'_broker',isolated):
                ui.serve_worker_api(handler,lambda worker_id,token:authorized)
            return handler
        ref=publication.reference.return_value
        self.assertEqual(self.response(call('runtime_manifest',False,**ref))[0],403)
        publication.lookup.assert_not_called()
        self.assertEqual(self.response(call('runtime_manifest',**ref))[0],200)
        self.response(call('poll',ready_fingerprint=None))
        self.assertFalse(isolated.capabilities()['worker'])
        self.response(call('poll',ready_fingerprint=ref['fingerprint']))
        self.assertTrue(isolated.capabilities()['worker'])
        publication.reference.side_effect=QueryError('map_data_not_ready',503)
        self.response(call('poll',ready_fingerprint=ref['fingerprint']))
        self.assertFalse(isolated.capabilities()['worker'])
        publication.object.side_effect=QueryError('map_object_not_authorized',403)
        self.assertEqual(self.response(call('runtime_object',file='../../private',**ref))[0],403)


if __name__ == "__main__":
    unittest.main()
