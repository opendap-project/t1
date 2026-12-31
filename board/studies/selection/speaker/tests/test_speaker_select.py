"""Fixture tests of the speaker selection study (python3 -m unittest discover -s board/studies/selection/speaker/tests)."""

import math
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import speaker_select as s  # noqa: E402

FIX = HERE / "fixtures"


def rows():
    result = s.run(s.load(FIX / "candidates.toml"), s.load(FIX / "homes.toml"))
    return {r["candidate"]: r for r in result["rows"]}


class Levels(unittest.TestCase):
    def test_level_moves_with_drive_voltage(self):
        r = rows()
        # REF: rated 0.5 W into 8 ohm = 2.0 Vrms, the same as the amplifier: level as stated.
        self.assertAlmostEqual(r["REF"]["spl_drive_db"], 90.0, places=1)
        # LOUD: 100 dB at 4 Vrms, driven at the amplifier's 2 Vrms: -6.02 dB.
        self.assertAlmostEqual(r["LOUD"]["spl_drive_db"], 100 + 20 * math.log10(0.5), places=1)
        self.assertEqual(r["LOUD"]["drive_limited_by"], "amplifier")
        self.assertAlmostEqual(r["LOUD"]["delta_ref_db"], 4.0, places=1)

    def test_level_moved_to_ten_centimetres(self):
        # FREEAIR: 95 dB at 1 W, 0.5 m -> +13.98 dB at 10 cm; driven at 2 Vrms (0.5 W): -3.01 dB.
        self.assertAlmostEqual(rows()["FREEAIR"]["spl_drive_db"], 95 + 13.98 - 3.01, places=1)


class BackVolume(unittest.TestCase):
    def test_anchored_on_the_reference(self):
        r = rows()
        self.assertAlmostEqual(r["REF"]["vb_cc"], 1.5)
        # LOUD displaces 12x10x3 = 0.36 cc against REF's 0.30 cc.
        self.assertAlmostEqual(r["LOUD"]["vb_cc"], 1.44)
        self.assertEqual(r["LOUD"]["gates"]["back_volume"]["verdict"], "pass")

    def test_free_air_rating_fails(self):
        self.assertEqual(rows()["FREEAIR"]["gates"]["back_volume"]["verdict"], "fail")

    def test_closed_box_resonance(self):
        # REF: fs free = 1000/sqrt(1+3/1) = 500 Hz; Fc in 1.5 cc = 500*sqrt(1+3/1.5) = 866 Hz.
        self.assertEqual(rows()["REF"]["fc_hz"], 866)

    def test_enclosed_module_brings_its_box(self):
        r = rows()["BOX"]
        self.assertIsNone(r["vb_cc"])
        self.assertEqual(r["gates"]["back_volume"]["verdict"], "pass")


class Gates(unittest.TestCase):
    def test_reference_passes(self):
        self.assertEqual(rows()["REF"]["verdict"], "pass")

    def test_missing_seal_is_conditional(self):
        self.assertEqual(rows()["LOUD"]["verdict"], "conditional")

    def test_springs_out_of_reach_fail_and_4_ohm_is_conditional(self):
        r = rows()["SPRING"]
        self.assertEqual(r["gates"]["connection"]["verdict"], "fail")
        self.assertEqual(r["gates"]["amplifier"]["verdict"], "conditional")

    def test_hand_soldering_fails_the_floor(self):
        self.assertIn("G9", rows()["PADS"]["gates"]["connection"]["why"])

    def test_fit_reports_the_shortfall(self):
        r = rows()["BIG"]["gates"]["fit"]
        self.assertEqual(r["verdict"], "fail")
        # Inner 14x12x4; BIG flat needs 30x20x5.
        self.assertIn("x 16, y 8, z 1", r["why"])

    def test_enclosed_module_uses_the_whole_envelope(self):
        self.assertEqual(rows()["BOX"]["gates"]["fit"]["verdict"], "pass")


class Outputs(unittest.TestCase):
    def test_writes_matrix(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(s.main([str(FIX / "candidates.toml"), str(FIX / "homes.toml"), "--out", tmp]), 0)
            for name in ("matrix.md", "matrix.csv", "speaker.result.json"):
                self.assertTrue(os.path.getsize(os.path.join(tmp, name)) > 0)
            md = Path(tmp, "matrix.md").read_text()
            self.assertEqual(md.count("\n| H1 |"), 7)


if __name__ == "__main__":
    unittest.main()
