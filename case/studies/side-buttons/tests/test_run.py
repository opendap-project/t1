"""run.py: the side buttons' press stack, setting strategies and locks; results current."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import run  # noqa: E402


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = run.load()
        cls.r = run.evaluate(cls.c)

    def test_force_at_stop_is_chosen_and_keeps_the_switch_under_its_push_strength(self):
        self.assertEqual(self.r["best"]["key"], "force-at-stop")
        for s, b, x, ok in self.r["rows"]:
            if s["key"] == "force-at-stop":
                self.assertTrue(ok)
                self.assertLessEqual(x["switch_at_stop_n"], self.c["switch"]["push_strength_n"])

    def test_no_button_rests_preloaded(self):
        for s, b, x, ok in self.r["rows"]:
            if ok:
                self.assertGreaterEqual(x["dead"][0], 0)

    def test_the_action_button_travels_deeper(self):
        rows = {b: x for s, b, x, ok in self.r["rows"] if s["key"] == "force-at-stop"}
        self.assertGreater(rows["action"]["dead"][0], rows["other"]["dead"][1] - 0.2)
        self.assertGreater(sum(rows["action"]["dead"]), sum(rows["other"]["dead"]))

    def test_only_the_back_screw_passes_on_each_strip(self):
        for q, load_n, rows in self.r["strips"]:
            self.assertEqual([o["key"] for o, cap, ok in rows if ok], ["back-screw"], q["name"])

    def test_the_left_load_is_action_and_one_volume_key(self):
        q, load_n, _ = self.r["strips"][0]
        self.assertAlmostEqual(load_n, 4.4 + 3.2)

    def test_results_current(self):
        with open(run.RESULTS, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), run.report(self.r, self.c))


class Threads(unittest.TestCase):
    def test_the_tapped_plate_is_chosen_and_the_unfitting_thin_or_unbuildable_fail(self):
        r = run.evaluate()
        ok = [o["key"] for o, good in r["threads"] if good]
        self.assertEqual(ok[0], "tapped-plate")
        for k in ("smt-nut", "tapped-stiffener", "extruded-stiffener", "clinch-or-weld-nut", "rib-insert"):
            self.assertNotIn(k, ok)


if __name__ == "__main__":
    unittest.main()
