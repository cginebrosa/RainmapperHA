"""Verify the rebuilt HA image on the Dec 2026 local snapshot. No worker or host network."""
import hashlib
from pathlib import Path
import subprocess
import sys

FILES = ["web_server.py", "mushroom_prediction_map_ui.py",
         *["rainmapper_core/mushroom_" + module + ".py" for module in
           ("read_places", "read_geometry", "read_forecast", "map_read")]]


def run(replay):
    root = Path(__file__).resolve().parents[2]
    archive = root / "docker-media/rainmapper/cache/predictor-runtime-archives"
    if replay:
        import json
        meta = json.loads((archive/"published-runtime.json").read_bytes())
        sealed = archive / "mushroom_ml_version_registry.runtime.json"
        assert ("sha256:" + hashlib.sha256(sealed.read_bytes()).hexdigest()
                == meta["source_state"]["data/mushroom_ml_version_registry.json"]["sha256"])
    args = ["docker", "run", "--rm", "-i", "--network", "none", "--read-only",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=32m"]
    for local, container, names in [
        ("docker-media/rainmapper", "/media/rainmapper", [
            ".media-layout-v1.json", "geography", "results/predictor-precompute/active.sqlite3",
            "cache/predictor-runtime-archives/published-runtime.json"]),
        ("docker-data", "/share/rainmapper", [
            "stations.txt", "Data/weather-history", "prediction-map/config.json",
            *["mushroom-data/mushroom_" + name + ".json" for name in (
              "known_sites", "ml_prediction_policy", "ml_version_registry", "profiles",
              "observations", "reference_catalogs")]]),
    ]:
        for name in names:
            source = (root/local/name).resolve(strict=True)
            if replay and name == "mushroom-data/mushroom_ml_version_registry.json":
                source = sealed
            args.extend(["--mount", f"type=bind,src={source},dst={container}/{name},readonly"])
    args.extend(["--mount", f"type=bind,src={root}/assistant/map,dst=/app/assistant/map,readonly"])
    digests = [hashlib.sha256((root/("" if "/" in name else "rainmapper-app/app")/name).read_bytes()).hexdigest()
               for name in FILES]
    test = subprocess.run(args + ["--entrypoint", "python", "rainmapperha:map-read-check", "-B", "-", str(replay), *digests],
                          input=Path(__file__).read_bytes())
    if test.returncode:
        sys.exit(test.returncode)


def verify():
    from datetime import date
    from http.client import HTTPConnection
    from http.server import ThreadingHTTPServer
    import json
    import secrets
    from tempfile import TemporaryDirectory
    from threading import Thread
    from unittest.mock import patch

    replay = sys.argv[1] == "True"
    print("Registro sellado" if replay else "Registro de la copia local")
    assert len(sys.argv[2:]) == len(FILES)
    for name, digest in zip(FILES, sys.argv[2:]):
        assert hashlib.sha256((Path("/app")/name).read_bytes()).hexdigest() == digest, name
    print("SHA256 OK", len(FILES))
    import web_server as web
    import mushroom_prediction_map_ui as ui
    from assistant.map import queries
    from rainmapper_core import mushroom_map_read as m, mushroom_read_forecast as f

    class LocalHandler(web.RainmapperHandler):
        def log_message(self, *args):
            pass

    with TemporaryDirectory() as tmp, ThreadingHTTPServer(("127.0.0.1", 0), LocalHandler) as server:
        web.USERS_JSON_PATH, web.DEVICES_PATH = Path(tmp)/"users.json", Path(tmp)/"devices.json"
        server.rainmapper_listener_role = "web"
        Thread(target=server.serve_forever, daemon=True).start()
        secret = secrets.token_urlsafe()
        user = dict(username="tester", role="free", password=web.hash_password(secret))
        web.write_users({"tester": user})
        status, login = web.login_user("tester", secret, "", "test")
        assert status == 200
        auth = {"Authorization": "Bearer " + login["session_token"], "X-Rainmapper-Device": login["device_id"]}

        def read(query, want=200, headers=auth):
            conn = HTTPConnection(*server.server_address, timeout=15)
            try:
                conn.request("GET", m.contract.API_PATH + "/" + query, headers=headers)
                response = conn.getresponse()
                raw = response.read(m.LIMIT + 1)
                print(query.split("?")[0], response.status, len(raw), "bytes")
                if response.status == 503 and want == 200 and query.startswith("read/"):
                    action, params = query[5:].split("?")
                    m.project(action, m.parameters(action, params))
                assert response.status == want and len(raw) <= m.LIMIT
                if want == 200:
                    assert "no-store" in response.getheader("Cache-Control", "")
                    return json.loads(raw)
            finally:
                conn.close()

        place = m.municipality("Manresa")["codigo_ign"]
        recent = "read/weather?place=" + place + "&days=7"
        history = recent + "&end=2026-12-08"
        tomorrow = "read/forecast?place=" + place + "&date=tomorrow&radius=80"
        read(recent, 401, {})
        read(history, 403)
        read(tomorrow, 403)
        print("Reciente", read(recent)["estado"])
        user.update(can_use_prediction_map="true", can_use_observations_map="true", can_use_historical_map="true")
        web.write_users({"tester": user})
        obs = read("observations/species")
        print("Observaciones locales", sum(row["count"] for row in obs["species"]))
        weather = read(history)
        assert weather["estado"] == "completo" and weather["hasta"] == "2026-12-08"
        with patch.object(queries, "report", return_value=weather):
            assert queries.weather("Manresa", 7, "2026-12-08")["estaciones"]
        print("Histórico", len(weather["estaciones"]), "estaciones")
        assert read(tomorrow)["estado"] == "caducado"
        # Replay an in-window date only inside this process. No changes to the host clock.
        stamp = "2026-11-08"
        with patch.object(m, "calendar", return_value=(date(2026, 11, 7), "Europe/Madrid")):
            if not replay:
                try:
                    f.fingerprint()
                except ValueError as exc:
                    assert str(exc) == "Predictor runtime model settings changed."
                    read(tomorrow, 503)
                    print("Política distinta, no se emite recomendación")
                else:
                    read(tomorrow)
                server.shutdown()
                return
            forecast = read(tomorrow)
            assert forecast["estado"] in {"parcial", "completo"} and forecast["fecha"] == stamp
            with patch.object(queries, "report", return_value=forecast):
                assert queries.forecast("Manresa", 80, "mañana")["resultados"]
            print("Reproducción", forecast["clasificadas"], forecast["abstenciones"], forecast["favorables"])
            assert read(tomorrow + "&species=cantharellus_lutescens")["estado"] == "especie_sin_modelo"
        path = f.paths.mushroom_predictor_precompute_artifact_path()
        with f.weekly.ArtifactReader(path, expected_identity=None, validate_context=False) as reader:
            request = f.weekly._batch_request(reader.identity, view="recommender",
                        species_id=reader.identity.trained_species_ids[0], target_date=stamp)
            expected = f.weekly.lookup_active_artifact(path, runtime_fingerprint=f.fingerprint(), request=request)
            assert expected.hit and expected.response["data"]["species"] == f.read_day(reader, stamp)
        user.update(can_use_observations_map="false")
        web.write_users({"tester": user})
        read(tomorrow, 403)
        read("observations/species", 403)
        server.shutdown()
        assert ui._broker is None
        print("HTTP, revocación y paridad con Predictor OK, sin broker")


if __name__ == "__main__":
    if sys.argv[0] == "-":
        verify()
    else:
        run(False)
        run(True)
