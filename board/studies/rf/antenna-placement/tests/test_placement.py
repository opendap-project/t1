# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""Fixture tests of the antenna-placement study: the grids, the antenna on the wall and the distance always; the NEC-2
solver when PyNEC is installed (uv run --project board/studies/rf/antenna-placement)."""

import importlib.util
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import placement  # noqa: E402

HAVE_NEC = importlib.util.find_spec("PyNEC") is not None


class Geometry(unittest.TestCase):
    def setUp(self):
        self.inp, self.ainp = placement.load()

    def test_a_grid_has_every_cell_edge_once(self):
        segs = placement.rect_segments((0, 0, 0), (8, 0, 0), (0, 4, 0), 4.0)
        self.assertEqual(len(segs), 2 * 2 + 3 * 1)          # 2 x 1 cells: 2 lines of 2 along x, 3 lines of 1 along y

    def test_a_box_shares_its_edges(self):
        inp = {"box": [{"x_mm": [0, 4], "y_mm": [0, 4], "z_mm": [0, 4], "conductivity_s_per_m": 1.0,
                        "spacing_mm": 4.0}]}
        (segs, _, _), = placement.metal_segments(inp, 0.0)
        self.assertEqual(len(segs), 12)                       # a cube of one cell: its 12 edges, none twice

    def test_the_pullback_moves_only_the_board(self):
        a = placement.metal_segments(self.inp, 0.0)
        b = placement.metal_segments(self.inp, 4.0)
        top = lambda segs: max(max(p[1], q[1]) for p, q in segs)  # noqa: E731
        self.assertAlmostEqual(top(a[0][0]) - top(b[0][0]), 4.0)
        self.assertEqual(a[1][0], b[1][0])

    def test_the_antenna_lies_on_the_wall_in_its_area(self):
        a = self.ainp["antenna"]
        h = a["footprint_height_mm"] - a["strip_width_mm"]
        for zc in self.inp["sweep"]["z_centre_mm"]:
            wires = placement.antenna_segments("meander", h, (0.0, zc), self.inp, self.ainp)
            ys = {p[1] for w in wires for p in w[:2]}
            self.assertEqual(ys, {self.inp["antenna"]["plane_y_mm"]})
            zs = [p[2] for w in wires for p in w[:2]]
            lo, hi = self.inp["antenna"]["wall_z_mm"]
            self.assertGreaterEqual(min(zs) - a["strip_width_mm"] / 2, lo - 1e-9)
            self.assertLessEqual(max(zs) + a["strip_width_mm"] / 2, hi + 1e-9)

    def test_the_distance_to_the_board(self):
        d = placement.board_distance((0.0, -1.0), 0.0, "meander", 6.0, self.inp, self.ainp)
        board_z = next(p["z_mm"] for p in self.inp["plate"] if p.get("pullback"))
        self.assertAlmostEqual(d, math.hypot(46.2 - 45.8, board_z - (-1.0 + 3.0 + 1.0)))
        self.assertGreater(placement.board_distance((0.0, -1.0), 4.0, "meander", 6.0, self.inp, self.ainp), d)


@unittest.skipUnless(HAVE_NEC, "PyNEC not installed (uv run --project board/studies/rf/antenna-placement)")
class Solver(unittest.TestCase):
    def setUp(self):
        self.inp, self.ainp = placement.load()

    def test_free_space_matches_the_metal_study(self):
        f0 = 2441.75
        p = placement.stand.tune("dipole", self.ainp, f0)
        r, q, eff = placement.measure("dipole", p, (0.0, 0.0), 0.0, f0, self.inp, self.ainp, metal=False)
        self.assertTrue(60 < r < 80, r)
        self.assertAlmostEqual(eff, 1.0)
        self.assertAlmostEqual(q, placement.stand.q_factor("dipole", p, self.ainp, f0), places=3)

    def test_the_metal_lowers_the_resistance(self):
        f0 = 2441.75
        p = placement.stand.tune("dipole", self.ainp, f0)
        z_free = placement.solve(f0, "dipole", p, (0.0, -3.5), 0.0, self.inp, self.ainp, metal=False)[0]
        z_near = placement.solve(f0, "dipole", p, (0.0, -3.5), 0.0, self.inp, self.ainp)[0]
        self.assertLess(z_near.real, z_free.real)


if __name__ == "__main__":
    unittest.main()
