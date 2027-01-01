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

    def extent(self, w, i, j):
        return (max(max(s[i], s[j]) for s in w) - min(min(s[i], s[j]) for s in w)) / study.MM

    def test_a_part_sits_at_its_gap_and_fills_its_sections(self):
        for part in self.inp["part"]:
            w = study.metal_wires(part, 2.0, 10.0)
            nearest = max(max(s[1], s[4]) + s[6] for s in w) / study.MM                # the widest section's face
            self.assertAlmostEqual(-nearest, 2.0, msg=part["name"])
            self.assertAlmostEqual(self.extent(w, 2, 5), sum(h for _, h in part["sections"]), msg=part["name"])
            widest = max(d for d, _ in part["sections"])
            self.assertLessEqual(self.extent(w, 0, 3) + 2 * part["wire_radius_mm"], widest + 1e-9)

    def test_a_step_is_joined_by_spokes(self):
        part = {"sections": [[2.0, 3.0], [4.0, 1.0]], "wires": 8, "wire_radius_mm": 0.15, "segment_mm": 1.0}
        w = study.metal_wires(part, 2.0, 0.0)
        self.assertEqual(len(w), 2 * 8 + 4 * 8 + 8)           # wires along, a ring at each end, spokes at the step
        one = dict(part, sections=[[4.0, 4.0]])
        self.assertEqual(len(study.metal_wires(one, 2.0, 0.0)), 8 + 2 * 8)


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

    def test_the_highest_q_and_the_untuned_loss(self):
        band = {"centre_mhz": 2441.75, "half_width_mhz": 41.75}
        self.assertAlmostEqual(study.q_max(band, 2.0), 2441.75 / 83.5 / math.sqrt(2))
        s, loss = study.scaled(-10.0, 5.0, 2441.75, 20.0)
        self.assertAlmostEqual(s, -40.0)
        x = 2 * 20.0 * 40.0 / 2441.75
        self.assertAlmostEqual(loss, 10 * math.log10(1 + x * x / 4))

    def test_mismatch_is_zero_on_its_own_match_and_grows(self):
        self.assertAlmostEqual(study.mismatch_db(50 + 10j, 50 + 10j), 0.0)
        self.assertAlmostEqual(study.mismatch_db(100, 50), -10 * math.log10(1 - (1 / 3) ** 2))

    def test_verdict_and_the_limit(self):
        crit = self.inp["criteria"]
        self.assertEqual(study.verdict(0.1, 0.5, crit), "negligible")
        self.assertEqual(study.verdict(0.1, 0.6, crit), "significant")                # untuned at the highest Q
        self.assertEqual(study.verdict(0.6, 0.1, crit), "significant")                # at the stand-in's Q
        rows = [{"band": "b", "part": "p", "gap": g, "verdict": v} for g, v in
                [(2.0, "significant"), (3.0, "negligible"), (4.0, "negligible"), (3.0, "negligible")]]
        rows.append({"band": "b", "part": "other", "gap": 3.0, "verdict": "significant"})   # another part: apart
        self.assertEqual(study.limit(rows, "b", "p"), 3.0)
        rows.append({"band": "b", "part": "p", "gap": 4.0, "verdict": "significant"})  # any stand-in failing a gap
        self.assertIsNone(study.limit(rows, "b", "p"))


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
        far = study.resonance("dipole", L, self.inp, study.metal_wires(self.inp["part"][0], 7.0, L / 2), 2441.75)
        near = study.resonance("dipole", L, self.inp, study.metal_wires(self.inp["part"][0], 1.0, L / 2), 2441.75)
        self.assertLess(abs(far - 2441.75), abs(near - 2441.75))
        self.assertLess(near, 2441.75)                                                # metal at the tip: lower


if __name__ == "__main__":
    unittest.main()
