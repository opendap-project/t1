"""The placement a stored route depends on, part by part (route/route.json's placement_scope).

A route stays valid while every part it reaches is where it was routed against: same position, rotation, side,
lands and pad nets. Parts away from the route do not affect it, so an incremental placement change elsewhere keeps
the route; any change under it (a moved part, a new land, a renamed pad net, a part added or removed within reach)
does not. Reach is geometric: a part is in scope when its box (courtyard and lands) comes within MARGIN_MM of a
routed track, via or zone. A part far away on a routed net is out of scope: a route joins a pad only where it
reaches it.

Parts are plain data, read from the board by route_scope_read.py (KiCad's Python):
    {"ref", "at": [x, y], "rot", "layer", "box": [x0, y0, x1, y1], "pads": [{"number", "net", "box"}]}
"""

from __future__ import annotations

import hashlib
import json

MARGIN_MM = 1.0     # reach around the route copper: over every clearance of the route profile (0.31 mm at most)
VIA_RADIUS_MM = 0.25  # the largest via land of the profile (0.46 mm) over two, rounded up


def _grow(box, d):
    return [box[0] - d, box[1] - d, box[2] + d, box[3] + d]


def route_boxes(route, margin=MARGIN_MM):
    """Boxes around the route's copper, grown by margin."""
    out = []
    for t in route.get("tracks", []):
        h = t["width_mm"] / 2 + margin
        pts = t["points"]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            out.append(_grow([min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)], h))
    for v in route.get("vias", []):
        x, y = v["at"]
        out.append(_grow([x, y, x, y], VIA_RADIUS_MM + margin))
    for z in route.get("zones", []):
        rings = z["polygon_mm"] if isinstance(z["polygon_mm"][0][0], list) else [z["polygon_mm"]]
        for ring in rings:
            xs = [p[0] for p in ring]
            ys = [p[1] for p in ring]
            out.append(_grow([min(xs), min(ys), max(xs), max(ys)], margin))
    return out


def _overlap(a, b):
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def _signature(p):
    pads = sorted("%s=%s@%s" % (q["number"], q["net"], ",".join("%.4f" % v for v in q["box"])) for q in p["pads"])
    row = "%.4f %.4f %.3f %s %s" % (p["at"][0], p["at"][1], p["rot"], p["layer"], ";".join(pads))
    return hashlib.sha256(row.encode()).hexdigest()[:16]


def in_scope(parts, route, margin=MARGIN_MM):
    boxes = route_boxes(route, margin)
    return [p for p in parts if any(_overlap(p["box"], b) for b in boxes)]


def scope(parts, route, margin=MARGIN_MM):
    """The placement_scope record: the margin and each part in reach with its signature."""
    return {"margin_mm": margin, "parts": {p["ref"]: _signature(p) for p in in_scope(parts, route, margin)}}


def check(stored, parts, route):
    """What changed under the route since `stored` (a scope record): [] when the route still applies."""
    now = scope(parts, route, stored.get("margin_mm", MARGIN_MM))["parts"]
    old = stored["parts"]
    msgs = ["%s removed" % r for r in sorted(set(old) - set(now)) if r not in {p["ref"] for p in parts}]
    for r in sorted(set(old) - set(now)):
        if r in {p["ref"] for p in parts}:
            msgs.append("%s changed" % r)   # moved out of reach: the route's copper no longer meets it
    msgs += ["%s added" % r for r in sorted(set(now) - set(old))]
    msgs += ["%s changed" % r for r in sorted(set(old) & set(now)) if old[r] != now[r]]
    return msgs


def load_parts(path):
    with open(path) as fh:
        return json.load(fh)
