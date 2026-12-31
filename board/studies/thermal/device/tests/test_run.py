# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""The device thermal model (python3 -m unittest discover -s tests, from this folder)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import network  # noqa: E402
import run  # noqa: E402


class Model(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.thermal = network.engine()
        cls.env, cls.core, cls.model = network.inputs()

    def test_gaps_from_the_stack(self):
        """Board front at the board layer's top (4.8), back at datum A (3.754): 1.3 mm to the display, 1.654 to the
        pocket floor (2.1)."""
        gm = network.geometry(self.env, self.core, self.model)
        self.assertAlmostEqual(gm["gap_front"], 1.3, places=6)
        self.assertAlmostEqual(gm["gap_back"], 1.654, places=6)

    def test_energy_leaves_through_the_outer_faces(self):
        sc = self.model["scenario"][0]
        for pose in run.POSES:
            net, _ = network.network(self.env, self.core, self.model, sc, pose)
            r = self.thermal.solve(net)
            out = sum(q for lid, q in r["q_w"].items() if lid.endswith("-out"))
            self.assertAlmostEqual(out, sum(s["w"] for s in net["sources"]), places=4, msg=pose)

    def test_the_table_pose_is_the_hotter(self):
        sc = next(s for s in self.model["scenario"] if s["id"] == "playback-screen-on")
        held = run.evaluate(self.thermal, self.env, self.core, self.model, sc, "held")
        table = run.evaluate(self.thermal, self.env, self.core, self.model, sc, "table")
        self.assertGreater(table["air_rk809_c"], held["air_rk809_c"])

    def test_no_internal_design_beats_the_isothermal_bound(self):
        b = run.isothermal_bound(self.thermal, self.env, self.core, self.model)
        for pose in run.POSES:
            self.assertLessEqual(run.budget(self.thermal, self.env, self.core, self.model, pose)["w"],
                                 b["w_at_limit"] + 1e-6)

    def test_scenario_totals_add_up(self):
        for sc in self.model["scenario"]:
            self.assertGreater(sc["board"] + sc["battery"] + sc["display"], 0)
        worst = next(s for s in self.model["scenario"] if s["id"] == "t1-083")
        # the basis's terms on the board: TPS2121, charger, HAT path, headphone stage, Wi-Fi, SoC, pre-regulator, audio
        self.assertAlmostEqual(worst["board"], 0.28 + 0.60 + 0.69 + 3.5 + 1.49 + 0.8 + 0.11 + 0.18, places=6)

    def test_governor_thresholds_bound_every_case(self):
        """The threshold is the lowest reading over the poses and the sweep, and the hold power the lowest budget."""
        rows = run.rows()
        g = next(r for r in rows if "governor" in r)
        sweeps = [r for r in rows if "sensitivity" in r]
        self.assertAlmostEqual(g["w_hold"], min(r["w_min"] for r in sweeps), places=3)
        for name, _ in run.SENSORS:
            self.assertLessEqual(g[name]["threshold_c"], g[name]["max_c"])
            self.assertLess(g[name]["threshold_c"], 45.0 + 15)


if __name__ == "__main__":
    unittest.main()
