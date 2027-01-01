#!/usr/bin/env python3
"""Route the LPDDR4X nets from the far end of their escape (stage S1) to the LPDDR4X balls (router.py).

    run.py EXTRACT.json OUT.json [--order NAME] [--l4-k K]

EXTRACT.json is extract.py's reading of the placed board. OUT.json is route data (opendap.route/v1) for stage
S2: the new tracks and vias only. Prints one line per net and a summary; exit 1 when a net is left unrouted.
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later

import json
import math
import os
import re
import sys
import time
import tomllib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dram  # noqa: E402
import router as R  # noqa: E402

BODY = (10.0, 15.0)      # LPDDR4X FBGA-200 body (the footprint's name: 10.0 x 15.0 mm)
AREA_MARGIN = 1.0        # BGA_ESCAPE: the body plus 1.0 mm, as the RK3566's (bga-escape config AREA_MARGIN)
REACH = 10.0             # search window around a net's two ends (mm)
# The channel plan (channel_masks): by default a layer plan, between the SoC area's top edge and the LPDDR4X's
# middle B on L6 and A on L4, so channel A can turn down between the packages under channel B; --split Y plans
# the channels by area instead, B above Y and A below it on both layers.
SPLIT_Y = float(sys.argv[sys.argv.index("--split") + 1]) if "--split" in sys.argv else None
LAND_IN_Y = 80.1         # the SoC shield frame's top land, inner edge (shields.toml frame SOC: device y 19.9)
# Space kept for later stages: the route profile's keep-outs for stage S2-ddr (the SD bus's place under the shield
# frame's land), read from the profile so the router and odw route keep the same space.
PROFILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "hardware", "main-board",
                       "route", "profile.toml")


def reserved(path=PROFILE, stage="S2-ddr"):
    with open(path, "rb") as fh:
        p = tomllib.load(fh)
    st = next(s for s in p["stage"] if s["name"] == stage)
    return [(tuple(k["rect_mm"]), k.get("reason", "")) for k in st.get("keepout", [])
            if "In3.Cu" in k["layers"] and "rect_mm" in k]


RESERVED = reserved()
ITERATIONS = 40
HUG = 3.0            # the extra cost per step of a pair's second half away from the first
H_WEIGHT = 1.6       # weighted A*: a path within 1.6 x the cheapest, found far faster
# Negotiation (PathFinder): a cell another route holds costs pf x its use, pf growing each iteration up to PF_MAX
# so the search stays within its budget; a cell left in conflict gains HIST_STEP for good, the term that moves a
# route once pf has stopped growing.
PF0, PF_GROWTH, PF_MAX = 0.5, 1.5, 8.0
HIST_STEP = 1.0
VERBOSE = "--verbose" in sys.argv   # one line per search: the states it expanded and its time
RETRY_EXPAND = 4000000  # a search that ran out is retried with a larger budget before the net keeps its last route


def escape_rects(d):
    soc = [a["rect"] for a in d["areas"] if a["name"] == "BGA_ESCAPE"]
    x, y = d["dram_at"]
    dram = [x - BODY[0] / 2 - AREA_MARGIN, y - BODY[1] / 2 - AREA_MARGIN,
            x + BODY[0] / 2 + AREA_MARGIN, y + BODY[1] / 2 + AREA_MARGIN]
    # the escape floor only inside the two ball fields (pcb/build.py rule_areas): between them, the
    # corridor and the strip under the SoC frame's land keep PCB-I-05's widths, so no net necks down there
    return soc + [dram]


def allowed(d):
    out = []
    for a in d["areas"]:
        if a["name"] == "ZONE_CORE":
            for n in a["layers"]:
                out.append((R.LAYER_NAMES.index(n), a["rect"]))
    return out


def kind_of(net):
    return "pair" if re.search(r"_(DQS\d|CLK)[PN]_", net) else "se"


def second_half(net):
    return bool(re.search(r"_(DQS\d|CLK)N_", net))


def partner_of(net):
    m = re.search(r"_(DQS\d|CLK)([PN])_", net)
    if not m:
        return None
    return net[:m.start(2)] + ("N" if m.group(2) == "P" else "P") + net[m.end(2):]


def top_channel(nets):
    """The channel whose LPDDR4X balls lie higher (smaller KiCad y): B with U2101 as placed in the study's
    first plan, A with it turned by 180 degrees."""
    ys = {ch: [e["dram"][0][1] for n, e in nets.items() if channel_of(n) == ch and e["dram"]] for ch in "AB"}
    return min("AB", key=lambda ch: sum(ys[ch]) / max(len(ys[ch]), 1))


def channel_masks(b, esc, W, top="B"):
    """The channel plan as no-go masks. With --split, outside the RK3566's escape area the top channel (whose
    LPDDR4X half is the top one) keeps above SPLIT_Y and the other below it, each in its own half of the
    LPDDR4X's area. Without it, the layer plan, for B on top only: the two channels cross between the packages,
    B on L6 and A on L4."""
    soc, dram = esc[0], esc[1]          # escape_rects: the SoC's, the LPDDR4X's, then the strip
    X, Y = b.X, b.Y
    in_soc = (X >= soc[0]) & (X <= soc[2]) & (Y >= soc[1]) & (Y <= soc[3])
    body_x0 = d_body_x0(dram)
    in_body = (X >= body_x0) & (X <= dram[2]) & (Y >= dram[1]) & (Y <= dram[3])
    mid = (dram[1] + dram[3]) / 2
    other = "A" if top == "B" else "B"
    if SPLIT_Y is not None:
        low = ~in_soc & ((Y < SPLIT_Y + 0.5) | (in_body & (Y < mid)))
        high = ~in_soc & (Y > SPLIT_Y) & ~(in_body & (Y < mid))
        return {other: low, top: high}
    if top != "B":
        raise ValueError("the layer plan is drawn for channel B's half on top; use --split")
    # the layer plan: between the SoC area's top edge and the LPDDR4X's middle, outside the escape areas, channel
    # B keeps to L6 and channel A to L4; above that band only B, below it only A; in the LPDDR4X's body each
    # channel keeps to its half on both layers
    top = soc[1]
    other_half_a = in_body & (Y < mid)
    other_half_b = in_body & (Y >= mid)
    a6 = ~in_soc & ((Y < mid + 0.5) | other_half_a)
    a4 = ~in_soc & ((Y < top) | other_half_a)
    b6 = ~in_soc & (((Y > mid) & ~in_body) | other_half_b)
    b4 = ~in_soc & (((Y > top) & ~in_body) | other_half_b)
    return {"A": [a6, a4], "B": [b6, b4]}


def unrouted_nets(prepared, routes):
    """The nets with no route now: never found, or ejected by a search that ran out."""
    return [j["net"] for j in prepared if j["net"] not in routes]


def illegal(prepared, routes, clash):
    """A net is legal only when it is routed and breaks no other route; the run fails on any other."""
    return sorted(set(unrouted_nets(prepared, routes)) | set(clash))


def _rect_mask(b, rects):
    m = np.zeros((b.ny, b.nx), bool)
    for r in rects:
        m |= (b.X >= r[0]) & (b.X <= r[2]) & (b.Y >= r[1]) & (b.Y <= r[3])
    return m


def d_body_x0(dram):
    return dram[2] - BODY[0] - 2 * AREA_MARGIN


def channel_of(net):
    m = re.search(r"_([AB])(_N)?$", net)
    return m.group(1) if m else None


def far_end(board, net, soc_pad):
    """(layer, x, y) of the net's escape copper farthest from its SoC ball, or the ball itself."""
    best, far = (0, soc_pad[0], soc_pad[1]), 0.0
    for o in board.by_net.get(net, []):
        g = o.geom
        if o.kind == "seg":
            pts = [(g[0], g[1]), (g[2], g[3])]
        elif o.kind == "circle" and 0 < o.hole_r < 0.09:      # a microvia of the escape
            pts = [(g[0], g[1])]
        else:
            continue
        for x, y in pts:
            dd = math.hypot(x - soc_pad[0], y - soc_pad[1])
            if dd > far + 1e-9:
                far, best = dd, (o.layer, x, y)
    return best


def build_board(d):
    """The grid with every fixed obstacle of the extract and the LPDDR4X's own supply vias (dram.py)."""
    b = R.Board(d["window"], escape_rects(d), allowed(d))
    for o in d["obstacles"]:
        hole = 0.0
        if o["what"] == "via":
            hole = 0.1 if o["geom"][2] >= 0.2 else R.VIA_HOLE_R
        b.add(R.Obstacle(o["layer"], o["kind"], o["geom"], o["net"], hole))
    pw_tracks, pw_vias = dram.plan(d["dram_balls"])
    for t in pw_tracks:
        (x1, y1), (x2, y2) = t["points"]
        b.add(R.Obstacle(0, "seg", [x1, y1, x2, y2, t["width_mm"] / 2], t["net"]))
    for v in pw_vias:
        x, y = v["at"]
        if v["via"] == "through":
            for li in (0, 1):
                b.add(R.Obstacle(li, "circle", [x, y, 0.23], v["net"], 0.1))
        else:
            b.add(R.Obstacle(0, "circle", [x, y, R.VIA_R], v["net"], R.VIA_HOLE_R))
    return b, pw_tracks, pw_vias


def main(argv):
    src, out = argv[0], argv[1]
    order = argv[argv.index("--order") + 1] if "--order" in argv else "near"
    if "--l4-k" in argv:                       # L4 spacing as a multiple of its SE width (default 3, PCB-S-24)
        k = float(argv[argv.index("--l4-k") + 1])
        R.RULES[(1, "O", "se")] = (R.RULES[(1, "O", "se")][0], k * R.RULES[(1, "O", "se")][0])
        R.RULES[(1, "O", "pair")] = (R.RULES[(1, "O", "pair")][0], k * R.RULES[(1, "O", "se")][0])
    with open(src) as fh:
        d = json.load(fh)
    b, pw_tracks, pw_vias = build_board(d)
    nets = {n: e for n, e in d["ends"].items() if e["soc"] and e["dram"]}
    jobs = []
    for n, e in nets.items():
        s = e["soc"][0]
        li, x, y = far_end(b, n, s)
        g = e["dram"][0]
        jobs.append((n, (li, x, y), g))
    if order == "near":
        jobs.sort(key=lambda j: math.hypot(j[1][1] - j[2][0], j[1][2] - j[2][1]))
    elif order == "far":
        jobs.sort(key=lambda j: -math.hypot(j[1][1] - j[2][0], j[1][2] - j[2][1]))
    W = d["window"]
    top = top_channel(nets)
    forbids = channel_masks(b, escape_rects(d), W, top)
    kept = b.forbid_mask([r for r, why in RESERVED]) | _rect_mask(b, [r for r, why in RESERVED])
    forbids = {k: ([m | kept for m in v] if isinstance(v, list) else v | kept) for k, v in forbids.items()}
    data = {"schema": "opendap.route/v1", "stage": "S2-ddr", "tracks": list(pw_tracks), "vias": list(pw_vias)}
    order_ = []
    for j in jobs:                       # a pair's N half right after its P half
        if second_half(j[0]):
            continue
        order_.append(j)
        q = partner_of(j[0])
        if q:
            order_ += [k for k in jobs if k[0] == q]
    jobs = order_
    t0 = time.time()
    prepared = []
    for n, (li, x, y), g in jobs:
        k = kind_of(n)
        si, sj = b.cell(x, y)
        gi, gj = b.cell(g[0], g[1])
        rg = max(int(round((g[2] - 0.02) / R.S)), 0)
        goals = {(0, gi + a, gj + c) for a in range(-rg, rg + 1) for c in range(-rg, rg + 1) if a * a + c * c <= rg * rg}
        starts = [(li, si + a, sj + c) for a in (-1, 0, 1) for c in (-1, 0, 1)]
        m = int(REACH / R.S)
        win = (max(min(si, gi) - m, 0), max(min(sj, gj) - m, 0), min(max(si, gi) + m, b.nx), min(max(sj, gj) + m, b.ny))
        if channel_of(n) == top:         # over the packages: L4 may climb to the core zone's top (cuts.py)
            win = (win[0], 0, win[2], win[3])
        prepared.append(dict(net=n, kind=k, partner=partner_of(n), forbid=forbids.get(channel_of(n)), starts=starts,
                             goals=goals, g=g, gcell=(gi, gj), win=win))
    res = negotiate(b, prepared, out=out)
    routes, clash = res["routes"], res["clash"]
    for job in prepared:
        n = job["net"]
        short = n.split("/")[-1]
        if n not in routes:
            print("%-22s FAILED" % short)
            continue
        r = routes[n]
        data["tracks"] += r["tracks"]
        data["vias"] += r["vias"]
        length = sum(math.hypot(p[0] - q[0], p[1] - q[1]) for t in r["tracks"] for p, q in zip(t["points"], t["points"][1:]))
        print("%-22s %6.2f mm %d vias%s" % (short, length, len(r["vias"]), "  CONFLICT" if n in clash else ""))
    failed = illegal(prepared, routes, clash)
    with open(out, "w") as fh:
        json.dump(data, fh, indent=1)
    print("legal %d of %d nets, %d tracks, %d vias, %.0f s" % (len(jobs) - len(failed), len(jobs), len(data["tracks"]),
                                                               len(data["vias"]), time.time() - t0))
    return 1 if failed else 0


def negotiate(b, prepared, iterations=ITERATIONS, out=None, log=print):
    """Route every prepared net, then reroute the nets in conflict with the others (negotiated congestion)
    until none is: {"routes", "clash" (net: conflict cells), "kept", "failed", "iterations"}. With `out`, each
    iteration's copper and conflict cells go to OUT.it.json and OUT.clash.json."""
    t0 = time.time()
    hist = [np.zeros((b.ny, b.nx), np.float32) for _ in (0, 1)]
    histv = np.zeros((b.ny, b.nx), np.float32)
    routes, clash = {}, {}
    failed, kept = [], []
    it = -1
    for it in range(iterations):
        pf = min(PF0 * PF_GROWTH ** it, PF_MAX)
        failed, kept = [], []
        for job in prepared:
            n = job["net"]
            if it and n in routes and n not in clash:
                continue                         # only the nets in conflict are routed again
            r = _route(b, job, routes, pf, hist, histv)
            if r is None:
                old = routes.get(n)
                (kept if old else failed).append(n)
                continue
        clash, bad_xy = {}, {}
        for job in prepared:
            n = job["net"]
            if n not in routes:
                continue
            bad, badv = _conflicts(b, job, routes)
            bad_xy[n] = [[li, round(b.x0 + i * R.S, 3), round(b.y0 + j * R.S, 3)] for li, i, j in bad]
            for li, i, j in bad:
                hist[li][j, i] += HIST_STEP
            for i, j in badv:
                histv[j, i] += HIST_STEP
            if bad or badv:
                clash[n] = len(bad) + len(badv)
        if out:
            snap = {"tracks": [t for r in routes.values() for t in r["tracks"]],
                    "vias": [v for r in routes.values() for v in r["vias"]]}
            with open(out + ".it.json", "w") as fh:
                json.dump(snap, fh)
            with open(out + ".clash.json", "w") as fh:
                json.dump(bad_xy, fh)
        unrouted = unrouted_nets(prepared, routes)
        log("iteration %d: %d routed, %d unrouted, %d failed, %d kept, %d in conflict (%d cells), %.0f s" % (
            it, len(routes), len(unrouted), len(failed), len(kept), len(clash), sum(clash.values()),
            time.time() - t0))
        if not clash and not unrouted:
            break
    return {"routes": routes, "clash": clash, "kept": kept, "failed": failed, "iterations": it + 1}


def _lift(b, objs, sign):
    for o in objs:
        b.stamp(o, sign, soft=True)


def _route(b, job, routes, pf, hist, histv):
    """Rip up and reroute one net against the others' negotiated copper; the new route (in `routes`), or None
    when the search runs out (the old route, if any, stays)."""
    n = job["net"]
    old = routes.pop(n, None)
    if old:
        _lift(b, old["objs"], -1)
    partner = routes.get(job["partner"])
    free, vias = b.free(job["kind"], n, job["partner"], job["forbid"])
    occ, vocc = b.occupancy(job["kind"], partner["objs"] if partner else ())
    goals = set(job["goals"])
    gi, gj = job["gcell"]
    if vias[gj, gi]:
        goals.add((1, gi, gj))           # a microvia in the ball's land (L6-L4, filled and capped)

    def h(i, j):
        dx, dy = abs(i - gi), abs(j - gj)
        return H_WEIGHT * ((dx + dy) + (1.4142 - 2) * min(dx, dy))
    cost = [pf * occ[li] + hist[li] for li in (0, 1)]
    if partner and second_half(n):                       # the N half follows the P half
        hug = b.hug(partner["objs"], HUG)
        cost = [cost[li] + hug[li] for li in (0, 1)]
    vcost = pf * vocc + histv
    t = time.time()
    path = R.astar(free, vias, job["starts"], goals, h, job["win"], cost=cost, via_cost=vcost)
    tries = [R.STATS["expanded"]]
    if path is None:
        path = R.astar(free, vias, job["starts"], goals, h, job["win"], max_expand=RETRY_EXPAND, cost=cost,
                       via_cost=vcost)
        tries.append(R.STATS["expanded"])
    if VERBOSE:
        print("  %-16s %s expanded, %.1f s%s" % (n.split("/")[-1], "+".join(str(k) for k in tries), time.time() - t,
                                               "" if path else " (ran out)"), flush=True)
    if path is None:
        if old:
            _lift(b, old["objs"], 1)
            routes[n] = old
        return None
    tracks, vs = R.to_copper(b, n, job["kind"], path)
    if path[-1][0] == 1:
        vs.append({"net": n, "via": "l6-l4", "at": [round(job["g"][0], 4), round(job["g"][1], 4)]})
    objs = R.obstacles_of(tracks, vs, n, job["kind"], b)
    _lift(b, objs, 1)
    routes[n] = {"path": path, "tracks": tracks, "vias": vs, "objs": objs}
    return routes[n]


def _conflicts(b, job, routes):
    """The cells of a net's route (tracks and vias) that the other routes' copper breaks."""
    r = routes[job["net"]]
    _lift(b, r["objs"], -1)
    try:
        partner = routes.get(job["partner"])
        occ, vocc = b.occupancy(job["kind"], partner["objs"] if partner else ())
        return R.path_conflicts(r["path"], occ, vocc, goal_via=r["path"][-1][0] == 1)
    finally:
        _lift(b, r["objs"], 1)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
