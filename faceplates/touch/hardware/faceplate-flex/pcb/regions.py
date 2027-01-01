"""The faceplate flex's stiffeners and the router's keep-out strips along its outline (spec §6; data ../flex.toml
[pcb]). Device frame in, page frame out (layout.page)."""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

import math

from outline import fillet as outline_fillet, outline_vertices, polygon as outline_polygon

PI_MARGIN = 0.05        # the PI behind the microphone past its courtyard: the courtyard's drawn line is 0.05 wide
EDGE_BAND = 0.2         # router keep-out strip along the outline (edge_keepouts)


def _page(x, y):
    from layout import page                             # layout imports this module
    return page(x, y)


def _rect(x0, y0, x1, y1):
    from layout import rect
    return rect(x0, y0, x1, y1)


def clip(poly, box):
    """The polygon clipped to an axis-aligned box (x0, y0, x1, y1): Sutherland-Hodgman, the box convex."""
    def cut(pts, inside, cross):
        out = []
        for i, q in enumerate(pts):
            p = pts[i - 1]
            if inside(q):
                if not inside(p):
                    out.append(cross(p, q))
                out.append(q)
            elif inside(p):
                out.append(cross(p, q))
        return out

    def at_x(x):
        return lambda p, q: (x, p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0]))

    def at_y(y):
        return lambda p, q: (p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1]), y)

    x0, y0, x1, y1 = box
    pts = list(poly)
    for inside, cross in ((lambda p: p[0] >= x0, at_x(x0)), (lambda p: p[0] <= x1, at_x(x1)),
                          (lambda p: p[1] >= y0, at_y(y0)), (lambda p: p[1] <= y1, at_y(y1))):
        pts = cut(pts, inside, cross) if pts else pts
    clean = []
    for q in pts:
        q = (round(q[0], 6), round(q[1], 6))
        if not clean or q != clean[-1]:
            clean.append(q)
    return clean[:-1] if len(clean) > 1 and clean[0] == clean[-1] else clean


def stiffeners(g, parts):
    """FFX-26, FFX-27, FFX-36: FR-4 0.2 mm on the back of the foot and the head, flush with the outline (clipped to
    it) so that every front part's courtyard lies inside it, open over the microphone's courtyard (the microphone is
    on the back); PI on the front behind the microphone, over its courtyard, open over its port by a keyhole (one
    shape, so the part's courtyard lies inside it; its slit passes between the lands). The tail's PI stiffener is the footprint's."""
    from mic import COURTYARD, PORT
    fx0, fy0, fx1, fy1 = g["foot"]
    _, hy0, hx1, hy1 = g["head"]
    poly = outline_polygon(g)
    mx, my = parts["MK401"][0], parts["MK401"][1]
    cx0, cy0, cx1, cy1 = mx + COURTYARD[0], my + COURTYARD[1], mx + COURTYARD[2], my + COURTYARD[3]
    out = []
    for box in ((fx0, fy0, cx0, fy1), (cx1, fy0, fx1, fy1), (g["head_step_x"], hy0, hx1, hy1)):
        out.append({"layer": "B.Stiffener.FR4", "poly": [_page(*q) for q in clip(poly, box)]})
    g_ = PI_MARGIN
    cx0, cy0, cx1, cy1 = cx0 - g_, cy0 - g_, cx1 + g_, cy1 + g_
    px, py = mx + PORT[0], my + PORT[1]
    h, s = 0.6, 0.1                                     # the port's opening (half) and the keyhole's slit (half)
    # the slit runs west from the opening at the port's height, between the lands (pads 1-4 above it, pad 5 below),
    # so every land keeps the PI under it (the bare flex is probed on them, FFX-35)
    key = [(cx0, cy0), (cx1, cy0), (cx1, cy1), (cx0, cy1), (cx0, py + s), (px - h, py + s), (px - h, py + h),
           (px + h, py + h), (px + h, py - h), (px - h, py - h), (px - h, py - s), (cx0, py - s)]
    out.append({"layer": "F.Stiffener.PI", "poly": [_page(*q) for q in key]})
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
