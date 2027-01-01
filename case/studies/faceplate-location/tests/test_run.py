# SPDX-FileCopyrightText: 2027 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""The faceplate location study: the rigid-body stack, the edge option's contact, the choice and results current."""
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

    def test_the_posts_are_chosen(self):
        res, chosen = run.evaluate(self.c)
        self.assertEqual(chosen["key"], "d-core-posts")
        self.assertEqual(chosen["parts"], 0)

    def test_the_sleeves_never_pass(self):
        res, _ = run.evaluate(self.c)
        sleeves = next(r for r in res if r["key"] == "c-sleeves")
        self.assertIsNone(sleeves["scales"]["production"]["needed_mm"])

    def test_results_current(self):
        self.assertEqual(run.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
