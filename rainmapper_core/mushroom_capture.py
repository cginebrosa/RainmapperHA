"""One authenticated field observation, optionally accompanied by a small JPEG."""
from datetime import UTC, date, datetime, timedelta
import hashlib
import io
import json
import math
import re
from subprocess import TimeoutExpired
from urllib.parse import urlencode

from . import mushroom_map_known_sites, mushroom_map_observations as overlay, mushroom_paths
from .mushroom_observations import finalize_observation_payload

PREFIX = "/api/mushrooms/prediction-map/capture/"
RECORD = "can_record_observations"
PHOTO = "can_attach_observation_photos"
HEADER = 2048
PHOTO_BYTES = 1024 * 1024
MAX_BYTES = HEADER + 1 + PHOTO_BYTES


def catalog(store):
    if any(store.current_path(kind).stat().st_size > overlay.MAX_FILE_BYTES for kind in ("profiles", "catalogs")):
        raise ValueError("catalog size")
    profiles = store.load("profiles")["species_profiles"]
    levels = store.load("catalogs")["catalogs"]["observation_flush_abundance"]
    if len(profiles) > overlay.MAX_SPECIES or len(levels) > overlay.MAX_ABUNDANCES:
        raise ValueError("catalog size")
    return {
        "species": [[row["species_id"], row["scientific_name"], *(row.get("common_names") or [])[:12]]
                    for row in profiles],
        "levels": [[row["id"], {lang: row["label"][lang] for lang in ("es", "ca", "en")}] for row in sorted(levels, key=lambda x: x["sort_order"])
                   if row["id"] != "pending"],
    }


def number(value, lower, upper):
    return type(value) in (float, int) and math.isfinite(value) and lower <= value <= upper


def validate(data, has_photo):
    if not isinstance(data, dict) or set(data) - {"altitude"} != {
        "id", "species", "level", "day", "lat", "lon", "source", "accuracy", "dateSource", "photo"
    }:
        raise ValueError
    if not all(isinstance(data[k], str) for k in ("id", "species", "level", "day", "source", "dateSource")):
        raise ValueError
    if not re.fullmatch(r"[a-f0-9]{32}", data["id"]) or data["photo"] is not has_photo:
        raise ValueError
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", data["day"]):
        raise ValueError
    if date.fromisoformat(data["day"]) > datetime.now(UTC).date() + timedelta(days=1):
        raise ValueError
    if not number(data["lat"], -90, 90) or not number(data["lon"], -180, 180):
        raise ValueError
    if data["source"] not in ("manual_decimal", "device_gps", "photo_exif") or data["dateSource"] not in ("device", "manual", "photo_exif"):
        raise ValueError
    if data["accuracy"] is not None and not number(data["accuracy"], 0, 100000):
        raise ValueError
    if "altitude" in data and (data["source"] == "manual_decimal" or not number(data["altitude"], -500, 9000)):
        raise ValueError


def capture_altitude(data):
    """Keep the selected point's measurement, or sample the local terrain."""
    if "altitude" in data:
        # The altitude catalog uses imported for device measurements.
        return data["altitude"], "photo_exif" if data["source"] == "photo_exif" else "imported"
    from . import mushroom_gis_lab
    try:
        result = mushroom_gis_lab.sample_dem(data["lon"], data["lat"], None)
    except (OSError, ValueError, TimeoutExpired):
        return None, None
    meters = result.get("elevation_m")
    if result.get("status") == "ok" and number(meters, -500, 9000):
        return meters, "dem"
    return None, None


def observation(user, data, oid, digest):
    now = datetime.now(UTC).isoformat(timespec="seconds")
    name = user.get("name") or user["username"]
    lat, lon = data["lat"], data["lon"]
    row = {
        "observation_id": oid, "species_id": data["species"], "observed_at": data["day"],
        "flush_abundance": data["level"], "micro_area_id": None,
        "location": {"lat": lat, "lon": lon, "input": f"{lat}, {lon}", "source": data["source"],
                     "precision_m": data["accuracy"], "precision_origin": "declared" if data["accuracy"] is not None else "manual"},
        "observer": {"name": name, "expertise": "unknown"},
        "source": {"type": "personal_observation", "label": "Rainmapper · Mapa"},
        "source_quality": 0.75, "validation_status": "draft", "calibration_use": "review",
        "site_context": {},
        "metadata": {"created_by": user["username"], "updated_by": user["username"],
                     "created_at": now[:10], "updated_at": now[:10], "received_at": now,
                     "date_source": data["dateSource"], "capture_digest": digest},
    }
    if user.get("observation_owner"):
        row["metadata"]["observation_owner"] = user["observation_owner"]
    try:
        row["micro_area_id"] = mushroom_map_known_sites.unique_micro_area(lon, lat)
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        # A missing or unreadable local catalog must not lose a field observation.
        pass
    meters, source = capture_altitude(data)
    if meters is not None:
        row["altitude"] = {"meters": round(meters), "source": source, "resolved_at": now[:10]}
        if source == "imported":
            row["metadata"]["altitude_source"] = "device_gps"
    return finalize_observation_payload(row)


def attach(row, image):
    # Keep one standard EXIF block on the stored copy. Map previews omit EXIF.
    from PIL import Image
    try:
        with Image.open(io.BytesIO(image), formats=["JPEG"]) as pic:
            if max(pic.size) > 1600:
                raise ValueError
            exif = pic.info.get("exif", b"")
            if len(exif) > 65533 or not exif.startswith((b"Exif\x00\x00II*\x00", b"Exif\x00\x00MM\x00*")):
                exif = b""
            output = io.BytesIO()
            rgb = pic.convert("RGB")
            rgb.info.clear()
            for quality in (86, 70, 50):
                output.seek(0)
                output.truncate()
                rgb.save(output, "JPEG", quality=quality, exif=exif)
                if output.tell() <= PHOTO_BYTES:
                    break
            else:
                raise ValueError
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError("invalid JPEG") from exc
    year = row["observed_at"][:4]
    folder = mushroom_paths.mushroom_observation_photos_dir() / year
    folder.mkdir(parents=True, exist_ok=True)
    name = row["observation_id"] + ".jpg"
    path = folder / name
    relative = f"media/observation-photos/{year}/{name}"
    row["media"] = [{"kind": "photo", "path": relative, "url": "./observation-media?"+urlencode({"path": relative}),
                     "stored_filename": name, "original_filename": name, "content_type": "image/jpeg",
                     "size_bytes": output.tell(), "resized": True, "exif_preserved": bool(exif), "variant": "display"}]
    with path.open("xb") as stream:
        try:
            stream.write(output.getbuffer())
            stream.flush()
        except OSError:
            path.unlink(missing_ok=True)
            raise
    return path


def save(store, user, raw, data, photo, archive):
    # The caller holds the same mutation lock used by the observations editor.
    oid = "obs_map_" + hashlib.sha256((user["username"]+"\0"+data["id"]).encode()).hexdigest()[:32]
    digest = hashlib.sha256(raw).hexdigest()
    receipt = {"id": data["id"], "observation": oid, "photo": bool(photo)}
    if store.current_path("observations").stat().st_size > overlay.MAX_FILE_BYTES:
        return 409, {"error": "observation_limit"}
    payload = store.load("observations")
    rows = payload["observations"]
    for archived in (False, True):
        source = archive(store)["observations"] if archived else rows
        for row in source:
            if row["observation_id"] == oid:
                if (row["metadata"].get("capture_digest") != digest or
                        overlay.capture_owner(row) != overlay.account_owner(user)):
                    return 409, {"error": "capture_conflict"}
                return 200, receipt
    options = catalog(store)
    if not any(s[0] == data["species"] for s in options["species"]) or not any(a[0] == data["level"] for a in options["levels"]):
        raise ValueError
    if len(rows) >= overlay.MAX_RECORDS or store.current_path("observations").stat().st_size + 8192 > overlay.MAX_FILE_BYTES:
        return 409, {"error": "observation_limit"}
    row = observation(user, data, oid, digest)
    path = attach(row, photo) if photo else None
    try:
        rows.append(row)
        payload.setdefault("metadata", {}).update(updated_by="map", updated_at=row["metadata"]["updated_at"])
        if not store.replace("observations", payload).ok:
            raise ValueError
    except Exception:
        if path:
            path.unlink(missing_ok=True)
        raise
    return 201, receipt


def serve(handler, action, store, lock, archive):
    def send(status, value):
        raw = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()
        if len(raw) > 32768:
            return handler.send_json(503, {"error": "capture_catalog_limit"})
        handler.send_bytes(status, raw, "application/json; charset=utf-8", {"Cache-Control": "private, no-store"})

    user = handler.require_authentication()
    if not user:
        return
    if user.get(RECORD) is not True:
        return send(403, {"error": "capture_permission"})
    if action == "save" and user.get(PHOTO) is not True and handler.headers.get("X-Rainmapper-Photo") == "1":
        return send(403, {"error": "photo_permission"})
    raw = handler.read_request_body(MAX_BYTES if user.get(PHOTO) else HEADER + 1) if action == "save" else b""
    try:
        if action == "catalog":
            return send(200, dict(catalog(store), photos=user.get(PHOTO) is True))
        if action != "save":
            return send(404, {"error": "not_found"})
        split = raw.find(b"\n", 0, HEADER + 1)
        if split < 1 or len(raw) - split - 1 > PHOTO_BYTES:
            raise ValueError
        data = json.loads(raw[:split])
        photo = memoryview(raw)[split+1:]
        validate(data, bool(photo))
        with lock:
            current = handler.assistant_session()
            if not current or overlay.account_owner(current) != overlay.account_owner(user) or current.get(RECORD) is not True:
                return send(403, {"error": "capture_permission"})
            if photo and current.get(PHOTO) is not True:
                return send(403, {"error": "photo_permission"})
            result = save(store, current, raw, data, photo, archive)
        return send(*result)
    except (ValueError, KeyError, TypeError, RecursionError, OverflowError):
        return send(400, {"error": "invalid_capture"})
    except OSError:
        return send(503, {"error": "capture_unavailable"})
