"""The copper a route stage must not touch, as keep-outs: a stopgap until odw route carries it itself.

odw route hands the router the earlier stages' copper as protected wiring. Wiring of a net outside the stage goes in
without a net, and Freerouting 2.6.0 files net-less wiring under the plane's net (GND): the stage's ground then
connects to those lines as if they were its own. So pcb/build.py gives each stage only the wiring of its own nets and
of the plane's, and turns the rest into [[keepout]] areas, one per line segment and per via, of the copper's own
outline; the router keeps its clearance from them. Page frame (KiCad mm), as the route data. Python 3.9 or later,
standard library only.
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

import fnmatch
import json
import math


def net_class(net, patterns):
    """The KiCad net class of a net, from the project's netclass_patterns ([{netclass, pattern}]); None: Default."""
    for p in patterns:
        if fnmatch.fnmatchcase(net, p["pattern"]):
            return p["netclass"]
    return None


def in_stage(st, net, cls):
    """odw route's rule: a stage's names list, or its nets patterns (`class:<name>` matches the class) less its
    exclude patterns."""
    def match(pats):
        return any((p[6:] == cls) if p.startswith("class:") else fnmatch.fnmatchcase(net, p) for p in pats)
    if "names" in st:
        return net in st["names"]
    return match(st.get("nets", [])) and not match(st.get("exclude", []))


def segment_poly(a, b, w):
    """The outline of a straight line of width w from a to b, square ends grown by w/2 (covers the round ends)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1.0
    ux, uy = dx / n * w / 2, dy / n * w / 2
    return [(a[0] - ux - uy, a[1] - uy + ux), (b[0] + ux - uy, b[1] + uy + ux),
            (b[0] + ux + uy, b[1] + uy - ux), (a[0] - ux + uy, a[1] - uy - ux)]


def octagon(c, d):
    """An octagon around a circle of diameter d."""
    r = d / 2 / math.cos(math.pi / 8)
    return [(c[0] + r * math.cos(math.pi / 8 * (2 * k + 1)), c[1] + r * math.sin(math.pi / 8 * (2 * k + 1)))
            for k in range(8)]


def split(wiring, st, patterns, plane_nets, via_pad, grow=None):
    """(the stage's wiring, its keep-outs): the wiring of the stage's nets and the plane's, and a keep-out per segment
    or via of every other net, {"layers", "kind", "polygon_mm"}. via_pad: {via name: pad diameter}; grow: {net: mm}
    added to a net's keep-outs' width, for a net that needs more than the router's one clearance."""
    grow = grow or {}
    def mine(net):
        return net in plane_nets or in_stage(st, net, net_class(net, patterns))
    keep = {"tracks": [t for t in wiring["tracks"] if mine(t["net"])],
            "vias": [v for v in wiring["vias"] if mine(v["net"])]}
    outs = []
    for t in wiring["tracks"]:
        if not mine(t["net"]):
            for a, b in zip(t["points"], t["points"][1:]):
                outs.append({"layers": [t["layer"]], "kind": "keepout",
                             "polygon_mm": segment_poly(a, b, t["width_mm"] + grow.get(t["net"], 0.0))})
    for v in wiring["vias"]:
        if not mine(v["net"]):
            outs.append({"layers": ["F.Cu", "B.Cu"], "kind": "keepout",
                         "polygon_mm": octagon(v["at"], via_pad[v["via"]] + grow.get(v["net"], 0.0))})
    return keep, outs


def keepouts_toml(outs):
    """The keep-outs as [[keepout]] tables of the route profile."""
    return "".join("\n[[keepout]]\nlayers = %s\nkind = \"%s\"\npolygon_mm = [%s]\n" % (
        json.dumps(k["layers"]), k["kind"], ", ".join("[%.4f, %.4f]" % tuple(q) for q in k["polygon_mm"]))
        for k in outs)
