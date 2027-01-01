# SPDX-FileCopyrightText: 2027 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""The faceplate location tool: the rigid-body stack, the edge option's contact, the board's insertion, the choice and
the results current."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import run  # noqa: E402


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = run.load()
        cls.opt = {o["key"]: o for o in cls.c["option"]}
        cls.proto = cls.c["process"]["prototype"]

    def test_a_point_between_the_locators_takes_their_errors_in_proportion(self):
        o = dict(self.opt["d-core-posts"])
        a, span, (t, c2), ea, eb = run.chain(self.c, o, self.proto)
        mid = ((o["a_mm"][0] + o["b_mm"][0]) / 2, (o["a_mm"][1] + o["b_mm"][1]) / 2)
        w, _ = run.offset(self.c, o, self.proto, mid, 0, wall=False)
        frame = run.feature(self.proto, span / 2)
        self.assertAlmostEqual(w, 0.5 * (t + ea[0]) + 0.5 * (c2 + eb[0]) + frame, places=9)

    def test_the_edge_option_rests_on_a_wall(self):
        self.assertTrue(run.gap(self.c, self.opt["a-edge"], self.proto)["touches"])

    def test_a_tighter_feature_tolerance_never_widens_the_gap(self):
        for o in self.c["option"]:
            loose = run.gap(self.c, o, dict(self.proto, feature_mm=0.1))["worst"]
            tight = run.gap(self.c, o, dict(self.proto, feature_mm=0.05))["worst"]
            self.assertLessEqual(tight, loose, o["key"])

    def test_the_fit_pads_are_chosen(self):
        res, chosen = run.evaluate(self.c)
        self.assertEqual(chosen["key"], "f-fit-pads")
        self.assertEqual(chosen["parts"], 0)
        self.assertFalse(chosen["board_change"])
        self.assertTrue(all(v is not False for v, _ in chosen["build"].values()))

    def test_the_grooves_thin_the_wall_open_the_rim_and_break_in_a_drop(self):
        res, _ = run.evaluate(self.c)
        e = next(r for r in res if r["key"] == "e-wall-grooves")["build"]
        self.assertFalse(e["wall"][0])
        self.assertFalse(e["rim"][0])
        self.assertFalse(e["shock"][0])

    def test_the_board_passes_the_pads_and_a_taller_pad_blocks_it(self):
        o = dict(self.opt["f-fit-pads"])
        prod = dict(self.c["process"]["production"], feature_mm=0.05)
        self.assertTrue(run.buildable(self.c, o, prod)["insertion"][0])
        o["pad_mm"] = [3.0, 0.3]
        self.assertFalse(run.buildable(self.c, o, prod)["insertion"][0])

    def test_the_fit_closes_at_the_worst_and_the_land_takes_it(self):
        o = self.opt["f-fit-pads"]
        prod = dict(self.c["process"]["production"], feature_mm=0.05)
        worst, rss = run.fit_close(self.c, o, prod)
        self.assertAlmostEqual(worst, -0.15, places=9)
        self.assertAlmostEqual(rss, -0.05, places=9)
        self.assertLessEqual(-worst, o["land"]["slot_mm"])
        force, strain = run.land(o, o["land"]["slot_mm"])
        self.assertLessEqual(strain, o["land_strain_max"])
        self.assertLess(force, 1.0)
        self.assertTrue(run.buildable(self.c, o, prod)["fit"][0])

    def test_a_fit_floats_half_its_clearance_at_the_centre(self):
        o = self.opt["f-fit-pads"]
        w, _ = run.fit_offset(self.c, o, self.proto, (0.0, 0.0), 0, wall=False)
        fw, _ = run.fit_clearance(self.c, o, self.proto, 0)
        near = min((m for m, ax in run.pad_sites(self.c, o) if ax == 0), key=lambda m: math.hypot(*m))
        self.assertAlmostEqual(w, fw / 2 + run.feature(self.proto, math.hypot(*near)), places=9)

    def test_posts_over_the_board_need_notches_in_it(self):
        self.assertTrue(run.blocks_board(self.c, self.opt["d-core-posts"]))
        self.assertFalse(run.blocks_board(self.c, self.opt["e-wall-grooves"]))
        self.assertFalse(run.blocks_board(self.c, self.opt["b-pins"]))

    def test_the_along_line_locator_sets_y_at_its_own_height(self):
        o = self.opt["e-wall-grooves"]
        a, span, (t, _), ea, eb = run.chain(self.c, o, self.proto)
        w, _ = run.offset(self.c, o, self.proto, tuple(o["c_mm"]), 1, wall=False)
        ec = run.feature(self.proto, math.hypot(*o["c_mm"]))
        self.assertAlmostEqual(w, t + ec + run.feature(self.proto, 0.0), places=9)

    def test_the_sleeves_never_pass(self):
        res, _ = run.evaluate(self.c)
        sleeves = next(r for r in res if r["key"] == "c-sleeves")
        self.assertIsNone(sleeves["scales"]["production"]["needed_mm"])

    def test_results_current(self):
        self.assertEqual(run.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
