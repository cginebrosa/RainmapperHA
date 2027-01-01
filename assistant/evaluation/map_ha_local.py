"""Verify the rebuilt HA image on the Dec 2026 local snapshot. No worker or host network."""
import hashlib
from pathlib import Path
import subprocess
import sys

FILES = ["web_server.py", "mushroom_prediction_map_ui.py",
         *["rainmapper_core/viewers/prediction-map/" + name for name in
           ("assistant.js", "assistant-qwen.js", "assistant-places.js", "assistant-labels.js",
            "assistant.css", "assistant-voice.js", "observations-mode.js", "prediction-bootstrap.js")],
         *["rainmapper_core/mushroom_" + module + ".py" for module in
           ("read_places", "read_geometry", "read_forecast", "read_field", "map_read", "paths", "store",
            "map_weather", "map_known_sites", "map_observations", "prediction_map", "phenology", "map_assistant",
            "predictor_runtime", "predictor_precompute")]]


def image_args(network):
    from rainmapper_core import mushroom_predictor_runtime as runtime

    root = Path(__file__).resolve().parents[2]
    archive = root / "docker-media/rainmapper/cache/predictor-runtime-archives"
    if runtime._dirty_publication_path(archive / "published-runtime.json").exists():
        raise ValueError("Dirty local publication")
    args = ["docker", "run", "--pull", "never", "--rm", "-i", *network, "--read-only",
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
            args.extend(["--mount", f"type=bind,src={source},dst={container}/{name},readonly"])
    digests = [hashlib.sha256((root/("" if "/" in name else "rainmapper-app/app")/name).read_bytes()).hexdigest()
               for name in FILES]
    return args + ["--entrypoint", "python", "rainmapperha:map-read-check", "-B", "-", *digests]


def run():
    test = subprocess.run(image_args(["--network","none"]), input=Path(__file__).read_bytes())
    if test.returncode:
        sys.exit(test.returncode)


def verify():
    from datetime import date, timedelta
    from http.client import HTTPConnection
    from http.server import ThreadingHTTPServer
    import json
    import secrets
    from tempfile import TemporaryDirectory
    from threading import Thread

    assert len(sys.argv[1:]) == len(FILES)
    for name, digest in zip(FILES, sys.argv[1:]):
        assert hashlib.sha256((Path("/app")/name).read_bytes()).hexdigest() == digest, name
    assert json.loads(Path("/app/mushroom-data/mushroom_observations.json").read_bytes())["observations"] == []
    print("SHA256 OK", len(FILES), "y observaciones de fábrica vacías")
    import web_server as web
    import mushroom_prediction_map_ui as ui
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
                    action, _, params = query[5:].partition("?")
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
        read("read/seasons", 401, {})
        calendar = read("read/seasons")
        today, zone = m.calendar()
        assert calendar["hoy"] == today.isoformat() and calendar["zona_horaria"] == zone
        print("Calendario", today, zone, len(calendar["perfiles"]), "perfiles")
        assert read("read/municipality?place=Manresa")["codigo_ign"] == place
        assert read("read/seasons?species=ceps")["hospedadores_principales"]
        read("read/records?species=camagrocs", 403)
        read("read/observations?month=11", 403)
        read("read/observations?dates=1", 403)
        read("read/conditions?days=15", 403)
        read(history, 403)
        read(tomorrow, 403)
        current = read(recent)
        assert current["hasta"] == (today - timedelta(days=1)).isoformat()
        print("Reciente", current["estado"], current["hasta"])
        user.update(can_use_prediction_map="true", can_use_observations_map="true", can_use_known_sites_map="true", can_use_historical_map="true")
        web.write_users({"tester": user})
        destinations = ["read/map-site?place=Alinya", "read/map-records?species=Lactarius+deliciosus",
                        "read/map-conditions?days=15&place=Berga&radius=30&species=Cantharellus+lutescens&end=2026-12-30",
                        "read/map-forecast?species=Lactarius+deliciosus&date=today"]
        for request in destinations:
            read(request, 403)
        user.update(can_use_map_assistant="true")
        web.write_users({"tester": user})
        site, = read(destinations[0])["puntos"]
        area, = [a for a in f.private_areas().values() if a["properties"]["name"] == "Alinyà"]
        assert site["tipo"] == "area" and site["point"] == area["properties"]["label_point"]
        micro, = read("read/map-site?place=La+Cadolla")["puntos"]
        assert micro["tipo"] == "micro_area" and micro["point"] and micro["point"] != site["point"]
        town, = read("read/map-site?place=sant+iscle+de+vallalta")["puntos"]
        ign = m.municipality("Sant Iscle de Vallalta")
        assert town == dict(tipo="municipio", area=ign["municipio"], point=[ign["lon"], ign["lat"]])
        print("Referencia municipal IGN OK", town["area"])
        records = read(destinations[1])
        more = read(destinations[1]+"&page=2")
        assert len(more["puntos"]) == 5 and more["revision"] == records["revision"] and more["pagina"] == 2
        assert len({r["id"] for r in records["puntos"] + more["puntos"]}) == 10
        latest = records["puntos"][0]
        assert latest["fecha"] == "2026-11-29" and len(records["puntos"]) <= 5
        detail = read("observations/detail?id=" + latest["id"] + "&revision=" + records["revision"])
        assert detail["observation"]["coordinates"] == latest["point"]
        matches = read(destinations[2])
        assert matches["con_coincidencias"] == 14 and len(matches["ejemplos"]) == 5
        obs = read("observations/species")
        print("Observaciones locales", sum(row["count"] for row in obs["species"]))
        assert sum(row[1] for row in read("read/observations")["recuentos"]) == sum(
            row["count"] for row in obs["species"])
        assert read("read/observations?month=11")["mes"] == 11
        dates = read("read/observations?dates=1")
        assert dates["total_observaciones"] == sum(row["count"] for row in obs["species"])
        assert dates["hay_mas_fechas"] and len(set(dates["fechas_recientes"])) == 10
        assert "recuentos" not in dates
        read("read/observations?dates=2", 400)
        filtered = read("read/observations?dates=1&place=Berga&radius=30&year=2026")
        assert filtered["total_observaciones"] == 92 and filtered["fechas_recientes"][0] == "2026-11-29"
        totals = read("read/records?species=rovellones")
        assert totals["ultimas"][0]["fecha"] == "2026-11-29"
        assert totals["presencias_por_mes"] == {"8":3, "9":27, "10":16, "11":20, "12":3}
        assert totals["ausencias_por_mes"] == {"8":2, "9":4, "10":5}
        assert totals["favorables_por_mes"] == {"8":3, "9":23, "10":15, "11":20, "12":3}
        habitat = read("read/conditions?days=15&place=Berga&radius=30&species=camagrocs&end=2026-12-30")
        assert (habitat["microareas"], habitat["con_coincidencias"], habitat["habitat_incompleto"]) == (41, 14, 10)
        assert read("read/records?species=camagrocs&detail=1")["registros"] > 0
        assert read("read/records?species=rovellones&year=2026&month=11&detail=1")["fichas"]
        assert read("read/conditions?days=15&place=Berga&radius=30")["ejemplos"]
        assert read("read/conditions?days=15&species=camagrocs")["ejemplos"]
        read("read/conditions?days=15&radius=30", 400)
        assert read(recent.replace("days=7", "days=1"))["dias"] == 1
        weather = read(history)
        assert weather["estado"] == "completo" and weather["hasta"] == "2026-12-08"
        read(recent + "&end=" + today.isoformat(), 400)
        read(recent + "&days=30", 400)
        read(tomorrow.replace("&radius=80", ""), 400)
        read(tomorrow.replace("radius=80", "radius=201"), 400)
        assert weather["estaciones"]
        print("Histórico", len(weather["estaciones"]), "estaciones")
        path = f.paths.mushroom_predictor_precompute_artifact_path()
        with f.weekly.ArtifactReader(path, expected_identity=None, validate_context=False) as reader:
            first = date.fromisoformat(reader.identity.coverage_start)
            last = date.fromisoformat(reader.identity.coverage_end)
            trained = reader.identity.trained_species_ids
            assert reader.identity.runtime_fingerprint == f.fingerprint()
        print("Publicación compatible", first, last)
        if not first <= today <= last:
            assert read(tomorrow)["estado"] == "caducado"
            raise ValueError("La copia ha caducado. Repetir con una publicación vigente.")
        # A published day may have no eligible model after the month changes.
        following = today + timedelta(days=1)
        next_day = read(tomorrow)
        assert next_day["fecha"] == following.isoformat()
        if following > last:
            assert next_day["estado"] == "fecha_sin_cobertura"
        elif following == date(2027, 1, 1):
            assert next_day["estado"] == "abstencion" and not next_day["resultados"]
            assert next_day["abstenciones"] > 0 and not next_day["sin_datos_o_geometria"]
        stamp = today.isoformat()
        query = tomorrow.replace("tomorrow", "today")
        forecast = read(query)
        ranked = read(destinations[3].replace("map-forecast", "forecast"))
        pins = read(destinations[3])["puntos"]
        assert [p["area"] for p in pins] == [r["area"] for r in ranked["resultados"]
                                             if r["dictamen"] == "favorable"]
        assert all("point" not in r for r in ranked["resultados"])
        print("Referencias favorables", len(pins), "Alinyà entre ellas", any(
            p["area"] == site["area"] and p["point"] == site["point"] for p in pins))
        if not next_day.get("favorables"):
            assert not read(tomorrow.replace("forecast", "map-forecast"))["puntos"]
        global_result = read("read/forecast?date=" + stamp)
        # This snapshot crosses into January, when the published models can abstain.
        for result in (global_result, forecast):
            assert result["fecha"] == stamp
            if result["estado"] == "abstencion":
                assert today.month != first.month and result["abstenciones"] > 0
                assert not result["resultados"] and not result["sin_datos_o_geometria"]
                assert result["clasificadas"] == result["favorables"] == 0
            else:
                assert result["estado"] in {"parcial", "completo"} and result["resultados"]
        assert all(r["km"] is None for r in global_result["resultados"])
        assert read("read/forecast?place=" + place + "&radius=80&date=" + stamp) == forecast
        print("Predicción", stamp, forecast["clasificadas"], forecast["abstenciones"], forecast["favorables"])
        assert sum(v[2] for v in forecast["por_especie"].values()) == forecast["favorables"]
        missing = next((sid for sid in calendar["perfiles"] if sid not in trained), None)
        if missing:
            assert read(query + "&species=" + missing)["estado"] == "especie_sin_modelo"
        with f.weekly.ArtifactReader(path, expected_identity=None, validate_context=False) as reader:
            request = f.weekly._batch_request(reader.identity, view="recommender",
                        species_id=reader.identity.trained_species_ids[0], target_date=stamp)
            expected = f.weekly.lookup_active_artifact(path, runtime_fingerprint=f.fingerprint(), request=request)
            assert expected.hit and expected.response["data"]["species"] == f.read_day(reader, stamp)
        user.update(can_use_observations_map="false")
        web.write_users({"tester": user})
        for request in destinations:
            read(request, 403)
        read("read/observations?dates=1", 403)
        read("read/records?species=rovellones", 403)
        read(tomorrow, 403)
        read("read/conditions?days=15", 403)
        read("read/observations?month=11", 403)
        read("observations/species", 403)
        server.shutdown()
        assert ui._broker is None
        print("HTTP, revocación y paridad con Predictor OK, sin broker")


if __name__ == "__main__":
    if sys.argv[0] == "-":
        verify()
    else:
        run()
