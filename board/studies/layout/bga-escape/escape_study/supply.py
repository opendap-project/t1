"""The escape on the placed board (ESCAPE_BOARD): the board's own pads as obstacles, and the ways a power ball
with no via site of its own reaches its rail. A mixin of study.Study."""

import math
import os

import pcbnew

from .config import K_MV2, PAD_D, REAL_BOARD, REAL_REF, W, W_PWR
from .grid import astar, simplify


class PlacedBoard:
    """The escape on the placed board. A mixin of study.Study."""

    def real_soc(self):
        """The SoC footprint on the placed board (loaded once)."""
        if getattr(self, "real_board", None) is None:
            self.real_board = pcbnew.LoadBoard(REAL_BOARD)
        soc = self.real_board.FindFootprintByReference(REAL_REF)
        if soc is None or not soc.IsFlipped():
            raise SystemExit("ESCAPE_BOARD has no %s on the back" % REAL_REF)
        return soc

    def real_obstacles(self):
        """ESCAPE_BOARD: every pad of another part of the placed board inside the routing window, as an obstacle
        on its outer layer: its copper outline as KiCad draws it (the effective polygon, error outside), edge by edge,
        and a stadium inscribed in its box for the inside. The SoC's own position on that board is the package
        centre."""
        real = self.real_board
        soc = self.real_soc()
        c0 = soc.GetPosition()
        self.real_origin = (pcbnew.ToMM(c0.x), pcbnew.ToMM(c0.y))
        hx, hy = -self.x0, -self.y0
        # a pad on one of the SoC's supply or ground nets carries the study's name of that net, so the same net's
        # vias may land on it (via in pad, filled and capped) and its own tracks may reach it
        same = {}
        for pad in soc.Pads():
            b = self.balls.get(pad.GetNumber())
            if b and b["kind"] in ("pwr", "gnd") and pad.GetNetname():
                same[pad.GetNetname()] = b["net"]
        n = 0
        for fp in real.GetFootprints():
            if fp.GetReference() == REAL_REF:
                continue
            for pad in fp.Pads():
                if not (pad.IsOnLayer(pcbnew.F_Cu) or pad.IsOnLayer(pcbnew.B_Cu)):
                    continue
                bb = pad.GetBoundingBox()
                ox, oy = self.real_origin
                x0, y0 = pcbnew.ToMM(bb.GetLeft()) - ox, pcbnew.ToMM(bb.GetTop()) - oy
                x1, y1 = pcbnew.ToMM(bb.GetRight()) - ox, pcbnew.ToMM(bb.GetBottom()) - oy
                if x1 < -hx or x0 > hx or y1 < -hy or y0 > hy:
                    continue
                w = min(x1 - x0, y1 - y0)
                cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                half = (max(x1 - x0, y1 - y0) - w) / 2
                ax, ay = (half, 0.0) if x1 - x0 >= y1 - y0 else (0.0, half)
                name = same.get(pad.GetNetname(), "~%s.%s" % (fp.GetReference(), pad.GetNumber()))
                for lid, k in ((pcbnew.F_Cu, self.n - 1), (pcbnew.B_Cu, 0)):
                    if pad.IsOnLayer(lid):
                        self.L[k].add_seg(cx - ax, cy - ay, cx + ax, cy + ay, w, name)
                        for (qx1, qy1), (qx2, qy2) in self.pad_edges(pad, lid):
                            self.L[k].add_seg(qx1, qy1, qx2, qy2, 0.002, name)
                        n += 1
        self.result["real_board"] = {"board": os.path.basename(REAL_BOARD), "ref": REAL_REF, "obstacle_pads": n}

    def pad_edges(self, pad, lid):
        """The edges of a pad's copper outline on one layer, in the study's frame."""
        poly = pad.GetEffectivePolygon(lid, pcbnew.ERROR_OUTSIDE)
        ox, oy = self.real_origin
        edges = []
        for i in range(poly.OutlineCount()):
            o = poly.Outline(i)
            pts = [(pcbnew.ToMM(o.CPoint(j).x) - ox, pcbnew.ToMM(o.CPoint(j).y) - oy) for j in range(o.PointCount())]
            edges += list(zip(pts, pts[1:] + pts[:1]))
        return edges

    def escape_supply(self, b):
        """A power ball with no way to its rail under the package: stacked microvias beside it, then out of
        the package on L4 as a signal escapes."""
        v = self.balls[b]
        net, lay = v["net"], self.L[K_MV2]
        for px, py in self.broad_sites(v["x"], v["y"], 1.4, 0.025):
            if not (self.via_fits(px, py, "mv2", net) and self.dogbone_fits(v["x"], v["y"], px, py, W, net)):
                continue
            self.rec = []
            self.track([(v["x"], v["y"]), (px, py)], 0, W, net)
            self.via(px, py, "mv2", net)
            own = next(c for c in lay.circles if c[3] == net and abs(c[0] - px) < 1e-6 and abs(c[1] - py) < 1e-6)
            path = self.route_out(K_MV2, px, py, net, own, None, 300000)
            if path:
                self.track(path, K_MV2, W, net)
                self.rec = None
                return True
            self.undo(self.rec)
            self.rec = None
        return False

    def join_rail_inner(self, b, vias, reach=4.0):
        """A power ball no L6 track can join: stacked microvias L6-L4 beside it (no front copper), then a track
        on L4 to the nearest through via of its rail within reach."""
        v = self.balls[b]
        net, lay = v["net"], self.L[K_MV2]
        vias = sorted(vias, key=lambda s: math.hypot(s[0] - v["x"], s[1] - v["y"]))
        vias = [s for s in vias if math.hypot(s[0] - v["x"], s[1] - v["y"]) <= reach][:3]
        if not vias:
            return False
        for px, py in self.broad_sites(v["x"], v["y"], 0.9, 0.025):
            if not (self.via_fits(px, py, "mv2", net) and self.dogbone_fits(v["x"], v["y"], px, py, W, net)):
                continue
            self.rec = []
            self.track([(v["x"], v["y"]), (px, py)], 0, W, net)
            self.via(px, py, "mv2", net)
            for tx, ty in vias:
                own = [c for c in lay.near_circles(px, py, 0.3) if c[3] == net
                       and abs(c[0] - px) < 1e-6 and abs(c[1] - py) < 1e-6]
                own += [c for c in lay.near_circles(tx, ty, 0.3) if c[3] == net
                        and abs(c[0] - tx) < 1e-6 and abs(c[1] - ty) < 1e-6]
                stamps = [lambda sg, c=c: lay.remove_circle_stamp(c, True, sg) for c in own]
                goal = lay.cell(tx, ty)
                path = astar(lay, lay.cell(px, py), lambda i, j: (i, j) == goal,
                             lambda i, j: max(abs(i - goal[0]), abs(j - goal[1])), 80000, None, stamps)
                if path:
                    pts = [lay.xy(i, j) for i, j in simplify(path)]
                    pts[0], pts[-1] = (px, py), (tx, ty)
                    self.track(pts, K_MV2, W, net)
                    self.rec = None
                    return True
            self.undo(self.rec)
            self.rec = None
        return False

    def join_rail(self, b, targets, reach=3.0):
        """A power ball with no via site of its own: a track on the SoC side (L6) to the nearest point of its
        rail within reach (a through via or a ball already joined), the power width where it fits, the escape
        width otherwise."""
        v = self.balls[b]
        cand = sorted((math.hypot(s[0] - v["x"], s[1] - v["y"]), s) for s in targets)
        lay = self.L[0]
        for d, s in cand:
            if d > reach:
                break
            if self.dogbone_fits(v["x"], v["y"], s[0], s[1], W_PWR, v["net"]):
                self.track([(v["x"], v["y"]), s], 0, W_PWR, v["net"])
                return True
            # routed at the escape width (the grid is inflated for it): the start pad and the target's own
            # copper (its via or ball) are lifted from the grid during the search
            mine = [c for c in lay.near_circles(s[0], s[1], 0.3) if c[3] == v["net"]
                    and abs(c[0] - s[0]) < 1e-6 and abs(c[1] - s[1]) < 1e-6]
            own = [(v["x"], v["y"], PAD_D / 2, v["net"], -1.0, False)] + [c[:6] for c in mine]
            stamps = [lambda sg, c=c: lay.remove_circle_stamp(c, False, sg) for c in own]
            goal = lay.cell(*s)
            path = astar(lay, lay.cell(v["x"], v["y"]), lambda i, j: (i, j) == goal,
                         lambda i, j: max(abs(i - goal[0]), abs(j - goal[1])), 60000, None, stamps)
            if path:
                pts = [lay.xy(i, j) for i, j in simplify(path)]
                pts[0], pts[-1] = (v["x"], v["y"]), s
                self.track(pts, 0, W, v["net"])
                return True
        return False
