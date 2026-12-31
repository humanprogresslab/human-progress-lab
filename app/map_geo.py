"""World map geometry: TopoJSON decode, Equal Earth projection, SVG paths.

The vendored ``data/map/countries-110m.json`` is Natural Earth 1:110m from
world-atlas. Runtime never fetches geometry or indicator data.
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOPO_PATH = ROOT / "data" / "map" / "countries-110m.json"

SKIP_NAMES = {"Antarctica", "Fr. S. Antarctic Lands"}
A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
M = math.sqrt(3) / 2


def _decode_arc(arc, transform):
    sx, sy = transform["scale"]
    tx, ty = transform["translate"]
    x = y = 0
    points = []
    for dx, dy in arc:
        x += dx
        y += dy
        points.append((x * sx + tx, y * sy + ty))
    return points


def _ring_coords(arc_indexes, arcs):
    coords = []
    for index in arc_indexes:
        arc = arcs[~index][::-1] if index < 0 else arcs[index]
        if coords:
            coords.extend(arc[1:])
        else:
            coords.extend(arc)
    return coords


def _geometry_rings(geom, arcs):
    kind = geom["type"]
    if kind == "Polygon":
        return [_ring_coords(ring, arcs) for ring in geom["arcs"]]
    if kind == "MultiPolygon":
        rings = []
        for polygon in geom["arcs"]:
            rings.extend(_ring_coords(ring, arcs) for ring in polygon)
        return rings
    return []


def equal_earth(lon, lat):
    lam = math.radians(lon)
    phi = math.radians(lat)
    theta = math.asin(max(-1.0, min(1.0, M * math.sin(phi))))
    theta2 = theta * theta
    theta6 = theta2 * theta2 * theta2
    x = (2 * math.sqrt(3) * lam * math.cos(theta)) / (
        3 * (A1 + 3 * A2 * theta2 + theta6 * (7 * A3 + 9 * A4 * theta2))
    )
    y = theta * (A1 + A2 * theta2 + theta6 * (A3 + A4 * theta2))
    return x, y


def _split_antimeridian(ring):
    if len(ring) < 2:
        return [ring]
    parts = [[ring[0]]]
    for prev, point in zip(ring, ring[1:]):
        if abs(point[0] - prev[0]) > 180:
            parts.append([point])
        else:
            parts[-1].append(point)
    return [part for part in parts if len(part) >= 2]


@lru_cache(maxsize=1)
def load_topology():
    return json.loads(TOPO_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def country_shapes():
    """Return drawable country shapes with lon/lat rings."""
    topo = load_topology()
    transform = topo["transform"]
    arcs = [_decode_arc(arc, transform) for arc in topo["arcs"]]
    shapes = []
    for geom in topo["objects"]["countries"]["geometries"]:
        name = geom.get("properties", {}).get("name") or ""
        if name in SKIP_NAMES:
            continue
        rings = []
        for ring in _geometry_rings(geom, arcs):
            rings.extend(_split_antimeridian(ring))
        numeric = geom.get("id")
        shapes.append({
            "id": numeric or "",
            "name": name,
            "rings": rings,
        })
    return shapes


def _project_ring(ring):
    return [equal_earth(lon, lat) for lon, lat in ring]


def _bounds(shapes):
    min_x = min_y = float("inf")
    max_x = max_y = float("-inf")
    for shape in shapes:
        for ring in shape["rings"]:
            for lon, lat in ring:
                x, y = equal_earth(lon, lat)
                min_x, max_x = min(min_x, x), max(max_x, x)
                min_y, max_y = min(min_y, y), max(max_y, y)
    return min_x, min_y, max_x, max_y


def fitted_map_size(width=1000, pad=2):
    """Canvas size that fits the Equal Earth landmass with only `pad` around it."""
    shapes = country_shapes()
    min_x, min_y, max_x, max_y = _bounds(shapes)
    span_x = max(max_x - min_x, 1e-9)
    span_y = max(max_y - min_y, 1e-9)
    scale = max(width - 2 * pad, 1e-9) / span_x
    height = span_y * scale + 2 * pad
    return width, height


def _fit(shapes, width, height, pad=6):
    min_x, min_y, max_x, max_y = _bounds(shapes)
    span_x = max(max_x - min_x, 1e-9)
    span_y = max(max_y - min_y, 1e-9)
    scale = min((width - 2 * pad) / span_x, (height - 2 * pad) / span_y)
    dx = pad + (width - 2 * pad - span_x * scale) / 2 - min_x * scale
    # SVG y grows downward; Equal Earth y grows north.
    dy = pad + (height - 2 * pad - span_y * scale) / 2 + max_y * scale
    return scale, dx, dy


def _path_d(rings, scale, dx, dy):
    parts = []
    for ring in rings:
        projected = _project_ring(ring)
        if len(projected) < 2:
            continue
        cmds = []
        for i, (x, y) in enumerate(projected):
            sx = x * scale + dx
            sy = dy - y * scale
            cmds.append(("M" if i == 0 else "L") + f"{sx:.2f},{sy:.2f}")
        cmds.append("Z")
        parts.append("".join(cmds))
    return "".join(parts)


def _centroid(rings, scale, dx, dy):
    xs, ys = [], []
    for ring in rings:
        for lon, lat in ring:
            x, y = equal_earth(lon, lat)
            xs.append(x * scale + dx)
            ys.append(dy - y * scale)
    if not xs:
        return 0.0, 0.0
    return sum(xs) / len(xs), sum(ys) / len(ys)


@lru_cache(maxsize=8)
def projected_countries(width=1000, height=520, pad=6):
    shapes = country_shapes()
    scale, dx, dy = _fit(shapes, width, height, pad)
    out = []
    for shape in shapes:
        d = _path_d(shape["rings"], scale, dx, dy)
        if not d:
            continue
        cx, cy = _centroid(shape["rings"], scale, dx, dy)
        out.append({
            "id": shape["id"],
            "name": shape["name"],
            "d": d,
            "cx": round(cx, 2),
            "cy": round(cy, 2),
        })
    return out


def graticule_path(width=1000, height=520, pad=6, step=10):
    shapes = country_shapes()
    scale, dx, dy = _fit(shapes, width, height, pad)
    parts = []
    lon = -180
    while lon <= 180:
        pts = []
        lat = -80
        while lat <= 80:
            x, y = equal_earth(lon, lat)
            pts.append((x * scale + dx, dy - y * scale))
            lat += 2
        parts.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts))
        lon += step
    lat = -80
    while lat <= 80:
        pts = []
        lon = -180
        while lon <= 180:
            x, y = equal_earth(lon, lat)
            pts.append((x * scale + dx, dy - y * scale))
            lon += 2
        parts.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts))
        lat += step
    return "".join(parts)
