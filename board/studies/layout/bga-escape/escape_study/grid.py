"""The routing grid: per-layer occupancy (circles and segments), distances, A* and path simplification."""

import heapq
import math

import numpy as np

from .config import C, EPS, HOLE_CU_IN, HOLE_CU_OUT, S, W
from .shapes import touch_width  # noqa: F401  study.py imports it from here


class Layer:
    """Exact geometry per copper layer plus a rasterised map of forbidden track centres."""

    def __init__(self, idx, x0, y0, nx, ny):
        self.idx = idx
        self.x0, self.y0, self.nx, self.ny = x0, y0, nx, ny
        self.block = np.zeros((ny, nx), dtype=np.int16)
        self.circles = []   # (x, y, r, net, hole_r, mech); hole_r -1 marks a pad
        self.segs = []      # (x1, y1, x2, y2, w, net)
        self.cb = {}        # circle buckets, 0.5 mm

    def near_circles(self, x, y, reach=1.2):
        k = int(math.ceil(reach / 0.5))
        bx, by = int(math.floor(x / 0.5)), int(math.floor(y / 0.5))
        for i in range(bx - k, bx + k + 1):
            for j in range(by - k, by + k + 1):
                for c in self.cb.get((i, j), ()):
                    yield c

    def cell(self, x, y):
        return int(round((x - self.x0) / S)), int(round((y - self.y0) / S))

    def xy(self, i, j):
        return self.x0 + i * S, self.y0 + j * S

    def _stamp_circle(self, x, y, R, sign):
        i0, i1 = int((x - R - self.x0) / S) - 1, int((x + R - self.x0) / S) + 2
        j0, j1 = int((y - R - self.y0) / S) - 1, int((y + R - self.y0) / S) + 2
        i0, j0 = max(i0, 0), max(j0, 0)
        i1, j1 = min(i1, self.nx), min(j1, self.ny)
        if i0 >= i1 or j0 >= j1:
            return
        xs = self.x0 + np.arange(i0, i1) * S
        ys = self.y0 + np.arange(j0, j1) * S
        d2 = (xs[None, :] - x) ** 2 + (ys[:, None] - y) ** 2
        self.block[j0:j1, i0:i1] += sign * (d2 < R * R).astype(np.int16)

    def _stamp_seg(self, x1, y1, x2, y2, R, sign):
        i0 = int((min(x1, x2) - R - self.x0) / S) - 1
        i1 = int((max(x1, x2) + R - self.x0) / S) + 2
        j0 = int((min(y1, y2) - R - self.y0) / S) - 1
        j1 = int((max(y1, y2) + R - self.y0) / S) + 2
        i0, j0 = max(i0, 0), max(j0, 0)
        i1, j1 = min(i1, self.nx), min(j1, self.ny)
        if i0 >= i1 or j0 >= j1:
            return
        xs = self.x0 + np.arange(i0, i1) * S
        ys = self.y0 + np.arange(j0, j1) * S
        X, Y = np.meshgrid(xs, ys)
        dx, dy = x2 - x1, y2 - y1
        L2 = dx * dx + dy * dy
        t = np.zeros_like(X) if L2 == 0 else np.clip(((X - x1) * dx + (Y - y1) * dy) / L2, 0, 1)
        d2 = (X - x1 - t * dx) ** 2 + (Y - y1 - t * dy) ** 2
        self.block[j0:j1, i0:i1] += sign * (d2 < R * R).astype(np.int16)

    def circle_R(self, r, hole_r, mech, inner):
        R = r + C
        if mech:
            R = max(R, hole_r + (HOLE_CU_IN if inner else HOLE_CU_OUT))
        return R + W / 2 + EPS

    def add_circle(self, x, y, r, net, hole_r=0.0, mech=False, inner=False):
        c = (x, y, r, net, hole_r, mech)
        self.circles.append(c)
        self.cb.setdefault((int(math.floor(x / 0.5)), int(math.floor(y / 0.5))), []).append(c)
        self._stamp_circle(x, y, self.circle_R(r, hole_r, mech, inner), 1)
        return c

    def del_circle(self, c, inner):
        self.circles.remove(c)
        self.cb[(int(math.floor(c[0] / 0.5)), int(math.floor(c[1] / 0.5)))].remove(c)
        self.remove_circle_stamp(c, inner, -1)

    def remove_circle_stamp(self, c, inner, sign):
        x, y, r, net, hole_r, mech = c
        self._stamp_circle(x, y, self.circle_R(r, hole_r, mech, inner), sign)

    def add_seg(self, x1, y1, x2, y2, w, net):
        q = (x1, y1, x2, y2, w, net)
        self.segs.append(q)
        self._stamp_seg(x1, y1, x2, y2, w / 2 + C + W / 2 + EPS, 1)
        return q

    def del_seg(self, q):
        self.segs.remove(q)
        self._stamp_seg(q[0], q[1], q[2], q[3], q[4] / 2 + C + W / 2 + EPS, -1)


def seg_seg_dist(a, b):
    (x1, y1, x2, y2), (x3, y3, x4, y4) = a, b
    def ccw(ax, ay, bx, by, cx, cy):
        return (cx - ax) * (by - ay) - (bx - ax) * (cy - ay)
    d1, d2 = ccw(x3, y3, x4, y4, x1, y1), ccw(x3, y3, x4, y4, x2, y2)
    d3, d4 = ccw(x1, y1, x2, y2, x3, y3), ccw(x1, y1, x2, y2, x4, y4)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return 0.0
    return min(seg_point_dist(x1, y1, x2, y2, x3, y3), seg_point_dist(x1, y1, x2, y2, x4, y4),
               seg_point_dist(x3, y3, x4, y4, x1, y1), seg_point_dist(x3, y3, x4, y4, x2, y2))


def seg_point_dist(x1, y1, x2, y2, px, py):
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
    return math.hypot(px - x1 - t * dx, py - y1 - t * dy)


DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]


def astar(layer, start, is_goal, h, max_expand=400000, window=None, own=()):
    """A* from a cell to any goal cell, avoiding blocked cells. Turn penalty keeps paths straight.
    own: stamps (callables) removed during the search and restored afterwards."""
    for f in own:
        f(-1)
    try:
        blk = layer.block
        si, sj = start
        if window:
            wi0, wj0, wi1, wj1 = window
        else:
            wi0, wj0, wi1, wj1 = 0, 0, layer.nx, layer.ny
        if blk[sj, si] > 0:
            return None
        best = {}
        openq = [(h(si, sj), 0.0, si, sj, -1, None)]
        came = {}
        n = 0
        while openq:
            f, g, i, j, d, parent = heapq.heappop(openq)
            key = (i, j, d)
            if key in came:
                continue
            came[key] = parent
            n += 1
            if n > max_expand:
                return None
            if is_goal(i, j):
                path = []
                k = key
                while k is not None:
                    path.append((k[0], k[1]))
                    k = came[k]
                path.reverse()
                return path
            for nd, (di, dj) in enumerate(DIRS):
                ni, nj = i + di, j + dj
                if ni < wi0 or nj < wj0 or ni >= wi1 or nj >= wj1:
                    continue
                if blk[nj, ni] > 0:
                    continue
                if di and dj and (blk[j, ni] > 0 or blk[nj, i] > 0):
                    continue
                step = 1.4142 if di and dj else 1.0
                turn = 0.0 if d < 0 or d == nd else (0.6 if (nd - d) % 8 in (1, 7) else 3.0)
                ng = g + step + turn
                nk = (ni, nj, nd)
                if nk in came or best.get(nk, 1e18) <= ng:
                    continue
                best[nk] = ng
                heapq.heappush(openq, (ng + h(ni, nj), ng, ni, nj, nd, key))
        return None
    finally:
        for f in own:
            f(1)


def simplify(path):
    if len(path) < 3:
        return path
    out = [path[0]]
    for a, b, c in zip(path, path[1:], path[2:]):
        if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
            out.append(b)
    out.append(path[-1])
    return out
