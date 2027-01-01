"""Optional prediction-map route using the unmodified meteorological viewer."""

from __future__ import annotations

import json
import os
import threading
from zoneinfo import available_timezones
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

import mushroom_profiles_ui
from rainmapper_core import mushroom_map_assistant as assistant
from rainmapper_core import mushroom_prediction_map as contract
from rainmapper_core import mushroom_map_history as history
from rainmapper_core import mushroom_map_observations as observations
from rainmapper_core import mushroom_map_known_sites as known_sites
from rainmapper_core import mushroom_map_competing as competing
from rainmapper_core.mushroom_map_queries import QueryBroker, QueryError

_broker = None
_broker_lock = threading.Lock()


def broker():
    global _broker
    with _broker_lock:
        if _broker is None:
            executor = None
            publication = None
            geography = None
            path = os.environ.get("RAINMAPPER_PREDICTION_MAP_CONFIG")
            if not path:
                for installed in (Path('/share/rainmapper/prediction-map/config.json'),
                                  Path('/media/rainmapper/geography/map-config.json')):
                    if installed.is_file():
                        path = str(installed)
                        break
            if path:
                from rainmapper_core.mushroom_map_execution import load_config, PointExecutor
                config, root = load_config(path)
                if config.get("geography_publication_root"):
                    from rainmapper_core.mushroom_map_geography_runtime import GeographyPublication, PublishedPointExecutor
                    geography = GeographyPublication(root / config["geography_publication_root"])
                    executor = PublishedPointExecutor(config, root, geography)
                else:
                    executor = PointExecutor(config,root)
                if config.get("private_runtime"):
                    from rainmapper_core.mushroom_map_runtime import MapPublication
                    publication = MapPublication(config, root)
            _broker = QueryBroker(executor, publication=publication, geography=geography)
        return _broker


def map_idle_heartbeat(worker_id):
    # A heartbeat must never initialize the map or any of its readers.
    current = _broker
    return current is not None and current.idle_heartbeat(worker_id)


def serve_worker_api(handler, authenticate):
    from rainmapper_core.mushroom_map_worker import PROTOCOL
    from rainmapper_core.mushroom_worker_registry import WORKER_ID_PATTERN
    try:
        raw = handler.read_request_body(contract.MAX_RESULT_BYTES+4096)
        if len(raw) > contract.MAX_RESULT_BYTES+4096:
            raise QueryError("worker_payload_limit",413)
        payload = json.loads(raw)
        token, _ = handler.auth_credentials()
        worker_id = payload.get("worker_id", "")
        if not isinstance(worker_id,str) or not WORKER_ID_PATTERN.fullmatch(worker_id) or not authenticate(worker_id,token):
            raise QueryError("forbidden",403)
        if payload.get("protocol") != PROTOCOL:
            raise QueryError("unsupported_protocol")
        if payload.get("action") in {"runtime_manifest", "runtime_object", "geography_manifest", "geography_object"}:
            public_geo = payload["action"].startswith("geography_")
            publication = broker().geography if public_geo else broker().publication
            if publication is None: raise QueryError("map_runtime_unavailable", 503)
            fingerprint = payload.get("fingerprint")
            if not isinstance(fingerprint, str): raise QueryError("invalid_map_reference")
            if payload["action"].endswith("_manifest"):
                from rainmapper_core.mushroom_map_runtime import encode
                raw_manifest = encode(publication.lookup(fingerprint)["manifest"])
                handler.send_bytes(200, raw_manifest, "application/json", {"Cache-Control":"no-store"})
            else:
                offset = payload.get("offset", 0) if public_geo else 0
                source, size = (publication.object(fingerprint, payload.get("file"), offset) if public_geo
                                else publication.object(fingerprint, payload.get("file")))
                with source.open("rb") as stream:
                    if not public_geo and source.stat().st_size != size: raise QueryError("map_object_changed", 409)
                    stream.seek(offset)
                    handler.send_response(200)
                    handler.send_header("Content-Type", "application/octet-stream")
                    handler.send_header("Content-Length", str(size))
                    handler.send_header("Cache-Control", "no-store")
                    handler.end_headers()
                    remaining = size
                    while remaining:
                        chunk = stream.read(min(1024*1024, remaining))
                        if not chunk: raise OSError("map_object_truncated")
                        handler.wfile.write(chunk); remaining -= len(chunk)
            return
        if payload.get("action") in {"poll", "busy"}:
            current = broker()
            reference, geo_ref = None, None
            eligible = True
            unavailable_reason = None
            if current.publication:
                try: reference = current.publication.reference()
                except QueryError: reference = None
                eligible = eligible and reference is not None and payload.get("ready_fingerprint") == reference['fingerprint']
                if reference is None:
                    unavailable_reason = 'map_data_updating'
                elif payload.get('ready_fingerprint') != reference['fingerprint']:
                    unavailable_reason = 'map_data_syncing'
                if reference:
                    eligible = eligible and set(reference.get('required_capabilities', [])) <= set(payload.get('capabilities') or [])
                    if not set(reference.get('required_capabilities', [])) <= set(payload.get('capabilities') or []):
                        unavailable_reason = unavailable_reason or 'worker_incompatible'
            if current.geography:
                try: geo_ref = current.geography.reference()
                except QueryError: geo_ref = None
                eligible = eligible and geo_ref is not None and payload.get('ready_geography') == geo_ref['fingerprint']
                if geo_ref is None:
                    unavailable_reason = 'map_data_updating'
                elif payload.get('ready_geography') != geo_ref['fingerprint']:
                    unavailable_reason = unavailable_reason or 'map_data_syncing'
                if reference and geo_ref:
                    reference = {**reference, 'geography': geo_ref}
            # Cache eligibility survives a busy online slot; the bounded map
            # queue can wait without accepting unprepared/stale generations.
            if not current.publication and not current.geography and payload['action'] == 'busy':
                eligible = False
            result = current.worker_poll(worker_id, busy=payload['action'] == 'busy' or not eligible,
                ready=eligible, capabilities=payload.get("capabilities"), unavailable_reason=unavailable_reason,
                versions=((reference or {}).get("fingerprint"), (geo_ref or {}).get("fingerprint")))
            if current.publication: result['runtime'] = reference
            if current.geography:
                result['geography'] = geo_ref
        elif payload.get("action") == "finish":
            result = broker().finish(worker_id,payload)
        else:
            raise QueryError("invalid_action")
        send_json(handler,200,result)
    except (ValueError, TypeError, AttributeError) as error:
        send_json(handler,getattr(error,"status",400),{"error":str(error)})


def send_json(handler, status: int, payload: dict) -> None:
    handler.send_bytes(status, contract.encode_result(payload), "application/json; charset=utf-8",
                       {"Cache-Control": "no-store, max-age=0"})


def serve_api(handler, path: str, *, post: bool = False) -> None:
    user = handler.require_authentication()
    if not user:
        return
    action = path.removeprefix(contract.API_PATH)
    if action.startswith("/read/"):
        from rainmapper_core import mushroom_map_read
        name = action.removeprefix(mushroom_map_read.PREFIX)
        if name.startswith("map-") and assistant.token():
            try:
                assistant.authorize(handler, user, name.removeprefix("map-"))
            except assistant.Failure as exc:
                return send_json(handler, exc.status, {"error": "forbidden"})
            if not assistant.channel.online():
                return send_json(handler, 503, {"error": "offline"})
        status, result = mushroom_map_read.dispatch(name, urlsplit(handler.path).query, user, post)
        if status == 200 and name.startswith("map-") and assistant.token():
            try:
                assistant.authorize(handler, user, name.removeprefix("map-"))
                if name == "map-forecast" and handler.headers.get("X-Assistant-Explain") == "1":
                    return assistant.run(handler, user, "forecast", b"", forecast=result)
            except assistant.Failure as exc:
                return send_json(handler, exc.status, {"error": "forbidden"})
        send_json(handler, status, result)
        return
    if action == '/known-sites':
        if user.get(known_sites.PERMISSION) is not True:
            send_json(handler, 403, {'error': 'forbidden'})
            return
        if post:
            send_json(handler, 405, {'error': 'method_not_allowed'})
            return
        try:
            handler.send_bytes(200, known_sites.response(), 'application/json; charset=utf-8',
                               {'Cache-Control': 'private, no-store, max-age=0'})
        except known_sites.SitesError as exc:
            send_json(handler, exc.status, {'error': str(exc)})
        except (OSError, ValueError, TypeError, KeyError):
            send_json(handler, 503, {'error': 'known_sites_unavailable'})
        return
    site_access = user.get(known_sites.PERMISSION) is True
    record_access = user.get("can_record_observations") is True and bool(user.get("username"))
    observation_access = user.get(observations.PERMISSION) is True
    if action.startswith('/observations/'):
        if not (observation_access or record_access):
            send_json(handler, 403, {'error': 'forbidden'})
            return
        try:
            if post:
                raise observations.ObservationError('method_not_allowed', 405)
            query = urlsplit(handler.path).query
            if len(query) > 2048:
                raise observations.ObservationError('request_too_large', 413)
            values = parse_qs(query, max_num_fields=6)
            if any(len(v) != 1 for v in values.values()):
                raise observations.ObservationError('invalid_parameters')
            params = {k: v[0] for k, v in values.items()}
            owner = None if observation_access else observations.account_owner(user)
            if action == '/observations/photo':
                handler.send_bytes(200, observations.photo(params, owner=owner), 'image/jpeg',
                                   {'Cache-Control': 'private, no-store, max-age=0',
                                    'X-Content-Type-Options': 'nosniff'})
                return
            payload = observations.response(action.removeprefix('/observations/'), params,
                                            owner=owner, include_sites=site_access)
            handler.send_bytes(200, observations.encode(payload), 'application/json; charset=utf-8',
                               {'Cache-Control': 'private, no-store, max-age=0'})
        except observations.ObservationError as exc:
            send_json(handler, exc.status, {'error': str(exc)})
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            send_json(handler, 503, {'error': 'observations_unavailable'})
        return
    assistant_access = user.get("can_use_map_assistant") is True
    if not contract.can_access(user) and user.get(history.PERMISSION) is not True and not observation_access and not (
        (assistant_access or site_access or record_access) and not post and action == "/capabilities"
    ):
        send_json(handler, 403, {"ok": False, "error": "forbidden"})
        return
    if not post and action == "/capabilities":
        map_access = {observations.PERMISSION: observation_access, known_sites.PERMISSION: site_access,
                      "can_record_observations": record_access, "can_use_map_assistant": assistant_access}
        if not contract.can_access(user) and user.get(history.PERMISSION) is not True:
            send_json(handler, 200, {contract.PERMISSION: False, history.PERMISSION: False,
                                   **map_access,
                                   'executors': {'local': False, 'worker': False}})
            return
        current = broker()
        current.note_activity()
        available = current.capabilities()
        data_mode = "prediction" if getattr(current.executor, "model", None) is not None else "simulation"
        send_json(handler, 200, {
            "contract": contract.CONTRACT_ID, contract.PERMISSION: contract.can_access(user),
            history.PERMISSION: user.get(history.PERMISSION) is True,
            **map_access,
            "history_contract": history.CONTRACT,
            "admin_only": False, "data_mode": data_mode, "worker_ready": available["worker"],
            "executors": available,
            "calendar_timezone": getattr(current.executor,'calendar_timezone','Europe/Madrid'),
            "prediction_defaults": competing.defaults(),
            "max_horizon_days": 7, "max_species": contract.MAX_SPECIES,
        })
        return
    if post and action in {"/demo", "/queries"}:
        try:
            request = contract.parse_request(handler.read_request_body(contract.MAX_REQUEST_BYTES))
            historical = history.is_request(request)
            if not historical:
                defaults = competing.defaults()
                enabled = request.get('competing_selection', defaults['competing_selection'])
                if enabled:
                    request['competing_selection'] = True
                    request.setdefault('k_value', defaults['k_value'])
                else:
                    request.pop('competing_selection', None)
                    request.pop('k_value', None)
            if request.get('observation_id') and user.get(observations.PERMISSION) is not True:
                raise QueryError('forbidden', 403)
            if not (user.get(history.PERMISSION) is True if historical else contract.can_access(user)):
                raise QueryError('forbidden', 403)
            if historical:
                if action != '/queries':
                    raise QueryError('invalid_action')
                from rainmapper_core.geojson import load_ignore_station_codes
                request['settings'] = {'include_aemet': True, 'minimum_rain': 0,
                    'history_records': min(90, max(1, int(os.environ.get('RAINMAPPER_LAST_RAINS_HISTORY', '30')))),
                    'ignored': sorted(load_ignore_station_codes(os.environ.get('RAINMAPPER_IGNORE_STATIONS_TOMAP_FILE', '/app/ignore_stations_tomap.txt')))}
            if action == "/queries":
                accepted = broker().submit(str(user.get("username","admin")),request)
                send_json(handler,202,accepted)
                return
            send_json(handler, 200, contract.demo_result(request))
        except ValueError as exc:
            send_json(handler, getattr(exc,"status",400), {"ok": False, "error": str(exc)})
        return
    if action.startswith("/queries/"):
        parts = action.split("/")
        cancelling = post and len(parts) == 4 and parts[3] == "cancel"
        if cancelling or (not post and len(parts) == 3):
            try:
                queries, key = broker(), parts[2]
                owner = str(user.get('username', 'admin'))
                historical = queries.is_history(owner, key)
                observation = queries.is_observation_check(owner, key)

                def authorize(current):
                    if str(current.get('username', 'admin')) != owner:
                        raise QueryError('query_not_found', 404)
                    if observation and current.get(observations.PERMISSION) is not True:
                        raise QueryError('forbidden', 403)
                    if not (current.get(history.PERMISSION) is True if historical else contract.can_access(current)):
                        raise QueryError('forbidden', 403)

                authorize(user)
                if (not cancelling and urlsplit(handler.path).query == 'wait=1'
                        and queries.wait_for_result(owner, key)):
                    current = handler.require_authentication()
                    if not current:
                        return
                    authorize(current)
                status, result = queries.status(owner, key, cancel=cancelling)
                send_json(handler,status,result)
            except QueryError as error:
                send_json(handler,error.status,{"error":str(error)})
            return
    send_json(handler, 404, {"ok": False, "error": "not_found"})


def assistant_demo_enabled() -> bool:
    return (os.environ.get("RAINMAPPER_APP_VERSION") == "local-ha-ui"
            and os.environ.get("RAINMAPPER_MAP_ASSISTANT_DEMO") == "true")


def serve_viewer(handler, requested_path: str, *, assets: Path, config_js: str, cache_bust) -> None:
    if not requested_path:
        handler.redirect_to("/protected/maplibre/index.html")
        return
    relative = requested_path.lstrip("/") or "index.html"
    extension_assets = assets.parent / "prediction-map"
    if relative == "index.html":
        # Both viewer URLs compose the shared weather template and resources.
        try:
            page = cache_bust((assets / "index.html").read_text(encoding="utf-8"))
        except OSError:
            handler.send_bytes(404, b"Not found", "text/plain; charset=utf-8")
            return
        page = page.replace("</body>", '<script src="prediction-bootstrap.js"></script>\n</body>')
        handler.send_bytes(200, page.encode("utf-8"), "text/html; charset=utf-8",
                           {"Cache-Control": "no-store, max-age=0"})
        return
    if relative == "config.js":
        labels = {key.removeprefix("ui.prediction_map_"): values
                  for key, values in mushroom_profiles_ui.PARAMETER_LABELS.items()
                  if key.startswith("ui.prediction_map_")}
        config = {"apiBase": contract.API_PATH, "contract": contract.CONTRACT_ID, "labels": labels,
                  "observationsMobileEnabled": os.environ.get('RAINMAPPER_MAPLIBRE_OBSERVATIONS_MOBILE_ENABLED', 'false').lower() == 'true',
                  "historyContract": history.CONTRACT,
                  "calendarTimezones": sorted(available_timezones()),
                  "defaultCalendarTimezone": "Europe/Madrid"}
        if assistant.token():
            config.update(assistantLive=True, assistantLocalVoice=True, assistantLocalQwen=True, assistantField=True)
        elif assistant_demo_enabled():
            config["assistantDemo"] = True
        source = config_js + "\nwindow.RAINMAPPER_CONFIG.predictionMap = " + json.dumps(config) + ";\n"
        handler.send_bytes(200, source.encode("utf-8"), "application/javascript",
                           {"Cache-Control": "no-store, max-age=0"})
        return
    assistant_assets = {"assistant.js", "assistant.css", "assistant-demo.js", "assistant-voice.js", "assistant-labels.js",
                        "assistant-places.js", "assistant-qwen.js"}
    if relative in assistant_assets and not (assistant_demo_enabled() or assistant.token()):
        handler.send_bytes(404, b"Not found", "text/plain; charset=utf-8")
        return
    capture_assets = {"capture.js", "capture.css", "capture-photo.js", "capture-queue.js",
                      "capture-worker.js", "capture-labels.js", "capture-offline.html"}
    if relative in capture_assets or relative in assistant_assets or relative in {"prediction-bootstrap.js", "prediction-mode.js", "prediction-mode.css", "prediction-weather.js", "historical-mode.js", "historical-mode.css", "observations-mode.js", "observations-mode.css", "known-sites-mode.js", "known-sites-mode.css", "measurement-mode.js", "measurement-mode.css", "measurement-terrain.js"}:
        content_type = {".css": "text/css", ".html": "text/html; charset=utf-8"}.get(
            "." + relative.rsplit(".", 1)[-1], "application/javascript")
        try:
            source = (extension_assets / relative).read_bytes()
        except OSError:
            handler.send_bytes(404, b"Not found", "text/plain; charset=utf-8")
            return
        handler.send_bytes(200, source, content_type,
                           {"Cache-Control": "no-store, max-age=0"})
        return
    handler.serve_protected_maplibre("/" + relative)
