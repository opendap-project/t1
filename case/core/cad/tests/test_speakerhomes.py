"""speakerhomes.py: the speaker module's homes in the whole device."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import plan  # noqa: E402
import speakerhomes as sh  # noqa: E402


class Geometry(unittest.TestCase):
    st = {"hx": 30.0, "hy": 46.0, "ri": 4.0, "cover": -10.0, "board_back": 4.0}

    def test_box_in_a_rounded_corner_is_outside(self):
        self.assertFalse(sh.inside([-30.0, -46.0, -10.0, -20.0, -36.0, -5.0], self.st))
        self.assertTrue(sh.inside([-26.0, -42.0, -10.0, -20.0, -36.0, -5.0], self.st))

    def test_box_past_the_board_is_outside(self):
        self.assertFalse(sh.inside([0, 0, -10.0, 1, 1, 4.5], self.st))

    def test_distance(self):
        self.assertAlmostEqual(sh._dist([0, 0, 0, 1, 1, 1], [4, 1, 0, 5, 2, 1]), 3.0)
        self.assertEqual(sh._dist([0, 0, 0, 2, 2, 2], [1, 1, 1, 3, 3, 3]), 0.0)

    def test_module_is_open_at_its_front(self):
        m = sh.module([0, -46, 0, 10, -43, 5], 1, -1, 0.8)
        self.assertEqual(m[1], -46)
        self.assertEqual(m[4], -43 + 0.8)


class Device(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core, env, cls.facts = plan.inputs()
        cls.plan = plan.plan(cls.core, env, cls.facts)
        cls.st = sh.setting(cls.core, cls.plan, cls.facts)
        cls.rows = sh.evaluate(cls.core, cls.plan, cls.facts, cls.st)

    def test_only_the_allowed_faces(self):
        faces = {f["face"] for f in self.core["speaker_search"]["faces"]}
        self.assertTrue({r["face"] for r in self.rows} <= faces)

    def test_every_home_is_clear_of_the_hard_volumes(self):
        for r in self.rows:
            self.assertTrue(sh.inside(r["module"], self.st))
            self.assertFalse([n for n, b in self.st["hard"] if sh._hit(r["module"], b)])

    def test_chamber_holds_the_speaker(self):
        for r in self.rows:
            c, s = r["chamber"], r["speaker"]
            self.assertTrue(all(c[i] <= s[i] + 1e-9 and s[i + 3] <= c[i + 3] + 1e-9 for i in range(3)))

    def test_a_bottom_wall_home_moves_nothing_and_meets_the_rated_box(self):
        rated = self.core["speaker_search"]["rated_box_cc"]
        best = sh.best(self.rows, rated, n=1)[0]
        self.assertEqual(best["face"], "-y")
        self.assertEqual(best["moved"], [])
        self.assertGreaterEqual(best["back_cc"], rated)

    def test_contacts_stay_out_of_the_analog_audio_area_and_on_the_board(self):
        c = self.core["speaker_search"]["contact"]
        bo = self.plan["board"]["outline"]
        for r in self.rows:
            if not r["pads"]:
                continue
            w = r["pads"]["window"]
            for k in c["keepout"]:
                self.assertFalse(w[0] < k[2] and k[0] < w[2] and w[1] < k[3] and k[1] < w[3])
            self.assertTrue(bo[0] < w[0] and w[2] < bo[2] and bo[1] < w[1] and w[3] < bo[3])
            col = [w[0], w[1], r["pads"]["tower_top"] - 0.01, w[2], w[3], self.plan["board"]["back"]]
            self.assertFalse([n for n, b in self.st["hard"] if sh._hit(col, b)])


if __name__ == "__main__":
    unittest.main()


class Chosen(unittest.TestCase):
    """core.toml [speaker] (board ADR 0035) is the tool's home for the chosen part."""

    @classmethod
    def setUpClass(cls):
        cls.core, env, cls.facts = plan.inputs()
        cls.plan = plan.plan(cls.core, env, cls.facts)
        cls.st = sh.setting(cls.core, cls.plan, cls.facts)
        rated = cls.core["speaker_search"]["rated_box_cc"]
        cls.home = sh.best(sh.evaluate(cls.core, cls.plan, cls.facts, cls.st), rated, n=1)[0]
        cls.sp = cls.core["speaker"]

    def test_speaker_and_box_are_the_tools(self):
        self.assertEqual(self.sp["speaker"], self.home["speaker"])
        w = self.core["speaker_search"]["wall_mm"]
        box = [round(v - w, 3) for v in self.home["chamber"][:3]] + [round(v + w, 3) for v in self.home["chamber"][3:]]
        box[1] = self.home["speaker"][1]                  # open at its front, against the bottom wall
        self.assertEqual(self.sp["box"], box)
        self.assertAlmostEqual(self.sp["back_volume_cc"], self.home["back_cc"], places=3)
        self.assertEqual(self.sp["tower"], self.home["pads"]["window"])

    def test_box_meets_nothing_hard(self):
        self.assertFalse([n for n, b in self.st["hard"] if sh._hit(self.sp["box"], b)])

    def test_slit_has_its_membrane_land_and_faces_the_speaker(self):
        sl, s = self.sp["slit"], self.sp["speaker"]
        self.assertGreaterEqual(sl["z"][0] - self.st["cover"], self.sp["membrane_land_mm"])
        self.assertTrue(s[0] + self.sp["membrane_land_mm"] <= sl["x"][0] and sl["x"][1] <= s[3] -
                        self.sp["membrane_land_mm"])
        self.assertIn("speaker-slit", {f["id"] for f in self.plan["features"]})
