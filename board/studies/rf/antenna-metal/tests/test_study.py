# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""Fixture tests of the antenna-metal study: geometry and bookkeeping always; the NEC-2 solver when PyNEC is
installed (uv run --project board/studies/rf/antenna-metal python -m unittest discover -s .../tests)."""

import importlib.util
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import study  # noqa: E402

HAVE_NEC = importlib.util.find_spec("PyNEC") is not None


class Geometry(unittest.TestCase):
    def setUp(self):
        self.inp = study.load()

    def test_the_metal_sits_at_its_gap(self):
        w = study.metal_wires(self.inp, 3.0, 10.0)
        screw, nut = w[0], w[1:]
        self.assertAlmostEqual(-screw[1] / study.MM - screw[6] / study.MM, 3.0)     # screw surface at the gap
        self.assertEqual(len(nut), 4)
        nearest = max(max(n[1], n[4]) + n[6] for n in nut) / study.MM                 # nut's face nearest the antenna
        self.assertAlmostEqual(-nearest, 2.0)                                         # the nut 1 mm closer (M2, s 4)
        self.assertAlmostEqual(screw[5] - screw[2], 6.0 * study.MM)

    def test_the_meander_stays_in_the_molex_outline(self):
        a = self.inp["antenna"]
        h = a["footprint_height_mm"] - a["strip_width_mm"]
        pts = [pt for path in study.antenna_paths("meander", h, self.inp) for pt in path]
        self.assertAlmostEqual(max(abs(x) for x, _ in pts), a["footprint_length_mm"] / 2)
        self.assertLessEqual(max(abs(z) for _, z in pts) * 2 + a["strip_width_mm"], a["footprint_height_mm"])

    def test_the_dipole_is_straight(self):
        arm, mirror = study.antenna_paths("dipole", 50.0, self.inp)
        self.assertEqual(arm[-1], (25.0, 0.0))
        self.assertEqual(mirror[-1], (-25.0, 0.0))

    def test_mismatch_is_zero_on_its_own_match_and_grows(self):
        self.assertAlmostEqual(study.mismatch_db(50 + 10j, 50 + 10j), 0.0)
        self.assertAlmostEqual(study.mismatch_db(100, 50), -10 * math.log10(1 - (1 / 3) ** 2))

    def test_verdict_and_the_limit(self):
        crit = self.inp["criteria"]
        self.assertEqual(study.verdict(8.0, 41.75, 0.1, crit), "negligible")
        self.assertEqual(study.verdict(9.0, 41.75, 0.1, crit), "significant")
        self.assertEqual(study.verdict(1.0, 41.75, 0.6, crit), "significant")
        rows = [{"band": "b", "gap": g, "verdict": v} for g, v in
                [(2.0, "significant"), (3.0, "negligible"), (4.0, "negligible"), (3.0, "negligible")]]
        self.assertEqual(study.limit(rows, "b"), 3.0)
        rows.append({"band": "b", "gap": 4.0, "verdict": "significant"})              # any stand-in failing a gap
        self.assertIsNone(study.limit(rows, "b"))


@unittest.skipUnless(HAVE_NEC, "PyNEC not installed (uv run --project board/studies/rf/antenna-metal)")
class Solver(unittest.TestCase):
    def setUp(self):
        self.inp = study.load()

    def test_a_half_wave_dipole_resonates_near_half_a_wavelength(self):
        L = study.tune("dipole", self.inp, 2441.75)
        self.assertTrue(0.44 < L / (299792.458 / 2441.75) < 0.49, L)
        z, e = study.solve(2441.75, "dipole", L, self.inp, pattern=True)
        self.assertTrue(60 < z.real < 80, z)                                          # about 73 ohm
        self.assertAlmostEqual(e, 1.0)                                                # no metal, no loss

    def test_metal_closer_detunes_more(self):
        L = study.tune("dipole", self.inp, 2441.75)
        far = study.resonance("dipole", L, self.inp, study.metal_wires(self.inp, 8.0, L / 2), 2441.75)
        near = study.resonance("dipole", L, self.inp, study.metal_wires(self.inp, 2.0, L / 2), 2441.75)
        self.assertLess(abs(far - 2441.75), abs(near - 2441.75))
        self.assertLess(near, 2441.75)                                                # metal at the tip: lower


if __name__ == "__main__":
    unittest.main()
