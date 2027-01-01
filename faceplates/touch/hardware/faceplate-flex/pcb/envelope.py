"""The flex against the case's envelope: the cavity with its rounded corners and the faceplate's anchor standoffs.
Device frame (mm, x right, y up). Python 3.9 or later, standard library only.

The outline (outline.outline(), page frame) is sampled into a polygon; the tail's edges, which its footprint draws,
are closed with a straight line across the tail. Each check reports by how much the flex falls short of its
clearance (negative: inside the wall or the standoff)."""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

import math

STEP = 0.05             # arc sampling, mm


def dev(p):
    return (round(p[0] - 100.0, 6), round(100.0 - p[1], 6))


def circle3(a, b, c):
    """Centre and radius of the circle through three points."""
    (ax, ay), (bx, by), (cx, cy) = a, b, c
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    return (ux, uy), math.hypot(ax - ux, ay - uy)


def arc_points(a, m, b):
    (cx, cy), r = circle3(a, m, b)
    t0, tm, t1 = (math.atan2(p[1] - cy, p[0] - cx) for p in (a, m, b))

    def ccw(t):                                    # angle from t0 going counter-clockwise
        return (t - t0) % (2 * math.pi)
    span = ccw(t1)
    sign = 1 if ccw(tm) < span else -1
    span = span if sign > 0 else 2 * math.pi - span
    n = max(2, int(math.ceil(r * span / STEP)))
    return [(cx + r * math.cos(t0 + sign * span * k / n), cy + r * math.sin(t0 + sign * span * k / n))
            for k in range(n + 1)]


def polygon(items):
    """The outline items (page frame) as a closed device-frame polygon."""
    pts = []
    for it in items:
        a, b = dev(it["start"]), dev(it["end"])
        seg = arc_points(a, dev(it["mid"]), b) if it["kind"] == "arc" else [a, b]
        pts += seg if not pts else seg[1:]
    return pts


def seg_dist(p, a, b):
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy or 1.0)))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)


def inside(p, poly):
    x, y, c = p[0], p[1], False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def wall_distance(p, cavity, radius):
    """Distance from p to the cavity's wall, positive inside: the rectangle with its corners rounded to radius."""
    x0, y0, x1, y1 = cavity
    cx = min(max(p[0], x0 + radius), x1 - radius)
    cy = min(max(p[1], y0 + radius), y1 - radius)
    if (cx, cy) != (p[0], p[1]) and not (x0 + radius <= p[0] <= x1 - radius or y0 + radius <= p[1] <= y1 - radius):
        return radius - math.hypot(p[0] - cx, p[1] - cy)
    return min(p[0] - x0, x1 - p[0], p[1] - y0, y1 - p[1])


def item_dist(p, it):
    """The distance from p (device frame) to one outline item: a line, or an arc measured on its circle, not on the
    chords that polygon() draws it with, so a notch concentric with a standoff measures its true radius."""
    a, b = dev(it["start"]), dev(it["end"])
    if it["kind"] != "arc":
        return seg_dist(p, a, b)
    pts = arc_points(a, dev(it["mid"]), b)
    (cx, cy), r = circle3(a, dev(it["mid"]), b)
    t = math.atan2(p[1] - cy, p[0] - cx)
    on = (cx + r * math.cos(t), cy + r * math.sin(t))
    near = min(range(len(pts)), key=lambda i: math.hypot(pts[i][0] - on[0], pts[i][1] - on[1]))
    if math.hypot(pts[near][0] - on[0], pts[near][1] - on[1]) <= STEP:     # the foot of p lies on the arc
        return abs(math.hypot(p[0] - cx, p[1] - cy) - r)
    return min(math.hypot(p[0] - q[0], p[1] - q[1]) for q in (a, b))


def check(items, cavity, radius, anchors, od, clearance):
    """The flex's shortfalls against the envelope: [{"what", "at", "short_by"}], short_by > 0 where the flex comes
    closer than `clearance` to the wall (with its rounded corners) or to an anchor's standoff (od). Empty: it fits."""
    poly = polygon(items)
    out = []
    worst = min(poly, key=lambda p: wall_distance(p, cavity, radius))
    d = wall_distance(worst, cavity, radius)
    if d < clearance - 1e-6:
        out.append({"what": "wall", "at": (round(worst[0], 3), round(worst[1], 3)),
                    "short_by": round(clearance - d, 3)})
    for name, c in anchors.items():
        d = min(item_dist(c, it) for it in items)
        gap = -od / 2 - d if inside(c, poly) else d - od / 2
        if gap < clearance - 1e-6:
            out.append({"what": name, "at": tuple(c), "short_by": round(clearance - gap, 3)})
    return out


def overlap(items, centre, od):
    """How far the flex reaches into a standoff of diameter od at centre (0 if clear): the depth of the deepest
    outline point inside the circle, or the whole radius past the centre when the flex covers it."""
    poly = polygon(items)
    if inside(centre, poly):
        return round(od / 2 + min(seg_dist(centre, poly[i - 1], poly[i]) for i in range(len(poly))), 3)
    d = min(seg_dist(centre, poly[i - 1], poly[i]) for i in range(len(poly)))
    return round(max(0.0, od / 2 - d), 3)
