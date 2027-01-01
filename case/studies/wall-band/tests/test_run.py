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

    def test_the_holes_clear_the_lands(self):
        """The left locks at 21.65 - 4.1 and 33.87 + 4.1: the nut's edge 0.3 from the lands' ends."""
        rows = {(q["strip"], q["hole"]): q for q in run.lands(run.load())}
        self.assertAlmostEqual(rows[("strip-left", "lock y 17.55: nut")]["copper"], 0.3, places=3)
        self.assertAlmostEqual(rows[("strip-left", "lock y 37.97: nut")]["copper"], 0.3, places=3)
        self.assertTrue(all(q["ok"] for q in rows.values()), [q for q in rows.values() if not q["ok"]])

    def test_the_old_locks_hit_the_lands(self):
        """The spec's first locks stood between land rows 1.1 mm apart: they fail (here on today's switches)."""
        c = run.load()
        c["strip"]["side"][0]["slot_y_mm"] = [24.7, 30.81]
        rows = [q for q in run.lands(c) if q["strip"] == "strip-left"]
        self.assertFalse(any(q["ok"] for q in rows))

    def test_results_current(self):
        with open(run.RESULTS, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), run.report(self.r))


if __name__ == "__main__":
    unittest.main()
