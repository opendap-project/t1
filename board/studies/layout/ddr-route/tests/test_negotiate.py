"""The negotiation's invariants on small synthetic boards: two routes see each other alike, a pair's hug band is
legal, and nets that must share a channel in turn settle in a few iterations.

Run from this folder: python3 -m unittest discover tests
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import router as R  # noqa: E402
import run  # noqa: E402

L6 = R.LAYER_NAMES[0]


def soft(b, net, kind, pts, width):
    """A negotiated route's copper on L6, stamped soft; its centre-line cells as a path."""
    tracks = [{"net": net, "layer": L6, "width_mm": width, "points": pts}]
    objs = R.obstacles_of(tracks, [], net, kind, b)
    for o in objs:
        b.stamp(o, 1, soft=True)
    (x1, y1), (x2, y2) = pts
    n = int(max(abs(x2 - x1), abs(y2 - y1)) / R.S)
    path = [(0, *b.cell(x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n)) for k in range(n + 1)]
    return objs, path


def conflicts(b, kind, objs, path):
    for o in objs:
        b.stamp(o, -1, soft=True)
    occ, vocc = b.occupancy(kind)
    for o in objs:
        b.stamp(o, 1, soft=True)
    return len(R.path_conflicts(path, occ, vocc)[0])


class Symmetry(unittest.TestCase):
    def test_an_escape_track_and_an_outside_track_see_each_other_alike(self):
        # L6: E 0.08 / 0.0762, O SE 0.188 / 0.376; they clash when the centres are closer than
        # max(0.0762, 0.376) + 0.04 + 0.094 + EPS = 0.514 mm
        for off in (0.25, 0.35, 0.45, 0.55, 0.65):
            b = R.Board((0, 0, 3, 2), [(0, 0, 1.5, 2)], [(0, (0, 0, 3, 2))])
            a = soft(b, "A", "se", [[1.45, 0.3], [1.45, 1.7]], 0.08)
            c = soft(b, "B", "se", [[1.45 + off, 0.3], [1.45 + off, 1.7]], 0.188)
            seen_by_a, seen_by_b = conflicts(b, "se", *a) > 0, conflicts(b, "se", *c) > 0
            self.assertEqual(seen_by_a, seen_by_b, off)
            self.assertEqual(seen_by_a, off < 0.514, off)

    def test_a_single_ended_track_and_a_pair_see_each_other_alike(self):
        for off in (0.50, 0.55, 0.575, 0.625, 0.70):      # on the grid, as routed copper is
            b = R.Board((0, 0, 3, 2), [], [(0, (0, 0, 3, 2))])
            a = soft(b, "A", "se", [[1.0, 0.3], [1.0, 1.7]], 0.188)
            c = soft(b, "P", "pair", [[1.0 + off, 0.3], [1.0 + off, 1.7]], 0.1355)
            self.assertEqual(conflicts(b, "se", *a) > 0, conflicts(b, "pair", *c) > 0, off)


class PairHug(unittest.TestCase):
    def test_the_zero_cost_band_never_breaks_the_partner(self):
        for li_rect, esc in (((0, 0, 3, 2), []), ((0, 0, 3, 2), [(0, 0, 3, 2)])):
            b = R.Board(li_rect, esc, [(0, li_rect)])
            width = R.RULES[(0, "E" if esc else "O", "pair")][0]
            objs, _ = soft(b, "DQS_P", "pair", [[0.5, 1.0], [2.5, 1.0]], width)
            occ, _v = b.occupancy("pair", objs)
            zero = b.hug(objs, run.HUG)[0] == 0
            self.assertGreater(int(zero.sum()), 0)
            self.assertEqual(int((zero & (occ[0] > 0)).sum()), 0)


def job(b, net, start, goal):
    si, sj = b.cell(*start)
    gi, gj = b.cell(*goal)
    return dict(net=net, kind="se", partner=None, forbid=None,
                starts=[(0, si + a, sj + c) for a in (-1, 0, 1) for c in (-1, 0, 1)],
                goals={(0, gi, gj)}, g=[goal[0], goal[1], 0.1, "1"], gcell=(gi, gj), win=(0, 0, b.nx, b.ny))


class Convergence(unittest.TestCase):
    def test_three_nets_through_a_gap_for_two_settle_within_five_iterations(self):
        # L6 outside the escape areas: a centre keeps 0.474 mm from a wall and 0.568 mm from another centre, so
        # the 1.6 mm gap A takes two tracks; the third must go round through gap B
        b = R.Board((0, 0, 6, 6), [], [(0, (0, 0, 6, 6))])
        for r in ((2.5, 0, 3.0, 1.2), (2.5, 2.8, 3.0, 3.6), (2.5, 5.2, 3.0, 6)):
            b.add(R.Obstacle(0, "rect", r, "GND"))
        prepared = [job(b, n, (0.4, y), (5.6, y)) for n, y in (("N1", 1.4), ("N2", 2.0), ("N3", 2.6))]
        lines = []
        res = run.negotiate(b, prepared, iterations=8, log=lines.append)
        self.assertEqual(res["clash"], {}, lines)
        self.assertEqual(sorted(res["routes"]), ["N1", "N2", "N3"])
        self.assertLessEqual(res["iterations"], 5, lines)
        self.assertGreater(res["iterations"], 1, "the fixture must start in conflict")


if __name__ == "__main__":
    unittest.main()
