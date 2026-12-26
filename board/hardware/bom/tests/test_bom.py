"""BOM lines data, BOM v1 §2 rendered from it, and the coverage rule against a schematic BOM.

Run from the board folder: python3 -m unittest discover -s hardware/bom/tests
(no KiCad and no odw needed: the coverage rule runs on fixture BOMs; `bom.py check` runs it on the schematic).
"""

import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bom  # noqa: E402


def row(mpn, fp="T1_Main_Board:X", dnp=False):
    return {"refs": ["U1"], "quantity": 1, "value": "", "footprint": fp, "mpn": mpn, "manufacturer": "M",
            "blocks": [], "dnp": dnp}


class Lines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = bom.load()

    def test_shape(self):
        self.assertEqual(self.doc["schema"], "opendap.t1.bom-lines/v1")
        self.assertEqual([ln["line"] for ln in self.doc["line"]], sorted(ln["line"] for ln in self.doc["line"]))
        for ln in self.doc["line"]:
            for k in bom.KEYS:
                self.assertIn(k, ln, ln["line"])

    def test_spec_current(self):
        with open(bom.SPEC, encoding="utf-8") as fh:
            text = fh.read()
        self.assertEqual(bom.render_spec(self.doc, text), text, "fix: " + bom.FIX)

    def test_fixture_coverage_clean(self):
        placed = [row(m) for m in sorted(bom.line_of(self.doc))[:5]] + [row("GRM1", "X:C_0402"), row("BAT54J,115")]
        self.assertEqual(bom.coverage_errors(self.doc, {"full": {"lines": placed}}), [])

    # negative controls
    def test_unclaimed_part(self):
        boms = {"full": {"lines": [row("NEW-IC-1"), row("BAT54J,115")]}}
        self.assertTrue(any("NEW-IC-1" in e for e in bom.coverage_errors(self.doc, boms)))

    def test_passive_exempt(self):
        boms = {"full": {"lines": [row("RC0402X", "Resistor_SMD:R_0402_1005Metric"), row("BAT54J,115")]}}
        self.assertEqual(bom.coverage_errors(self.doc, boms), [])

    def test_removed_line_with_parts(self):
        doc = copy.deepcopy(self.doc)
        ln = next(x for x in doc["line"] if x["status"].startswith("Removed"))
        ln["mpns"] = ["X"]
        self.assertTrue(bom.coverage_errors(doc, {"full": {"lines": [row("BAT54J,115")]}}))

    def test_unlisted_not_placed(self):
        self.assertTrue(bom.coverage_errors(self.doc, {"full": {"lines": []}}))

    def test_stale_table(self):
        doc = copy.deepcopy(self.doc)
        doc["line"][0]["qty"] = "2"
        with open(bom.SPEC, encoding="utf-8") as fh:
            text = fh.read()
        self.assertNotEqual(bom.render_spec(doc, text), text)


if __name__ == "__main__":
    unittest.main()
