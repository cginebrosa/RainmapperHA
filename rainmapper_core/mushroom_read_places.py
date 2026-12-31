"""Exact municipal names and public references in the published IGN layer."""
from contextlib import closing
from pathlib import Path
import re
import sqlite3
import unicodedata

from rainmapper_core.mushroom_map_geography_runtime import published_geography_config


class Clarify(ValueError):
    """Fixed messages only, never interpolate queries or paths."""


def key(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 128:
        raise Clarify("Escribe un nombre concreto.")
    text = unicodedata.normalize("NFKD", text.casefold().replace("’", "'"))
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).split())


def valid_lookup(value):
    """Allow official bilingual names and grouped scientific names."""
    return isinstance(value, str) and len(value) <= 100 and bool(
        re.fullmatch(r"[\w .,'’·()ºª&+-]+(?: / [\w .,'’·()ºª&+-]+)?", value) and value.strip())


def municipality(name):
    """Use only the official name, code and extent, never a private site's coordinates."""
    target = key(name)
    config = published_geography_config()
    source = Path(config["municipalities"]).resolve(strict=True)
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        if db.execute("SELECT srs_id FROM gpkg_geometry_columns WHERE table_name='municipalities' "
                      "AND column_name='geom'").fetchone() != (4326,):
            raise ValueError
        # The sealed IGN layer contains 8,220 names. Skip all geometry blobs.
        matches = []
        query = "SELECT fid, name, national_code FROM municipalities"
        if re.fullmatch(r"[0-9]{11}", target):
            rows = db.execute(query + " WHERE national_code=? LIMIT 2", (target,))
        else:
            rows = db.execute(query + " LIMIT 10001")
        for n, (fid, label, code) in enumerate(rows):
            if n >= 10000:
                raise ValueError
            if target == code or target == key(label):
                matches.append((fid, label, code))
        if not matches:
            raise Clarify("Municipio sin coincidencia exacta. Pide el nombre oficial completo, no una comarca.")
        if len(matches) != 1:
            raise Clarify("Hay varios municipios con ese nombre. Pide el código nacional del IGN.")
        fid, label, code = matches[0]
        if not re.fullmatch(r"[0-9]{11}", code):
            raise ValueError
        west, east, south, north = db.execute(
            "SELECT minx,maxx,miny,maxy FROM rtree_municipalities_geom WHERE id=?", (fid,)).fetchone()
        if not -180 <= west < east <= 180 or not -90 <= south < north <= 90:
            raise ValueError
    return {"fuente": "IGN", "edicion": config["municipalities_edition"],
            "municipio": label, "codigo_ign": code, "lat": round((north+south)/2, 5),
            "lon": round((west+east)/2, 5),
            "referencia": "Centro de la envolvente municipal, aproximado. No es el GPS ni el casco urbano."}
