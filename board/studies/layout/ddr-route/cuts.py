#!/usr/bin/env python3
"""Cut capacity of the LPDDR4X route: the tracks each cut must carry against the tracks its rules let through.

    cuts.py EXTRACT.json [--json OUT.json]

EXTRACT.json is extract.py's reading of the placed board. A cut is a polyline every net of a group must cross
(the channel plan of run.py). Along it, the copper of everything else (pads, tracks, vias, the LPDDR4X's own
ground and supply vias from dram.py) leaves free intervals per layer; an interval of length D between two
copper edges carries floor((D - c) / (w + c)) tracks at the region's single-ended width w and spacing c
(router.RULES: the escape floor inside BGA_ESCAPE, PCB-I-05 and PCB-S-24 outside). A pair is counted as two
single-ended tracks: optimistic for DQS and CK, which keep 3 x W on L6. Cuts are drawn across every exit of a
region a channel must cross, pockets included (the strip between the RK3566's area and its frame's land). Prints
the table; a cut past TIGHT of its capacity is reported TIGHT; exit 1 when a cut is over its capacity.
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later

import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dram  # noqa: E402
import router as R  # noqa: E402
import run  # noqa: E402

STEP = 0.005


def cuts(d):
    """name -> (channel, polyline) in KiCad mm, from the placed parts (U2101's ball grid, the areas)."""
    xs = sorted({round(b[0], 3) for b in d["dram_balls"]})
    ys = sorted({round(b[1], 3) for b in d["dram_balls"]})
    mid = (ys[0] + ys[-1]) / 2
    esc = run.escape_rects(d)
    soc, dram_area = esc[0], esc[1]
    xc = (soc[2] + run.d_body_x0(dram_area)) / 2     # the corridor's middle
    out = {
        # through the centres of the outer column and the outer row: a track enters the field between two balls
        "LPDDR4X top half (channel B, into the ball field)": ("B", [(xs[0], mid), (xs[0], ys[0]), (xs[-1], ys[0])]),
        "LPDDR4X bottom half (channel A, into the ball field)": ("A", [(xs[0], mid), (xs[0], ys[-1]), (xs[-1], ys[-1])]),
    }
    if run.SPLIT_Y is None:
        out.update(layer_plan_cuts(soc, dram_area, xc, a_ends(d)))
        return out
    out.update({
        # just outside the RK3566's area, over its top edge, where channel B leaves the escape floor
        "RK3566 top edge (channel B leaves the escape area)": ("B", [(soc[0], soc[1] - 0.05), (soc[2], soc[1] - 0.05)]),
        "corridor (channel A, between the packages)": ("A", [(xc, run.SPLIT_Y + 0.5), (xc, 100.0)]),
        "top band (channel B, over the packages)": ("B", [(xc, 70.0), (xc, run.SPLIT_Y)]),
    })
    # channel A leaves by the RK3566's right edge below the split, where its tracks widen to PCB-I-05
    out["RK3566 right edge below the split (channel A leaves the escape area)"] = (
        "A", [(soc[2] + 0.05, run.SPLIT_Y + 0.5), (soc[2] + 0.05, soc[3])])
    if run.SPLIT_Y + 0.5 < mid_dram(dram_area):
        # channel A leaving above the LPDDR4X's middle turns down between the packages to reach the bottom half
        out["corridor descent (channel A, across the corridor at the LPDDR4X's middle)"] = (
            "A", [(soc[2], mid_dram(dram_area)), (run.d_body_x0(dram_area), mid_dram(dram_area))])
    if run.SPLIT_Y > soc[1] + 0.5:
        out["RK3566 right edge above the split (channel B, with the top edge)"] = (
            "B", [(soc[0], soc[1] - 0.05), (soc[2] + 0.05, soc[1] - 0.05), (soc[2] + 0.05, run.SPLIT_Y)])
    if run.SPLIT_Y <= soc[1] + 0.5:
        # channel B may leave only by the SoC's top edge, into the pocket between the RK3566's area and its frame's
        # top land: its only exits are across the land (L4 only: the land is L6 copper) and out of its end
        out["strip exits (channel B, frame land and strip end)"] = ("B", [(soc[0], run.LAND_IN_Y - 0.2),
                                                                          (soc[2], run.LAND_IN_Y - 0.2),
                                                                          (soc[2], soc[1] - 0.01)])
    return out


def a_ends(d):
    """The SoC-side ends of channel A's nets (x, y)."""
    return [tuple(e["soc"][0][:2]) for n, e in d["ends"].items() if e["soc"] and e["dram"] and run.channel_of(n) == "A"]


def layer_plan_cuts(soc, area, xc, ends_a):
    """The cuts of run.py's layer plan, each a polyline per layer (0 L6, 1 L4): between the SoC area's top edge
    and the LPDDR4X's middle, B on L6 and A on L4."""
    top, md, xe = soc[1], mid_dram(area), soc[2] + 0.05
    above = [p for p in ends_a if p[1] < md]
    x0 = min(p[0] for p in above) - 0.2 if above else soc[2]
    return {
        # every A net whose SoC end is above the LPDDR4X's middle crosses it to reach the bottom half: inside the
        # SoC's ball field on either layer, between the packages on L4 only
        "A descent (across the LPDDR4X's middle, from A's first SoC end to the field)": (
            "A", {0: [(x0, md), (soc[2], md)], 1: [(x0, md), (run.d_body_x0(area), md)]}, len(above)),
        "RK3566 exits of channel B (top edge; right edge above the LPDDR4X's middle on L6)": (
            "B", {0: [(soc[0], top - 0.05), (xe, top - 0.05), (xe, md)], 1: [(soc[0], top - 0.05), (xe, top - 0.05)]}),
        "RK3566 exits of channel A (right edge; on L6 below the LPDDR4X's middle)": (
            "A", {0: [(xe, md + 0.5), (xe, soc[3])], 1: [(xe, top), (xe, soc[3])]}),
        "top band (channel B, over the packages)": ("B", {0: [(xc, 70.0), (xc, md)], 1: [(xc, 70.0), (xc, top)]}),
        "corridor (channel A, between the packages)": ("A", {0: [(xc, md + 0.5), (xc, 100.0)],
                                                            1: [(xc, top), (xc, 100.0)]}),
    }


TIGHT = 0.5    # a cut whose need passes this share of its capacity is reported TIGHT: the negotiated router
               # converges slowly there (S2 run 13: the strip exits at 33 of 55)


def status(need, have):
    """OVER when the cut cannot carry its nets, TIGHT past TIGHT of its capacity, else ok."""
    if have < need:
        return "OVER"
    return "TIGHT" if need > TIGHT * have else "ok"


def mid_dram(area):
    return (area[1] + area[3]) / 2


def blocked(obstacles, layer, x, y):
    for o in obstacles:
        if o["layer"] != layer:
            continue
        g = o["geom"]
        if o["kind"] == "circle":
            if math.hypot(x - g[0], y - g[1]) < g[2]:
                return True
        elif o["kind"] == "seg":
            dx, dy = g[2] - g[0], g[3] - g[1]
            L2 = dx * dx + dy * dy
            t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((x - g[0]) * dx + (y - g[1]) * dy) / L2))
            if math.hypot(x - g[0] - t * dx, y - g[1] - t * dy) < g[4]:
                return True
    return False


def capacity(obstacles, esc, layer, poly):
    """Tracks the cut carries on one layer: free intervals, each split where the region changes."""
    total, intervals = 0, []
    for (xa, ya), (xb, yb) in zip(poly, poly[1:]):
        L = math.hypot(xb - xa, yb - ya)
        near = [o for o in obstacles if o["layer"] == layer and _near(o, xa, ya, xb, yb)]
        n = int(L / STEP)
        run_start, run_rg = None, None
        for k in range(n + 1):
            t = k / n
            x, y = xa + t * (xb - xa), ya + t * (yb - ya)
            rg = "E" if any(r[0] <= x <= r[2] and r[1] <= y <= r[3] for r in esc) else "O"
            free = not blocked(near, layer, x, y)
            if free and run_start is None:
                run_start, run_rg = k, rg
            if run_start is not None and (not free or rg != run_rg or k == n):
                D = (k - run_start) * L / n
                w, c = R.RULES[(layer, run_rg, "se")]
                cap = max(0, math.floor((D - c) / (w + c) + 1e-9))
                total += cap
                intervals.append((round(D, 3), run_rg, cap))
                run_start = k if free else None
                run_rg = rg
    return total, intervals


def _near(o, xa, ya, xb, yb):
    g = o["geom"]
    if o["kind"] == "circle":
        bx = (g[0] - g[2], g[1] - g[2], g[0] + g[2], g[1] + g[2])
    elif o["kind"] == "seg":
        bx = (min(g[0], g[2]) - g[4], min(g[1], g[3]) - g[4], max(g[0], g[2]) + g[4], max(g[1], g[3]) + g[4])
    else:
        return False
    return not (bx[2] < min(xa, xb) - 0.5 or bx[0] > max(xa, xb) + 0.5 or bx[3] < min(ya, yb) - 0.5
                or bx[1] > max(ya, yb) + 0.5)


def main(argv):
    out = argv[argv.index("--json") + 1] if "--json" in argv else None
    with open(argv[0]) as fh:
        d = json.load(fh)
    obs = [o for o in d["obstacles"] if o["kind"] in ("circle", "seg")]
    tracks, vias = dram.plan(d["dram_balls"])
    for t in tracks:
        (x1, y1), (x2, y2) = t["points"]
        obs.append({"layer": 0, "kind": "seg", "geom": [x1, y1, x2, y2, t["width_mm"] / 2], "net": t["net"]})
    for v in vias:
        x, y = v["at"]
        if v["via"] == "through":       # its land on L6, and its hole's distance to inner copper on L4
            obs.append({"layer": 0, "kind": "circle", "geom": [x, y, 0.23], "net": v["net"]})
            obs.append({"layer": 1, "kind": "circle", "geom": [x, y, 0.1 + R.HOLE_CU_IN], "net": v["net"]})
    esc = run.escape_rects(d)
    nets = [n for n, e in d["ends"].items() if e["soc"] and e["dram"]]
    rows, bad = [], 0
    table = cuts(d)
    below_mid = None
    if any(n.startswith("corridor descent") for n in table):
        soc, area = esc[0], esc[1]
        edge = [(soc[2] + 0.05, mid_dram(area) + 0.5), (soc[2] + 0.05, soc[3])]
        below_mid = sum(capacity(obs, esc, li, edge)[0] for li in (0, 1))
    for name, entry in table.items():
        ch, poly = entry[0], entry[1]
        need = entry[2] if len(entry) > 2 else sum(1 for n in nets if run.channel_of(n) == ch)
        if name.startswith("corridor descent"):
            # only the channel-A nets the right edge below the LPDDR4X's middle cannot take turn down here
            need = max(0, need - below_mid)
        polys = poly if isinstance(poly, dict) else {0: poly, 1: poly}
        caps = {L: capacity(obs, esc, li, polys[li]) if li in polys else (0, []) for li, L in ((0, "L6"), (1, "L4"))}
        have = sum(c[0] for c in caps.values())
        rows.append({"cut": name, "channel": ch, "need": need, "L6": caps["L6"][0], "L4": caps["L4"][0],
                     "capacity": have, "intervals": {L: c[1] for L, c in caps.items()}})
        verdict = status(need, have)
        rows[-1]["verdict"] = verdict
        bad += verdict == "OVER"
        print("%-52s need %2d   L6 %2d  L4 %2d  total %2d  %s" % (name, need, caps["L6"][0], caps["L4"][0], have,
                                                                verdict))
    if out:
        with open(out, "w") as fh:
            json.dump(rows, fh, indent=1)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))


# ------------------------------------------------------------------ the later stages' demand across a cut
IMPEDANCE = re.compile(r"_\d+(SE|D)$")       # the board's impedance classes end in their ohms: DDR_50SE, USB2_90D


def net_classes(project):
    """net name pattern -> class, from the KiCad project's netclass patterns."""
    with open(project) as fh:
        p = json.load(fh)
    return [(x["pattern"], x["netclass"]) for x in p["net_settings"].get("netclass_patterns", [])]


def classes_of(net, patterns):
    import fnmatch
    return {c for pat, c in patterns if fnmatch.fnmatchcase(net, pat)}


def _plane_net(name, pads):
    short = name.split("/")[-1]
    return short == "GND" or (re.match(r"(vcc|vdd|VSYS|VBAT)", short) is not None and len(pads) > 6)


def _points(v):
    out = [(x, y) for ref, x, y, side in v["pads"] if not (ref == "U1301" and v["escape_end"])]
    if v["escape_end"]:
        out.append(tuple(v["escape_end"]))
    return list(dict.fromkeys(out))


def _mst(p):
    """Edges of the points' minimum spanning tree (Prim): the shortest topology a router would start from."""
    if len(p) < 2:
        return []
    best = {i: (math.dist(p[0], p[i]), 0) for i in range(1, len(p))}
    edges = []
    while best:
        i = min(best, key=lambda k: best[k][0])
        edges.append((p[best[i][1]], p[i]))
        del best[i]
        for k in best:
            dd = math.dist(p[i], p[k])
            if dd < best[k][0]:
                best[k] = (dd, i)
    return edges


def _crosses(a, b, c, e):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return o(a, b, c) * o(a, b, e) < 0 and o(c, e, a) * o(c, e, b) < 0


def later_demand(netpads, patterns, seg):
    """The nets outside the LPDDR4X route (planes left out) whose spanning tree crosses the segment, split into
    impedance-class nets (L4 and L6 only in the core zone, PCB-S-14) and the others (L1 allowed, PCB-S-22)."""
    imp, other = [], []
    for n, v in netpads.items():
        if "DDR_" in n or _plane_net(n, v["pads"]):
            continue
        if any(_crosses(a, b, seg[0], seg[1]) for a, b in _mst(_points(v))):
            (imp if any(IMPEDANCE.search(c) for c in classes_of(n, patterns)) else other).append(n.split("/")[-1])
    return sorted(imp), sorted(other)
