"""Interface direction check: a part's balls on an interface face the part at the interface's other end.

A placement intent (plan.FACING) names a part, its partner and the interface. The interface's nets are the signal
nets the two parts share directly (power, ground and unconnected nets left out). The part's pads on them have a
centroid; its offset from the part's centre, projected on the direction to the partner's centre, is the facing
distance in mm. Positive faces the partner; zero or negative does not (the routes would cross the part's own ball
field or wrap around it). It catches a mirrored or rotated part, as a back-side BGA flipped the wrong way.
"""

from __future__ import annotations

import math
import re

NOT_SIGNAL = re.compile(r"^(GND|GNDA|AGND|vdd|vcc|vdda|vcca|vccio|vsys|vbat|unconnected-)", re.I)


def _short(net):
    return net.rsplit("/", 1)[-1]


def shared_nets(nl, a, b):
    """{net: [pins of a]} for the signal nets with a pad on both a and b."""
    out = {}
    for net, nodes in nl.nets.items():
        if NOT_SIGNAL.match(_short(net)):
            continue
        refs = {r for r, _ in nodes}
        if a in refs and b in refs:
            out[net] = [p for r, p in nodes if r == a]
    return out


def check(nl, pad_xy, centre, intents):
    """One row per intent (part, partner, what[, must]): {part, partner, what, must, nets, mm, ok}."""
    rows = []
    for a, b, what, *rest in intents:
        nets = shared_nets(nl, a, b)
        pts = [pad_xy(a, p) for pins in nets.values() for p in pins]
        ax, ay = centre(a)
        bx, by = centre(b)
        d = math.hypot(bx - ax, by - ay) or 1.0
        mm = 0.0
        if pts:
            cx = sum(x for x, _ in pts) / len(pts) - ax
            cy = sum(y for _, y in pts) / len(pts) - ay
            mm = (cx * (bx - ax) + cy * (by - ay)) / d
        rows.append({"part": a, "partner": b, "what": what, "must": bool(rest[0]) if rest else True,
                     "nets": len(nets), "mm": round(mm, 3),
                     "ok": bool(nets) and mm > 0})
    return rows


def _centroid(nl, pad_xy, ref, nets):
    pts = [pad_xy(r, p) for n in nets for r, p in nl.nets[n] if r == ref]
    return (sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)) if pts else None


def order(nl, pad_xy, centre, intents):
    """One row per intent (part, partner, what, group A regex, group B regex): the two groups' order across the
    interface, measured on the axis perpendicular to part -> partner, is the same on both parts (the channels do
    not cross). {part, partner, what, part_mm, partner_mm, ok}."""
    rows = []
    for a, b, what, ra, rb in intents:
        shared = shared_nets(nl, a, b)
        ga = [n for n in shared if re.search(ra, _short(n))]
        gb = [n for n in shared if re.search(rb, _short(n))]
        ax, ay = centre(a)
        bx, by = centre(b)
        d = math.hypot(bx - ax, by - ay) or 1.0
        px, py = -(by - ay) / d, (bx - ax) / d          # the perpendicular axis
        sides = []
        for ref in (a, b):
            ca, cb = _centroid(nl, pad_xy, ref, ga), _centroid(nl, pad_xy, ref, gb)
            sides.append(None if ca is None or cb is None else (ca[0] - cb[0]) * px + (ca[1] - cb[1]) * py)
        ok = None not in sides and sides[0] * sides[1] > 0
        rows.append({"part": a, "partner": b, "what": what,
                     "part_mm": None if sides[0] is None else round(sides[0], 3),
                     "partner_mm": None if sides[1] is None else round(sides[1], 3), "ok": ok})
    return rows
