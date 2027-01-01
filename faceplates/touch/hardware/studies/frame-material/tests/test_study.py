# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""The frame-material study: geometry, the thread model by hand, and the verdicts."""

import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import study  # noqa: E402


class StudyTest(unittest.TestCase):
    def setUp(self):
        self.c = study.load()

    def test_wall_round_the_tap_bore(self):
        self.assertAlmostEqual(study.wall(self.c), 1.1)

    def test_strip_force_by_hand(self):
        m = {"yield_mpa": 100}
        self.assertAlmostEqual(study.strip_force(self.c, m, 2.0), 0.6 * 100 * math.pi * 2 * 2 * 0.5)

    def test_proof_load_of_an_a2_70_m2(self):
        self.assertAlmostEqual(study.proof_load(self.c), 450 * 2.07)

    def test_the_pc_family_thread_is_torque_limited(self):
        """PC and PC-GF need more engagement than the anchors have to carry the screw's proof load."""
        for m in self.c["material"]:
            if m["key"] in ("pc", "pc-gf10", "pc-abs"):
                self.assertGreater(study.matched_length(self.c, m), self.c["design"]["min_engagement_mm"], m["key"])

    def test_a_fail_in_any_column_rejects(self):
        rows = {r["key"]: r for r in (study.evaluate(self.c, m) for m in self.c["material"])}
        self.assertEqual(rows["al6061"]["verdict"], "fail")       # the antenna's non-metallic top band
        self.assertEqual(rows["pa66-gf30"]["verdict"], "fail")    # finish: another family from the PC core
        self.assertEqual(rows["pc-abs"]["verdict"], "fail")       # creep under the standing preload

    def test_the_chosen_candidate(self):
        _, rows = study.report(self.c)
        self.assertEqual(rows[0]["key"], "pc-gf10")
        self.assertEqual(rows[0]["verdict"], "pass")

    def test_frame_depth(self):
        self.assertAlmostEqual(study.frame_depth(self.c), 0.7 + 1.0 + 0.3)

    def test_the_screw_limit(self):
        self.assertAlmostEqual(study.screw_limit_torque(self.c), 0.2 * 450 * 2.07 * 2 / 1000)

    def test_joint_verdicts(self):
        rows = {o["key"]: study.joint(self.c, o) for o in self.c["option"]}
        self.assertEqual(rows["tapped"]["verdict"], "fail")
        self.assertFalse(rows["tapped"]["checks"]["hand"])          # a precision screwdriver strips it
        self.assertFalse(rows["forming"]["checks"]["hand"])
        self.assertFalse(rows["deep"]["checks"]["stack"])           # the frame under the display grows
        self.assertFalse(rows["insert"]["checks"]["wall"])          # no wall round an insert in a 3.8 mm boss
        nut = rows["nut"]
        self.assertEqual(nut["verdict"], "pass")
        self.assertEqual(nut["weakest"], "nut")                     # ISO 3506-2 class 035 thin nut, below the screw
        self.assertGreaterEqual(nut["margin"], 3.0)

    def test_the_chosen_joint(self):
        _, rows = study.joint_report(self.c)
        self.assertEqual(rows[0]["key"], "nut")

    def test_results_current(self):
        self.assertEqual(study.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
