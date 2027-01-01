"""Repeatable tests without private observations, HA, Qwen or Docker."""
from datetime import date
import errno
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace as Record
import unittest
from unittest.mock import Mock, patch
import zlib

from assistant.map import catalog, cherry, llama_chat, queries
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
    def test_paired_mac_closes_its_bridge_when_qwen_exits(self):
        server, bridge = Mock(), Mock()
        server.wait.return_value = 0
        bridge.poll.return_value = None
        with patch.object(Path, "is_file", return_value=True), patch.object(llama_chat.signal, "signal"), \
                patch.object(llama_chat.subprocess, "Popen", side_effect=[server, bridge]) as launch:
            with self.assertRaises(SystemExit) as result:
                llama_chat.exec_server(["llama-server"])
        self.assertEqual(result.exception.code, 0)
        self.assertEqual(launch.call_args.args[0], [str(llama_chat.ROOT / "asistente_ha.command"), "--auto"])
        bridge.terminate.assert_called_once()
        bridge.wait.assert_called_once_with(timeout=3)

    def test_unpaired_mac_only_starts_qwen(self):
        with patch.object(Path, "is_file", return_value=False), patch.object(llama_chat.os, "execve") as run, \
                patch.object(llama_chat.subprocess, "Popen") as launch:
            llama_chat.exec_server(["llama-server"])
            run.assert_called_once()
            launch.assert_not_called()

    def test_existing_server_is_never_replaced(self):
        with patch.object(llama_chat.socket, "socket") as socket:
            check = socket.return_value.__enter__.return_value.connect_ex
            check.return_value = 0
            with self.assertRaisesRegex(SystemExit, "9931 ya está en uso"):
                llama_chat.check_port()
            check.assert_called_once_with(("127.0.0.1", 9931))
            check.return_value = errno.EACCES
            with self.assertRaisesRegex(SystemExit, "No se pudo comprobar"):
                llama_chat.check_port()
            check.return_value = errno.ECONNREFUSED
            llama_chat.check_port()

    def test_cherry_keeps_qwen_and_leaves_mcp_to_the_client(self):
        with patch.object(llama_chat.shutil, "which", return_value="/test/llama-server"), \
                patch.object(Path, "is_file", return_value=True), patch.object(llama_chat.subprocess, "run") as run:
            args = cherry.command()
            run.assert_not_called()
            original = llama_chat.command(vision=True, local=True, ui_mcp_proxy=True)
            self.assertEqual(args, original[:original.index("--ui-mcp-proxy")] + [
                "--no-webui", "--no-ui-mcp-proxy", "--cache-ram", "2048"])

    def test_shared_server_has_local_rainmapper_and_keeps_cherry_limits(self):
        with patch.object(llama_chat.shutil, "which", return_value="/test/llama-server"), \
                patch.object(Path, "is_file", return_value=True), patch.object(llama_chat.subprocess, "run"):
            args = cherry.command(llama_chat=True)
            self.assertEqual(args[args.index("-np") + 1], "2")
            self.assertIn("--kv-unified", args)
            self.assertEqual(args[args.index("-c") + 1], "65536")
            self.assertEqual(args[args.index("--kv-unified-per-slot") + 1], "65536")
            self.assertEqual(args, llama_chat.command(vision=True, local=True, ui_mcp_proxy=True) + [
                "--cache-ram", "2048"])
            self.assertIn("--ui-mcp-proxy", args)
            self.assertNotIn("--no-ui-mcp-proxy", args)
            self.assertNotIn("--ui-mcp-proxy-allow-private-urls", args)
            self.assertNotIn("--no-webui", args)
            self.assertEqual(args.count("--mcp-servers-json"), 1)

    def test_cherry_checks_port_before_opening_app_or_starting_server(self):
        with patch("sys.argv", ["cherry", "--open-app"]), patch.object(cherry, "command"), \
                patch.object(cherry, "check_port", side_effect=SystemExit), \
                patch.object(cherry.subprocess, "run") as launch, patch.object(cherry, "exec_server") as start:
            with self.assertRaises(SystemExit):
                cherry.main()
            launch.assert_not_called()
            start.assert_not_called()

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

    def test_local_chat_uses_only_the_isolated_stdio_process(self):
        with patch.object(llama_chat.shutil, "which", return_value="/test/llama-server"), \
                patch.object(Path, "is_file", return_value=True), patch.object(llama_chat.subprocess, "run") as run:
            normal = llama_chat.command(vision=True, ui_mcp_proxy=True)
            local = llama_chat.command(vision=True, ui_mcp_proxy=True, local=True)
            self.assertEqual(normal[:-1], local[:-1])
            servers = json.loads(local[-1])["mcpServers"]
            self.assertEqual(list(servers), ["rainmapper"])
            self.assertEqual(servers["rainmapper"]["args"],
                             ["-B", "-m", "assistant.evaluation.map_read_local", "--stdio"])
            self.assertEqual(json.loads(normal[-1])["mcpServers"]["rainmapper"]["args"],
                             ["-B", "-m", "assistant.map.mcp_server"])
            self.assertIn("check_chat()", run.call_args.args[0][-1])
            self.assertTrue(run.call_args.kwargs["check"])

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

    def test_filters_and_record_totals_are_checked(self):
        for args in [("camagroc", "", 5), ("camagroc", "Vic"), ("camagroc", "", 0, 0, 13)]:
            with patch.object(queries.api, "client") as client:
                self.assertFalse(queries.run(queries.records, *args)["ok"])
                client.assert_not_called()
        data = dict(especie="Camagroc", registros=1, favorables=1, sin_posicion_excluidas_antes_de_filtrar=0,
                    por_mes={"11":1}, por_anio={"2026":1}, abundancias={"yes":1}, anio=0, mes=0, radio_km=0,
                    ultimas=[dict(fecha=DAY, abundancia="yes", favorable=True)])
        with patch.object(queries, "report", return_value=data):
            self.assertEqual(queries.records("camagrocs")["registros"], 1)
        for change in (dict(por_mes={"11":0}), dict(por_anio={"2025":1}), dict(ultimas=[]),
                       dict(mes=1), dict(favorables=2), dict(abundancias={"x":1})):
            with patch.object(queries, "report", return_value=data | change):
                self.assertFalse(queries.run(queries.records, "camagrocs")["ok"])

    def test_output_limits_and_error_privacy(self):
        for fn in (lambda: {"data": "x"*8192}, lambda: {"n": float("inf")}, Mock(side_effect=OSError("private"))):
            self.assertEqual(queries.run(fn), {"ok": False, "error": queries.HINT})

    def test_recent_days_are_bounded_distinct_and_filtered(self):
        days = [f"2026-11-{n:02}" for n in (12, 12, 1, 11, 5, 10, 2, 8, 3, 9, 4, 7, 6)]
        rows = [dict(date=d) for d in [*days, "2025-11-30", "2026-10-25"]]
        with patch.object(api.observations, "snapshot", return_value={"records": dict(enumerate(rows))}):
            payload = api.observation_counts(dict(year="2026", month="11", dates="1"), None)
        self.assertEqual(payload["total_observaciones"], len(days))
        self.assertTrue(payload["hay_mas_fechas"])
        self.assertEqual(payload["fechas_recientes"], sorted(set(days), reverse=True)[:10])
        for values in (days, days[:2], days[1:4], ["2025-11-01"], ["2026-10-01"], []):
            with patch.object(queries, "report", return_value=dict(payload, fechas_recientes=values, hay_mas_fechas=False)):
                self.assertFalse(queries.run(queries.summary, "", 0, 2026, 11, True)["ok"])


class BoundedReads(unittest.TestCase):
    def test_record_pages_and_catalog_are_independent_of_presence(self):
        flags = {"very_scarce":0, "absent":0, "pending":0, "normal":1}
        rows = [dict(id=str(i), date=f"2026-09-{i//2+1:02}", abundance=k, coordinates=[2,41], area="zona")
                for i,k in enumerate(list(flags)*3)]
        snapshot = dict(points={"sp":rows}, records={r["id"]:r for r in rows}, names={"sp":"Sp"},
                        counts={"sp":12}, revision="r", abundance_favorable=flags)
        params = dict(species="Sp", year="2026", month="9")
        with patch.object(api, "seasons", return_value={"perfiles":["sp"]}), patch.object(
                api.observations, "snapshot", return_value=snapshot):
            pages = [api.records(dict(params,page=str(p)),None,destinations=True) for p in (1,2,3)]
            self.assertEqual([len(p["puntos"]) for p in pages],[5,5,2])
            self.assertEqual([r["id"] for p in pages for r in p["puntos"]],
                             [r["id"] for r in sorted(rows,key=lambda r:(r["date"],r["id"]),reverse=True)])
            def read(path, **filters):
                return dict(api.records(filters,None), contrato="map_read_v1", consulta="records")
            def results():
                return queries.records("Sp",anio=2026,mes=9,reader=read)
            data = results()
            self.assertEqual(data["desglose_mensual"][9],dict(presencias=6,ausencias=3,sin_clasificar=3,
                                                            favorables=3,desfavorables=9))
            flags["very_scarce"] = 1
            self.assertEqual(results()["desglose_mensual"][9],dict(data["desglose_mensual"][9],
                                                                    favorables=6,desfavorables=6))
            for value in ("0", "2001", "-1", "1.5"):
                with self.assertRaises(ValueError):
                    api.parameters("records","species=Sp&page="+value)

    def test_inconsistent_monthly_results_rejected(self):
        totals = dict(por_mes={9:4},presencias=3,ausencias=1,favorables=2)
        base = dict(presencias_por_mes={"9":3},ausencias_por_mes={"9":1},favorables_por_mes={"9":2})
        for bad in ({"9":True},{"10":1},{"9":2},{"9":-1},{"09":1},{9:1,"9":1}):
            with self.assertRaises(ValueError):
                queries.monthly_results(totals,dict(base,ausencias_por_mes=bad))

    def test_map_permissions_and_ambiguous_names(self):
        grants = dict(can_use_map_assistant=True, can_use_known_sites_map=True, can_use_observations_map=True,
                      can_use_prediction_map=True, can_use_historical_map=True)
        for action, query in [("map-site", "place=Centro"), ("map-forecast", "date=today"),
                              ("map-conditions", "days=7"), ("map-records", "species=ceps")]:
            required = ["can_use_map_assistant", "can_use_observations_map"]
            if action != "map-records":
                required.append("can_use_known_sites_map")
            if action == "map-forecast":
                required.append("can_use_prediction_map")
            if action == "map-conditions":
                required.append("can_use_historical_map")
            for flag in required:
                self.assertEqual(api.dispatch(action, query, {**grants, flag:False}, False)[0], 403)
            self.assertEqual(api.dispatch(action, query, grants, True)[0], 405)
        self.assertEqual(api.dispatch("site", "place=Centro", grants, False)[0], 404)
        feature = {"properties":{"name":"Centro"}}
        with patch.object(predictor.sites, "response", return_value=json.dumps({"features":[feature]*2})), \
                patch.object(api, "municipality", side_effect=AssertionError("ambiguous site")):
            self.assertEqual(api.dispatch("map-site", "place=Centro", grants, False)[0], 400)

    def test_map_site_falls_back_to_exact_municipality_only(self):
        grants = dict(can_use_map_assistant=True, can_use_known_sites_map=True, can_use_observations_map=True)
        query = "place=sant+iscle+de+vallalta"
        with patch.object(predictor.sites, "response", return_value='{"features":[]}'), \
                patch.object(api, "municipality", return_value=dict(ORIGIN, municipio="Sant Iscle de Vallalta")) as lookup:
            code, result = api.dispatch("map-site", query, grants, False)
            self.assertEqual(code, 200)
            lookup.assert_called_once_with("sant iscle de vallalta")
            self.assertEqual(result["puntos"], [dict(area="Sant Iscle de Vallalta", tipo="municipio", point=[2,41])])
            lookup.side_effect = places.Clarify("municipio desconocido")
            self.assertEqual(api.dispatch("map-site", "place=Desconocido", grants, False)[0], 400)

    def test_reference_avoids_holes_and_invalid_rings(self):
        outer = POLYGON["coordinates"][0]
        hole = [[1.8,40.5],[2.2,40.5],[2.2,41.5],[1.8,41.5],[1.8,40.5]]
        def locate(p, rings):
            return geometry.map_reference(dict(geometry=dict(type="Polygon", coordinates=rings),
                                               properties=dict(label_point=p)))
        self.assertEqual(locate([1.5,41], [outer,hole]), [1.5,41])
        for p in ([2,41], [1.8,41], [0,0], [1,41]):
            actual = locate(p, [outer,hole])
            self.assertTrue(geometry._inside(actual, outer))
            self.assertFalse(geometry._inside(actual, hole))
        self.assertIsNone(locate([2,41], [outer[:-1]]))

    def test_map_pin_uses_ranked_id_and_only_favorable(self):
        areas = {k:dict(geometry=POLYGON, properties=dict(name="Centro", label_point=[x,41]))
                 for k,x in [("a",1.5),("b",2.5)]}
        pairs = {k:{DAY:dict(interpretation=dict(verdict=v,reference_range=dict(min=0,midpoint=.5,max=1)))}
                 for k,v in [("a","uncertain"),("b","favorable")]}
        species = {"sp":dict(areas=list(areas),season_phase="main",model_comparisons=pairs)}
        args = species, DAY, None, ORIGIN, 30, areas
        plain = predictor.rank(*args)["resultados"]
        pins = predictor.rank(*args, destinations=True)["resultados"]
        self.assertNotIn("point", plain[0])
        self.assertEqual(pins[0].pop("point"), [2.5,41])
        self.assertEqual(pins, plain)

    def test_request_validation_and_cost_gates(self):
        self.assertEqual(api.parameters("seasons", "species=Lactarius+salmonicolor+%2F+quieticolor"),
                         {"species": "Lactarius salmonicolor / quieticolor"})
        base = "place=" + CODE
        weather = base + "&days=7"
        forecast = base + "&radius=30"
        with patch.object(api, "project") as project:
            for action, query, post, status in (
                ("seasons", "place="+CODE, False, 400), ("seasons", "", True, 405),
                ("observations", "year=2026", False, 403), ("observations", base, False, 400),
                ("observations", "dates=1", False, 403), ("observations", "dates=2", False, 400),
                ("observations", "dates=1&dates=1", False, 400),
                ("observations", "month=13", False, 400), ("observations", "radius=1", False, 400),
                ("observations", "year=0", False, 400), ("observations", base+"&radius=0", False, 400),
                ("weather", base+"&days=61", False, 400), ("weather", base+"&days=0", False, 400),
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
            self.assertEqual(row["dias_bajo_cero"], 1)
            self.assertEqual(row["dias_con_lluvia"], 0)
            self.assertIsNone(row["ultima_lluvia"])
            reader._load.return_value = ({}, {}, 0)
            self.assertEqual(api.weather(ORIGIN, 7, date.fromisoformat(DAY))["estado"], "sin_datos")
        data.update(hoy="2026-11-09", municipio="Centro")
        with patch.object(queries, "report", return_value=data):
            self.assertEqual(queries.weather("Centro")["estado"], "parcial")
            row["rain_mm"] = -1
            self.assertFalse(queries.run(queries.weather, "Centro")["ok"])

    def test_missing_rain_and_minimum_are_unknown(self):
        station = Record(**ORIGIN, station_name="Centro", records_by_day={DAY: Record(
            rain_mm=None, temp_min_c=None, temp_max_c=5, humidity_min_pct=None, humidity_max_pct=None)})
        reader = Mock()
        reader._nearby.return_value = {1: ORIGIN}
        reader._load.return_value = ({1: station}, {}, 1)
        with patch.object(api, "weather_reader", return_value=reader):
            data = api.weather(ORIGIN, 1, date.fromisoformat(DAY))
        data.update(hoy="2026-11-09", municipio="Centro")
        with patch.object(queries, "report", return_value=data):
            for result in (data, queries.weather("Centro", 1)):
                self.assertEqual(result["estado"], "parcial")
                for field in ("dias_con_lluvia", "ultima_lluvia", "dias_bajo_cero"):
                    self.assertIsNone(result["estaciones"][0][field])
            data["estaciones"][0]["dias_con_lluvia"] = 0
            self.assertFalse(queries.run(queries.weather, "Centro", 1)["ok"])

    def test_geometry_and_partial_coverage(self):
        self.assertEqual(geometry.centroid(POLYGON)[0], ORIGIN)
        self.assertIsNone(geometry.centroid({"type": "Point", "coordinates": [2,41]})[0])
        self.assertIsNone(geometry.centroid({"type": "Polygon", "coordinates": [
            [[1,40], [3,42], [3,40], [1,42], [1,40]]]})[0])
        self.assertIsNone(geometry.point({"lat": True, "lon": 0}))

    def test_one_day_and_gaps(self):
        station = Record(**ORIGIN, station_name="Centro", records_by_day={date.fromisoformat(DAY): Record(
            rain_mm=1.5, temp_min_c=0, temp_max_c=5, humidity_min_pct=20, humidity_max_pct=90)})
        reader = Mock()
        reader._nearby.return_value = {1: ORIGIN}
        reader._load.return_value = ({1: station}, {}, 1)
        with patch.object(api, "weather_reader", return_value=reader):
            data = api.weather(ORIGIN, 1, date.fromisoformat(DAY))
        self.assertEqual(data["estado"], "completo")
        row, = data["estaciones"]
        self.assertEqual((row["dias_con_lluvia"], row["ultima_lluvia"], row["dias_bajo_cero"]), (1, DAY, 0))
        data.update(hoy="2026-11-09", municipio="Centro")
        with patch.object(queries, "report", return_value=data):
            self.assertEqual(queries.weather("Centro", 1)["estaciones"][0]["ultima_lluvia"], DAY)
            row["ultima_lluvia"] = "2024-01-01"
            self.assertFalse(queries.run(queries.weather, "Centro", 1)["ok"])

    def test_species_beyond_fifth_pair_and_mismatched_totals(self):
        areas = {k: {"geometry": POLYGON, "properties": {"name": k}} for k in "abcdef"}
        def group(ids, value):
            info = dict(verdict="favorable", reference_range=dict(min=value, midpoint=value, max=value))
            return dict(areas=list(ids), season_phase="main",
                        model_comparisons={k: {DAY: {"interpretation": info}} for k in ids})
        data = predictor.rank({"first": group("abcde", .8), "second": group("f", .6)},
                              DAY, None, ORIGIN, 30, areas)
        self.assertEqual({row["especie"] for row in data["resultados"]}, {"first"})
        data.update(**WEEK, fecha=DAY, hoy="2026-11-07", municipio="Centro", radio_km=30)
        with patch.object(queries, "report", return_value=data):
            result = queries.forecast("Centro", 30, "mañana")
            self.assertEqual(result["por_especie"]["second"]["favorables"], 1)
            self.assertEqual(result["por_especie"]["second"]["ejemplo_favorable_fuera_del_top_5"]["area"], "f")
            data["otros_favorables"]["second"][1] = 31
            self.assertFalse(queries.run(queries.forecast, "Centro", 30, "mañana")["ok"])
            data["otros_favorables"]["second"][1] = 0
            data["por_especie"]["second"][2] = 0
            self.assertFalse(queries.run(queries.forecast, "Centro", 30, "mañana")["ok"])

    def test_unavailable_due_to_reliability_is_an_abstention(self):
        area = {"a": {"geometry": POLYGON, "properties": {"name": "a"}}}
        row = dict(available=False, reason="reliability_selection_abstained")
        species = {"sp": dict(areas=["a"], season_phase="secondary", model_comparisons={"a": {DAY: row}})}
        def rank():
            return predictor.rank(species, DAY, "sp", None, None, area, destinations=True)
        result = rank()
        self.assertEqual(result["estado"], "abstencion")
        self.assertEqual(result["por_especie"]["sp"], ["secondary", 0, 0, 1, 0])
        self.assertEqual(result["abstenciones"], 1)
        self.assertEqual(result["desglose_dia"]["abstenciones_en_seleccion_de_modelo"], 1)
        payload = dict(result, **WEEK, fecha=DAY, hoy="2026-11-07", radio_km=0)
        with patch.object(queries, "report", return_value=payload):
            daily = queries.forecast(fecha="mañana")
            self.assertEqual(daily["desglose_dia"]["desfavorables"], 0)
            self.assertIn("fecha consultada", daily["unidad"])
            self.assertNotIn("criterio", daily)
            for value in (True, 2, -1):
                payload["desglose_dia"]["abstenciones_en_seleccion_de_modelo"] = value
                self.assertFalse(queries.run(queries.forecast, "", 0, "mañana")["ok"])
            del payload["desglose_dia"]
            self.assertNotIn("desglose_dia", queries.forecast(fecha="mañana"))
        self.assertEqual(result["sin_datos_o_geometria"], 0)
        self.assertEqual(result["resultados"], [])
        row["reason"] = "missing"
        self.assertEqual(rank()["estado"], "sin_cobertura")
        self.assertEqual(rank()["desglose_dia"]["sin_resultado"], 1)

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
        self.assertEqual(result["desglose_dia"]["desfavorables"], 6)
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
        self.assertEqual(rank()["desglose_dia"]["sin_geometria"], 1)
        self.assertEqual(rank()["desglose_dia"]["abstenciones_del_dictamen"], 5)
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
