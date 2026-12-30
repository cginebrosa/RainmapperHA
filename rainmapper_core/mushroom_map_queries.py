"""Ephemeral, bounded report queries. Never writes training jobs or user data."""
from __future__ import annotations

from collections import OrderedDict
from copy import deepcopy
import json
import logging
import secrets
import threading
import time

from rainmapper_core import mushroom_prediction_map as contract
from rainmapper_core import mushroom_map_history as history

WORKER_PATH = "/api/mushrooms/workers/map-queries"
MAX_QUERIES = 8
RESULT_WAIT_SECONDS = 8
TTL = 120
WORKER_EXPIRY_SECONDS = 15
MAP_ACTIVE_SECONDS = 120
MAP_IDLE_CAPABILITY = "map_idle_v1"
LOCAL_READER_IDLE_SECONDS = 60
_LOG = logging.getLogger(__name__)


class QueryError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


class PublicationSchedule:
    """Check stable inputs less often until the first map request wakes us."""
    def __init__(self):
        self.wake = threading.Event()
        self.active_until = float("-inf")

    def note_activity(self):
        now = time.monotonic()
        idle = now >= self.active_until
        self.active_until = now + MAP_ACTIVE_SECONDS
        if idle:
            self.wake.set()

    def wait(self):
        interval = 2 if time.monotonic() < self.active_until else 10
        self.wake.wait(interval)
        self.wake.clear()


class QueryBroker:
    def __init__(self, executor=None, clock=time.monotonic, publication=None, geography=None):
        self.executor, self.clock = executor, clock
        self.publication = publication
        self.geography = geography
        self.lock = threading.RLock()
        self.queries = OrderedDict()
        self._waiters = {}
        self.workers = {}
        self._active_until = float("-inf")
        self._idle_workers = {}
        self.worker_capabilities = {}
        self.worker_unavailable_reasons = {}
        self.local_ready = False
        self.stop = threading.Event()
        self.wake = threading.Event()
        self.thread = None
        if executor is not None:
            self.thread = threading.Thread(target=self._local_loop, daemon=True, name="map-local-reports")
            self.thread.start()

    def close(self):
        self.stop.set()
        self.wake.set()
        with self.lock:
            for event in self._waiters.values():
                event.set()
        if self.publication: self.publication.close()
        if self.geography: self.geography.close()
        if self.thread:
            self.thread.join(timeout=2)

    def _prune(self):
        now = self.clock()
        for key in list(self.queries):
            if now-self.queries[key]["created"] >= TTL:
                self._notify(key)
                del self.queries[key]
        self.workers = {key:value for key,value in self.workers.items() if now-value[0] < WORKER_EXPIRY_SECONDS}
        self.worker_capabilities = {key:value for key,value in self.worker_capabilities.items() if key in self.workers}
        self.worker_unavailable_reasons = {key:value for key,value in self.worker_unavailable_reasons.items() if key in self.workers}

        if self._idle_workers:
            for key in self._idle_workers.keys() - self.workers.keys():
                del self._idle_workers[key]

    def note_activity(self):
        with self.lock:
            self._active_until = self.clock() + MAP_ACTIVE_SECONDS
            for source in (self.publication, self.geography):
                if source is not None:
                    source.schedule.note_activity()

    def idle_heartbeat(self, worker_id):
        """Only a live map loop can renew a previously prepared association."""
        with self.lock:
            state = self.workers.get(worker_id)
            versions = self._idle_workers.get(worker_id)
            now = self.clock()
            if state is None or versions is None or now - state[0] >= WORKER_EXPIRY_SECONDS:
                return False
            # Existing publication threads maintain these pointers. Never call
            # reference() here: it checks files and belongs on the full poll.
            current = (self.publication.current if self.publication else None,
                       self.geography.current if self.geography else None)
            if versions != current or now < self._active_until:
                del self._idle_workers[worker_id]
                return False
            self.workers[worker_id] = (now, state[1], state[2])
            return True

    def capabilities(self):
        with self.lock:
            self._prune()
            return {"local":self.local_ready,"worker":any(value[2] for value in self.workers.values())}

    def submit(self, owner, payload):
        request = contract.parse_request(json.dumps(payload).encode())
        mode = request.get("execution","local")
        with self.lock:
            if mode == "worker":
                self.note_activity()
            self._prune()
            for key,row in self.queries.items():
                if row["owner"] == owner and row["request"]["request_id"] == request["request_id"]:
                    if row["request"] != request:
                        raise QueryError("request_id_conflict",409)
                    return {"query_id":key,"state":row["state"]}
            if history.is_request(request) and mode == 'worker' and not any(
                value[2] and history.CAPABILITY in self.worker_capabilities.get(key, [])
                for key, value in self.workers.items()
            ):
                capable = [key for key in self.workers if history.CAPABILITY in self.worker_capabilities.get(key, [])]
                if not self.workers:
                    raise QueryError('executor_unavailable', 503)
                if not capable:
                    raise QueryError('worker_history_unsupported', 503)
                reasons = {self.worker_unavailable_reasons.get(key) for key in capable}
                for reason in ('map_data_updating', 'map_data_syncing', 'worker_incompatible'):
                    if reason in reasons:
                        raise QueryError(reason, 503)
                if any(self.workers[key][1] for key in capable):
                    raise QueryError('worker_busy', 503)
                raise QueryError('executor_unavailable', 503)
            if not self.capabilities()[mode]:
                if mode == "worker" and self.workers:
                    raise QueryError("worker_busy",503)
                raise QueryError("executor_unavailable",503)
            if mode == 'worker' and request.get('competing_selection'):
                CAPABILITY = contract.COMPETING_CAPABILITY
                if not any(state[2] and CAPABILITY in self.worker_capabilities.get(key, [])
                           for key, state in self.workers.items()):
                    raise QueryError('executor_unavailable', 503)
            if len(self.queries) >= MAX_QUERIES:
                disposable = next((key for key,row in self.queries.items() if row.get("delivered") or row["state"] in ("cancelled","failed")),None)
                if disposable:
                    del self.queries[disposable]
                else:
                    raise QueryError("query_queue_full",429)
            reference = self.publication.reference() if mode == "worker" and self.publication else None
            if self.geography:
                reference = {**(reference or {}), "geography": self.geography.reference()}
            key = secrets.token_urlsafe(18)
            self.queries[key] = {"owner":owner,"request":deepcopy(request),"mode":mode,
                "created":self.clock(),"state":"queued","worker_id":None,"claim":None,"runtime":reference}
            if mode == "local":
                self.wake.set()
            return {"query_id":key,"state":"queued"}

    def is_history(self, owner, key):
        with self.lock:
            self._prune()
            row = self.queries.get(key)
            if not row or row['owner'] != owner:
                raise QueryError('query_not_found', 404)
            return history.is_request(row['request'])

    def is_observation_check(self, owner, key):
        with self.lock:
            row = self.queries.get(key)
            if not row or row['owner'] != owner:
                raise QueryError('query_not_found', 404)
            return bool(row['request'].get('observation_id'))

    def _notify(self, key):
        # Caller holds the broker lock. Signal only the matching HTTP request.
        event = self._waiters.get(key)
        if event is not None:
            event.set()

    def wait_for_result(self, owner, key):
        """One bounded wait per pending query. Never hold the lock while asleep."""
        with self.lock:
            self._prune()
            row = self.queries.get(key)
            if not row or row["owner"] != owner:
                raise QueryError("query_not_found", 404)
            if self.stop.is_set() or row["state"] not in ("queued", "running"):
                return False
            if key in self._waiters or len(self._waiters) >= MAX_QUERIES:
                raise QueryError("query_wait_busy", 429)
            event = self._waiters[key] = threading.Event()
            timeout = min(RESULT_WAIT_SECONDS, TTL - (self.clock() - row["created"]))
        try:
            event.wait(timeout)
            return True
        finally:
            with self.lock:
                del self._waiters[key]

    def status(self, owner, key, cancel=False):
        with self.lock:
            self._prune()
            row = self.queries.get(key)
            if not row or row["owner"] != owner:
                raise QueryError("query_not_found",404)
            if cancel and row["state"] in ("queued","running"):
                row["state"] = "cancelled"
                self._notify(key)
            if cancel:
                return 200, {"query_id":key,"state":row["state"]}
            if row["state"] == "complete":
                row["delivered"] = True
                return 200, deepcopy(row["result"])
            if row["state"] in ("cancelled","failed"):
                raise QueryError("query_"+row["state"],409)
            return 202, {"query_id":key,"state":row["state"]}

    def _claim(self, mode, worker_id):
        # Caller holds lock. One active query per executor.
        if any(row["state"] == "running" and row["worker_id"] == worker_id for row in self.queries.values()):
            return None
        for key,row in self.queries.items():
            if mode == 'worker' and row['request'].get('competing_selection'):
                CAPABILITY = contract.COMPETING_CAPABILITY
                if CAPABILITY not in self.worker_capabilities.get(worker_id, []):
                    continue
            if mode == 'worker' and history.is_request(row['request']) and history.CAPABILITY not in self.worker_capabilities.get(worker_id, []):
                continue
            if row["mode"] == mode and row["state"] == "queued":
                row.update(state="running",worker_id=worker_id,claim=secrets.token_urlsafe(24))
                return {"query_id":key,"claim":row["claim"],"request":deepcopy(row["request"]),
                        **({"runtime":row["runtime"]} if row.get("runtime") else {})}
        return None

    def worker_poll(self, worker_id, busy=False, ready=None, capabilities=None, unavailable_reason=None,
                    versions=(None, None)):
        with self.lock:
            self._prune()
            if worker_id not in self.workers and len(self.workers) >= 8:
                raise QueryError("worker_limit",429)
            self.worker_capabilities[worker_id] = capabilities or []
            self.workers[worker_id] = (self.clock(), busy, not busy if ready is None else bool(ready))
            # Only coordinator-derived, bounded reasons; never arbitrary worker text.
            if not self.workers[worker_id][2] and unavailable_reason in {'map_data_updating', 'map_data_syncing', 'worker_incompatible'}:
                self.worker_unavailable_reasons[worker_id] = unavailable_reason
            else:
                self.worker_unavailable_reasons.pop(worker_id, None)
            self._idle_workers.pop(worker_id, None)
            result = {"query": None if busy else self._claim("worker", worker_id)}
            if (self.workers[worker_id][2] and self.clock() >= self._active_until
                    and MAP_IDLE_CAPABILITY in self.worker_capabilities[worker_id]
                    and not any(row["mode"] == "worker" and row["state"] in ("queued", "running")
                                for row in self.queries.values())):
                self._idle_workers[worker_id] = versions
                result["map_idle"] = True
            return result

    def finish(self, worker_id, payload):
        with self.lock:
            self._prune()
            row = self.queries.get(payload.get("query_id"))
            if not row or row["worker_id"] != worker_id or not secrets.compare_digest(row.get("claim") or "", str(payload.get("claim",""))):
                raise QueryError("invalid_claim",403)
            if row["state"] != "running":
                return {"accepted":False,"state":row["state"]}
            result = payload.get("result")
            if payload.get("failed") is True:
                row["state"] = "failed"
                self._notify(payload["query_id"])
                return {"accepted":True}
            contract.encode_result(result)
            req = row["request"]
            try:
                contract.validate_result(result, req)
            except (ValueError,TypeError,KeyError,AttributeError) as error:
                raise QueryError("invalid_result") from error
            row.update(state="complete",result=deepcopy(result))
            self._notify(payload["query_id"])
            return {"accepted":True}

    def _local_loop(self):
        try:
            self.local_ready = self.executor.ready()
            if not self.local_ready:
                _LOG.error("Prediction map local executor unavailable at initialization; see reader diagnostics")
                return
            idle_at = self.clock() + LOCAL_READER_IDLE_SECONDS
            while not self.stop.is_set():
                # Submissions and shutdown wake us immediately. Once the local
                # readers close, only TTL housekeeping needs a periodic wake.
                self.wake.wait(10 if idle_at is None else min(10, max(0, idle_at - self.clock())))
                self.wake.clear()
                if self.stop.is_set():
                    break
                with self.lock:
                    self._prune()
                    job = self._claim("local","_local")
                if job:
                    self._execute_local(job)
                    idle_at = self.clock() + LOCAL_READER_IDLE_SECONDS
                    self.wake.set()
                elif idle_at is not None and self.clock() >= idle_at:
                    # This thread owns local execution. ResidentReader.call reopens
                    # only the readers needed by the next request.
                    self.executor.close()
                    idle_at = None
        except Exception:
            _LOG.exception("Prediction map local executor initialization or loop failed")
            self.local_ready = False
        finally:
            self.executor.close()

    def _execute_local(self, job):
        try:
            result = (self.executor.execute_snapshot(job["request"], job.get("runtime"))
                      if hasattr(self.executor, "execute_snapshot") else self.executor.execute(job["request"]))
            self.finish("_local",{**job,"result":result})
        except Exception:
            _LOG.exception("Prediction map local query %s failed", job["query_id"])
            try:
                self.finish("_local",{**job,"failed":True})
            except QueryError:
                pass
