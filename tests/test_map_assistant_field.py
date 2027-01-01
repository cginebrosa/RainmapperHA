"""Synthetic field and weather data. No user files or network."""
from datetime import date
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from assistant.map import queries
from rainmapper_core import mushroom_map_read as api, mushroom_read_field as field


END = date(2026, 12, 31)
HERE = dict(lat=41.01, lon=2)
SITE = dict(area="Área A", hosts=["tree"], forest=["wood"], point=HERE, low=800, high=1300)
PROFILE = dict(species_id="a", scientific_name="Species a",
               phenology=dict(main_months=[1], secondary_months=[]),
               ecology=dict(host_affinities=[dict(id="tree", relationship="primary")],
                            forest_type_affinities=[dict(id="wood", relationship="primary")]),
               topography=dict(altitude_min_m=900, altitude_max_m=1400))
LABELS = dict(host_taxa={"tree": {"es": "Árbol"}}, forest_types={"wood": {"es": "Bosque"}})


class FieldTest(unittest.TestCase):
    def test_microarea_and_season_are_joint_not_independent(self):
        sites = [SITE, dict(SITE, hosts=["other"]), dict(SITE, forest=["other"]),
                 dict(SITE, high=850), dict(SITE, hosts=[]), dict(SITE, point=None, low=None)]
        profiles = [PROFILE, dict(PROFILE, scientific_name="Species b", ecology={}),
                    dict(PROFILE, scientific_name="Species c", phenology=dict(main_months=[12], secondary_months=[]))]
        reader = Mock()
        reader._nearby.return_value = {}
        def invoke(place=None, budget=7500):
            return field.conditions(dict(habitats=dict(enumerate(sites)), labels=LABELS), profiles, END, 15,
                                    None, place, 10 if place else 0, 1, reader, budget)
        raw = invoke()
        self.assertEqual(raw["resumen"], [["Species a", "main", 2], ["Species b", "main", None]])
        self.assertEqual(raw["habitat_incompleto"], 1)
        self.assertEqual(raw["temporada_en"], "2027-01-01")
        self.assertEqual([x["coincidencias"][0][-1] for x in raw["ejemplos"]], ["parcial", "desconocida"])
        self.assertNotRegex(json.dumps(raw), "41.01|point|area_id")
        self.assertEqual(invoke(HERE)["sin_posicion"], 1)
        self.assertEqual(invoke(HERE)["con_coincidencias"], 1)
        with self.assertRaises(ValueError):
            invoke(budget=20)
        with patch.object(queries, "report", return_value=dict(raw, hoy="2027-01-01")):
            self.assertEqual(queries.conditions()["con_coincidencias"], 2)
            raw["ejemplos"][0]["km"] = 1
            self.assertFalse(queries.run(queries.conditions)["ok"])

    def test_page_and_species_caps(self):
        reader = Mock()
        reader._nearby.return_value = {}
        data = dict(habitats={i: dict(SITE, area=str(i)) for i in range(6)}, labels=LABELS)
        profiles = [dict(PROFILE, scientific_name=f"Species {i}") for i in range(10)]
        raw = field.conditions(data, profiles, END, 15, None, None, 0, 2, reader, 7500)
        self.assertEqual(raw["con_coincidencias"], 6)
        last, = raw["ejemplos"]
        self.assertEqual((last["area"], last["omitidas"], len(last["coincidencias"])), ("5", 2, 8))
        self.assertIsNone(last["meteo"])
        reader._load.assert_not_called()

    def test_one_station_scan_missing_is_not_zero(self):
        reader = Mock()
        reader._nearby.return_value = {"x": HERE}
        start = date(2026, 12, 30)
        station = SimpleNamespace(**HERE, station_name="private@example.invalid",
            records_by_day={start: SimpleNamespace(rain_mm=0, temp_min_c=None),
                            END: SimpleNamespace(rain_mm=3, temp_min_c=-1)})
        reader._load.return_value = {"x": station}, {}, 2
        samples = field.weather_samples(reader, [HERE, HERE, None], start, END, 2)
        reader._load.assert_called_once_with({"x": HERE}, start, END, max_days=2)
        self.assertNotIn("@", json.dumps(samples))
        self.assertIsNone(samples[-1])
        item = queries.checked_sample(samples[0], start, END, 2)
        self.assertEqual((item["dias_con_dato_lluvia"], item["dias_con_lluvia"]), (2, 1))
        self.assertEqual((item["dias_bajo_cero"], item["cobertura"]), (1, "parcial"))
        with self.assertRaises(ValueError):
            queries.checked_sample(dict(item, dias_con_lluvia=3), start, END, 2)

    def test_other_records_respect_site_date_radius_and_provenance(self):
        row = dict(habitat=SITE, date=str(END), coordinates=[2, 41.01], abundance="absent",
                   hosts=["tree"], forest=["wood"], gis=dict(hosts=[], forest=[0]), altitude_m=900)
        data = dict(names=dict(a="Species a", b="Species b"), labels=LABELS, records={
            "secret": dict(row, species_id="a"), "same": dict(row, species_id="b"),
            "other": dict(row, species_id="b", habitat=dict(SITE)),
            "far": dict(row, species_id="b", coordinates=[2, 43]),
            "earlier": dict(row, species_id="b", date="2026-12-30")})
        card, = field.record_details(data, [(str(END), "secret")], HERE, 5, 7500, include_sites=True)["fichas"]
        self.assertEqual(card["otros_registros"], [["Species b", "absent"]])
        report = dict(anio=0, mes=0, radio_km=0, especie="Species a", registros=1, favorables=0,
                      sin_posicion_excluidas_antes_de_filtrar=0, por_mes={"12":1}, por_anio={"2026":1},
                      abundancias={"absent":1}, fichas=[card],
                      ultimas=[dict(fecha=str(END), abundancia="absent", favorable=False)],
                      habitat_del_primer_registro_mostrado=dict(altitud_m=900, hospedadores=[], bosques=[]))
        with patch.object(queries, "report", return_value=report):
            result = queries.records("Species a", ficha=True)
        self.assertIn("misma salida", result["alcance_fichas"])
        self.assertEqual(result["fichas"][0]["otros_registros"][0]["resultado"], "ausencia")
        self.assertEqual(card["hospedadores_campo"], ["Árbol"])
        self.assertEqual(card["bosques_gis"], ["Bosque"])
        self.assertNotIn("bosques_campo", card)
        self.assertNotRegex(json.dumps(card), "secret|coordinates|41.01")

    def test_permissions_scope_and_closed_days(self):
        for key in (api.observations.PERMISSION, api.history.PERMISSION):
            self.assertEqual(api.dispatch("conditions", "days=1", {key: True}, False)[0], 403)
        for query in ("days=0", "days=31", "days=1&radius=20", "days=1&place=X", "days=1&page=0",
                      "days=1&page=1&page=2", "days=1&end=2026-02-29"):
            self.assertEqual(api.dispatch("conditions", query, {}, False)[0], 400)
