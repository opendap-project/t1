# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""The pocket floor's matrix (python3 -m unittest discover -s tests, from this folder)."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import run  # noqa: E402


class Matrix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.opts = run.load()
        cls.rows = {r["option"]: r for r in run.rows(cls.opts)}

    def test_pc_is_the_reference(self):
        self.assertEqual(self.rows["pc-0.4"]["stiffness_rel"], 1.0)
        self.assertFalse(self.rows["pc-0.4"]["insulated_edges"])

    def test_stiffness_by_hand(self):
        """E t^3 against PC: 70 x 0.027 / (2.3 x 0.064)."""
        self.assertAlmostEqual(self.rows["al5052-0.3"]["stiffness_rel"], round(70 * 0.3 ** 3 / (2.3 * 0.4 ** 3), 1))

    def test_metal_spreads_heat(self):
        for o in ("al5052-0.3", "ss304-0.2"):
            self.assertGreater(self.rows[o]["budget_held_w"], self.rows["pc-0.4"]["budget_held_w"])

    def test_a_thick_metal_floor_fails_the_stack(self):
        opts = copy.deepcopy(self.opts)
        opts["option"] = [o for o in opts["option"] if o["id"] in ("pc-0.4", "al5052-0.3")]
        opts["option"][1]["thickness_mm"] = 0.4
        r = {x["option"]: x for x in run.rows(opts)}
        self.assertFalse(r["al5052-0.3"]["stack_pass"])


if __name__ == "__main__":
    unittest.main()
