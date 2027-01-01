"""Fixture tests of cuts.py: the cut verdicts and the strip-exit cut, the blind spot the S2 run found.

Run from this folder: python3 -m unittest discover tests
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import cuts  # noqa: E402
import run  # noqa: E402

# a strip 1.7 mm tall between an escape area's top (y 0) and a land on L6 at y -1.9, 17.5 mm long (the RK3566 area's width), ending at x 17.5
LAND = [{"layer": 0, "kind": "seg", "geom": [-1.0, -1.9, 17.5, -1.9, 0.2], "net": "GND"}]
EXITS = [(0.0, -1.9), (17.5, -1.9), (17.5, -0.01)]      # along the land's centre line, then down its end


class Verdicts(unittest.TestCase):
    def test_over_tight_ok(self):
        self.assertEqual(cuts.status(33, 30), "OVER")
        self.assertEqual(cuts.status(33, 55), "TIGHT")
        self.assertEqual(cuts.status(33, 222), "ok")


class StripExits(unittest.TestCase):
    def test_the_land_closes_l6(self):
        """Across the land, L6 carries nothing: only the strip's end, 1.7 mm at PCB-I-05 (2W), takes L6 tracks."""
        l6, _ = cuts.capacity(LAND, [], 0, EXITS)
        self.assertLessEqual(l6, 3)

    def test_the_exits_of_this_geometry_are_tight_for_33_nets(self):
        """The cut the table lacked: 33 nets against the exits of the strip outside the escape area."""
        have = sum(cuts.capacity(LAND, [], li, EXITS)[0] for li in (0, 1))
        self.assertEqual(cuts.status(33, have), "TIGHT", have)

    def test_the_board_table_has_the_strip_exits_when_b_leaves_by_the_top(self):
        """With the channels split at the SoC area's top edge, channel B's only way out is the strip."""
        import inspect
        self.assertIn("strip exits (channel B, frame land and strip end)", inspect.getsource(cuts.cuts))
        self.assertIn("run.SPLIT_Y <= soc[1]", inspect.getsource(cuts.cuts))


if __name__ == "__main__":
    unittest.main()
