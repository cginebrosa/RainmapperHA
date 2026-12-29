"""Opt-in outbound point reports using the worker's existing coordinator URLs."""
from dataclasses import dataclass
import json
import logging
import threading
import time
from urllib.request import Request, urlopen

from rainmapper_core.mushroom_map_execution import PointExecutor, load_config
from rainmapper_core.mushroom_map_queries import MAP_IDLE_CAPABILITY, WORKER_PATH
from rainmapper_core import mushroom_prediction_map as contract
from rainmapper_core import mushroom_ml_prediction_policy as model_policy
from rainmapper_core import mushroom_recommendation_policy as recommendations
from rainmapper_core import mushroom_map_history as history

PROTOCOL = "map_report_v1"
_RETRY_DELAYS = (2, 4, 8, 16, 30)
_REMINDER_SECONDS = 300
_LOG = logging.getLogger(__name__)


@dataclass
class _IdleTicket:
    confirmed_at: float
    loop_at: float


class MapPolling:
    """Share idle state between the map and heartbeat threads, per coordinator."""
    def __init__(self):
        self._lock = threading.Lock()
        self._idle = {}
        self._wake = threading.Event()

    def pause(self, key):
        with self._lock:
            now = time.monotonic()
            self._idle[key] = _IdleTicket(now, now)

    def skip_poll(self, key):
        with self._lock:
            ticket = self._idle.get(key)
            if ticket is None:
                return False
            now = time.monotonic()
            # Resume normal polling before the broker's 15 s expiry even
            # when heartbeats are blocked or never arrive.
            if now - ticket.confirmed_at >= 10:
                del self._idle[key]
                return False
            ticket.loop_at = now
            return True

    def heartbeat_ticket(self, key):
        with self._lock:
            ticket = self._idle.get(key)
            # Do not keep a blocked or stopped map thread alive on HA.
            if ticket is not None and time.monotonic() - ticket.loop_at < 3:
                return ticket
            return None

    def confirm(self, key, ticket, response):
        with self._lock:
            if ticket is None or self._idle.get(key) is not ticket:
                return
            if response.get("map_idle") is True:
                ticket.confirmed_at = time.monotonic()
            else:
                del self._idle[key]
                self._wake.set()

    def wait(self):
        self._wake.wait(1)
        self._wake.clear()


def exchange(coordinator, payload):
    raw = json.dumps({"protocol":PROTOCOL,**payload},allow_nan=False).encode()
    if len(raw) > contract.MAX_RESULT_BYTES+4096:
        raise ValueError("map_worker_payload_limit")
    request = Request(coordinator["rainmapper_url"].rstrip("/")+WORKER_PATH, data=raw,
                      headers={"Authorization":"Bearer "+coordinator["token"],"Content-Type":"application/json"})
    with urlopen(request,timeout=5) as response:
        data = response.read(contract.MAX_REQUEST_BYTES+4097)
    if len(data) > contract.MAX_REQUEST_BYTES+4096:
        raise ValueError("map_worker_response_limit")
    return json.loads(data)


def run_loop(coordinators, worker_id, executors, stop, busy=lambda:False, transport=exchange, online_slot=None, polling=None):
    """One online slot; private snapshots are synchronized within their association."""
    def announce(executor, response):
        geography = getattr(executor, 'geography', None)
        if geography and response.get('geography'):
            geography.request(response['geography'])

    def readiness(executor):
        return {'capabilities': [model_policy.CAPABILITY, recommendations.CAPABILITY, history.CAPABILITY, contract.COMPETING_CAPABILITY,
                                 *([MAP_IDLE_CAPABILITY] if polling else [])],
                **({'ready_fingerprint': executor.fingerprint} if hasattr(executor, 'prepare') else {}),
                **({'ready_geography': executor.executor_geography} if getattr(executor, 'geography', None) else {})}

    def recovered(key):
        count = failures.pop(key, 0)
        if count:
            retry_after.pop(key)
            remind_after.pop(key)
            _LOG.warning("Map association %s recovered after %d failed attempt%s",
                         key, count, "" if count == 1 else "s")

    ready = {}
    retry_after, failures, remind_after = {}, {}, {}
    try:
        for key,executor in executors.items():
            try:
                ready[key] = executor.ready()
            except Exception:
                ready[key] = False
        while not stop.is_set():
            for coordinator in coordinators:
                key = coordinator["coordinator_id"]
                if stop.is_set() or not ready.get(key):
                    continue
                # A busy announcement is still a network request. Skip this
                # association entirely, without reserving the shared online slot.
                if time.monotonic() < retry_after.get(key, 0):
                    continue
                if polling and polling.skip_poll(key):
                    continue
                reserved = False
                try:
                    if not busy():
                        reserved = online_slot is None or online_slot.acquire(blocking=False)
                    # Announce liveness even when the foreground slot is busy.
                    action = "poll" if reserved else "busy"
                    response = transport(coordinator, {
                        "worker_id": worker_id, "action": action, **readiness(executors[key])})
                    announce(executors[key], response)
                    job = response.get("query") if reserved else None
                    if not job:
                        if reserved and response.get("runtime") and hasattr(executors[key], "prepare"):
                            geo = getattr(executors[key], 'geography', None)
                            if not geo or (response.get('geography') and geo.reference() == response['geography']['fingerprint']):
                                executors[key].prepare(response["runtime"])
                        recovered(key)
                        if polling and response.get("map_idle") is True:
                            polling.pause(key)
                        continue
                    request = contract.parse_request(json.dumps(job["request"]).encode())
                    if request.get("execution") != "worker":
                        raise ValueError("invalid_map_executor")
                    completion = {"worker_id":worker_id,"action":"finish","query_id":job["query_id"],"claim":job["claim"]}
                    try:
                        completion["result"] = (executors[key].execute_snapshot(request, job.get("runtime"))
                            if hasattr(executors[key], "execute_snapshot") else executors[key].execute(request))
                    except Exception:
                        completion["failed"] = True
                    # One identical retry is safe; completion is claim-protected and idempotent.
                    try:
                        transport(coordinator,completion)
                    except Exception:
                        if stop.wait(1):
                            return
                        transport(coordinator,completion)
                    recovered(key)
                except Exception as error:
                    # Only the failed association backs off. Count all failures
                    # but emit at most one reminder per five minutes of outage.
                    count = failures[key] = failures.get(key, 0) + 1
                    now = time.monotonic()
                    retry_after[key] = now + _RETRY_DELAYS[min(count, len(_RETRY_DELAYS)) - 1]
                    if count == 1 or now >= remind_after[key]:
                        _LOG.warning("Map association %s paused after %s (failures: %d)",
                                     key, type(error).__name__, count)
                        remind_after[key] = now + _REMINDER_SECONDS
                finally:
                    if reserved and online_slot is not None:
                        online_slot.release()
            if polling:
                polling.wait()
            else:
                stop.wait(1)
    finally:
        for executor in executors.values():
            executor.close()


def start(config_path, coordinators, worker_id, stop, busy=lambda:False, online_slot=None, worker_data_dir=None, background_slot=None, polling=None):
    config, root = load_config(config_path)
    contexts = config.get("coordinators",{})
    executors = {}
    for coordinator in coordinators:
        key = coordinator["coordinator_id"]
        selected = contexts.get(key)
        if selected is None and (len(coordinators) == 1 or config.get("all_coordinators") is True) and "coordinators" not in config:
            selected = config
        if selected is not None:
            if selected.get("private_runtime"):
                if worker_data_dir is None: raise ValueError("missing_worker_cache_root")
                from rainmapper_core.mushroom_map_runtime import CachedPointExecutor
                executors[key] = CachedPointExecutor(selected, root, coordinator, worker_id, worker_data_dir, background_slot=background_slot)
            else:
                executors[key] = PointExecutor(selected,root)
    thread = threading.Thread(target=run_loop,args=(coordinators,worker_id,executors,stop,busy),
                              kwargs={"online_slot":online_slot,"polling":polling},daemon=True,name="map-worker-reports")
    thread.start()
    return thread
