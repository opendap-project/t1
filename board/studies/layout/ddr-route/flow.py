#!/usr/bin/env python3
"""Routing capacity of the LPDDR4X channels: the largest factor by which both channels' nets could cross the
board at once (a concurrent two-commodity flow), for the placement as extracted and for placement variants.

    flow.py EXTRACT.json [--rot 0|180] [--dx MM] [--plan | --planar] [--q MM] [--json OUT.json]

The board is read as run.py reads it (build_board). On a grid of step q, each node carries a capacity in tracks:
the share of its cells free for a track centre, times q over the track pitch of its region and layer (width plus
spacing: the escape floor inside BGA_ESCAPE, PCB-I-05 and PCB-S-24 outside; a pair counts as two single-ended
tracks), the free cells kept c/2 from every obstacle so a gap of D carries (D - c) / pitch tracks. Each channel
is one commodity from its nets' escape ends (stage S1) to their LPDDR4X balls, both layers and the microvias
between them. The linear program finds the largest lambda with lambda x (nets) of each channel routed at once;
lambda - 1 is the flow margin. Fluid flow is optimistic: it ignores that tracks are whole, and two channels may
cross on one layer at no cost, so --plan keeps run.py's layer plan (channel_masks) where the channels must cross,
and --planar a planar plan (split_plan) where they need not.

Variants move U2101 as a placement change would: --rot 180 turns it about its centre (same balls, same
schematic), --dx moves it and everything right of the corridor toward +x (KiCad mm).
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later

import copy
import json
import os
import sys
import time

import numpy as np
from scipy import sparse
from scipy.optimize import linprog

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import router as R  # noqa: E402
import run  # noqa: E402

DRAM = "pad U2101"
# Extra stripline routing layers (an 8-layer candidate): (the layer whose obstacle map it copies, (width, spacing)
# outside the escape area). Empty: the 6-layer board, L6 and L4.
EXTRA = []
CORRIDOR_X = 110.0        # KiCad x: everything whose extent starts right of it moves with U2101 (--dx)
MARGIN = 3.0              # the flow region: the two ball fields plus this margin (mm)
# ... and up to the window's top, where a channel may pass over the packages (the core zone reaches KiCad y 54)
VERBOSE = "--verbose" in sys.argv
FORCED = 10.0             # an escape end or a ball takes its net whatever its own copper leaves


def _rot_pts(g, kind, c):
    cx, cy = c
    if kind == "circle":
        return [2 * cx - g[0], 2 * cy - g[1], g[2]]
    if kind == "rect":
        return [2 * cx - g[2], 2 * cy - g[3], 2 * cx - g[0], 2 * cy - g[1]]
    return [2 * cx - g[0], 2 * cy - g[1], 2 * cx - g[2], 2 * cy - g[3], g[4]]


def _shift(g, kind, dx):
    if kind == "circle":
        return [g[0] + dx, g[1], g[2]]
    if kind == "rect":
        return [g[0] + dx, g[1], g[2] + dx, g[3]]
    return [g[0] + dx, g[1], g[2] + dx, g[3], g[4]]


def _xmin(g, kind):
    if kind == "circle":
        return g[0] - g[2]
    if kind == "rect":
        return g[0]
    return min(g[0], g[2]) - g[4]


def variant(d, rot=0, dx=0.0):
    """The extract with U2101 turned by rot (0 or 180) about its centre, then moved by dx with everything right
    of the corridor."""
    v = copy.deepcopy(d)
    c = tuple(v["dram_at"])
    if rot == 180:
        for o in v["obstacles"]:
            if o["what"] == DRAM:
                o["geom"] = _rot_pts(o["geom"], o["kind"], c)
        for b in v["dram_balls"]:
            b[0], b[1] = 2 * c[0] - b[0], 2 * c[1] - b[1]
        for e in v["ends"].values():
            for p in e["dram"]:
                p[0], p[1] = 2 * c[0] - p[0], 2 * c[1] - p[1]
    elif rot:
        raise ValueError("rot is 0 or 180")
    if dx:
        for o in v["obstacles"]:
            if o["what"] == DRAM or _xmin(o["geom"], o["kind"]) >= CORRIDOR_X:
                o["geom"] = _shift(o["geom"], o["kind"], dx)
        for b in v["dram_balls"]:
            b[0] += dx
        for e in v["ends"].values():
            for p in e["dram"]:
                p[0] += dx
        v["dram_at"] = [c[0] + dx, c[1]]
        v["window"][2] += dx
        for a in v["areas"]:
            r = a["rect"]
            if a["name"] == "BGA_ESCAPE":
                continue
            if r[0] >= CORRIDOR_X:
                r[0] += dx
            if r[2] >= CORRIDOR_X:
                r[2] += dx
    return v


FRAME_X = 124.7           # KiCad x of the SoC shield frame's right wall (device x 24.7)


def real_move(d, dx):
    """The U2101 move a placement can make: only what lies between the corridor and the frame's right wall moves
    with it; the back pads right of the wall (U4101-U4103 and the like) are taken out, to be placed elsewhere."""
    v = variant(d, 0, 0.0)
    keep = []
    for o in v["obstacles"]:
        g, k = o["geom"], o["kind"]
        x0 = _xmin(g, k)
        x1 = g[0] + g[2] if k == "circle" else (g[2] if k == "rect" else max(g[0], g[2]) + g[4])
        if o["what"] == DRAM or (x0 >= CORRIDOR_X and x1 <= FRAME_X):
            o["geom"] = _shift(g, k, dx)
            keep.append(o)
        elif not (x0 >= FRAME_X and o["layer"] == 0 and o["what"].startswith("pad")):
            keep.append(o)
    v["obstacles"] = keep
    for ball in v["dram_balls"]:
        ball[0] += dx
    for e in v["ends"].values():
        for pt in e["dram"]:
            pt[0] += dx
    v["dram_at"] = [v["dram_at"][0] + dx, v["dram_at"][1]]
    return v


def _blocks(m, k, i0, j0, nr, nc):
    """Mean of m over k x k blocks, the grid's block (r, c) starting at fine cell (j0 + r k, i0 + c k)."""
    sub = m[j0:j0 + nr * k, i0:i0 + nc * k].astype(np.float32)
    return sub.reshape(nr, k, nc, k).mean(axis=(1, 3))


def capacities(b, d, q, kept):
    """Per layer, the node capacity in tracks on the flow grid, and the grid's origin and size."""
    soc, dram = run.escape_rects(d)[:2]
    x0 = max(min(soc[0], dram[0]) - MARGIN, b.x0)
    x1 = min(max(soc[2], dram[2]) + MARGIN, b.x0 + (b.nx - 1) * R.S)
    y0 = b.y0
    y1 = min(max(soc[3], dram[3]) + MARGIN, b.y0 + (b.ny - 1) * R.S)
    k = max(int(round(q / R.S)), 1)
    i0, j0 = b.cell(x0, y0)
    nc, nr = int((x1 - x0) / (k * R.S)), int((y1 - y0) / (k * R.S))
    caps = []
    esc = _blocks(b.esc, k, i0, j0, nr, nc) >= 0.5
    for li in (0, 1):
        free = np.where(b.esc, b.maps[(li, "E", "se", "t")] == 0, b.maps[(li, "O", "se", "t")] == 0)
        free &= b.allowed[li] & ~kept
        share = _blocks(free, k, i0, j0, nr, nc)
        pe = sum(R.RULES[(li, "E", "se")])
        po = sum(R.RULES[(li, "O", "se")])
        caps.append(share * (k * R.S) / np.where(esc, pe, po))
    for src, (w, c) in EXTRA:
        free = np.where(b.esc, b.maps[(src, "E", "se", "t")] == 0, b.maps[(src, "O", "se", "t")] == 0)
        free &= b.allowed[src] & ~kept
        share = _blocks(free, k, i0, j0, nr, nc)
        caps.append(share * (k * R.S) / np.where(esc, sum(R.RULES[(src, "E", "se")]), w + c))
    return caps, (i0, j0, k, nr, nc)


def half_rules():
    """RULES with no width and half the spacing: a cell is free when c/2 clears it of every obstacle."""
    return {key: (0.0, c / 2) for key, (w, c) in R.RULES.items()}


def solve(caps, grid, commodities):
    """commodities: [(name, starts {(layer, r, c): nets}, goals {(layer, r, c): nets}, allowed [per layer bool
    array] or None)]. Returns lambda and, per layer, the node capacity constraints' shadow prices."""
    _i0, _j0, _k, nr, nc = grid
    nn = nr * nc

    def node(li, r, c):
        return li * nn + r * nc + c

    caps = [c.copy() for c in caps]
    for _n, st, go, _a in commodities:
        for (li, r, c) in list(st) + list(go):
            caps[li][r, c] = max(caps[li][r, c], FORCED)
    nl = len(caps)
    cap = np.concatenate([c.ravel() for c in caps])
    arcs = []                                        # (tail, head) over the whole multi-layer grid
    idx = np.arange(nn).reshape(nr, nc)
    for li in range(nl):
        off = li * nn
        for a, bb in ((idx[:, :-1], idx[:, 1:]), (idx[:-1, :], idx[1:, :])):
            t, h = a.ravel() + off, bb.ravel() + off
            arcs += [(t, h), (h, t)]
    for li in range(nl - 1):                         # vias between neighbouring routing layers
        a, bb = idx.ravel() + li * nn, idx.ravel() + (li + 1) * nn
        arcs += [(a, bb), (bb, a)]
    tail = np.concatenate([a[0] for a in arcs])
    head = np.concatenate([a[1] for a in arcs])
    rows_c, cols_c, vals_c = [], [], []              # conservation (equalities)
    rows_u, cols_u = [], []                          # node capacity (inequalities): inflow
    beq = []
    nvar = 0
    ncons = 0
    lam_terms = []
    for ci, (_name, st, go, allowed) in enumerate(commodities):
        ok = cap > 0 if allowed is None else (cap > 0) & np.concatenate(
            [allowed[li].ravel() if li < len(allowed) else np.ones(nn, bool) for li in range(nl)])
        for key in list(st) + list(go):
            ok[node(*key)] = True
        keep = ok[tail] & ok[head]
        t, h = tail[keep], head[keep]
        na = len(t)
        v = np.arange(nvar, nvar + na)
        # conservation row of node n for this commodity: inflow - outflow + source - sink = 0
        rows_c += [ncons + h, ncons + t]
        cols_c += [v, v]
        vals_c += [np.ones(na), -np.ones(na)]
        rows_u += [h]
        cols_u += [v]
        nvar += na
        for sign, ends in ((1.0, st), (-1.0, go)):
            for key, m in ends.items():
                n = node(*key)
                rows_c.append(np.array([ncons + n]))
                cols_c.append(np.array([nvar]))
                vals_c.append(np.array([sign]))
                if sign > 0:
                    rows_u.append(np.array([n]))
                    cols_u.append(np.array([nvar]))
                lam_terms.append((nvar, m))          # this end's flow equals lambda x its nets
                nvar += 1
        ncons += nl * nn
        beq += [0.0] * (nl * nn)
    lam = nvar
    nvar += 1
    rows_c, cols_c, vals_c = [np.concatenate(x) for x in (rows_c, cols_c, vals_c)]
    extra_r, extra_c, extra_v = [], [], []
    for var, m in lam_terms:
        extra_r += [ncons, ncons]
        extra_c += [var, lam]
        extra_v += [1.0, -float(m)]
        beq.append(0.0)
        ncons += 1
    A_eq = sparse.csr_matrix((np.concatenate([vals_c, extra_v]), (np.concatenate([rows_c, extra_r]),
                                                                  np.concatenate([cols_c, extra_c]))),
                             shape=(ncons, nvar))
    ru, cu = np.concatenate(rows_u), np.concatenate(cols_u)
    A_ub = sparse.csr_matrix((np.ones(len(ru)), (ru, cu)), shape=(nl * nn, nvar))
    cvec = np.zeros(nvar)
    cvec[lam] = -1.0
    res = linprog(cvec, A_ub=A_ub, b_ub=cap, A_eq=A_eq, b_eq=np.array(beq), bounds=(0, None), method="highs-ipm", options={"presolve": True, "disp": VERBOSE})
    if res.status != 0:
        raise RuntimeError(res.message)
    price = -res.ineqlin.marginals
    return res.x[lam], [price[li * nn:(li + 1) * nn].reshape(nr, nc) for li in range(nl)]


def split_plan(b, esc, nets):
    """A planar plan for a placement where each channel's LPDDR4X half faces it: outside the RK3566's escape area
    the channel whose balls lie higher keeps above the LPDDR4X's middle and the other below it."""
    soc, dram = esc[0], esc[1]
    X, Y = b.X, b.Y
    in_soc = (X >= soc[0]) & (X <= soc[2]) & (Y >= soc[1]) & (Y <= soc[3])
    mid = (dram[1] + dram[3]) / 2
    ys = {ch: np.mean([e["dram"][0][1] for n, e in nets.items() if run.channel_of(n) == ch]) for ch in "AB"}
    top = min(ys, key=ys.get)
    other = "B" if top == "A" else "A"
    return {top: ~in_soc & (Y > mid), other: ~in_soc & (Y < mid)}


def commodities_of(b, d, grid, plan):
    i0, j0, k, nr, nc = grid

    def gnode(li, x, y):
        i, j = b.cell(x, y)
        return li, min(max((j - j0) // k, 0), nr - 1), min(max((i - i0) // k, 0), nc - 1)

    nets = {n: e for n, e in d["ends"].items() if e["soc"] and e["dram"]}
    forbids = {}
    if plan == "layers":
        forbids = run.channel_masks(b, run.escape_rects(d), d["window"], run.top_channel(nets))
    elif plan == "split":
        forbids = split_plan(b, run.escape_rects(d), nets)
    out = []
    for ch in ("A", "B"):
        st, go = {}, {}
        for n, e in nets.items():
            if run.channel_of(n) != ch:
                continue
            li, x, y = run.far_end(b, n, e["soc"][0])
            s = gnode(li, x, y)
            st[s] = st.get(s, 0) + 1
            g = gnode(0, e["dram"][0][0], e["dram"][0][1])
            go[g] = go.get(g, 0) + 1
        allowed = None
        f = forbids.get(ch)
        if f is not None:
            fl = f if isinstance(f, list) else [f, f]
            allowed = [_blocks(~fl[li], k, i0, j0, nr, nc) >= 0.5 for li in (0, 1)]
        out.append((ch, st, go, allowed))
    return out


T0 = time.time()


def _log(msg):
    if VERBOSE:
        print("  %.0f s %s" % (time.time() - T0, msg), flush=True)


def evaluate(d, rot=0, dx=0.0, q=0.15, plan=False):
    v = variant(d, rot, dx)
    saved = dict(R.RULES)
    R.RULES.update(half_rules())
    try:
        b, _t, _v = run.build_board(v)
    finally:
        R.RULES.clear()
        R.RULES.update(saved)
    kept = b.forbid_mask([r for r, _w in run.RESERVED]) | run._rect_mask(b, [r for r, _w in run.RESERVED])
    _log("board built")
    caps, grid = capacities(b, v, q, kept)
    _log("grid %d x %d" % (grid[3], grid[4]))
    comm = commodities_of(b, v, grid, plan)
    lam, price = solve(caps, grid, comm)
    _log("solved")
    i0, j0, k, nr, nc = grid
    hot = []
    for li in range(len(price)):
        rr, cc = np.nonzero(price[li] > 1e-6)
        for r, c in zip(rr, cc):
            x, y = b.x0 + (i0 + c * k + k / 2) * R.S, b.y0 + (j0 + r * k + k / 2) * R.S
            hot.append([li, round(x, 2), round(y, 2), round(float(price[li][r, c]), 4)])
    return {"rot": rot, "dx": dx, "plan": plan, "q": q, "lambda": round(float(lam), 3),
            "margin_pct": round(100 * (lam - 1), 1), "nets": {c[0]: sum(c[1].values()) for c in comm},
            "bottleneck": hot}


def main(argv):
    src = argv[0]
    opt = {"rot": 0, "dx": 0.0, "q": 0.15}
    for key, cast in (("--rot", int), ("--dx", float), ("--q", float)):
        if key in argv:
            opt[key[2:]] = cast(argv[argv.index(key) + 1])
    with open(src) as fh:
        d = json.load(fh)
    t0 = time.time()
    plan = "layers" if "--plan" in argv else "split" if "--planar" in argv else None
    r = evaluate(d, opt["rot"], opt["dx"], opt["q"], plan)
    hot = r["bottleneck"]
    box = ""
    if hot:
        xs, ys = [h[1] for h in hot], [h[2] for h in hot]
        box = " bottleneck %d nodes in x %.1f-%.1f y %.1f-%.1f" % (len(hot), min(xs), max(xs), min(ys), max(ys))
    print("rot %d dx %.1f plan %s q %.2f: lambda %.3f (margin %+.1f %%), nets %s,%s, %.0f s" % (
        r["rot"], r["dx"], r["plan"], r["q"], r["lambda"], r["margin_pct"], r["nets"], box, time.time() - t0))
    if "--json" in argv:
        with open(argv[argv.index("--json") + 1], "w") as fh:
            json.dump(r, fh)
    return 0 if r["lambda"] >= 1.2 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
