"""The side-key-nut study: the catalogue nut fails widened and within the strip, for the reasons the README gives;
the tapped plate passes and is kept; the placement rules hold."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import run  # noqa: E402


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = run.load()
        cls.r = run.evaluate(cls.c)
        cls.by = {q["option"]["key"]: q for q in cls.r["rows"]}

    def test_the_plate_is_kept(self):
        self.assertEqual(self.r["kept"]["option"]["key"], "tapped-plate")
        self.assertTrue(self.by["tapped-plate"]["ok"])

    def test_widening_meets_the_pack(self):
        q = self.by["smt-nut-widened"]
        self.assertFalse(q["ok"])
        self.assertTrue(any(e["between"] == "pack" and not e["ok"] for e in q["ears"]))

    def test_within_the_strip_meets_h1_and_the_stop(self):
        q = self.by["smt-nut-in-strip"]
        self.assertFalse(q["ok"])
        self.assertTrue(q["seat"])
        hit = {n for b in q["band"] for n in b["between"]}
        self.assertIn("boss-H1", hit)
        self.assertIn("stop y 37.125", hit)

    def test_locks_never_move_in_and_clear_the_lands(self):
        wb = run._study("wall-band").load()
        for o in self.c["option"]:
            v, _, _ = run.place(wb, o)
            for old, new in zip(wb["strip"]["side"], v["strip"]["side"]):
                self.assertLessEqual(new["slot_y_mm"][0], old["slot_y_mm"][0])
                self.assertGreaterEqual(new["slot_y_mm"][1], old["slot_y_mm"][1])

    def test_the_plate_leaves_the_strips_as_they_are(self):
        wb = run._study("wall-band").load()
        o = next(o for o in self.c["option"] if o["key"] == "tapped-plate")
        v, _, _ = run.place(wb, o)
        for old, new in zip(wb["strip"]["side"], v["strip"]["side"]):
            self.assertEqual(old["slot_y_mm"], new["slot_y_mm"])
            self.assertEqual(old["y_mm"], new["y_mm"])
        self.assertEqual(v["strip"]["lock_x_mm"], wb["strip"]["lock_x_mm"])

    def test_results_current(self):
        self.assertEqual(run.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
