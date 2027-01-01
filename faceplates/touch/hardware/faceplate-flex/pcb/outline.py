"""The faceplate flex's outline: the tail, the neck, the foot, the arm and the head as one filleted polygon. Device
frame (mm, x right, y up) in, KiCad page frame out. Python 3.9 or later, standard library only."""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

import math


def page(x, y):
    return (round(100.0 + x, 6), round(100.0 - y, 6))


NECK_SLOPE = 1.3 / 6.7  # the neck's west edge falls 1.3 mm over 6.7 mm from the tail (the tail's inside corner
                        # keeps room for its 1 mm tear relief) until it meets the band over the foot's west part


def outline_vertices(g):
    """The outline as a clockwise vertex list (device frame), from the tail's right edge round to its left edge; the
    tail footprint draws the edges between those two ends and its tip. A vertex (x, y, r) takes its own fillet radius:
    the cavity's corners and the inside corner round the H1 standoff."""
    tx0, tx1 = g["tail_x"]
    ty = g["tail_end_y"]
    n, (fx0, fy0, fx1, fy1) = g["neck"], g["foot"]
    ax0, _, ax1, ay1 = g["arm"]
    hx0, hy0, hx1, hy1 = g["head"]
    yw = n["y_widen"]
    rc, xs = g["cavity_corner_radius"], g["head_step_x"]
    return [(tx1, ty), (tx1, yw), (n["x1"], yw - n.get("shoulder_drop", n["x1"] - tx1)), (fx1, fy0), (fx0, fy0, rc), (hx0, hy1, rc),
            (hx1, hy1), (hx1, hy0), (xs, hy0), (xs - (ay1 - hy0) / math.tan(math.radians(g["head_step_deg"])), ay1), (ax1, ay1, g["anchor_radius"]),
            (ax1, n["y_band"]), (tx0 - (yw - n["y_band"]) / NECK_SLOPE, n["y_band"]), (tx0, yw), (tx0, ty)]


def fillet(prev, v, nxt, r):
    """Tangent points and arc midpoint rounding the corner v with radius r."""
    ux, uy = prev[0] - v[0], prev[1] - v[1]
    wx, wy = nxt[0] - v[0], nxt[1] - v[1]
    lu, lw = math.hypot(ux, uy), math.hypot(wx, wy)
    ux, uy, wx, wy = ux / lu, uy / lu, wx / lw, wy / lw
    half = math.acos(max(-1.0, min(1.0, ux * wx + uy * wy))) / 2
    d = r / math.tan(half)
    if d > min(lu, lw) + 1e-9:
        raise ValueError("corner %s: radius %.2f does not fit" % (v, r))
    bx, by = ux + wx, uy + wy
    lb = math.hypot(bx, by)
    k = r / math.sin(half) - r
    return ((v[0] + ux * d, v[1] + uy * d), (v[0] + bx / lb * k, v[1] + by / lb * k), (v[0] + wx * d, v[1] + wy * d))


def outline(g):
    """Edge.Cuts items (page frame): segments and arcs, every corner but the two tail joints filleted; clockwise in
    the device frame, so a right turn is an outer corner."""
    raw = outline_vertices(g)
    vs = [v[:2] for v in raw]
    items, cur = [], vs[0]
    for i in range(1, len(vs) - 1):
        p, v, q = vs[i - 1], vs[i], vs[i + 1]
        turn = (v[0] - p[0]) * (q[1] - v[1]) - (v[1] - p[1]) * (q[0] - v[0])
        r = raw[i][2] if len(raw[i]) > 2 else g["outer_radius"] if turn < 0 else g["inner_radius"]
        a, m, b = fillet(p, v, q, r)
        if math.hypot(a[0] - cur[0], a[1] - cur[1]) > math.hypot(v[0] - cur[0], v[1] - cur[1]) + 1e-9 or \
                (a[0] - cur[0]) * (v[0] - cur[0]) + (a[1] - cur[1]) * (v[1] - cur[1]) < -1e-9:
            raise ValueError("corner %s: its fillet overlaps the one before" % (v,))
        items.append({"kind": "segment", "start": page(*cur), "end": page(*a)})
        items.append({"kind": "arc", "start": page(*a), "mid": page(*m), "end": page(*b)})
        cur = b
    items.append({"kind": "segment", "start": page(*cur), "end": page(*vs[-1])})
    return items


def polygon(g, step=0.2):
    """The outline as a closed polygon (device frame, clockwise), its fillets sampled every `step` mm of arc and the
    tail's two ends joined by a straight line (the tail footprint draws its tip): for clipping shapes to the flex."""
    raw = outline_vertices(g)
    vs = [v[:2] for v in raw]
    out = [vs[0]]
    for i in range(1, len(vs) - 1):
        p, v, q = vs[i - 1], vs[i], vs[i + 1]
        turn = (v[0] - p[0]) * (q[1] - v[1]) - (v[1] - p[1]) * (q[0] - v[0])
        r = raw[i][2] if len(raw[i]) > 2 else g["outer_radius"] if turn < 0 else g["inner_radius"]
        a, m, b = fillet(p, v, q, r)
        # the fillet's centre: r from both tangent points, on the side of the mid point away from the corner
        ux, uy = m[0] - v[0], m[1] - v[1]
        lu = math.hypot(ux, uy)
        c = (m[0] + ux / lu * r, m[1] + uy / lu * r)
        a0, a1 = math.atan2(a[1] - c[1], a[0] - c[0]), math.atan2(b[1] - c[1], b[0] - c[0])
        sweep = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        n = max(2, int(math.ceil(abs(sweep) * r / step)))
        out += [(c[0] + r * math.cos(a0 + sweep * k / n), c[1] + r * math.sin(a0 + sweep * k / n)) for k in range(n + 1)]
    out.append(vs[-1])
    return out
