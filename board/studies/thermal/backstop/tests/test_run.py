# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""The backstop sizing (python3 -m unittest discover -s tests, from this folder)."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import run  # noqa: E402


class Sizing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = run.load()

    def test_ntc_round_trip(self):
        r = run.ntc_r(58.0, 100000, 4250)
        self.assertAlmostEqual(run.ntc_t(r, 100000, 4250), 58.0, places=6)
        self.assertAlmostEqual(run.ntc_r(25.0, 100000, 4250), 100000, places=3)

    def test_thresholds_by_hand(self):
        """OUT low: the reference is vcc (R2 || Rh) / (R1 + R2 || Rh); the NTC equals Rtop vref / (vcc - vref)."""
        k = self.c["chosen"]
        p = k["r2_ohm"] * k["rh_ohm"] / (k["r2_ohm"] + k["rh_ohm"])
        vref = 3.3 * p / (k["r1_ohm"] + p)
        rntc = k["rtop_ohm"] * vref / (3.3 - vref)
        t = 1 / (1 / 298.15 + math.log(rntc / 100000) / 4250) - 273.15
        trip, release = run.thresholds(self.c, k["rtop_ohm"], k["r1_ohm"], k["r2_ohm"], k["rh_ohm"])
        self.assertAlmostEqual(trip, t, places=6)
        self.assertLess(release, trip)

    def test_corners_cover_every_axis(self):
        self.assertEqual(len(list(run.corners(self.c))), 2 ** 8)

    def test_the_chosen_values_pass_inside_the_window(self):
        r = next(x for x in run.rows(search_all=False) if x["chosen"])
        w, e = r["window"], r["evaluation"]
        self.assertLess(w["governed_max_c"], w["ts1_min_c"])
        self.assertTrue(e["pass"], e)
        self.assertGreater(e["trip_min_c"], w["governed_max_c"])
        self.assertLessEqual(e["trip_max_c"], w["ts1_min_c"])
        self.assertLess(e["draw_25c_ua"], 50)

    def test_the_chosen_values_cover_a_wider_ntc_b_tolerance(self):
        """The NTC's values are UNVERIFIED: the chosen set must still pass at twice the B25/50 tolerance assumed."""
        r = next(x for x in run.rows(search_all=False) if x["chosen"])
        s = {x["b_tol"]: x for x in r["ntc_sensitivity"]}
        self.assertTrue(s[0.02]["pass"], s[0.02])
        self.assertLess(s[0.02]["margin_c"], r["evaluation"]["margin_c"])


if __name__ == "__main__":
    unittest.main()
