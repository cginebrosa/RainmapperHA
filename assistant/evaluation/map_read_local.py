"""Direct MCP calls against an isolated HTTP server, with the local HA data copy."""
import asyncio
from contextlib import contextmanager
import json
import os
from pathlib import Path
import secrets
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from types import SimpleNamespace
from http.server import ThreadingHTTPServer
import http.client
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]


@contextmanager
def local_copy():
    # The MCP venv and the HA venv use the same Python on this Mac.
    sys.path.extend([str(ROOT / "rainmapper-app/app"),
                     str(ROOT / f".venv/lib/python{sys.version_info.major}.{sys.version_info.minor}/site-packages")])
    media = ROOT / "docker-media/rainmapper"
    share = ROOT / "docker-data"
    archive = media / "cache/predictor-runtime-archives"
    with TemporaryDirectory() as tmp, patch.dict(os.environ, RAINMAPPER_MEDIA_ROOT=str(media),
            RAINMAPPER_SHARE_ROOT=str(share), RAINMAPPER_PREDICTOR_RUNTIME_ARCHIVE_DIR=tmp):
        root = Path(tmp)
        import web_server as web
        import mushroom_prediction_map_ui as ui
        from rainmapper_core import mushroom_predictor_runtime as runtime
        source = archive / "published-runtime.json"
        if runtime._dirty_publication_path(source).exists():
            raise ValueError("Dirty local publication")
        doc = json.loads(source.read_bytes())
        policy = doc["policy_source"]
        if policy["registry_path"] != "/share/rainmapper/mushroom-data/mushroom_ml_version_registry.json":
            raise ValueError("Unknown registry location")
        policy["registry_path"] = str(share / "mushroom-data/mushroom_ml_version_registry.json")
        (root/source.name).write_text(json.dumps(doc))
        del doc
        yield web, ui, root


@contextmanager
def local_api():
    from assistant.map import rainmapper_read as api
    with local_copy() as (web, ui, root):
        class Handler(web.RainmapperHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                if self.path.partition("?")[0] not in api.LIMITS:
                    return self.send_error(404)
                return super().do_GET()

            def do_POST(self):
                self.send_error(405)

        with (ThreadingHTTPServer(("127.0.0.1", 0), Handler) as httpd,
              patch.object(web, "USERS_JSON_PATH", root/"users.json"),
              patch.object(web, "DEVICES_PATH", root/"devices.json"),
              patch.object(api, "SESSION", root/"session.json"),
              patch.object(api, "SOURCE", "Rainmapper local (copia del Mac)"),
              patch.object(api, "OFFLINE", "No se pudo consultar la copia local de Rainmapper."),
              patch.object(api, "homeassistant", return_value=("local-test", "127.0.0.1"))):
            httpd.rainmapper_listener_role = "web"
            password = secrets.token_urlsafe()
            user = dict(username="tester", role="free", password=web.hash_password(password),
                        can_use_prediction_map="true", can_use_observations_map="true", can_use_known_sites_map="true", can_use_historical_map="true")
            web.write_users({"tester": user})
            status, login = web.login_user("tester", password, "", "test")
            assert status == 200
            api.SESSION.write_text(json.dumps(dict(peer_id="local-test", device_id=login["device_id"],
                                                   session_token=login["session_token"])))
            api.SESSION.chmod(0o600)
            connection = http.client.HTTPConnection
            def loopback(host, port, **kwargs):
                if (host, port) != ("127.0.0.1", 8099):
                    raise ValueError("Non-local destination")
                return connection(*httpd.server_address, **kwargs)
            Thread(target=httpd.serve_forever, args=(0.05,), daemon=True).start()
            def revoke():
                user["can_use_observations_map"] = "false"
                web.write_users({"tester": user})

            try:
                from assistant.map import catalog
                # Only redirect Rainmapper. The concurrent planner must still reach llama.cpp.
                client = SimpleNamespace(HTTPConnection=loopback, HTTPException=http.client.HTTPException)
                with (patch.object(api, "http", SimpleNamespace(client=client)),
                      patch.object(catalog, "reference", side_effect=AssertionError("Repository data used"))):
                    yield revoke
            finally:
                httpd.shutdown()
            assert ui._broker is None


async def call(name, **args):
    from assistant.map.mcp_server import server
    result = await server.call_tool(name, args)
    if result.is_error:
        raise ValueError(result.content[0].text)
    return result.structured_content


def check_chat():
    """Check the same read-only connection as the local Llama Chat launcher."""
    with local_api():
        result = asyncio.run(call("especies", fecha="hoy"))
        if not result.get("ok") or not result.get("fecha"):
            raise SystemExit("El catálogo local no responde. Se cancela el inicio de Llama Chat.")


async def exercise(revoke):
    """Acceptance cases for the 29 December copy. No model or generated answers."""
    from rainmapper_core import mushroom_map_read as reads, mushroom_read_forecast as forecast
    from datetime import date, timedelta
    from collections import Counter
    import pyarrow.dataset as ds

    sizes = {}
    async def check(name, *, ok=True, **args):
        result = await call(name, **args)
        size = len(json.dumps(result, ensure_ascii=False).encode())
        assert result["ok"] is ok and size <= 8192, (name, args, result.get("error"))
        sizes.setdefault(name, []).append(size)
        return result

    grants = await check("permisos")
    assert all(grants[k] for k in ("observaciones", "mapa_prediccion", "historico"))
    assert (await check("municipio", nombre="llambilles"))["municipio"] == "Llambilles"
    unknown = await check("municipio", nombre="Municipio inexistente", ok=False)
    assert "Municipio desconocido" in unknown["error"]
    profiles = json.loads(reads.paths.mushroom_profiles_path().read_bytes())["species_profiles"]
    catalogs = json.loads(reads.paths.mushroom_reference_catalogs_path().read_bytes())["catalogs"]
    for profile in profiles:
        result = await check("especies", especie=profile["scientific_name"])
        assert result["nombres"] == profile["common_names"]
        for field, table, output in (("host_affinities", "host_taxa", "hospedadores_principales"),
                                     ("forest_type_affinities", "forest_types", "bosques_principales")):
            ids = {x["id"] for x in profile["ecology"][field] if x["relationship"] == "primary"}
            expected = {r.get("scientific_name") or r.get("label", {}).get("es") or r["common_names"]["es"][0]
                        for r in catalogs[table] if r["id"] in ids}
            assert set(result[output]) == expected
    print("Perfiles y hábitats de la instalación", len(profiles))
    for month in range(1, 13):
        data = await check("especies", mes=month)
        for group, field in (("principal", "main_months"), ("secundaria", "secondary_months")):
            assert {row["especie"] for row in data[group]} == {
                p["scientific_name"] for p in profiles if month in p["phenology"][field]}
    december = await check("especies", fecha="2026-12-31")
    print("Diciembre", len(december["principal"]), len(december["secundaria"]))
    today, zone = reads.calendar()
    tomorrow = (today + timedelta(days=1)).isoformat()
    for es, ca, stamp in (("hoy", "avui", today.isoformat()), ("mañana", "demà", tomorrow)):
        by_date = await check("especies", fecha=stamp)
        assert by_date["fecha"] == stamp and by_date["zona_horaria"] == zone
        for word in (es, ca):
            assert await check("especies", fecha=word) == by_date
    unknown = await check("especies", especie="Especie inexistente", ok=False)
    assert "Especie desconocida" in unknown["error"]
    await check("especies", fecha="2026-02-29", ok=False)
    assert (await check("especies", especie="ceps", mes=12))["temporada"] == "secundaria"
    await check("especies", fecha="mañana", mes=12, ok=False)

    rows = json.loads((reads.paths.mushroom_data_dir()/"mushroom_observations.json").read_bytes())["observations"]
    assert (await check("observaciones"))["total_observaciones"] == len(rows)
    recent_days = await check("observaciones", fechas=True)
    days = sorted({r["observed_at"][:10] for r in rows}, reverse=True)
    assert recent_days["fechas_recientes"] == days[:10] and recent_days["hay_mas_fechas"] == (len(days) > 10)
    month = await check("observaciones", anio=2024, mes=11)
    assert month["total_observaciones"] == sum(r["observed_at"].startswith("2024-11-") for r in rows)
    local = await check("observaciones", municipio="Berga", radio_km=30, mes=11)
    assert local["total_observaciones"] == 15
    await check("observaciones", municipio="Berga", ok=False)
    obs = await check("registros", especie="camagrocs", ficha=True)
    assert all(set(r) == {"fecha", "abundancia", "resultado", "favorable"} for r in obs["ultimas"])
    history = await check("registros", especie="rovellons", ficha=False)
    assert [history[k] for k in ("registros", "presencias", "ausencias", "favorables", "desfavorables")] == [80,69,11,64,16]
    assert history["desglose_mensual"]["9"] == dict(presencias=27, ausencias=4, favorables=23, desfavorables=8)
    first = await check("registros", especie="rovellons", ficha=True)
    second = await check("registros", especie="rovellons", ficha=True, pagina=first["siguiente_pagina"])
    assert second["pagina"] == 2 and second["siguiente_pagina"] == 3 and "ultimas" not in second
    assert second["desglose_mensual"] == first["desglose_mensual"]
    keys = ("fecha","abundancia","resultado","favorable")
    assert [{k:c[k] for k in keys} for c in second["fichas"]] == first["ultimas"][5:]
    assert len(obs["fichas"]) == min(5, obs["registros"])
    november = await check("registros", especie="rovellones", anio=2026, mes=11)
    last = await check("registros", especie="rovellones", anio=2026, mes=11, ultima=True)
    assert last["ultima_observacion"] == {k: november["fichas"][0][k] for k in
                                         ("fecha","area","altitud_m","abundancia","resultado","favorable")}
    assert "fichas" not in last and "por_anio" not in last
    assert len(november["fichas"]) == 3 and all(c["area"] for c in november["fichas"])
    assert [c["fecha"] for c in november["fichas"]] == [c["fecha"] for c in november["ultimas"]]
    for filters in ({}, {"especie":"camagrocs"}, {"municipio":"Berga", "radio_km":30}):
        context = await check("condiciones", **filters)
        full = await check("condiciones", detalle=True, **filters)
        assert context["ejemplos"] == full["ejemplos"][:2] and "siguiente_pagina" not in context
        assert context["dias_periodo"] == 15
        for key in ("desde","hasta","por_especie","microareas","con_coincidencias","habitat_incompleto"):
            assert context[key] == full[key]
        assert context["temporada_en"] == today.isoformat() and context["ejemplos"]
    await check("condiciones", ok=False, municipio="Berga")
    await check("condiciones", ok=False, radio_km=30)
    await check("condiciones", ok=False, hasta=today.isoformat())
    global_result = await check("recomendaciones")
    assert all(r["km"] is None for r in global_result["resultados"])
    assert set(obs["habitat_del_primer_registro_mostrado"]) == {"altitud_m", "hospedadores", "bosques"}
    for month_number, count in obs["por_mes"].items():
        filtered = await check("registros", especie="camagrocs", mes=int(month_number), ficha=False)
        assert filtered["registros"] == count and "habitat_del_primer_registro_mostrado" not in filtered
    assert obs["por_mes"] == dict(Counter(str(date.fromisoformat(r["observed_at"]).month)
                                          for r in rows if r["species_id"] == "cantharellus_lutescens"))
    print("Registros, noviembre 2024, noviembre a 30 km de Berga", len(rows),
          month["total_observaciones"], local["total_observaciones"])
    station = (await check("meteorologia", municipio="Llambilles", dias=7, hasta="2026-12-29"))["estaciones"][0]
    reader = reads.weather_reader(reads.paths.weather_data_dir(), reads.paths.share_root()/"stations.txt")
    daily = []
    for part in reader.generation.partitions:
        if part.source == "wunderground" and part.year == 2026:
            table = ds.dataset(reader.generation.object_path(part.path), format="parquet")
            daily.extend(table.to_table(filter=(ds.field("station_code") == "IQUART61") &
                (ds.field("local_date") >= "20261223") & (ds.field("local_date") <= "20261229"),
                columns=["station_name", "local_date", "rain_mm", "min_temp_celsius"]).to_pylist())
    assert len(daily) == 7 and all(row["station_name"] == station["estacion"] for row in daily)
    assert station["rain_mm"] == round(sum(r["rain_mm"] for r in daily), 2)
    assert station["dias_bajo_cero"] == sum(r["min_temp_celsius"] < 0 for r in daily)
    rain = [r["local_date"] for r in daily if r["rain_mm"] > 0]
    assert station["dias_con_lluvia"] == len(rain) and station["ultima_lluvia"] == date.fromisoformat(max(rain)).isoformat()
    print("Lluvia 23-29/12, última lluvia, días bajo cero", station["rain_mm"], station["ultima_lluvia"], station["dias_bajo_cero"])
    for days in (1, 3, 14, 30, 60):
        data = await check("meteorologia", municipio="Manresa", dias=days, hasta="2026-12-08")
        assert data["estaciones"] and (date.fromisoformat(data["hasta"])-date.fromisoformat(data["desde"])).days+1 == days
    await check("meteorologia", municipio="Manresa", dias=61, ok=False)
    recent = await check("meteorologia", municipio="Llambilles")
    assert recent["hasta"] == (today - timedelta(days=1)).isoformat()
    assert recent == await check("meteorologia", municipio="Llambilles", hasta=recent["hasta"])
    for end in (today.isoformat(), tomorrow):
        await check("meteorologia", municipio="Llambilles", hasta=end, ok=False)
    args = dict(municipio="Berga", radio_km=30, fecha="2026-12-31")
    batch = await check("recomendaciones", **args)
    if batch["estado"] in ("caducado", "fecha_sin_cobertura"):
        raise ValueError("La copia ha caducado. Repetir con una publicación vigente.")
    assert batch["estado"] == "completo" and batch["sin_datos_o_geometria"] == 0
    assert batch["desglose_dia"]["abstenciones_en_seleccion_de_modelo"] == 3
    for es, ca, stamp in (("hoy", "avui", today.isoformat()), ("mañana", "demà", tomorrow)):
        by_date = await check("recomendaciones", **dict(args, fecha=stamp))
        assert by_date["fecha"] == stamp
        for word in (es, ca):
            assert await check("recomendaciones", **dict(args, fecha=word)) == by_date
    assert {r["especie"] for r in batch["resultados"]} == {"lactarius_deliciosus"}
    for kind, species in (("boletus_edulis", "ceps"), ("lactarius_deliciosus", "rovellons"),
                          ("cantharellus_cibarius_sl", "rossinyols")):
        single = await check("recomendaciones", **args, especie=species)
        counts = dict(batch["por_especie"][kind])
        extra = counts.pop("ejemplo_favorable_fuera_del_top_5", None)
        assert counts == single["por_especie"][kind]
        if kind == "boletus_edulis":
            assert extra and all(single["resultados"][0][k] == v for k, v in extra.items())
    assert batch["por_especie"]["boletus_edulis"]["favorables"] == 1
    assert (await check("recomendaciones", **args, especie="camagrocs"))["estado"] == "especie_sin_modelo"
    assert (await check("recomendaciones", **dict(args, fecha="2027-01-05")))["estado"] == "fecha_sin_cobertura"
    await check("recomendaciones", **dict(args, radio_km=201), ok=False)
    await check("recomendaciones", **dict(args, radio_km=0), ok=False)
    await check("recomendaciones", **args, especie="Especie inexistente", ok=False)
    await check("recomendaciones", **dict(args, municipio="Municipio inexistente"), ok=False)
    path = forecast.paths.mushroom_predictor_precompute_artifact_path()
    with forecast.weekly.ArtifactReader(path, expected_identity=None, validate_context=False) as reader:
        request = forecast.weekly._batch_request(reader.identity, view="recommender",
            species_id=reader.identity.trained_species_ids[0], target_date=args["fecha"])
        original = forecast.weekly.lookup_active_artifact(path, runtime_fingerprint=forecast.fingerprint(), request=request)
        assert original.hit and original.response["data"]["species"] == forecast.read_day(reader, args["fecha"])
    print("Berga, clasificación y favorables", batch["clasificadas"], batch["favorables"])
    revoke()
    for tool, filters in (("registros", dict(especie="camagrocs")), ("observaciones", dict(mes=11)), ("condiciones", {}),
                          ("recomendaciones", args)):
        denial = await check(tool, ok=False, **filters)
        assert "Observation map access" in denial["error"] and set(denial) == {"ok", "error"}
    assert (await check("especies", especie="ceps", mes=12))["temporada"] == "secundaria"
    season = await check("especies", fecha="mañana")
    assert season["fecha"] == tomorrow and season["principal"]
    print("Mañana sin permiso de observaciones", tomorrow, len(season["principal"]), len(season["secundaria"]))
    print("Llamadas por herramienta y máximo en bytes", {k:(len(v), max(v)) for k,v in sizes.items()})
    print("Total", sum(map(len, sizes.values())))


async def check_stdio():
    """Use a separate MCP process and its own temporary local HTTP session."""
    from mcp.client.session import ClientSession
    from mcp.client.stdio import stdio_client, StdioServerParameters
    from assistant.map.guidance import INSTRUCTIONS
    from assistant.map.mcp_server import server

    params = StdioServerParameters(command=sys.executable,
        args=["-B", "-m", "assistant.evaluation.map_read_local", "--stdio"])
    cases = {
        "permisos": {},
        "municipio": {"nombre": "llambilles"},
        "especies": {"fecha": "mañana"},
        "observaciones": {},
        "condiciones": {"especie": "camagrocs", "municipio": "Berga", "radio_km": 30},
        "registros": {"especie": "camagrocs", "ficha": True},
        "meteorologia": {"municipio": "Llambilles", "dias": 7},
        "recomendaciones": {"municipio": "Llambilles", "radio_km": 20, "fecha": "mañana", "especie": "ceps"},
    }
    async with stdio_client(params) as (r, w), ClientSession(r, w) as session:
        info = await session.initialize()
        assert info.instructions == INSTRUCTIONS
        listed = (await session.list_tools()).tools
        assert {tool.name for tool in listed} == cases.keys()
        expected = {tool.name: tool for tool in await server.list_tools()}
        for tool in listed:
            assert tool.description == expected[tool.name].description
            assert tool.input_schema == expected[tool.name].input_schema
            args = cases[tool.name]
            result = await session.call_tool(tool.name, args)
            assert not result.is_error and result.structured_content["ok"], tool.name
            assert result.structured_content == await call(tool.name, **args), tool.name
            data = result.structured_content
            print("stdio", tool.name, data.get("estado", "OK"), data.get("fecha", ""), data.get("favorables", ""))


if __name__ == "__main__":
    if sys.argv[1:] == ["--stdio"]:
        with local_api():
            from assistant.map.mcp_server import server
            server.run(transport="stdio")
    elif not sys.argv[1:]:
        with local_api() as revoke:
            asyncio.run(check_stdio())
            asyncio.run(exercise(revoke))
    else:
        raise SystemExit("Uso: python -m assistant.evaluation.map_read_local [--stdio]")
