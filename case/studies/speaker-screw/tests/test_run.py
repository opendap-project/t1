"""run.py: the speaker screw's length and torque from inputs.toml, tied to the case's data; results current."""

import os
import sys
import tomllib
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(STUDY, "..", "..", ".."))
sys.path.insert(0, STUDY)
import run  # noqa: E402


class Study(unittest.TestCase):
    def setUp(self):
        self.c = run.load()
        with open(os.path.join(REPO, "case", "speaker-box", "box.toml"), "rb") as fh:
            self.box = tomllib.load(fh)

    def test_inputs_follow_the_box(self):
        m, g = self.box["mount"], self.c["geometry"]
        self.assertEqual(m["screw"], "M1.6")
        self.assertEqual(g["ear_height_mm"], m["ear_mm"]["height"])
        self.assertEqual(g["ear_top_z_mm"], m["ear_mm"]["top_z"])
        self.assertEqual(self.c["screw"]["clearance_mm"], m["screw_clearance_mm"])
        self.assertEqual(self.c["screw"]["dk_mm"], m["screw_head_mm"][0])

    def test_the_box_records_the_result(self):
        r = run.evaluate(self.c, next(o for o in self.c["option"] if o["key"] == "heat-set-boss"))
        s = self.box["mount"]["screw_spec"]
        self.assertEqual(s["length_mm"], r["fit"]["length"])
        self.assertEqual(s["torque_n_m"], list(r["spec"]))

    def test_the_longer_screws_bottom(self):
        fits = {f["length"]: f for f in run.evaluate(self.c, self.c["option"][0])["fits"]}
        self.assertTrue(fits[3]["clear"])
        self.assertFalse(fits[4]["clear"])

    def test_the_margin_holds(self):
        r = run.evaluate(self.c, self.c["option"][0])
        self.assertLessEqual(r["spec"][1] * self.c["design"]["margin_target"], r["torques"][r["first"]])
        self.assertTrue(r["holds"])

    def test_the_box_builds_the_insert(self):
        o = next(o for o in self.c["option"] if o["key"] == "heat-set-boss")
        i = self.box["mount"]["insert"]
        for k in ("part", "length_mm", "hole_mm", "boss_mm"):
            self.assertEqual(i[k], o["insert"][k])
        self.assertEqual(i["hole_depth_mm"], o["hole_depth_mm"])

    def test_the_insert_needs_the_boss(self):
        rows = {o["key"]: run.evaluate(self.c, o) for o in self.c["option"]}
        self.assertTrue(rows["brass-insert"]["verdict"].startswith("fail"))
        boss = rows["heat-set-boss"]
        self.assertEqual(boss["verdict"], "pass")
        self.assertEqual(boss["fit"]["length"], 5)
        self.assertEqual(boss["first"], "head seat yields")
        opt = next(o for o in self.c["option"] if o["key"] == "heat-set-boss")
        self.assertEqual(opt["thread_mm"], opt["insert"]["length_mm"])

    def test_results_current(self):
        with open(run.RESULTS, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), run.report(self.c))


if __name__ == "__main__":
    unittest.main()
