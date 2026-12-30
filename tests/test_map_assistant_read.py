"""Repeatable tests without private observations, HA, Qwen or Docker."""
from datetime import date
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace as Record
import unittest
from unittest.mock import Mock, patch
import zlib

from assistant.map import catalog, llama_chat, queries
from rainmapper_core import (
    mushroom_map_read as api, mushroom_read_forecast as predictor,
    mushroom_read_places as places, mushroom_read_geometry as geometry,
)


ORIGIN = {"lat": 41, "lon": 2}
CODE = "01234567890"
DAY = "2026-11-08"
WEEK = dict(emision="2026-11-07", inicio="2026-11-07", fin="2026-11-13")
POLYGON = {"type": "Polygon", "coordinates": [[[1,40], [3,40], [3,42], [1,42], [1,40]]]}


class PersonalTools(unittest.TestCase):
    def test_existing_server_is_never_replaced(self):
        with patch.object(llama_chat.socket, "socket") as socket:
            check = socket.return_value.__enter__.return_value.connect_ex
            check.return_value = 0
            with self.assertRaisesRegex(SystemExit, "9931 ya está en uso"):
                llama_chat.check_port()
            check.assert_called_once_with(("127.0.0.1", 9931))
            check.return_value = 61
            llama_chat.check_port()

    def test_projector_is_optional_and_preserves_stdio(self):
        with patch.object(llama_chat.shutil, "which", return_value="/test/llama-server"), \
                patch.object(Path, "is_file", return_value=True), patch.object(llama_chat.subprocess, "run"):
            plain = llama_chat.command()
            vision = llama_chat.command(vision=True)
            self.assertNotIn("--mmproj", plain)
            self.assertEqual(plain[:3]+["--mmproj", str(llama_chat.PROJECTOR)]+plain[3:], vision)
            self.assertEqual(list(json.loads(vision[-1])["mcpServers"]), ["rainmapper"])
            self.assertIn("127.0.0.1", vision)
            self.assertIn("--offline", vision)

    def test_ui_mcp_proxy_is_opt_in_and_keeps_loopback_and_stdio(self):
        with patch.object(llama_chat.shutil, "which", return_value="/test/llama-server"), \
                patch.object(Path, "is_file", return_value=True), patch.object(llama_chat.subprocess, "run"):
            for vision in (False, True):
                default = llama_chat.command(vision=vision)
                args = llama_chat.command(vision=vision, ui_mcp_proxy=True)
                self.assertNotIn("--ui-mcp-proxy", default)
                self.assertEqual(args.count("--ui-mcp-proxy"), 1)
                self.assertNotIn("--ui-mcp-proxy-allow-private-urls", args)
                self.assertNotIn("--agent", args)
                self.assertEqual(args[args.index("--host") + 1], "127.0.0.1")
                self.assertEqual(args[args.index("--cors-origins") + 1], "http://127.0.0.1:9931")
                self.assertEqual([x for x in args if x != "--ui-mcp-proxy"], default)

    def test_aliases_and_profiles(self):
        self.assertEqual(catalog.resolve_species("Camagrocs")["species_id"], "cantharellus_lutescens")
        self.assertEqual(catalog.resolve_species("rossinyols")["species_id"], "cantharellus_cibarius_sl")
        self.assertEqual(catalog.resolve_species("rovello")["species_id"], "lactarius_deliciosus")
        for species in catalog.profile("")["especies"]:
            self.assertEqual(catalog.profile(species)["especie"], species)
        with self.assertRaises(places.Clarify):
            catalog.profile("inventada")

    def test_exact_name_or_code_and_ambiguity(self):
        with tempfile.TemporaryDirectory() as root:
            filename = Path(root) / "places.gpkg"
            db = sqlite3.connect(filename)
            db.executescript("""
                CREATE TABLE gpkg_geometry_columns(table_name, column_name, srs_id);
                INSERT INTO gpkg_geometry_columns VALUES ('municipalities','geom',4326);
                CREATE TABLE municipalities(fid,name,national_code);
                INSERT INTO municipalities VALUES (1,'Àger','01234567890'), (2,'Dos','00000000002'), (3,'Dos','00000000003');
                CREATE TABLE rtree_municipalities_geom(id,minx,maxx,miny,maxy);
                INSERT INTO rtree_municipalities_geom VALUES (1,1,3,40,42);
            """)
            db.close()
            with patch.object(places, "published_geography_config", return_value={
                    "municipalities": str(filename), "municipalities_edition": "test"}):
                self.assertEqual(places.municipality(" ager "), places.municipality(CODE))
                self.assertEqual(places.municipality(CODE)["lat"], 41)
                for name in ("Dos", "Ag", "';SELECT", " ", "a"*129):
                    with self.assertRaises(places.Clarify):
                        places.municipality(name)

    def test_filters_and_revision_are_closed(self):
        for args in [("camagroc", "", 5), ("camagroc", "Vic"), ("camagroc", "", 0, 0, 13)]:
            with patch.object(queries.api, "client") as client:
                self.assertFalse(queries.run(queries.records, *args)["ok"])
                client.assert_not_called()
        row = dict(id="cantharellus_lutescens", name="sp", count=1, mapped_count=1, favorable_count=1)
        source = dict(species=[row], revision="a"*24, abundance_favorable={"yes": 1})
        for change in (dict(revision="b"*24), dict(next_offset=200), dict(points=[]),
                       dict(points=[["id", 1, 200, DAY, "yes"]])):
            page = dict(points=[["id", 1, 41, DAY, "yes"]], next_offset=None, revision="a"*24)
            page.update(change)
            with patch.object(queries.api, "client") as client:
                client.return_value.__enter__.return_value.side_effect = [source, page]
                self.assertFalse(queries.run(queries.records, "camagrocs")["ok"])
        row.update(mapped_count=201, count=201)
        with patch.object(queries.api, "client") as client:
            get = client.return_value.__enter__.return_value
            get.return_value = source
            self.assertIn("200", queries.run(queries.records, "camagrocs")["error"])
            get.assert_called_once()

    def test_output_limits_and_error_privacy(self):
        for fn in (lambda: {"data": "x"*8192}, lambda: {"n": float("inf")}, Mock(side_effect=OSError("private"))):
            self.assertEqual(queries.run(fn), {"ok": False, "error": queries.HINT})


class BoundedReads(unittest.TestCase):
    def test_request_validation_and_cost_gates(self):
        base = "place=" + CODE
        weather = base + "&days=7"
        forecast = base + "&radius=30"
        with patch.object(api, "project") as project:
            for action, query, post, status in (
                ("weather", weather, True, 405), ("jobs", "", False, 404),
                ("weather", weather+"&end=2026-11-08", False, 403),
                ("forecast", forecast, False, 403), ("forecast", base+"&radius=201", False, 400),
                ("forecast", forecast+"&species=a/b", False, 400),
                ("weather", weather+"&days=7", False, 400), ("weather", weather+"&lat=0", False, 400),
                ("weather", weather+"&end=20261108", False, 400), ("weather", "x"*513, False, 400)):
                self.assertEqual(api.dispatch(action, query, {}, post)[0], status)
            for key in ("can_use_prediction_map", "can_use_observations_map"):
                self.assertEqual(api.dispatch("forecast", forecast, {key: True}, False)[0], 403)
            with api._lock:
                self.assertEqual(api.dispatch("weather", weather, {}, False)[0], 429)
            project.assert_not_called()
            for payload in [{"bad": float("nan")}, {"bad": "x"*8193}]:
                project.return_value = payload
                self.assertEqual(api.dispatch("weather", weather, {}, False)[0], 503)
            project.return_value = {"ok": True}
            self.assertEqual(api.dispatch("weather", weather, {}, False)[0], 200)

    def test_weather_gaps_are_not_dry_days(self):
        station = Record(**ORIGIN, station_name="Centro", records_by_day={DAY: Record(
            rain_mm=0, temp_min_c=-2, temp_max_c=5, humidity_min_pct=None, humidity_max_pct=110)})
        reader = Mock()
        reader._nearby.return_value = {i: ORIGIN for i in range(10)}
        reader._load.return_value = ({0: station}, {}, 1)
        with patch.object(api, "weather_reader", return_value=reader):
            data = api.weather(ORIGIN, 7, date.fromisoformat(DAY))
            self.assertEqual(len(reader._load.call_args.args[0]), 5)
            self.assertEqual(data["estado"], "parcial")
            row, = data["estaciones"]
            self.assertEqual((row["rain_mm"], row["rain_mm_dias"]), (0, 1))
            self.assertIsNone(row["humidity_max_pct"])
            self.assertEqual(row["temp_min_c"], -2)
            reader._load.return_value = ({}, {}, 0)
            self.assertEqual(api.weather(ORIGIN, 7, date.fromisoformat(DAY))["estado"], "sin_datos")
        data.update(hoy="2026-11-09", municipio="Centro")
        with patch.object(queries, "report", return_value=data):
            self.assertEqual(queries.weather("Centro")["estado"], "parcial")
            row["rain_mm"] = -1
            self.assertFalse(queries.run(queries.weather, "Centro")["ok"])

    def test_geometry_and_partial_coverage(self):
        self.assertEqual(geometry.centroid(POLYGON)[0], ORIGIN)
        self.assertIsNone(geometry.centroid({"type": "Point", "coordinates": [2,41]})[0])
        self.assertIsNone(geometry.centroid({"type": "Polygon", "coordinates": [
            [[1,40], [3,42], [3,40], [1,42], [1,40]]]})[0])
        self.assertIsNone(geometry.point({"lat": True, "lon": 0}))

    def test_rank_and_ties_and_no_favorable(self):
        labels = list("abcdef")
        areas = {k: {"geometry": POLYGON, "properties": {"name": k}} for k in labels}
        interpretation = dict(verdict="unfavorable", reference_range=dict(min=0, midpoint=0, max=0))
        pairs = {k: {DAY: {"operational_comparison": {"interpretation": interpretation}}} for k in labels}
        data = {"sp": dict(areas=labels, season_phase="main", model_comparisons=pairs)}
        def rank(origin=ORIGIN):
            return predictor.rank(data, DAY, None, origin, 30, areas)
        result = rank()
        self.assertTrue(result["empate_en_corte"])
        self.assertEqual([x["puesto"] for x in result["resultados"]], [1]*5)
        self.assertEqual(result["favorables"], 0)
        self.assertEqual(rank({"lat": 0,"lon": 0})["estado"], "sin_candidatos")
        with patch.object(queries, "report", return_value=dict(result, **WEEK, fecha=DAY,
                          municipio="Centro", hoy="2026-11-07", radio_km=30)):
            self.assertIn("aviso", queries.forecast("Centro", 30, "mañana"))
        areas.pop("a")
        self.assertEqual(rank()["estado"], "parcial")
        interpretation.update(verdict="abstain")
        self.assertEqual(rank()["estado"], "sin_cobertura")
        labels.remove("a")
        self.assertEqual(rank()["estado"], "abstencion")
        interpretation.update(verdict="favorable", reference_range=dict(min=.2,midpoint=.5,max=.995))
        self.assertEqual(rank()["resultados"][0]["iff_min_max"], [20,100])
        interpretation["reference_range"]["min"] = .9
        with self.assertRaises(ValueError):
            rank()
        data["sp"]["season_phase"] = "out_of_season"
        self.assertEqual(rank()["estado"], "fuera_temporada")

    def test_published_limits_and_integrity(self):
        reader = Mock()
        reader.identity = Record(trained_species_ids=("sp",), runtime_fingerprint="id", expected_counts={"areas":1})
        request = {"day": DAY}
        species = {"sp":{"areas":["a"], "model_comparisons":{}}}
        raw = json.dumps(dict(request=request, runtime_fingerprint="id", data=dict(species=species))).encode()
        key = "sha256:"+hashlib.sha256(raw).hexdigest()
        fetch = reader.connection.execute.return_value.fetchone
        with patch.object(predictor.weekly, "_batch_request", return_value=request), \
                patch.object(predictor.weekly, "_request_key", return_value="key"):
            fetch.return_value = json.dumps(request), key, zlib.compress(raw)
            self.assertEqual(predictor.read_day(reader, DAY), species)
            with patch.object(predictor, "MAX_EXPANDED", len(raw)-1), self.assertRaises(ValueError):
                predictor.read_day(reader, DAY)
            for digest, blob in [(key, zlib.compress(raw)+b"extra"), (key, zlib.compress(raw)[:-1]),
                                 ("bad", zlib.compress(raw))]:
                fetch.return_value = json.dumps(request), digest, blob
                with self.assertRaises(ValueError):
                    predictor.read_day(reader, DAY)

    def test_expired_unknown_species_and_mismatched_runtime_skip_payload(self):
        reader = Record(identity=Record(issue_date=WEEK["emision"], coverage_start=WEEK["inicio"],
                        coverage_end=WEEK["fin"], model_selection_policy="test", trained_species_ids=["sp"],
                        runtime_fingerprint="id"))
        with patch.object(predictor.paths,"mushroom_predictor_precompute_artifact_path", return_value=Path(__file__)), \
                patch.object(predictor.weekly,"ArtifactReader") as artifact, \
                patch.object(predictor,"read_day") as read, patch.object(predictor,"fingerprint", return_value="id") as fp:
            artifact.return_value.__enter__.return_value = reader
            day = date.fromisoformat(DAY)
            late = date(2026, 12, 1)
            for today, target, expected in ((late,late,"caducado"), (day,late,"fecha_sin_cobertura"),
                                             (day,day,"especie_sin_modelo")):
                self.assertEqual(predictor.forecast(today, target, "other", ORIGIN, 1)["estado"], expected)
            fp.return_value = "wrong"
            self.assertEqual(predictor.forecast(day,day,None,ORIGIN,1)["estado"], "caducado")
            read.assert_not_called()
