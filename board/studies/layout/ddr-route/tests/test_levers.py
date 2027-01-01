"""levers.py: each case sets the rules it names and leaves the defaults behind; real_move moves only what lies
between the corridor and the frame wall.

Run from this folder: python3 -m unittest discover tests
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import flow  # noqa: E402
import levers  # noqa: E402
import router as R  # noqa: E402


class Rules(unittest.TestCase):
    def tearDown(self):
        levers.rules()
        flow.EXTRA[:] = []

    def test_v3_spacing_factor(self):
        levers.rules(l4_k=2.0)
        self.assertAlmostEqual(R.RULES[(1, "O", "se")][1], 0.205)

    def test_v4_layers(self):
        levers.rules(inner=levers.V4_L6, extra=(levers.V4_L4,))
        self.assertAlmostEqual(R.RULES[(1, "O", "se")][0], 0.0795)
        self.assertAlmostEqual(R.RULES[(1, "O", "se")][1], 3 * 0.0795)
        self.assertEqual(flow.EXTRA, [(1, (0.0905, 3 * 0.0905))])

    def test_default_is_v3_at_3w(self):
        levers.rules()
        self.assertAlmostEqual(R.RULES[(1, "O", "se")][1], 3 * 0.1025)
        self.assertEqual(flow.EXTRA, [])

    def test_every_case_names_a_stack(self):
        for name, case in levers.CASES.items():
            self.assertIn(case[0], ("v3", "v4"), name)
            self.assertTrue(name.startswith(case[0]), name)


class RealMove(unittest.TestCase):
    def test_moves_inside_the_band_and_drops_pads_past_the_wall(self):
        d = {"obstacles": [
            {"what": "pad U2101", "kind": "circle", "geom": [115.0, 80.0, 0.1], "layer": 0, "net": "a"},
            {"what": "pad C1", "kind": "circle", "geom": [112.0, 80.0, 0.1], "layer": 0, "net": "b"},
            {"what": "pad U4101", "kind": "circle", "geom": [126.0, 80.0, 0.1], "layer": 0, "net": "c"},
            {"what": "pad C2", "kind": "circle", "geom": [100.0, 80.0, 0.1], "layer": 0, "net": "d"}],
            "dram_balls": [[115.0, 80.0]], "ends": {"n": {"dram": [[115.0, 80.0]], "soc": [[100.0, 80.0]]}},
            "dram_at": [115.0, 80.0]}
        v = flow.real_move(d, 4.5)
        xs = {o["what"]: o["geom"][0] for o in v["obstacles"]}
        self.assertEqual(xs, {"pad U2101": 119.5, "pad C1": 116.5, "pad C2": 100.0})
        self.assertEqual(v["dram_at"][0], 119.5)
        self.assertEqual(d["obstacles"][0]["geom"][0], 115.0)


if __name__ == "__main__":
    unittest.main()
