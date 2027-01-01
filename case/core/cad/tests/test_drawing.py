import os
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import drawing  # noqa: E402


class Drawing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = drawing.evaluate()

    def test_every_feature_and_tolerance_resolves(self):
        self.assertEqual(self.r["problems"], [])

    def test_every_row_matches_plan_features(self):
        for c in self.r["rows"]:
            self.assertTrue(c["matched"], c["name"])

    def test_a_stale_tolerance_fails(self):
        """A tolerance cited from data that no longer says it is a problem, not a silent drawing."""
        spec = drawing.planmod.load_toml(drawing.SPEC)
        spec["critical"][0]["tol"][0]["plus"] = 0.02
        r = drawing.evaluate(spec, self.r["plan"])
        self.assertTrue(any("case_bore_tol_mm" in p for p in r["problems"]))

    def test_a_missing_feature_fails(self):
        spec = drawing.planmod.load_toml(drawing.SPEC)
        spec["critical"][0]["features"] = ["no-such-feature"]
        r = drawing.evaluate(spec, self.r["plan"])
        self.assertTrue(any("no-such-feature" in p for p in r["problems"]))

    def test_the_datums_are_the_pins_and_the_bosses(self):
        names = {d["name"]: d["features"] for d in self.r["spec"]["datum"]}
        self.assertEqual(names["B"], ["datum-pillar-1-hole"])
        self.assertEqual(names["C"], ["datum-pillar-2-hole"])
        self.assertEqual(len(names["A"]), 4)

    def test_the_volume_halves_are_drawn_flat_at_the_split(self):
        """The wall view draws each Volume half with one rounded end: two arcs for a full capsule, one for a half."""
        feats = {f["id"]: f for f in self.r["plan"]["features"]}
        one = drawing._outline(feats["cap-volume-up-opening"], lambda y: y, lambda z: -z, 1.0)
        both = drawing._outline(feats["cap-main-opening"], lambda y: y, lambda z: -z, 1.0)
        self.assertEqual(one.count(" A "), 1)
        self.assertEqual(both.count(" A "), 2)

    def test_the_sheet_is_well_formed_svg(self):
        ET.fromstring(drawing.svg(self.r).encode("utf-8"))

    def test_the_plan_tags_keep_apart(self):
        """No two tags of the plan view overlap (their circles are 2.2 in radius)."""
        import re as _re
        sv = drawing.svg(self.r)
        part = sv[:sv.index("Left wall")]
        pts = [(float(x), float(y)) for x, y in _re.findall(r'<circle cx="([-0-9.]+)" cy="([-0-9.]+)" r="2.2"', part)]
        self.assertGreater(len(pts), 10)
        for i, p in enumerate(pts):
            for q in pts[i + 1:]:
                self.assertGreaterEqual(((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** 0.5, 5.9, (p, q))

    def test_outputs_current(self):
        self.assertEqual(drawing.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
