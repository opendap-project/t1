"""Fixture tests for the anchor study (python3 -m unittest discover -s tests)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.dont_write_bytecode = True
import anchors  # noqa: E402

PCB = {"cavity": [-30.0, -46.0, 30.0, 46.0], "cavity_radius": 3.8, "envelope_clearance": 0.2}
FACTS = {"parts": [{"ref": "U1", "side": "back", "box": [-23.9, -28.0, -21.0, -26.0]}]}


class Study(unittest.TestCase):
    def test_band_is_the_head_bus(self):
        self.assertAlmostEqual(anchors.band_needed(), 5 * 0.19 + 2 * 0.35)     # headbus.PITCH, headbus.EDGE

    def test_corner_band_grows_as_h1_moves_inboard(self):
        cc = (-26.2, 42.2)
        a = anchors.diag_band(cc, (-26.0, 42.0), 1.8, 0.2, 3.8)
        b = anchors.diag_band(cc, (-25.8, 41.8), 1.8, 0.2, 3.8)
        self.assertAlmostEqual(b - a, 0.283, places=3)

    def test_a_part_in_the_keepout_makes_it_conditional(self):
        anc = {"at_mm": [[-26.0, 42.0], [26.0, 42.0], [-26.8, -27.0], [26.8, -27.0]], "standoff_od_mm": 4.6}
        rows = {r["key"]: r for r in anchors.options(PCB, anc, FACTS)}
        self.assertEqual(rows["A"]["verdict"], "fail")
        self.assertEqual(rows["B"]["verdict"], "fail")
        self.assertEqual(rows["C-3.6"]["verdict"], "conditional")
        self.assertEqual(rows["C-3.6"]["board"][0][1], "U1")
        self.assertEqual(anchors.choose(list(rows.values()))["key"], "C-4.6")  # one courtyard each: the widest wins

    def test_thread_is_pending_until_the_case_decides(self):
        self.assertEqual(anchors.thread_check({"status": "pending"}, 3.6), ("pending", None))

    def test_thin_wall_fails_the_standoff(self):
        th = {"status": "decided", "form": "insert", "bore_mm": 3.2, "min_wall_mm": 0.4, "engagement_mm": 1.3,
              "min_engagement_mm": 1.0}
        self.assertEqual(anchors.thread_check(th, 3.6)[1], "fail")
        self.assertEqual(anchors.thread_check(th, 4.0)[1], "pass")
        anc = {"at_mm": [[-26.0, 42.0], [26.0, 42.0], [-26.8, -27.0], [26.8, -27.0]], "standoff_od_mm": 4.6,
               "thread": th}
        rows = {r["key"]: r for r in anchors.options(PCB, anc, FACTS)}
        self.assertEqual(rows["C-3.6"]["verdict"], "fail")

    def test_results_are_current(self):
        self.assertEqual(anchors.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
