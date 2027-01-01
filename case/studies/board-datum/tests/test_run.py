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

    def test_today_fails_the_anchors_and_the_recommendation_passes_all(self):
        v = self.r["verdict"]
        self.assertFalse(v["today"]["anchors"])
        self.assertTrue(v["diagonal-anchors-2.7-diamond"]["all"])

    def test_the_recommended_site_passes_every_site_rule(self):
        import math
        datums, core, p, facts = run.model()
        c = run.load()
        r = next(a for a in self.r["anchors"] if a["key"] == "diagonal-anchors-2.7-diamond")
        s, half = tuple(r["site"]), r["diamond"]["hole_mm"] / 2
        q = dict(p, pocket_floor=[{"id": "top", "box": c["diagonal"]["band_mm"]}])
        self.assertTrue(datums.site_ok(core, q, facts, s))
        self.assertTrue(run.anchors.courtyards_clear(c, facts, s, half))
        self.assertGreaterEqual(run.anchors.edge_distance(facts, s) - half, c["diagonal"]["edge_web_mm"] - 1e-9)
        for h in facts["holes"]:
            if h["ref"].startswith("H"):
                self.assertGreaterEqual(math.hypot(s[0] - h["at"][0], s[1] - h["at"][1]) - half,
                                        c["diagonal"]["anchor_ring_mm"] + c["diagonal"]["ring_margin_mm"] - 1e-9)

    def test_no_slot_finds_a_site_once_the_courtyards_are_kept_clear(self):
        for key in ("diagonal-open-anchors", "diagonal-open-anchors-routed-slot"):
            self.assertIsNone(next(a for a in self.r["anchors"] if a["key"] == key)["site"])

    def test_edge_distance_at_a_corner_uses_the_radius(self):
        facts = {"board": {"outline": [0, 0, 10, 10], "corner_radius_mm": 2}}
        self.assertAlmostEqual(run.anchors.edge_distance(facts, (5, 1)), 1)
        self.assertAlmostEqual(run.anchors.edge_distance(facts, (1, 1)), 2 - 2 ** 0.5)

    def test_a_rotation_moves_a_point_across_its_lever_only(self):
        d = ((0.0, 0.0), 100.0, 0.1, 0.1, 0.0, 0.0)
        w, _ = run.anchors.offset_axis(d, (0.0, 50.0), 0, 0.0, 0.0)
        self.assertAlmostEqual(w, 0.1 + 0.2 * 50 / 100)
        w, _ = run.anchors.offset_axis(d, (0.0, 50.0), 1, 0.0, 0.0)
        self.assertAlmostEqual(w, 0.1)

    def test_a_diamond_pin_floats_along_the_line_by_its_relief(self):
        import math
        self.assertAlmostEqual(run.anchors.diamond_float(1.2, 1.0, 0.2), math.sqrt(0.36 - 0.25 + 0.01) - 0.1)
        self.assertIsNone(run.anchors.diamond_float(1.0, 1.01, 0.2))

    def test_the_diamond_pin_fits_floats_enough_and_passes_all(self):
        v = self.r["verdict"]
        self.assertTrue(v["diagonal-anchors-2.7-diamond"]["all"])
        self.assertFalse(v["diagonal-open-anchors-diamond"]["anchors"])
        d = next(a for a in self.r["anchors"] if a["key"] == "diagonal-anchors-2.7-diamond")["diamond"]
        self.assertGreater(d["hole_min_mm"], d["pin_max_mm"])
        self.assertGreaterEqual(d["float_mm"], d["need_mm"] - 1e-9)

    def test_results_current(self):
        with open(run.RESULTS, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), run.report(self.r))


if __name__ == "__main__":
    unittest.main()
