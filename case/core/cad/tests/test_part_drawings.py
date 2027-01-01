"""The case parts' fab drawings (case/cad/sheet.py and each part's cad/drawing.py): every row resolves against its
plan, a stale tolerance or a missing feature fails, the sheets are well-formed and their tags keep apart."""
import copy
import importlib.util
import os
import re
import unittest
import xml.etree.ElementTree as ET

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
PARTS = ("back-cover", "pocket-floor", "speaker-box")


def load(part):
    path = os.path.join(REPO, "case", part, "cad", "drawing.py")
    spec = importlib.util.spec_from_file_location("drawing_" + part.replace("-", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class PartDrawings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mods = {p: load(p) for p in PARTS}
        cls.results = {p: m.evaluate() for p, m in cls.mods.items()}

    def test_every_row_resolves(self):
        for p, r in self.results.items():
            self.assertEqual(r["problems"], [], p)
            for c in r["rows"]:
                self.assertTrue(c["matched"], (p, c["name"]))

    def test_a_stale_tolerance_fails(self):
        for p, m in self.mods.items():
            spec = copy.deepcopy(self.results[p]["spec"])
            row = next(c for c in spec["critical"] if any("from" in t for t in c["tol"]))
            t = next(t for t in row["tol"] if "from" in t)
            t["plus"] = t["minus"] = max(t["plus"], t["minus"]) + 0.01
            self.assertTrue(any("the drawing says" in x for x in m.evaluate(spec)["problems"]), p)

    def test_a_missing_feature_fails(self):
        for p, m in self.mods.items():
            spec = copy.deepcopy(self.results[p]["spec"])
            spec["critical"][0]["features"] = ["no-such-feature"]
            self.assertTrue(any("no plan feature" in x for x in m.evaluate(spec)["problems"]), p)

    def test_the_hooks_free_length_is_checked(self):
        m = self.mods["back-cover"]
        spec = copy.deepcopy(self.results["back-cover"]["spec"])
        spec["hook_free"]["face_to_a_mm"] = 4.13
        self.assertTrue(any("free retention face" in x for x in m.evaluate(spec)["problems"]))

    def test_sheets_are_well_formed_and_tags_keep_apart(self):
        for p, m in self.mods.items():
            sv = m.svg(self.results[p])
            ET.fromstring(sv.encode("utf-8"))
            pts = [(float(x), float(y)) for x, y in re.findall(r'<circle cx="([-0-9.]+)" cy="([-0-9.]+)" r="2.2"', sv)]
            self.assertTrue(pts, p)
            for i, a in enumerate(pts):
                for b in pts[i + 1:]:
                    self.assertGreaterEqual(((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5, 5.9, (p, a, b))

    def test_outputs_current(self):
        for p, m in self.mods.items():
            self.assertEqual(m.main(["--check"]), 0, p)


if __name__ == "__main__":
    unittest.main()
