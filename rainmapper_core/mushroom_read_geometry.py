"""Bounded, dependency-free projection of known-place coordinates for MCP.

Centroids use the planar area of WGS84 longitude/latitude rings. They are
geographic search references, not guaranteed interior or prediction points.
Holes subtract area irrespective of winding. Antimeridian-spanning geometries
are declined rather than silently averaged across the world.
"""
from __future__ import annotations

import math

MAX_GEOMETRY_VERTICES = 10000
MAX_GEOMETRY_RINGS = 256
MAX_INTERSECTION_CHECKS = 100000


def distance_m(a, b):
    first, second = math.radians(a["lat"]), math.radians(b["lat"])
    value = (math.sin((second - first) / 2) ** 2 + math.cos(first) * math.cos(second)
             * math.sin(math.radians(b["lon"] - a["lon"]) / 2) ** 2)
    return 2 * 6371008.8 * math.asin(math.sqrt(min(1., max(0., value))))


def point(value):
    if not isinstance(value, dict):
        return None
    if any(type(value.get(key)) not in (int, float) or abs(value[key]) > bound or not math.isfinite(value[key])
           for key, bound in (("lat", 90), ("lon", 180))):
        return None
    return {"lat": value["lat"], "lon": value["lon"]}


def _cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _on_segment(p, a, b):
    return (_cross(a, b, p) == 0 and min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
            and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]))


def _intersects(a, b, c, d):
    ab_c, ab_d, cd_a, cd_b = _cross(a, b, c), _cross(a, b, d), _cross(c, d, a), _cross(c, d, b)
    if ((ab_c > 0 > ab_d or ab_d > 0 > ab_c) and (cd_a > 0 > cd_b or cd_b > 0 > cd_a)):
        return True
    return ((ab_c == 0 and _on_segment(c, a, b)) or (ab_d == 0 and _on_segment(d, a, b))
            or (cd_a == 0 and _on_segment(a, c, d)) or (cd_b == 0 and _on_segment(b, c, d)))


def _inside(p, ring):
    inside = False
    for a, b in zip(ring, ring[1:]):
        if _on_segment(p, a, b):
            return False
        if (a[1] > p[1]) != (b[1] > p[1]):
            if p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]:
                inside = not inside
    return inside


def polygon_contains(p, polygon):
    """Strict interior of a validated polygon, excluding holes and boundaries."""
    return _inside(p, polygon[0]) and not any(
        _inside(p, hole) or any(_on_segment(p, a, b) for a, b in zip(hole, hole[1:]))
        for hole in polygon[1:])


def map_reference(feature):
    """Prefer the saved label when inside. Otherwise use a verified interior scanline midpoint."""
    shape = feature["geometry"]
    if shape["type"] == "Point":
        return shape["coordinates"]
    if not centroid(shape)[0]:
        return None
    coords = shape["coordinates"]
    polygons = coords if shape["type"] == "MultiPolygon" else [coords]
    saved = feature["properties"]["label_point"]
    best, width = None, 0
    for polygon in polygons:
        if polygon_contains(saved, polygon):
            return saved
        # A horizontal slice between vertex latitudes avoids touching a vertex.
        ys = sorted({p[1] for ring in polygon for p in ring})
        lo, hi = max(zip(ys, ys[1:]), key=lambda pair: pair[1]-pair[0])
        y = (lo + hi) / 2
        xs = sorted(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1])
                    for ring in polygon for a, b in zip(ring, ring[1:]) if (a[1] > y) != (b[1] > y))
        if len(xs) % 2:
            return None
        left, right = max(zip(xs[::2], xs[1::2]), key=lambda pair: pair[1]-pair[0], default=(0, 0))
        candidate = [(left+right)/2, y]
        if right-left > width and polygon_contains(candidate, polygon):
            best, width = candidate, right-left
    return best


def _ring_centroid(ring):
    # Translate before the shoelace sum to preserve precision for small rings.
    ox, oy = ring[0][:2]
    cross_sum = x_sum = y_sum = 0.0
    for a, b in zip(ring, ring[1:]):
        ax, ay, bx, by = a[0] - ox, a[1] - oy, b[0] - ox, b[1] - oy
        cross = ax * by - bx * ay
        cross_sum += cross
        x_sum += (ax + bx) * cross
        y_sum += (ay + by) * cross
    if cross_sum == 0:
        raise ValueError("invalid_geometry")
    return abs(cross_sum) / 2, ox + x_sum / (3 * cross_sum), oy + y_sum / (3 * cross_sum)


def _validate_intersections(rings):
    # A bounded x sweep avoids an unconditional quadratic walk of every edge.
    segments = []
    for ring_id, ring in enumerate(rings):
        for edge, (a, b) in enumerate(zip(ring, ring[1:])):
            segments.append((min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]),
                             ring_id, edge, len(ring) - 1, a, b))
    active, checks = [], 0
    for segment in sorted(segments, key=lambda item: item[0]):
        xmin, _, ymin, ymax, ring_id, edge, count, a, b = segment
        active = [other for other in active if other[1] >= xmin]
        for other in active:
            checks += 1
            if checks > MAX_INTERSECTION_CHECKS:
                raise ValueError("geometry_complexity_limit")
            if other[3] < ymin or other[2] > ymax:
                continue
            if other[4] == ring_id and (abs(other[5] - edge) in (1, count - 1)):
                continue
            if _intersects(a, b, other[7], other[8]):
                raise ValueError("invalid_geometry")
        active.append(segment)


def centroid(geometry):
    """Return (centroid, reason); never substitute a representative point."""
    if geometry is None:
        return None, "geometry_missing"
    try:
        return _centroid(geometry), None
    except (ValueError, TypeError, OverflowError) as exc:
        reason = str(exc)
        return None, reason if reason in {"geometry_limit", "geometry_complexity_limit",
                                          "unsupported_geometry_extent"} else "invalid_geometry"


def _centroid(geometry):
    if not isinstance(geometry, dict) or geometry.get("type") not in ("Polygon", "MultiPolygon"):
        raise ValueError("invalid_geometry")
    coordinates = geometry.get("coordinates")
    polygons = coordinates if geometry["type"] == "MultiPolygon" else [coordinates]
    if not isinstance(polygons, list) or not polygons:
        raise ValueError("invalid_geometry")
    if len(polygons) > MAX_GEOMETRY_RINGS:
        raise ValueError("geometry_limit")
    rings, vertices = [], 0
    for polygon in polygons:
        if not isinstance(polygon, list) or not polygon:
            raise ValueError("invalid_geometry")
        if len(rings) + len(polygon) > MAX_GEOMETRY_RINGS:
            raise ValueError("geometry_limit")
        for ring in polygon:
            if not isinstance(ring, list) or len(ring) < 4:
                raise ValueError("invalid_geometry")
            vertices += len(ring)
            if vertices > MAX_GEOMETRY_VERTICES:
                raise ValueError("geometry_limit")
            for coord in ring:
                if (not isinstance(coord, list) or len(coord) not in (2, 3)
                        or any(type(v) not in (int, float) or not math.isfinite(v) for v in coord)
                        or abs(coord[0]) > 180 or abs(coord[1]) > 90):
                    raise ValueError("invalid_geometry")
            if ring[0][:2] != ring[-1][:2]:
                raise ValueError("invalid_geometry")
            if max(p[0] for p in ring) - min(p[0] for p in ring) > 180:
                raise ValueError("unsupported_geometry_extent")
            for index, a in enumerate(ring[:-1]):
                prior, following = ring[index - 1 if index else -2], ring[index + 1]
                if (a[:2] == following[:2] or
                        (_cross(prior, a, following) == 0 and
                         (prior[0] - a[0]) * (following[0] - a[0]) +
                         (prior[1] - a[1]) * (following[1] - a[1]) > 0)):
                    raise ValueError("invalid_geometry")
            rings.append(ring)
    _validate_intersections(rings)
    weighted_x = weighted_y = total = 0.0
    for polygon in polygons:
        polygon_area = 0.0
        for index, ring in enumerate(polygon):
            if index and (not _inside(ring[0], polygon[0]) or
                          any(_inside(ring[0], other) or _inside(other[0], ring) for other in polygon[1:index])):
                raise ValueError("invalid_geometry")
            area, x, y = _ring_centroid(ring)
            weight = -area if index else area
            weighted_x += weight * x
            weighted_y += weight * y
            total += weight
            polygon_area += weight
        if polygon_area <= 0:
            raise ValueError("invalid_geometry")
    for index, polygon in enumerate(polygons):
        for other in polygons[:index]:
            for first, second in ((polygon, other), (other, polygon)):
                p = first[0][0]
                if _inside(p, second[0]) and not any(_inside(p, hole) for hole in second[1:]):
                    raise ValueError("invalid_geometry")
    result = point({"lat": weighted_y / total, "lon": weighted_x / total})
    if result is None:
        raise ValueError("invalid_geometry")
    return {key: round(value, 7) for key, value in result.items()}
