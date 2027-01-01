"""The speaker box's planner and checks (python3 -m unittest discover tests, from case/speaker-box/cad)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import build  # noqa: E402
import check  # noqa: E402
import plan  # noqa: E402


class Box(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box, cls.core, cls.facts = plan.inputs()
        cls.p = plan.plan(cls.box, cls.core, cls.facts)
        cls.datum = build.board_back(cls.facts)
        cls.rows = check.all_rows(cls.box, cls.core, cls.facts, cls.p, cls.datum)

    def test_every_check_passes(self):
        self.assertEqual([r for r in self.rows if r[3] != "pass"], [])

    def test_springs_window_is_the_adr_window(self):
        """The module board's underside to the speaker's front face: the middle of 4.1 +0.15/-0 (board ADR 0035)."""
        lv = self.p["levels"]
        self.assertAlmostEqual(lv["board_under"] - self.box["speaker"]["front_z_mm"], 4.175, places=6)

    def test_pins_height_is_the_adr_height(self):
        """Datum A 3.748 (the board's front face at 4.8 less its 1.052 mm) to the module board's top, -3.7."""
        self.assertAlmostEqual(self.datum, 3.748, places=6)
        self.assertAlmostEqual(self.datum - self.p["levels"]["board_top"], 7.448, places=6)

    def test_extension_is_the_shortest_that_reaches_the_target(self):
        """One step shorter misses the target volume; the found end reaches it."""
        lv = self.p["levels"]
        nominal, pocket = plan.speaker_box(self.box)
        t = self.box["extension"]["back_volume_target_cc"] * 1000
        x = self.p["x_end"]
        self.assertGreaterEqual(plan.back_volume(self.box, lv, x, nominal, pocket), t)
        self.assertLess(plan.back_volume(self.box, lv, x - self.box["extension"]["x_step_mm"], nominal, pocket), t)

    def test_volume_by_hand(self):
        """The main cavity alone, by hand: 27.2 x 15.65 x 5.45 mm."""
        b = self.box["body"]
        x0, y0, x1, y1 = b["outline_mm"]
        w = b["wall_mm"]
        lv = self.p["levels"]
        self.assertAlmostEqual((x1 - x0 - 2 * w) * (y1 - y0 - 2 * w) * (lv["board_under"] - lv["floor_top"]),
                               27.2 * 15.65 * 5.45, places=3)

    def test_lugs_sit_on_the_fin_and_the_ear(self):
        fin, ear = self.box["mount"]["fin_mm"], self.box["mount"]["ear_mm"]
        left, right = self.p["lugs"]
        self.assertEqual(left["z"][0], fin["top_z"])
        self.assertEqual(right["z"][0], ear["top_z"])

    def test_duct_is_the_core_slit(self):
        sl = self.core["speaker"]["slit"]
        self.assertEqual(self.box["seat"]["duct_x_mm"], sl["x"])
        self.assertEqual(self.box["seat"]["duct_z_mm"], sl["z"])

    def test_a_late_speaker_breaks_the_window(self):
        """A check that can fail: the speaker 0.1 mm lower leaves the springs outside their window."""
        b = dict(self.box, speaker=dict(self.box["speaker"], front_z_mm=self.box["speaker"]["front_z_mm"] - 0.1))
        rows = check.window(b, self.p["levels"])
        self.assertTrue(all(r[3] == "fail" for r in rows))


if __name__ == "__main__":
    unittest.main()
