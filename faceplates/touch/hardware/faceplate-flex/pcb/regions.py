"""The faceplate flex's stiffeners and the router's keep-out strips along its outline (spec §6; data ../flex.toml
[pcb]). Device frame in, page frame out (layout.page)."""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

import math

from outline import fillet as outline_fillet, outline_vertices

EDGE_BAND = 0.2         # router keep-out strip along the outline (edge_keepouts)


def _page(x, y):
    from layout import page                             # layout imports this module
    return page(x, y)


def _rect(x0, y0, x1, y1):
    from layout import rect
    return rect(x0, y0, x1, y1)


def stiffeners(g, parts):
    """FFX-26, FFX-27: FR-4 behind the foot's and the head's parts; a PI window stiffener in front of the
    microphone, which is on the back, open over its port (FFX-27). The tail's PI stiffener is the footprint's."""
    fx0, fy0, fx1, fy1 = g["foot"]
    _, hy0, hx1, hy1 = g["head"]                        # behind the head's parts, east of its step over H1
    mx, my = parts["MK401"][0], parts["MK401"][1]
    win = (mx - 2.1, mx + 2.1)                           # no FR-4 behind the microphone (on the back) ...
    m = 0.3
    out = []
    for x0, x1 in ((fx0 + m, win[0]), (win[1], fx1 - m)):
        out.append({"layer": "B.Stiffener.FR4", "poly": _rect(x0, fy0 + m, x1, fy1 - m)})
    out.append({"layer": "B.Stiffener.FR4", "poly": _rect(g["head_step_x"] + m, hy0 + m, hx1 - m, hy1 - m)})
    port = (mx, my - 0.68)          # ... PI in front of it, open over the bottom port: the footprint's 0.8 mm NPTH
    pi = (mx - 1.9, my - 2.0, mx + 1.9, my + 1.4)       # at local y -0.68, mirrored on the back
    for x0, x1 in ((pi[0], port[0] - 0.6), (port[0] + 0.6, pi[2])):
        out.append({"layer": "F.Stiffener.PI", "poly": _rect(x0, pi[1], x1, pi[3])})
    return out


def edge_keepouts(g, band=EDGE_BAND):
    """Keep-out strips inside the outline for the router (odw route has no copper-to-outline rule): a strip `band`
    wide along each edge, and a square at each outer corner over its fillet; with the router's 0.15 mm clearance a
    line keeps the fab's 0.30 mm to the outline (pcbway-flex). Page frame."""
    raw = outline_vertices(g)
    vs = [v[:2] for v in raw]
    out = []
    for a, b in zip(vs, vs[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy)
        nx, ny = dy / ln * band, -dx / ln * band          # clockwise outline: the inside is to the right
        out.append([_page(*a), _page(*b), _page(b[0] + nx, b[1] + ny), _page(a[0] + nx, a[1] + ny)])
    for i in range(1, len(vs) - 1):
        p, v, q = vs[i - 1], vs[i], vs[i + 1]
        if (v[0] - p[0]) * (q[1] - v[1]) - (v[1] - p[1]) * (q[0] - v[0]) < 0:
            if len(raw[i]) > 2:                          # a large corner: the strip follows its arc
                out.append(corner_keepout(p, v, q, raw[i][2], band))
                continue
            r = g["outer_radius"] + band
            out.append(_rect(v[0] - r, v[1] - r, v[0] + r, v[1] + r))
    return out


def corner_keepout(p, v, q, r, band, steps=12):
    """The keep-out over an outer corner of radius r: from the corner to the arc `band` inside the fillet (page)."""
    a, _, b = outline_fillet(p, v, q, r)
    ux, uy = p[0] - v[0], p[1] - v[1]
    wx, wy = q[0] - v[0], q[1] - v[1]
    lu, lw = math.hypot(ux, uy), math.hypot(wx, wy)
    bx, by = ux / lu + wx / lw, uy / lu + wy / lw
    lb = math.hypot(bx, by)
    half = math.acos(max(-1.0, min(1.0, (ux * wx + uy * wy) / (lu * lw)))) / 2
    cx, cy = v[0] + bx / lb * r / math.sin(half), v[1] + by / lb * r / math.sin(half)
    t0, t1 = math.atan2(a[1] - cy, a[0] - cx), math.atan2(b[1] - cy, b[0] - cx)
    dt = (t1 - t0 + math.pi) % (2 * math.pi) - math.pi
    arc = [(cx + (r - band) * math.cos(t0 + dt * k / steps), cy + (r - band) * math.sin(t0 + dt * k / steps))
           for k in range(steps + 1)]
    return [_page(*v)] + [_page(*pt) for pt in arc]
