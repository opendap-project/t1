# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""run.py: the via resistances and the options, on a fixture land and the board's stack-up."""
import math
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import run  # noqa: E402

LAND = '''[footprint]
[[footprint.vias]]
count = [3, 1]
drill = 0.254
[[footprint.vias]]
count = [2, 3]
drill = 0.254
'''


class Run(unittest.TestCase):
    def test_barrel_is_a_copper_tube(self):
        r = run.barrel_r(1.0, 0.2, 0.02)
        area = math.pi * (0.12 ** 2 - 0.1 ** 2) * 1e-6
        self.assertAlmostEqual(r, 1e-3 / (run.K_CU * area), places=6)

    def test_filled_via_is_a_cylinder(self):
        self.assertAlmostEqual(run.filled_r(0.15, 0.1), 0.15e-3 / (run.K_CU * math.pi * 0.05 ** 2 * 1e-6), places=6)

    def test_length_from_the_stackup(self):
        self.assertAlmostEqual(run.l6_to_l5_mm(run.layers()), 0.150, places=4)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.libs = self.tmp.name
        path = os.path.join(self.libs, run.PART)
        os.makedirs(os.path.dirname(path))
        with open(path, "w") as fh:
            fh.write(LAND)

    def tearDown(self):
        self.tmp.cleanup()

    def test_options_read_the_land_and_rank(self):
        rows = run.options(self.libs)
        self.assertEqual(rows[0]["through_vias"], 9)
        rs = [r["r_land_c_per_w"] for r in rows]
        self.assertEqual(rs, sorted(rs, reverse=True))      # more microvias, lower resistance
        self.assertAlmostEqual(rows[0]["r_land_c_per_w"], 2.52, places=2)
        self.assertEqual([r["land_within_share"] for r in rows], [False, True, True, True])

    def test_junction_budget(self):
        row = run.options(self.libs, placed=0)[0]
        self.assertAlmostEqual(row["tj_c"], run.AMBIENT_C + run.P_MAX_W * (run.THETA_JA + row["r_land_c_per_w"]), 1)
        self.assertAlmostEqual(row["margin_c"], run.TJ_MAX_C - row["tj_c"], 1)
        self.assertEqual(row["pass"], row["margin_c"] >= run.MARGIN_C)
        self.assertAlmostEqual(row["ta_max_c"] + run.MARGIN_C, run.AMBIENT_C + row["margin_c"], 1)

    def test_board_counts_microvias_l6_l5_in_the_pad(self):
        pcb = ('(footprint "x"\n\t\t(layer "B.Cu")\n\t\t(at 10 20)\n\t\t(property "Reference" "U1101")\n\t)'
               '\n\t(via micro\n\t\t(at 11 21)\n\t\t(layers "In4.Cu" "B.Cu")\n\t)'      # in the pad: counted
               '\n\t(via micro\n\t\t(at 10 20)\n\t\t(layers "In3.Cu" "In4.Cu")\n\t)'    # not to L6
               '\n\t(via micro\n\t\t(at 13 20)\n\t\t(layers "In4.Cu" "B.Cu")\n\t)')     # outside the pad
        self.assertEqual(run.board_microvias(pcb), 1)


if __name__ == "__main__":
    unittest.main()
