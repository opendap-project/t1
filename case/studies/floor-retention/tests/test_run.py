"""run.py: the ledges in front of the pocket floor's sheet, from the core's plan and the board export."""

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
        cls.p, cls.facts = run.core_plan()
        cls.r = run.evaluate(cls.c, cls.p, cls.facts)

    def test_no_back_part_within_the_clearance_of_a_ledge(self):
        cl = self.c["ledge"]["part_clearance_mm"]
        for q in run.back_parts(self.p, self.facts):
            b = q["box"]
            for e in self.r["pieces"]:
                x = e["box"]
                near = b[0] - cl < x[2] and x[0] < b[2] + cl and b[1] - cl < x[3] and x[1] < b[3] + cl
                if near:
                    self.assertGreaterEqual(q["bottom"], e["z"][1] + cl - 1e-9, q["ref"])

    def test_every_seat_behind_the_sheet_is_notched(self):
        sheet = self.p["pocket_floor"][0]["box"]
        seats = {f["id"] for f in self.p["features"] if f["id"].startswith("cover-seat") and
                 f["box"][1] < sheet[3] and sheet[1] < f["box"][3]}
        self.assertEqual(seats, {n["id"] for n in self.r["notches"]})

    def test_the_liner_face_does_not_move(self):
        self.assertEqual(self.r["z"][0], self.p["pocket_floor_levels"]["liner_top"])

    def test_bearing_counts_only_where_the_sheet_is(self):
        for e, n in zip(self.r["pieces"], self.r["lengths"]):
            self.assertLessEqual(n, e["box"][3] - e["box"][1] + 1e-9)
            self.assertGreaterEqual(n, 0.0)

    def test_retention_passes_and_stiffness_is_reported(self):
        self.assertTrue(self.r["verdict"])
        self.assertFalse(self.r["bend_ok"])

    def test_results_current(self):
        with open(run.RESULTS, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), run.report(self.r))


if __name__ == "__main__":
    unittest.main()
