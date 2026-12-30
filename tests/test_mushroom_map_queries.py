import json
import sys
import threading
import time
import unittest
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from unittest import mock

from rainmapper_core import mushroom_prediction_map as contract
from rainmapper_core.mushroom_map_execution import ResidentReader
from rainmapper_core.mushroom_map_queries import LOCAL_READER_IDLE_SECONDS, QueryBroker, QueryError, MAX_QUERIES
from rainmapper_core import mushroom_map_worker as worker


def request(**changes):
    return dict(contract=contract.CONTRACT_ID,request_id="query_test_0001",point=dict(lat=42.,lon=2.),
                start_date="2026-09-12",history_days=60,horizon_days=7,execution="worker",**changes)


class Executor:
    def ready(self): return True
    def close(self): pass
    def execute(self, req):
        result = contract.demo_result(req)
        result["execution"] = {"mode":req["execution"],"compute_ms":1.0}
        return result


class LocalReaderLifetimeTests(unittest.TestCase):
    def wait_for(self, condition):
        until = time.monotonic() + 4
        while not condition():
            if time.monotonic() >= until:
                self.fail("Timed out waiting for the local executor")
            time.sleep(.01)

    def test_idle_process_is_reaped_then_reopened_only_for_local_work(self):
        reader = ResidentReader(sys.executable, "unused", [])
        reader.command = [sys.executable, "-u", "-c",
                          "import sys\nfor line in sys.stdin: print(line.strip())"]
        stopped = threading.Event()
        started = threading.Event()
        resume = threading.Event()
        now = [0.]

        class ProcessExecutor(Executor):
            def ready(self):
                return reader.call({"op": "check"}) == {"op": "check"}

            def close(self):
                reader.close()
                stopped.set()

            def execute(self, req):
                reader.call({"op": "execute"})
                started.set()
                if not resume.wait(4):
                    raise TimeoutError
                return super().execute(req)

        broker = QueryBroker(ProcessExecutor(), clock=lambda: now[0])
        self.addCleanup(broker.close)
        self.addCleanup(resume.set)
        self.wait_for(lambda: broker.local_ready)
        first = reader.process
        now[0] += LOCAL_READER_IDLE_SECONDS
        broker.worker_poll("worker-A")
        broker.wake.set()
        self.assertTrue(stopped.wait(4))
        self.assertIsNotNone(first.poll())
        stopped.clear()
        accepted = broker.submit("alice", request())
        self.assertEqual(broker.worker_poll("worker-A")["query"]["query_id"], accepted["query_id"])
        self.assertIsNone(reader.process)

        local = broker.submit("bob", {**request(), "execution": "local"})
        self.assertTrue(started.wait(4))
        second = reader.process
        self.assertIsNot(first, second)
        now[0] += LOCAL_READER_IDLE_SECONDS + 1
        broker.wake.set()
        self.assertFalse(stopped.is_set())
        resume.set()
        self.wait_for(lambda: broker.status("bob", local["query_id"])[0] == 200)
        self.assertIsNone(second.poll())
        self.assertEqual(broker.status("bob", local["query_id"])[1]["execution"]["mode"], "local")
        now[0] += LOCAL_READER_IDLE_SECONDS
        broker.wake.set()
        self.assertTrue(stopped.wait(4))
        self.assertIsNotNone(second.poll())

    def test_failed_initialization_closes_partial_readers_and_keeps_worker_available(self):
        stopped = threading.Event()

        class FailedExecutor(Executor):
            def ready(self): return False
            def close(self): stopped.set()

        with self.assertLogs("rainmapper_core.mushroom_map_queries", level="ERROR"):
            broker = QueryBroker(FailedExecutor())
            self.addCleanup(broker.close)
            self.assertTrue(stopped.wait(4))
        broker.worker_poll("worker-A")
        self.assertEqual(broker.capabilities(), {"local": False, "worker": True})


class WorkerRetryTests(unittest.TestCase):
    class Clock:
        def __init__(self, end):
            self.now = 0
            self.end = end

        def is_set(self):
            return self.now >= self.end

        def wait(self, seconds):
            self.now += seconds
            return self.is_set()

    def run_associations(self, clock, transport, busy=False):
        slot = threading.Lock()
        targets = [{"coordinator_id": key} for key in ("local", "primary")]
        executors = {c["coordinator_id"]: Executor() for c in targets}
        with mock.patch.object(worker, "time", SimpleNamespace(monotonic=lambda: clock.now)):
            with self.assertLogs(worker.__name__, level="INFO") as logs:
                worker.run_loop(targets, "worker-A", executors, clock,
                                busy=lambda: busy, transport=transport, online_slot=slot)
        self.assertFalse(slot.locked())
        return logs.output

    def test_outage_is_silent_between_attempts_and_other_target_keeps_polling(self):
        clock = self.Clock(1180)
        calls = {"local": [], "primary": []}

        def transport(coordinator, payload):
            key = coordinator["coordinator_id"]
            calls[key].append((clock.now, payload["action"]))
            if key == "local":
                raise OSError("sensitive connection details")
            return {"query": None}

        logs = self.run_associations(clock, transport)
        attempts = [0, 2, 6, 14, *range(30, 1180, 30)]
        self.assertEqual(calls["local"], [(t, "poll") for t in attempts])
        self.assertEqual(calls["primary"], [(t, "poll") for t in range(clock.end)])
        self.assertIn("local paused after OSError", logs[0])
        self.assertEqual(len(logs), 4)
        self.assertIn("failures: 34", logs[-1])
        self.assertNotIn("sensitive", str(logs))
        self.assertNotIn("primary", str(logs))

    def test_busy_and_empty_poll_both_reset_retry_delay(self):
        for busy in (True, False):
            with self.subTest(busy=busy):
                clock = self.Clock(11)
                calls = []

                def transport(coordinator, payload):
                    if coordinator["coordinator_id"] == "local":
                        calls.append((clock.now, payload["action"]))
                        if clock.now in (0, 2, 7):
                            raise TimeoutError()
                    return {"query": None}

                logs = self.run_associations(clock, transport, busy)
                action = "busy" if busy else "poll"
                self.assertEqual(calls, [(t, action) for t in (0, 2, 6, 7, 9, 10)])
                self.assertEqual(len(logs), 4)
                self.assertIn("local recovered after 2 failed attempts", logs[1])
                self.assertIn("local recovered after 1 failed attempt", logs[3])

    def test_failed_runtime_preparation_does_not_signal_recovery(self):
        clock = self.Clock(8)
        attempts = []

        def transport(coordinator, payload):
            if coordinator["coordinator_id"] == "local":
                attempts.append(clock.now)
                return {"runtime": {"fingerprint": "new"}}
            return {}

        def prepare(executor, runtime):
            if clock.now < 6:
                raise ValueError("invalid runtime")

        with mock.patch.object(Executor, "prepare", prepare, create=True), \
                mock.patch.object(Executor, "fingerprint", "", create=True):
            logs = self.run_associations(clock, transport)
        self.assertEqual(attempts, [0, 2, 6, 7])
        self.assertEqual(len(logs), 2)
        self.assertIn("local recovered after 2 failed attempts", logs[1])

    def test_recovery_after_completion_keeps_identical_finish_retry(self):
        clock = self.Clock(5)
        calls = []

        def transport(coordinator, payload):
            if coordinator["coordinator_id"] == "primary":
                return {}
            calls.append(deepcopy(payload))
            if len(calls) in (1, 3):
                raise TimeoutError()
            if len(calls) == 2:
                return {"query": {"request": request(), "query_id": "job", "claim": "claim"}}
            return {}

        logs = self.run_associations(clock, transport)
        self.assertEqual([p["action"] for p in calls], ["poll", "poll", "finish", "finish", "poll"])
        self.assertEqual(calls[2], calls[3])
        self.assertEqual(len(logs), 2)
        self.assertIn("local recovered", logs[1])


class MapIdleTests(unittest.TestCase):
    def setUp(self):
        self.clock = WorkerRetryTests.Clock(3600)
        self.broker = QueryBroker(clock=lambda: self.clock.now)
        self.caps = [worker.MAP_IDLE_CAPABILITY]
        self.polling = worker.MapPolling()
        self.timer = mock.patch.object(worker, "time", SimpleNamespace(monotonic=lambda: self.clock.now))
        self.timer.start()
        self.addCleanup(self.timer.stop)

    def test_idle_hour_active_window_and_other_legacy_coordinator(self):
        calls = {"primary": [], "legacy": []}
        associations = [{"coordinator_id": key} for key in calls]
        executors = {key: Executor() for key in calls}
        def transport(coordinator, payload):
            key = coordinator["coordinator_id"]
            self.assertIn(worker.MAP_IDLE_CAPABILITY, payload["capabilities"])
            calls[key].append(self.clock.now)
            if key == "legacy":
                return {"query": None}
            return self.broker.worker_poll("worker-A", capabilities=payload["capabilities"])

        def advance():
            self.clock.wait(1)
            if self.clock.now == 3601:
                self.broker.note_activity()
            if self.clock.now == 3650:
                # A second user renews the same timer, never a second loop.
                self.broker.note_activity()
            if self.clock.now % 5 == 0:
                ticket = self.polling.heartbeat_ticket("primary")
                if ticket:
                    response = {"map_idle": self.broker.idle_heartbeat("worker-A")}
                    self.polling.confirm("primary", ticket, response)
                self.assertTrue(self.broker.capabilities()["worker"])
        self.clock.end = 3900
        self.polling.wait = advance
        worker.run_loop(associations, "worker-A", executors, self.clock,
                        transport=transport, polling=self.polling)
        self.assertEqual(calls["primary"], [0] + list(range(3605, 3771)))
        self.assertEqual(calls["legacy"], list(range(3900)))

    def test_direct_query_wakes_busy_and_is_claimed_once_when_free(self):
        self.assertTrue(self.broker.worker_poll("worker-A", busy=True, ready=True, capabilities=self.caps)["map_idle"])
        key = self.broker.submit("owner", request())["query_id"]
        self.assertFalse(self.broker.idle_heartbeat("worker-A"))
        self.assertEqual(self.broker.worker_poll("worker-A", busy=True, ready=True,
                                                capabilities=self.caps), {"query": None})
        self.assertEqual(self.broker.worker_poll("worker-A", capabilities=self.caps)["query"]["query_id"], key)
        self.assertEqual(self.broker.worker_poll("worker-A", capabilities=self.caps), {"query": None})

    def test_only_prepared_workers_sleep_and_heartbeat_cannot_resurrect(self):
        self.assertEqual(self.broker.worker_poll("legacy-1"), {"query": None})
        self.assertFalse(self.broker.idle_heartbeat("legacy-1"))
        self.assertEqual(self.broker.worker_poll("worker-A", busy=True, ready=False,
                                                capabilities=self.caps), {"query": None})
        self.assertFalse(self.broker.idle_heartbeat("worker-A"))
        self.broker.worker_poll("worker-A", capabilities=self.caps)
        self.clock.now = 15
        self.assertFalse(self.broker.idle_heartbeat("worker-A"))
        self.assertFalse(self.broker.capabilities()["worker"])
        self.assertFalse(self.broker._idle_workers)

    def test_publication_switch_wakes_without_reading_files(self):
        self.broker.publication = mock.Mock(current="runtime")
        self.broker.geography = mock.Mock(current="geo")
        for changed in (self.broker.geography, self.broker.publication):
            versions = (self.broker.publication.current, self.broker.geography.current)
            self.broker.worker_poll("worker-A", capabilities=self.caps, versions=versions)
            self.assertTrue(self.broker.idle_heartbeat("worker-A"))
            changed.current += "-new"
            self.assertFalse(self.broker.idle_heartbeat("worker-A"))
        self.broker.publication.reference.assert_not_called()
        self.broker.geography.reference.assert_not_called()

    def test_lost_heartbeat_stale_loop_and_late_response(self):
        self.polling.pause("primary")
        old = self.polling.heartbeat_ticket("primary")
        self.clock.now = 3
        self.assertIsNone(self.polling.heartbeat_ticket("primary"))
        self.clock.now = 9
        self.assertTrue(self.polling.skip_poll("primary"))
        self.clock.now = 10
        self.assertFalse(self.polling.skip_poll("primary"))
        self.polling.pause("primary")
        self.polling.confirm("primary", old, {})
        self.assertTrue(self.polling.skip_poll("primary"))
        ticket = self.polling.heartbeat_ticket("primary")
        self.polling.confirm("primary", ticket, {"ok": True})
        self.assertFalse(self.polling.skip_poll("primary"))


class QueryWaitTests(unittest.TestCase):
    def setUp(self):
        self.broker = QueryBroker()
        self.addCleanup(self.broker.close)
        self.broker.worker_poll("worker-A")
        self.key = self.broker.submit("alice", request())["query_id"]

    def test_wait_has_deadline_no_other_owner_and_no_leaks(self):
        with self.assertRaisesRegex(QueryError, "query_not_found"):
            self.broker.wait_for_result("bob", self.key)
        with mock.patch("rainmapper_core.mushroom_map_queries.RESULT_WAIT_SECONDS", 0):
            self.assertTrue(self.broker.wait_for_result("alice", self.key))
        self.assertEqual(self.broker.status("alice", self.key)[0], 202)
        self.assertFalse(self.broker._waiters)

    def test_bounded_waiters_wake_on_result_failure_cancel_and_shutdown(self):
        from concurrent.futures import ThreadPoolExecutor
        broker = self.broker
        keys = [self.key] + [broker.submit(str(i), request())["query_id"] for i in range(1, MAX_QUERIES)]
        owners = ["alice", *map(str, range(1, MAX_QUERIES))]
        with ThreadPoolExecutor(max_workers=MAX_QUERIES) as pool:
            waits = [pool.submit(broker.wait_for_result, owner, key) for owner, key in zip(owners, keys)]
            deadline = time.monotonic() + 2
            while len(broker._waiters) < MAX_QUERIES and time.monotonic() < deadline:
                time.sleep(.005)
            self.assertEqual(len(broker._waiters), MAX_QUERIES)
            with self.assertRaisesRegex(QueryError, "query_wait_busy"):
                broker.wait_for_result("alice", self.key)
            with self.assertRaisesRegex(QueryError, "query_queue_full"):
                broker.submit("overflow", request())
            for i in range(MAX_QUERIES - 2):
                job = broker.worker_poll("worker-A")["query"]
                self.assertEqual(job["query_id"], keys[i])
                payload = {"failed": True} if i == 1 else {"result": Executor().execute(job["request"])}
                broker.finish("worker-A", {**job, **payload})
                self.assertTrue(waits[i].result(timeout=1))
                self.assertFalse(broker.wait_for_result(owners[i], keys[i]))
                if i == 1:
                    with self.assertRaisesRegex(QueryError, "query_failed"):
                        broker.status(owners[i], keys[i])
                else:
                    self.assertEqual(broker.status(owners[i], keys[i])[0], 200)
            broker.status(owners[-2], keys[-2], cancel=True)
            self.assertTrue(waits[-2].result(timeout=1))
            self.assertFalse(waits[-1].done())
            broker.close()
            self.assertTrue(waits[-1].result(timeout=1))
        self.assertFalse(broker._waiters)

    def test_idle_publications_wake_once_on_activity_and_slow_down_again(self):
        from rainmapper_core import mushroom_map_queries as queries
        schedules = [queries.PublicationSchedule() for _ in range(2)]
        self.broker.publication, self.broker.geography = [mock.Mock(schedule=s) for s in schedules]
        with mock.patch.object(queries, "time") as clock:
            clock.monotonic.return_value = 0
            for schedule in schedules:
                schedule.wake = mock.Mock()
                schedule.wait()
                schedule.wake.wait.assert_called_with(10)
            self.broker.note_activity()
            clock.monotonic.return_value = 59
            self.broker.note_activity()
            clock.monotonic.return_value = 121
            for schedule in schedules:
                schedule.wake.set.assert_called_once()
                schedule.wait()
                schedule.wake.wait.assert_called_with(2)
            clock.monotonic.return_value = 179
            for schedule in schedules:
                schedule.wait()
                schedule.wake.wait.assert_called_with(10)


class QueryTests(unittest.TestCase):
    def test_map_shares_online_slot_and_background_does_not_block_it(self):
        slot = threading.Lock()
        slot.acquire()  # Existing foreground job owns the online lane.
        stop = threading.Event()
        background = threading.Thread(target=lambda:stop.wait(5),daemon=True)
        background.start()
        self.addCleanup(lambda:(stop.set(),background.join(timeout=1)))
        actions = []
        test = self
        class CheckedExecutor(Executor):
            def execute(self, req):
                test.assertTrue(background.is_alive())
                test.assertFalse(slot.acquire(blocking=False))
                return super().execute(req)
        def transport(coordinator,payload):
            actions.append(payload['action'])
            if payload['action'] == 'busy':
                slot.release()  # Foreground finishes, background keeps running.
                return {'query':None}
            if payload['action'] == 'poll':
                return {'query':{'request':request(),'query_id':'test_query','claim':'test_claim'}}
            stop.set()
            return {'accepted':True}
        worker.run_loop([{'coordinator_id':'a'}],'worker-A',{'a':CheckedExecutor()},stop,
                        transport=transport,online_slot=slot)
        self.assertEqual(actions,['busy','poll','finish'])
        self.assertTrue(slot.acquire(blocking=False))
        slot.release()

    def test_online_slot_is_released_after_transport_failure(self):
        slot = threading.Lock()
        stop = threading.Event()
        def transport(coordinator,payload):
            stop.set()
            raise OSError('unavailable coordinator')
        worker.run_loop([{'coordinator_id':'a'}],'worker-A',{'a':Executor()},stop,
                        transport=transport,online_slot=slot)
        self.assertTrue(slot.acquire(blocking=False))
        slot.release()

    def test_busy_worker_stays_connected_without_claiming_and_recovers(self):
        now = [1.]
        broker = QueryBroker(clock=lambda:now[0])
        broker.worker_poll("worker-A")
        accepted = broker.submit("alice",request())
        self.assertIsNone(broker.worker_poll("worker-A",busy=True)["query"])
        self.assertEqual(broker.status("alice",accepted["query_id"])[1]["state"],"queued")
        with self.assertRaisesRegex(QueryError,"worker_busy"):
            broker.submit("bob",request())
        now[0] += 10
        broker.worker_poll("worker-A",busy=True)
        now[0] += 10
        with self.assertRaisesRegex(QueryError,"worker_busy"):
            broker.submit("bob",request())
        self.assertEqual(broker.worker_poll("worker-A")["query"]["query_id"],accepted["query_id"])
        self.assertTrue(broker.capabilities()["worker"])
        now[0] += 16
        with self.assertRaisesRegex(QueryError,"executor_unavailable"):
            broker.submit("bob",request())

    def test_busy_loop_announces_status_without_executing_or_polling(self):
        stop = threading.Event()
        messages = []
        class NoExecution(Executor):
            def execute(self, req): raise AssertionError("busy worker must not calculate")
        def transport(coordinator,payload):
            messages.append(payload)
            stop.set()
            return {"query":None}
        worker.run_loop([{"coordinator_id":"a"}],"worker-A",{"a":NoExecution()},stop,
                        busy=lambda:True,transport=transport)
        self.assertEqual(messages,[{"worker_id":"worker-A","action":"busy",
                                    "capabilities":["prediction_model_policy_v1", "recommendation_consensus_v1", "map_weather_history_v1", "map_competing_selection_v3"]}])

    def setUp(self):
        self.broker = QueryBroker()
        self.broker.worker_poll("worker-A")

    def test_claim_owner_cancel_and_late_result(self):
        accepted = self.broker.submit("alice",request())
        with self.assertRaises(QueryError) as error:
            self.broker.status("bob",accepted["query_id"])
        self.assertEqual(error.exception.status,404)
        job = self.broker.worker_poll("worker-A")["query"]
        self.assertIsNone(self.broker.worker_poll("worker-A")["query"])
        with self.assertRaises(QueryError):
            self.broker.finish("worker-B",{**job,"result":Executor().execute(job["request"])})
        self.broker.status("alice",accepted["query_id"],cancel=True)
        result = self.broker.finish("worker-A",{**job,"result":Executor().execute(job["request"])})
        self.assertFalse(result["accepted"])

    def test_idempotency_and_changed_request_rejected(self):
        req = request()
        accepted = self.broker.submit("alice",req)
        self.assertEqual(self.broker.submit("alice",deepcopy(req)),accepted)
        req["point"]["lat"] = 41
        with self.assertRaises(QueryError) as error:
            self.broker.submit("alice",req)
        self.assertEqual(error.exception.status,409)

    def test_bounded_queue_and_expiry(self):
        now = [1.]
        broker = QueryBroker(clock=lambda:now[0])
        broker.worker_poll("worker-A")
        for i in range(MAX_QUERIES):
            req = request(); req["request_id"] += str(i)
            broker.submit("alice",req)
        req["request_id"] += "extra"
        with self.assertRaises(QueryError) as error: broker.submit("alice",req)
        self.assertEqual(error.exception.status,429)
        now[0] = 200
        self.assertFalse(broker.capabilities()["worker"])
        self.assertEqual(len(broker.queries),0)

    def test_prepared_worker_busy_online_accepts_bounded_queue_without_claim(self):
        broker = QueryBroker()
        self.addCleanup(broker.close)
        self.assertIsNone(broker.worker_poll('worker-A', busy=True, ready=True)['query'])
        self.assertTrue(broker.capabilities()['worker'])
        accepted = broker.submit('alice', request())
        self.assertIsNone(broker.worker_poll('worker-A', busy=True, ready=True)['query'])
        claimed = broker.worker_poll('worker-A', busy=False, ready=True)['query']
        self.assertEqual(claimed['query_id'], accepted['query_id'])
        broker.worker_poll('worker-A', busy=True, ready=False)
        self.assertFalse(broker.capabilities()['worker'])

    def test_no_implicit_local_fallback(self):
        broker = QueryBroker()
        req = request()
        with self.assertRaises(QueryError) as error: broker.submit("alice",req)
        self.assertEqual(error.exception.status,503)
        self.assertEqual(len(broker.queries),0)

    def test_mismatched_point_and_unvalidated_science_rejected(self):
        self.broker.submit("alice",request())
        job = self.broker.worker_poll("worker-A")["query"]
        result = Executor().execute(job["request"])
        result["point"]["lon"] = 99
        with self.assertRaises(QueryError): self.broker.finish("worker-A",{**job,"result":result})
        result = Executor().execute(job["request"])
        result["provenance"]["scientifically_validated"] = True
        with self.assertRaises(QueryError): self.broker.finish("worker-A",{**job,"result":result})

    def test_http_worker_transport_and_local_parity(self):
        broker = self.broker
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def do_POST(self):
                if self.headers.get("Authorization") != "Bearer isolated-test-token":
                    self.send_error(403); return
                payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path != worker.WORKER_PATH or payload["protocol"] != worker.PROTOCOL:
                    self.send_error(400); return
                result = broker.worker_poll(payload["worker_id"]) if payload["action"] == "poll" else broker.finish(payload["worker_id"],payload)
                raw = json.dumps(result).encode()
                self.send_response(200);self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
        server = ThreadingHTTPServer(("127.0.0.1",0),Handler)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        coordinator = dict(coordinator_id="isolated",rainmapper_url=f"http://127.0.0.1:{server.server_port}",token="isolated-test-token")
        before = deepcopy(coordinator)
        stop = threading.Event()
        thread = threading.Thread(target=worker.run_loop,args=([coordinator],"worker-A",{"isolated":Executor()},stop),daemon=True)
        thread.start();self.addCleanup(lambda:(stop.set(),thread.join(timeout=2)))
        req = request()
        remote = broker.submit("alice",req)
        local = QueryBroker(Executor());self.addCleanup(local.close)
        deadline=time.monotonic()+4
        while not local.local_ready and time.monotonic()<deadline: time.sleep(.01)
        local_req = {**req,"execution":"local"}
        accepted = local.submit("alice",local_req)
        while time.monotonic()<deadline:
            remote_status, remote_result = broker.status("alice",remote["query_id"])
            local_status, local_result = local.status("alice",accepted["query_id"])
            if remote_status == local_status == 200: break
            time.sleep(.02)
        self.assertEqual((remote_status,local_status),(200,200))
        self.assertEqual(remote_result["execution"]["mode"],"worker")
        self.assertEqual(local_result["execution"]["mode"],"local")
        remote_result.pop("execution");local_result.pop("execution")
        self.assertEqual(remote_result,local_result)
        self.assertEqual(coordinator,before)
