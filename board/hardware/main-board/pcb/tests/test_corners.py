"""The board's rounded corners (geometry.py): the radius from the case envelope, concentric with the cavity, and
the area a part may not take in each corner (placement mask, PCB-B-01 check)."""

import math
import os
import sys
import tomllib
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

import checks  # noqa: E402
import geometry as g  # noqa: E402

ENVELOPE = os.path.join(HERE, *[os.pardir] * 5, "product", "records", "envelope.toml")


class Radius(unittest.TestCase):
    def test_concentric_with_the_cavity(self):
        with open(ENVELOPE, "rb") as fh:
            case = tomllib.load(fh)["case"]
        self.assertAlmostEqual(g.CORNER_R, case["corner_radius_mm"] - case["wall_mm"] - case["board_clearance_mm"])
        self.assertAlmostEqual(g.CORNER_R, 3.3)
        self.assertEqual((g.WALL, g.CLEARANCE), (case["wall_mm"], case["board_clearance_mm"]))


class Inside(unittest.TestCase):
    def test_points_in_a_corner(self):
        cx, cy = g.HX - g.CORNER_R, g.HY - g.CORNER_R
        self.assertFalse(g.inside_outline(g.HX - 0.01, g.HY - 0.01))
        self.assertTrue(g.inside_outline(0.0, 0.0))
        d = (g.CORNER_R - 0.05) / math.sqrt(2)
        self.assertTrue(g.inside_outline(cx + d, cy + d))
        self.assertFalse(g.inside_outline(cx + d, cy + d, margin=0.3))
        self.assertTrue(g.inside_outline(-g.HX + 0.1, 0.0))      # on a straight edge, away from the corners

    def test_corner_cut_covers_everything_outside(self):
        m = 0.35
        rects = g.corner_cut_rects(m)
        self.assertEqual(len({(r[0] > 0, r[1] > 0) for r in rects}), 4)
        step = 0.05
        for i in range(int(g.CORNER_R / step)):
            for j in range(int(g.CORNER_R / step)):
                x, y = g.HX - g.CORNER_R + i * step, g.HY - g.CORNER_R + j * step
                if not g.inside_outline(x, y, m):
                    self.assertTrue(any(r[0] <= x <= r[2] and r[1] <= y <= r[3] for r in rects), (x, y))

    def test_rect_in_outline(self):
        self.assertTrue(g.rect_in_outline((-1, -1, 1, 1), 0.3))
        self.assertFalse(g.rect_in_outline((g.HX - 1.2, g.HY - 1.2, g.HX - 0.4, g.HY - 0.4), 0.3))


class Check(unittest.TestCase):
    def test_a_courtyard_in_a_corner_is_a_b01_finding(self):
        placed = {"C1": {"side": "F", "zone": "CORE", "rect": (g.HX - 1.2, g.HY - 1.2, g.HX - 0.4, g.HY - 0.4)},
                  "J1": {"side": "F", "zone": "CORE", "rect": (-g.HX + 0.1, -g.HY, -g.HX + 1.0, -g.HY + 1.0)},
                  "J2": {"side": "F", "zone": "CORE", "rect": (0.0, -g.HY - 0.2, 1.0, -g.HY + 1.0)}}
        f = [(r, ref) for r, ref, _ in checks.edge_findings(placed)]
        self.assertIn(("PCB-B-01", "C1"), f)
        self.assertNotIn(("PCB-B-01", "J1"), f)    # an edge part's courtyard margin may cross the arc
        self.assertIn(("PCB-B-01", "J2"), f)       # but never leave the board


if __name__ == "__main__":
    unittest.main()
