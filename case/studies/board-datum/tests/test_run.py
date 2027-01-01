"""run.py: the slot datum's site search over the case core's datum model; results current."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import run  # noqa: E402


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = run.evaluate()

    def test_today_matches_the_core_model(self):
        self.assertEqual(self.r["dh2"], (27.6, -24.55))
        self.assertAlmostEqual(self.r["base"]["pads"], 0.287, places=3)

    def test_the_best_site_passes_the_site_rules_and_lowers_the_knobs(self):
        key, s, e, m = self.r["best"]
        datums, core, p, facts = run.model()
        self.assertTrue(datums.site_ok(core, p, facts, s))
        self.assertLess(m["knob"], self.r["base"]["knob"])

    def test_no_site_keeps_every_other_point(self):
        self.assertTrue(self.r["best"][0][0])

    def test_results_current(self):
        with open(run.RESULTS, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), run.report(self.r))


if __name__ == "__main__":
    unittest.main()
