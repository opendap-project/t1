"""A grid router for the LPDDR4X nets on L6 and L4 with rules that change by region (pure Python and numpy).

The board's rules for these nets differ by place: inside a BGA escape area the escape floor (track and space
0.0762 mm, PCB-G-02) and everywhere else the impedance widths of PCB-I-05 with its spacing (2 x W on L6,
3 x W around DQS and CK, 3 x W on L4: PCB-S-24). A router with one rule per class cannot hold both, so this one
keeps, per layer and per rule set, a map of the cells a track centre (or a via centre) may not take, grown from
the exact obstacle geometry by the rule's clearance and half width, and picks the map by the region of each cell.
Each net is one multi-layer A* search from the far end of its escape copper to its LPDDR4X ball; a via is a
stacked microvia L6-L5-L4 (0.125 mm laser drill in a 0.275 mm land, ADR 0032).
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later

import heapq

import numpy as np

S = 0.025               # grid step (mm)
EPS = 0.004             # grid safety margin
VIA_R = 0.1375          # microvia land radius (ADR 0032)
VIA_HOLE_R = 0.0625     # microvia drill radius
HOLE_HOLE = 11 * 0.0254  # the fab's via hole to hole (bga-escape config HOLE_HOLE)
HOLE_CU_IN = 9 * 0.0254  # a through hole to inner copper (bga-escape config HOLE_CU_IN)
VIA_COST = 4.0          # mm of track a via is worth in the search

# (layer, region, kind) -> (width, clearance). Layers: 0 L6 (B.Cu), 1 L4 (In3.Cu). Regions: E escape, O outside.
RULES = {
    (0, "E", "se"): (0.08, 0.0762), (0, "E", "pair"): (0.08, 0.0762),
    (1, "E", "se"): (0.08, 0.0762), (1, "E", "pair"): (0.08, 0.0762),
    (0, "O", "se"): (0.188, 2 * 0.188), (0, "O", "pair"): (0.1355, 3 * 0.1355),
    (1, "O", "se"): (0.1025, 0.3075), (1, "O", "pair"): (0.089, 0.3075),
}
# L4 spacing 3 x W (0.3075 mm, PCB-S-24); run.py --l4-k changes it (run 24: 2.7 x W, results/levers.md)
PAIR_GAP = {(0, "E"): 0.0762, (1, "E"): 0.0762, (0, "O"): 0.175, (1, "O"): 0.25}
LAYER_NAMES = ("B.Cu", "In3.Cu")


class Obstacle:
    """clr: the clearance the obstacle's own rule asks (a negotiated route's copper); a cell then keeps the larger
    of its own rule's and this one, as the DRC does, so two routes see each other alike."""
    __slots__ = ("layer", "kind", "geom", "net", "hole_r", "clr")

    def __init__(self, layer, kind, geom, net, hole_r=0.0, clr=None):
        self.layer, self.kind, self.geom, self.net, self.hole_r = layer, kind, list(geom), net, hole_r
        self.clr = clr


class Board:
    """The grid, the region and allowed masks, the obstacles and the blocked-cell maps."""

    def __init__(self, window, escapes, allowed_rects):
        x0, y0, x1, y1 = window
        self.x0, self.y0 = x0, y0
        self.nx, self.ny = int((x1 - x0) / S) + 1, int((y1 - y0) / S) + 1
        xs = x0 + np.arange(self.nx) * S
        ys = y0 + np.arange(self.ny) * S
        self.X, self.Y = np.meshgrid(xs, ys)
        self.esc = np.zeros((self.ny, self.nx), bool)
        for r in escapes:
            self.esc |= (self.X >= r[0]) & (self.X <= r[2]) & (self.Y >= r[1]) & (self.Y <= r[3])
        self.allowed = [np.zeros((self.ny, self.nx), bool) for _ in LAYER_NAMES]
        for li, r in allowed_rects:
            self.allowed[li] |= (self.X >= r[0]) & (self.X <= r[2]) & (self.Y >= r[1]) & (self.Y <= r[3])
        self.obs = []
        self.by_net = {}
        # blocked counts: key (layer, region, kind, what) with what "t" (track centre) or "v" (via centre)
        self.maps = {(li, rg, k, w): np.zeros((self.ny, self.nx), np.int16)
                     for li in (0, 1) for rg in "EO" for k in ("se", "pair") for w in "tv"}
        self.via_holes = np.zeros((self.ny, self.nx), np.int16)
        self.soft = {k: np.zeros((self.ny, self.nx), np.int16) for k in self.maps}
        self.soft_holes = np.zeros((self.ny, self.nx), np.int16)

    # ------------------------------------------------------------------ geometry
    def cell(self, x, y):
        return int(round((x - self.x0) / S)), int(round((y - self.y0) / S))

    def xy(self, i, j):
        return self.x0 + i * S, self.y0 + j * S

    def _box(self, xa, ya, xb, yb, R):
        i0 = max(int((min(xa, xb) - R - self.x0) / S) - 1, 0)
        i1 = min(int((max(xa, xb) + R - self.x0) / S) + 2, self.nx)
        j0 = max(int((min(ya, yb) - R - self.y0) / S) - 1, 0)
        j1 = min(int((max(ya, yb) + R - self.y0) / S) + 2, self.ny)
        return i0, i1, j0, j1

    def _dist(self, o, i0, i1, j0, j1):
        X, Y = self.X[j0:j1, i0:i1], self.Y[j0:j1, i0:i1]
        g = o.geom
        if o.kind == "circle":
            return np.hypot(X - g[0], Y - g[1]) - g[2]
        if o.kind == "rect":
            dx = np.maximum(np.maximum(g[0] - X, X - g[2]), 0)
            dy = np.maximum(np.maximum(g[1] - Y, Y - g[3]), 0)
            return np.hypot(dx, dy)
        x1, y1, x2, y2, r = g
        dx, dy = x2 - x1, y2 - y1
        L2 = dx * dx + dy * dy
        t = np.zeros_like(X) if L2 == 0 else np.clip(((X - x1) * dx + (Y - y1) * dy) / L2, 0, 1)
        return np.hypot(X - x1 - t * dx, Y - y1 - t * dy) - r

    def _extent(self, o):
        g = o.geom
        if o.kind == "circle":
            return g[0] - g[2], g[1] - g[2], g[0] + g[2], g[1] + g[2]
        if o.kind == "rect":
            return g
        return min(g[0], g[2]) - g[4], min(g[1], g[3]) - g[4], max(g[0], g[2]) + g[4], max(g[1], g[3]) + g[4]

    def stamp(self, o, sign, clearance_of=None, only=None, soft=False):
        """Add (sign 1) or remove (-1) an obstacle's blocked cells in every map of its layer (the soft maps of
        the negotiated routes when soft). clearance_of(rule clearance, region) gives the clearance kept from it
        (default: the rule's own)."""
        xa, ya, xb, yb = self._extent(o)
        maps, holes = (self.soft, self.soft_holes) if soft else (self.maps, self.via_holes)
        for (li, rg, k, what), m in maps.items():
            if li != o.layer or (only and (rg, k, what) not in only):
                continue
            w, c = RULES[(li, rg, k)]
            if clearance_of:
                c = clearance_of(c, rg)
            elif o.clr is not None:
                c = max(c, o.clr)
            half = VIA_R if what == "v" else w / 2
            R = c + half + EPS
            i0, i1, j0, j1 = self._box(xa, ya, xb, yb, R + 0.3)
            if i0 >= i1 or j0 >= j1:
                continue
            d = self._dist(o, i0, i1, j0, j1)
            hit = d < R
            if o.hole_r and li == 1:            # a through hole keeps the fab's distance to inner copper
                hit |= np.hypot(self.X[j0:j1, i0:i1] - o.geom[0], self.Y[j0:j1, i0:i1] - o.geom[1]) < \
                    o.hole_r + HOLE_CU_IN + half + EPS
            m[j0:j1, i0:i1] += sign * hit.astype(np.int16)
        if o.kind == "circle" and o.hole_r and o.layer == 0:   # via holes: hole to hole for a new microvia
            x, y = o.geom[0], o.geom[1]
            R = o.hole_r + HOLE_HOLE + VIA_HOLE_R + EPS
            i0, i1, j0, j1 = self._box(x, y, x, y, R)
            holes[j0:j1, i0:i1] += sign * (np.hypot(self.X[j0:j1, i0:i1] - x,
                                                             self.Y[j0:j1, i0:i1] - y) < R).astype(np.int16)

    def add(self, o):
        self.obs.append(o)
        self.by_net.setdefault(o.net, []).append(o)
        self.stamp(o, 1)
        return o

    # ------------------------------------------------------------------ free masks for one net
    def forbid_mask(self, rects):
        """Cells outside the escape areas inside any of rects (the channel plan's no-go)."""
        m = np.zeros((self.ny, self.nx), bool)
        for r in rects:
            m |= (self.X >= r[0]) & (self.X <= r[2]) & (self.Y >= r[1]) & (self.Y <= r[3])
        return m & ~self.esc

    def free(self, kind, own, partner, forbid=None):
        """Per layer: (track mask, via mask) of the cells free for `own`, its own copper and its partner's
        stamps lifted (the partner kept at the pair gap instead)."""
        lifted = [o for o in self.by_net.get(own, [])]
        part = [o for o in self.by_net.get(partner, [])] if partner else []
        for o in lifted + part:
            self.stamp(o, -1)
        for o in part:
            self.stamp(o, 1, clearance_of=lambda c, rg, li=o.layer: PAIR_GAP[(li, rg)])
        try:
            out = []
            for li in (0, 1):
                t = np.where(self.esc, self.maps[(li, "E", kind, "t")] == 0, self.maps[(li, "O", kind, "t")] == 0)
                v = np.where(self.esc, self.maps[(li, "E", kind, "v")] == 0, self.maps[(li, "O", kind, "v")] == 0)
                f = forbid[li] if isinstance(forbid, (list, tuple)) else forbid     # one mask, or one per layer
                ok = self.allowed[li] if f is None else self.allowed[li] & ~f
                out.append((t & ok, v & ok))
            vh = self.via_holes == 0
            vias = out[0][1] & out[1][1] & vh
            return [out[0][0], out[1][0]], vias
        finally:
            for o in part:
                self.stamp(o, -1, clearance_of=lambda c, rg, li=o.layer: PAIR_GAP[(li, rg)])
            for o in lifted + part:
                self.stamp(o, 1)


    def occupancy(self, kind, partner_soft=()):
        """Per layer: (track, via) counts of the other negotiated routes a cell of this kind would break, the
        partner's copper kept at the pair gap. The caller has lifted its own soft copper."""
        for o in partner_soft:
            self.stamp(o, -1, soft=True)
            self.stamp(o, 1, clearance_of=lambda c, rg, li=o.layer: PAIR_GAP[(li, rg)], soft=True)
        try:
            out = []
            for li in (0, 1):
                t = np.where(self.esc, self.soft[(li, "E", kind, "t")], self.soft[(li, "O", kind, "t")])
                v = np.where(self.esc, self.soft[(li, "E", kind, "v")], self.soft[(li, "O", kind, "v")])
                out.append((t.astype(np.float32), v.astype(np.float32)))
            vias = out[0][1] + out[1][1] + self.soft_holes
            return [out[0][0], out[1][0]], vias
        finally:
            for o in partner_soft:
                self.stamp(o, -1, clearance_of=lambda c, rg, li=o.layer: PAIR_GAP[(li, rg)], soft=True)
                self.stamp(o, 1, soft=True)


    def hug(self, partner_objs, extra, band=2 * S):
        """Per layer, the extra cost of a cell for the second half of a pair: 0 in a band of `band` just outside
        the pair's centre distance (width + gap of the region and layer, plus the grid margin, where the partner's
        stamp ends), `extra` elsewhere."""
        out = []
        for li in (0, 1):
            c = np.full((self.ny, self.nx), extra, np.float32)
            objs = [o for o in partner_objs if o.layer == li and o.kind == "seg"]
            if objs:
                d = np.full((self.ny, self.nx), np.inf, np.float32)
                for o in objs:
                    xa, ya, xb, yb = self._extent(o)
                    i0, i1, j0, j1 = self._box(xa, ya, xb, yb, 0.6)
                    if i0 < i1 and j0 < j1:
                        d[j0:j1, i0:i1] = np.minimum(d[j0:j1, i0:i1], self._dist(o, i0, i1, j0, j1) + o.geom[4])
                tE = RULES[(li, "E", "pair")][0] + PAIR_GAP[(li, "E")]
                tO = RULES[(li, "O", "pair")][0] + PAIR_GAP[(li, "O")]
                target = np.where(self.esc, tE, tO)
                lo = target + EPS
                c[(d > lo) & (d <= lo + band)] = 0.0
            out.append(c)
        return out


DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
STATS = {"expanded": 0}     # the last search's expanded states (for the run's progress lines)


def astar(free, vias, starts, goals, h, window, max_expand=1500000, cost=None, via_cost=None):
    """Search over (layer, i, j, dir). starts: [(layer, i, j)]; goals: set of (layer, i, j). cost: per layer an
    array of extra cost per cell entered (negotiated congestion), via_cost one array for a via at a cell."""
    wi0, wj0, wi1, wj1 = window
    openq, came, best = [], {}, {}
    for li, i, j in starts:
        if free[li][j, i]:
            heapq.heappush(openq, (h(i, j), 0.0, li, i, j, -1, None))
    n = 0
    while openq:
        f, g, li, i, j, d, parent = heapq.heappop(openq)
        key = (li, i, j, d)
        if key in came:
            continue
        came[key] = parent
        n += 1
        STATS["expanded"] = n
        if n > max_expand:
            return None
        if (li, i, j) in goals:
            path, k = [], key
            while k is not None:
                path.append(k[:3])
                k = came[k]
            return path[::-1]
        fl = free[li]
        for nd, (di, dj) in enumerate(DIRS):
            ni, nj = i + di, j + dj
            if ni < wi0 or nj < wj0 or ni >= wi1 or nj >= wj1 or not fl[nj, ni]:
                continue
            if di and dj and not (fl[j, ni] and fl[nj, i]):
                continue
            step = 1.4142 if di and dj else 1.0
            turn = 0.0 if d < 0 or d == nd else (0.5 if (nd - d) % 8 in (1, 7) else 4.0)
            ng = g + step * (1.0 + (cost[li][nj, ni] if cost is not None else 0.0)) + turn
            nk = (li, ni, nj, nd)
            if nk in came or best.get(nk, 1e18) <= ng:
                continue
            best[nk] = ng
            heapq.heappush(openq, (ng + h(ni, nj), ng, li, ni, nj, nd, key))
        if vias[j, i]:
            ol = 1 - li
            nk = (ol, i, j, -1)
            ng = g + VIA_COST / S * (1.0 + (via_cost[j, i] if via_cost is not None else 0.0)) + \
                (cost[ol][j, i] if cost is not None else 0.0)
            if free[ol][j, i] and nk not in came and best.get(nk, 1e18) > ng:
                best[nk] = ng
                heapq.heappush(openq, (ng + h(i, j), ng, ol, i, j, -1, key))
    return None


def to_copper(board, net, kind, path):
    """Tracks and vias from a cell path: a via at each layer change, each layer run split where the region
    changes (its width is the region's), straight runs merged."""
    tracks, vias = [], []
    runs, cur = [], [path[0]]
    for a, b in zip(path, path[1:]):
        if a[0] != b[0]:
            runs.append(cur)
            vias.append(board.xy(a[1], a[2]))
            cur = [b]
        else:
            cur.append(b)
    runs.append(cur)
    for run in runs:
        li = run[0][0]
        groups, g = [], [run[0]]
        for a, b in zip(run, run[1:]):
            if board.esc[b[2], b[1]] != board.esc[a[2], a[1]]:
                g.append(b)          # the boundary cell closes this group and opens the next
                groups.append(g)
                g = [b]
            else:
                g.append(b)
        groups.append(g)
        for g in groups:
            if len(g) < 2:
                continue
            region = "E" if board.esc[g[len(g) // 2][2], g[len(g) // 2][1]] else "O"
            w = RULES[(li, region, kind)][0]
            pts = [g[0]]
            for a, b, c in zip(g, g[1:], g[2:]):
                if (b[1] - a[1], b[2] - a[2]) != (c[1] - b[1], c[2] - b[2]):
                    pts.append(b)
            pts.append(g[-1])
            tracks.append({"net": net, "layer": LAYER_NAMES[li], "width_mm": w,
                           "points": [[round(v, 4) for v in board.xy(p[1], p[2])] for p in pts]})
    return tracks, [{"net": net, "via": "l6-l4", "at": [round(x, 4), round(y, 4)]} for x, y in vias]


def clearance_of_track(li, kind, width):
    """The clearance of the region whose width a track of `kind` has on layer li (None if no region matches)."""
    for rg in "EO":
        w, c = RULES[(li, rg, kind)]
        if abs(w - width) < 1e-6:
            return c
    return None


def obstacles_of(tracks, vias, net, kind=None, board=None):
    """A route's copper as obstacles; with its kind (and the board, for a via's region) each carries its own
    rule's clearance (Obstacle.clr)."""
    li_of = {n: i for i, n in enumerate(LAYER_NAMES)}
    out = []
    for t in tracks:
        li = li_of[t["layer"]]
        clr = clearance_of_track(li, kind, t["width_mm"]) if kind else None
        for (x1, y1), (x2, y2) in zip(t["points"], t["points"][1:]):
            out.append(Obstacle(li, "seg", [x1, y1, x2, y2, t["width_mm"] / 2], net, clr=clr))
    for v in vias:
        x, y = v["at"]
        rg = "O"
        if board is not None:
            i, j = board.cell(x, y)
            rg = "E" if 0 <= j < board.ny and 0 <= i < board.nx and board.esc[j, i] else "O"
        for li in (0, 1):
            clr = RULES[(li, rg, kind)][1] if kind else None
            out.append(Obstacle(li, "circle", [x, y, VIA_R], net, VIA_HOLE_R if li == 0 else 0.0, clr=clr))
    return out


def place(board, tracks, vias, net):
    """Stamp a routed net's copper as fixed obstacles."""
    for o in obstacles_of(tracks, vias, net):
        board.add(o)


def path_conflicts(path, occ, vocc, goal_via=False):
    """The cells of a path that other negotiated routes break: (track cells [(layer, i, j)], via cells [(i, j)]),
    a via at each layer change and, with goal_via, one at the path's last cell."""
    bad = [(li, i, j) for li, i, j in path if occ[li][j, i] > 0]
    vs = [(a[1], a[2]) for a, b in zip(path, path[1:]) if a[0] != b[0]]
    if goal_via:
        vs.append((path[-1][1], path[-1][2]))
    return bad, [(i, j) for i, j in vs if vocc[j, i] > 0]
