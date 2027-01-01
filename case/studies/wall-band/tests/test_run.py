"""run.py: the wall band's pairs keep their clearances once the core yields to the strips; results current."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import run  # noqa: E402


class Geometry(unittest.TestCase):
    def test_boxes_apart_in_plan_and_in_z(self):
        a = run.box("a", "x", (0, 0, 1, 1), (0, 1))
        self.assertAlmostEqual(run.clearance(a, run.box("b", "y", (2, 0, 3, 1), (0, 1))), 1.0)
        self.assertAlmostEqual(run.clearance(a, run.box("b", "y", (0, 0, 1, 1), (1.5, 2))), 0.5)
        self.assertAlmostEqual(run.clearance(a, run.box("b", "y", (4, 0, 5, 1), (5, 6))), 5.0)
        self.assertLess(run.clearance(a, run.box("b", "y", (0.5, 0, 2, 1), (0, 1))), 0)

    def test_a_cylinder_beside_a_box(self):
        a = run.box("a", "x", (0, 0, 1, 1), (0, 1))
        self.assertAlmostEqual(run.clearance(a, run.cyl("c", "y", (3, 0.5), 1.0, (0, 1))), 1.0)


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = run.evaluate()

    def test_every_pair_keeps_its_clearance(self):
        bad = [q for q in self.r["rows"] if not q["ok"]]
        self.assertEqual(bad, [])
        self.assertTrue(self.r["bearing"]["ok"])

    def test_the_sheet_is_notched_at_both_strips(self):
        self.assertEqual({n for n, _ in self.r["res"]["notches"]}, {"strip-left", "strip-right"})

    def test_results_current(self):
        with open(run.RESULTS, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), run.report(self.r))


if __name__ == "__main__":
    unittest.main()
