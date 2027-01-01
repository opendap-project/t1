# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""Fixture tests of the 8-layer candidate study (standard library; `odw stackup` is not run here)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import study  # noqa: E402


class Candidates(unittest.TestCase):
    def setUp(self):
        self.inp = study.inputs()
        self.stacks = {k: study.load_toml(p) for k, p in study.stack_files(self.inp).items()}

    def test_v3_reads_as_its_spec_gives_it(self):
        f = study.facts(self.stacks["v3"], self.inp)
        self.assertEqual(f["layers"], 6)
        self.assertAlmostEqual(f["finished_mm"], 1.046)
        self.assertEqual(f["distances"]["L1-L3"], 235.0)

    def test_every_candidate_has_eight_layers_and_fits_the_z_budget(self):
        for c in self.inp["candidate"]:
            f = study.facts(self.stacks[c["key"]], self.inp)
            self.assertEqual(f["layers"], 8, c["key"])
            self.assertTrue(study.verdicts(f, self.inp)["thickness"], (c["key"], f))

    def test_every_impedance_track_is_at_or_above_the_fab_floor(self):
        for key, st in self.stacks.items():
            for cl in st["class"]:
                self.assertIn("width_um", cl, (key, cl["name"]))
                self.assertGreaterEqual(cl["width_um"], self.inp["budget"]["track_floor_um"], (key, cl["name"]))

    def test_rf_grounds_sit_where_pcb_r_03_wants_them(self):
        for c in self.inp["candidate"]:
            d = study.facts(self.stacks[c["key"]], self.inp)["distances"]
            for pair in ("L1-L3", "L8-L6"):
                self.assertTrue(230 <= d[pair] <= 240, (c["key"], pair, d[pair]))

    def test_the_plane_pair_is_kept_only_where_the_candidate_says_so(self):
        p = study.facts(self.stacks["8-P"], self.inp)["distances"]
        self.assertLessEqual(p["L2-L3"], 90)
        self.assertNotIn("L2-L3", study.facts(self.stacks["8-D"], self.inp)["distances"])

    def test_a_stack_over_the_budget_fails(self):
        st = study.load_toml(study.stack_files(self.inp)["8-D"])
        st["layer"][0]["thickness_um"] += 100
        self.assertFalse(study.verdicts(study.facts(st, self.inp), self.inp)["thickness"])


if __name__ == "__main__":
    unittest.main()
