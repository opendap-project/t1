"""Via sites for the escape: candidate cells and the via placement. A mixin of study.Study."""

import math

import numpy as np

from .config import BODY_X, BODY_Y, ESCAPE_MARGIN, PAD_D, S, W, W_PWR
from .grid import astar, simplify


class ViaSites:
    """Via sites for the escape: candidate cells and the via placement. A mixin of study.Study."""

    def site_edge(self, s):
        return min(BODY_X / 2 - abs(s[0]), BODY_Y / 2 - abs(s[1]))

    def out_window(self, x, y, lateral):
        """Box from the point to the nearest body side, extended past the escape line."""
        ex, ey = BODY_X / 2 + ESCAPE_MARGIN + 0.2, BODY_Y / 2 + ESCAPE_MARGIN + 0.2
        dx, dy = ex - abs(x), ey - abs(y)
        if dx < dy:
            sx = 1 if x > 0 else -1
            return (min(x - sx * 0.3, sx * ex), y - lateral, max(x - sx * 0.3, sx * ex), y + lateral)
        sy = 1 if y > 0 else -1
        return (x - lateral, min(y - sy * 0.3, sy * ey), x + lateral, max(y - sy * 0.3, sy * ey))

    def candidates(self, b, kind):
        """Via sites around a ball, best first: dog-bone positions on 0.025 mm steps."""
        v = self.balls[b]
        x, y = v["x"], v["y"]
        out = []
        if v["ring"]:
            # into the channel between the ring and the core, then sideways along it
            ix, iy = -np.sign(x) if abs(abs(x) - 7.0) < 1e-6 else 0, -np.sign(y) if abs(abs(y) - 6.4) < 1e-6 else 0
            if abs(abs(x) - 7.4) < 1e-6:
                ix = -np.sign(x)
            if abs(abs(y) - 6.8) < 1e-6:
                iy = -np.sign(y)
            if ix and iy:  # corner balls: outward diagonal first
                cand = [(x - ix * d, y - iy * d) for d in (0.3, 0.35, 0.4)]
                cand += [(x + ix * d, y + iy * d) for d in (0.3, 0.35, 0.4)]
            else:
                cand = []
                depth = (0.825 if ix else 0.875) / 2
                base = abs(abs(x) - 7.4) < 1e-6 or abs(abs(y) - 6.8) < 1e-6  # outer row: farther
                for dd in np.arange(-0.10, 0.11, 0.025):
                    for lat in np.arange(0, 1.61, 0.025):
                        for sgn in ((1,) if lat == 0 else (1, -1)):
                            d = depth + dd + (0.4 if base else 0.0)
                            if ix:
                                cand.append((x + ix * d, y + sgn * lat))
                            else:
                                cand.append((x + sgn * lat, y + iy * d))
                cand.sort(key=lambda p: math.hypot(p[0] - x, p[1] - y))
            if kind == "gnd":
                # ground: also outward: into the gap of the outer row, or outside the body
                ox = np.sign(x) if abs(abs(x) - 7.4) < 1e-6 or abs(abs(x) - 7.0) < 1e-6 else 0
                oy = np.sign(y) if abs(abs(y) - 6.8) < 1e-6 or abs(abs(y) - 6.4) < 1e-6 else 0
                out = []
                for d in (0.4, 0.6, 0.7, 0.8, 1.0, 1.1, 1.2):
                    if ox:
                        out.append((x + ox * d, y))
                    if oy:
                        out.append((x, y + oy * d))
                cand = out + cand
            return [(round(px / S) * S, round(py / S) * S) for px, py in cand]
        # core: the four interstitial sites, then (outer core rows) the channel
        h = 0.325
        cand = [(x + sx * h, y + sy * h) for sx in (1, -1) for sy in (1, -1)]
        # quadrant fan-out: the diagonal pointing away from the package centre first, which
        # gives every ball of a full quadrant its own site
        qx, qy = (1 if x > 1e-6 else -1), (1 if y > 1e-6 else -1)
        cand.sort(key=lambda p: ((np.sign(p[0] - x) != qx) + (np.sign(p[1] - y) != qy),
                                 min(BODY_X / 2 - abs(p[0]), BODY_Y / 2 - abs(p[1]))))
        if kind == "sig":
            extra = []
            for d in np.arange(0.35, 0.56, 0.025):
                for lat in np.arange(-0.5, 0.51, 0.025):
                    for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        px, py = x + sx * d + sy * 0 + (lat if sy else 0), y + sy * d + (lat if sx else 0)
                        if abs(px) > 6.175 + 0.2 or abs(py) > 5.525 + 0.2:
                            extra.append((px, py))
            extra.sort(key=lambda p: math.hypot(p[0] - x, p[1] - y))
            cand = extra + cand if min(BODY_X / 2 - abs(x), BODY_Y / 2 - abs(y)) < 1.7 else cand + extra
        return [(round(px / S) * S, round(py / S) * S) for px, py in cand]

    def place_via(self, b, role):
        v = self.balls[b]
        x, y, net = v["x"], v["y"], v["net"]
        w = W if role == "sig" else W_PWR
        if role == "pwr" and len(self.pvias.get(net, ())) >= self.vias_needed(net):
            # shared via: a through via of the same rail already at one of this ball's
            # interstitial sites (the grid diagonals); one dog-bone, no new hole in the planes
            for px, py in self.candidates(b, role)[:4]:
                if any(abs(px - qx) < 1e-6 and abs(py - qy) < 1e-6 for qx, qy in self.pvias.get(net, ())) \
                        and self.dogbone_fits(x, y, px, py, w, net):
                    self.track([(x, y), (px, py)], 0, w, net)
                    self.result["shared_power_vias"] += 1
                    return (px, py, "shared")
        for px, py in self.candidates(b, role):
            if role == "gnd":
                kind = "mvg"
            elif role == "pwr":
                kind = "th"
            else:
                kind = "mv2"
            if not self.via_fits(px, py, kind, net):
                continue
            straight = self.dogbone_fits(x, y, px, py, w, net)
            if straight:
                self.track([(x, y), (px, py)], 0, w, net)
                self.via(px, py, kind, net)
                return (px, py, kind)
            if role == "sig":
                # a routed dog-bone on L10 to the site
                lay = self.L[0]
                goal = lay.cell(px, py)
                own = (x, y, PAD_D / 2, net, -1.0, False)
                stamp = [lambda s, c=own: lay.remove_circle_stamp(c, False, s)]
                path = astar(lay, lay.cell(x, y), lambda i, j: (i, j) == goal,
                             lambda i, j: max(abs(i - goal[0]), abs(j - goal[1])), 4000, None, stamp)
                if path and len(path) < 120:
                    pts = [lay.xy(i, j) for i, j in simplify(path)]
                    pts[0], pts[-1] = (x, y), (px, py)
                    self.track(pts, 0, w, net)
                    self.via(px, py, kind, net)
                    return (px, py, kind)
        if role == "gnd":
            # ground: join a neighbouring ground ball or ground via on L10 (Rockchip's "#" pattern
            # of ground traces on top, HSPCB p. 26), nearest first
            near = sorted((math.hypot(c[0] - x, c[1] - y), c) for c in self.L[0].circles
                          if c[3] == net and 1e-6 < math.hypot(c[0] - x, c[1] - y) < 0.95)
            for wd in (W_PWR, W):
                for _, c in near:
                    if self.dogbone_fits(x, y, c[0], c[1], wd, net):
                        self.track([(x, y), (c[0], c[1])], 0, wd, net)
                        self.result.setdefault("ground_joined_on_L10", []).append(b)
                        return (c[0], c[1], "shared")
        if role in ("gnd", "pwr"):
            kind = "mvg" if role == "gnd" else "th"
            for px, py in self.broad_sites(x, y, 1.4):
                if not self.via_fits(px, py, kind, net):
                    continue
                if self.dogbone_to(x, y, px, py, W, net, 8000):
                    self.via(px, py, kind, net)
                    self.result.setdefault("routed_dogbones", []).append(b)
                    return (px, py, kind)
        # last resort: microvia in the pad (counted; the study reports it)
        kind = "mvg" if role == "gnd" else ("th" if role == "pwr" else "mv2")
        if self.via_fits(x, y, kind, net):
            self.via(x, y, kind, net)
            self.result["via_in_pad"].append(b)
            return (x, y, kind)
        return None
