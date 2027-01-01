"""run.py: the side-key strips' connection options on one matrix; results current."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import run  # noqa: E402


class Blocks(unittest.TestCase):
    def test_a_box_blocks_only_where_plan_and_z_overlap(self):
        s = {"kind": "box", "box": (0, 0, 1, 1), "z": (0, 1)}
        self.assertTrue(run._blocks(s, (0.5, 0.5, 2, 2), (0.5, 2)))
        self.assertFalse(run._blocks(s, (0.5, 0.5, 2, 2), (1, 2)))
        self.assertFalse(run._blocks(s, (1.5, 0, 2, 1), (0, 1)))

    def test_a_cylinder_blocks_within_its_radius(self):
        s = {"kind": "cyl", "at": (0, 0), "r": 1.0, "z": (0, 1)}
        self.assertTrue(run._blocks(s, (0.5, -0.1, 2, 0.1), (0, 1)))
        self.assertFalse(run._blocks(s, (1.1, -0.1, 2, 0.1), (0, 1)))


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = run.evaluate()

    def test_only_the_bench_mated_back_connector_passes(self):
        self.assertEqual([o["key"] for o in self.r["options"] if o["ok"]], ["back-connector-bench-mated"])

    def test_every_lock_is_reached_from_the_back(self):
        self.assertTrue(all(q["ok"] for q in self.r["cols"]))

    def test_the_screw_tip_stays_under_the_board(self):
        f = self.r["fit"]
        self.assertLess(f["tip"][1], f["board_back"])
        self.assertGreaterEqual(f["engage"], 0.8 - 1e-9)

    def test_spring_contacts_sit_in_their_working_range_but_not_in_the_band(self):
        self.assertTrue(1.0 <= self.r["gap"] <= 1.8)
        self.assertFalse(any(v["ok"] for v in self.r["spring"].values()))

    def test_results_are_current(self):
        with open(run.RESULTS, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), run.report(self.r))


if __name__ == "__main__":
    unittest.main()
