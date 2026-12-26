"""KiCad connectivity of the planes: rail pieces, ground clusters and islands, and the rail joins. A mixin of
study.Study."""

import math
import os

import pcbnew

from .config import (BODY_X, BODY_Y, CX, CY, JOIN_LAYERS, K_CORE, K_SYS, OUT, PLANE_JOIN_W, RAILS, STACK, W,
                     rail_layers)
from .grid import astar, simplify


class Connectivity:
    """KiCad connectivity of the planes: rail pieces, ground clusters and islands, and the rail joins. A mixin of
    study.Study."""

    def snapshot(self):
        """KiCad connectivity of a saved and reloaded copy: in memory, KiCad 10.0.7 reported
        plane connections that the saved board (and its DRC) did not have."""
        tmp = os.path.join(OUT, ".connectivity-" + STACK + ".kicad_pcb")
        pcbnew.SaveBoard(tmp, self.board)
        copy = pcbnew.LoadBoard(tmp)
        os.remove(tmp)
        copy.BuildConnectivity()
        return copy, copy.GetConnectivity()

    def rail_components(self, net, snap=None):
        """Groups of the rail's through vias that KiCad's connectivity joins (planes, tracks)."""
        copy, conn = snap or self.snapshot()
        vias = list(self.pvias.get(net, ()))
        index = {(round(x, 4), round(y, 4)): i for i, (x, y) in enumerate(vias)}

        def key(item):
            p = item.GetPosition()
            return (round(pcbnew.ToMM(p.x) - CX, 4), round(pcbnew.ToMM(p.y) - CY, 4))
        seen, comps = set(), []
        for t in copy.GetTracks():
            if t.Type() != pcbnew.PCB_VIA_T or t.GetNetname() != net or key(t) not in index:
                continue
            i = index[key(t)]
            if i in seen:
                continue
            group = sorted({index[key(o)] for o in conn.GetConnectedItems(t)
                            if o.Type() == pcbnew.PCB_VIA_T and key(o) in index} | {i})
            seen.update(group)
            comps.append(group)
        return vias, comps

    def ground_clusters(self):
        """Number of separate ground clusters that hold SoC ground balls (KiCad connectivity,
        on a saved and reloaded copy as rail_components)."""
        tmp = os.path.join(OUT, ".connectivity-" + STACK + ".kicad_pcb")
        pcbnew.SaveBoard(tmp, self.board)
        copy = pcbnew.LoadBoard(tmp)
        os.remove(tmp)
        copy.BuildConnectivity()
        conn = copy.GetConnectivity()
        fp = next(f for f in copy.GetFootprints() if f.GetReference() == "U1")
        pads = [p for p in fp.Pads() if p.GetNetname() == "GND"]
        seen, n = set(), 0
        for p in pads:
            if p.GetNumber() in seen:
                continue
            n += 1
            seen.add(p.GetNumber())
            seen.update(o.GetNumber() for o in conn.GetConnectedItems(p) if o.Type() == pcbnew.PCB_PAD_T)
        return n

    def ground_islands(self):
        """L9 fill outlines holding ground microvias but no ground through via and not the
        main plane: each is a set of ground balls cut off from the board's ground."""
        gl9 = self.islands(1, "GND")
        if not gl9:
            return []
        areas = [abs(ch.Area()) for ch in gl9]
        main = areas.index(max(areas))
        mv = [(c[0], c[1]) for c in self.L[1].circles if c[3] == "GND" and not c[5]]
        th = [(c[0], c[1]) for c in self.L[1].circles if c[3] == "GND" and c[5]]
        out = []
        for i, ch in enumerate(gl9):
            if i == main or any(self.inside(ch, x, y) for x, y in th):
                continue
            pts = [(x, y) for x, y in mv if self.inside(ch, x, y)]
            if pts:
                out.append((ch, pts))
        return out

    def repair_ground(self, ch, pts):
        """A ground through via inside a cut-off L9 island joins it to L7, L4 and L2."""
        x0, x1 = min(p[0] for p in pts) - 0.7, max(p[0] for p in pts) + 0.7
        y0, y1 = min(p[1] for p in pts) - 0.7, max(p[1] for p in pts) + 0.7
        a0, b0 = self.cell_of(x0, y0)
        a1, b1 = self.cell_of(x1, y1)
        cands = []
        for a in range(a0, a1 + 1):
            for b in range(b0, b1 + 1):
                x, y = self.cell_xy(a, b)
                if self.inside(ch, x, y):
                    cands.append((min(math.hypot(x - p[0], y - p[1]) for p in pts), x, y))
        for _, x, y in sorted(cands):
            if self.via_fits(x, y, "th", "GND"):
                self.via(x, y, "th", "GND")
                return True
        return False

    def split_rails(self):
        """{rail: pieces} for every rail in more than one piece (KiCad connectivity of a saved copy)."""
        snap = self.snapshot()
        out = {}
        for net in sorted(RAILS):
            if self.pvias.get(net):
                n = len(self.rail_components(net, snap)[1])
                if n > 1:
                    out[net] = n
        return out

    def join_split_rails(self):
        """Join split rails. A join on a plane layer cuts the pours of the other rails there once
        the planes are refilled, so join, refill and look again until no rail is split."""
        for rnd in range(4):
            split = 0
            snap = self.snapshot()
            for net in sorted(RAILS):
                if not self.pvias.get(net):
                    continue
                vias, comps = self.rail_components(net, snap)
                if len(comps) > 1:
                    print("  round %d: %s in %d pieces" % (self.result["join_rounds"] + 1, net, len(comps)), flush=True)
                for _ in range(4):
                    if len(comps) < 2:
                        break
                    split += 1
                    self.join_on_l1(net, vias, sorted(comps, key=len, reverse=True))
                    vias, comps = self.rail_components(net)
            self.fill()
            self.result["join_rounds"] += 1
            if not split:
                break

    def join_on_l1(self, net, vias, comps):
        """Join a rail's separate plane pieces with a track on an inner routing layer, else on
        L1 (the front, where the decoupling sits)."""
        base = comps[0]
        for comp in comps[1:]:
            best = sorted((math.hypot(vias[i][0] - vias[j][0], vias[i][1] - vias[j][1]), i, j)
                          for i in comp for j in base)
            for li, (_, i, j) in [(li, t) for li in JOIN_LAYERS for t in best[:4]]:
                lay = self.L[li]
                (xa, ya), (xb, yb) = vias[i], vias[j]
                goal = lay.cell(xb, yb)
                own = [c for c in lay.circles if c[3] == net]
                if li in (K_CORE, K_SYS):
                    # on a plane layer the join may touch only the two vias it joins: grazing
                    # another via of its rail leaves a copper neck (PCB-W-01)
                    own = [c for c in own if min(math.hypot(c[0] - xa, c[1] - ya), math.hypot(c[0] - xb, c[1] - yb)) < 1e-3]
                inner = 0 < li < self.n - 1
                stamps = [lambda sg, c=c, lay=lay, inner=inner: lay.remove_circle_stamp(c, inner, sg) for c in own]

                start = lay.cell(xa, ya)
                path = astar(lay, start, lambda p, q, g=goal: (p, q) == g,
                             lambda p, q, g=goal: max(abs(p - g[0]), abs(q - g[1])), 600000, None, stamps)
                if path:
                    pts = [lay.xy(p, q) for p, q in simplify(path)]
                    pts[0], pts[-1] = (xa, ya), (xb, yb)
                    on_plane = li in (K_CORE, K_SYS)
                    self.track(pts, li, PLANE_JOIN_W if on_plane else W, net)
                    self.joins.setdefault(net, []).append((i, j))
                    self.result.setdefault("rail_joins", {}).setdefault(net, []).append(self.lname(li))
                    base = base + comp
                    break
            else:
                self.result.setdefault("rail_joins_failed", []).append(net)

    def feed_width(self, net):
        """Copper width of the rail's planes where they cross the package outline (mm), summed
        over its plane layers."""
        hx, hy, st = BODY_X / 2, BODY_Y / 2, 0.01
        pts = [(-hx + i * st, s * hy) for i in range(int(2 * hx / st) + 1) for s in (-1, 1)]
        pts += [(s * hx, -hy + i * st) for i in range(int(2 * hy / st) + 1) for s in (-1, 1)]
        total = 0.0
        for k in rail_layers(net):
            chains = self.islands(k, net)
            total += sum(st for x, y in pts if any(self.inside(ch, x, y) for ch in chains))
        return total
