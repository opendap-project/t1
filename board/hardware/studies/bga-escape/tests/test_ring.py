"""Fixture tests of ring.py (python3 -m unittest discover -s hardware/studies/bga-escape/tests)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import ring  # noqa: E402

# A 5 x 5 ring at 0.4 mm around one core ball: the outer line, then the inner line; B3 has no outer pad
# in front of it (A3 is missing), so it escapes through the gap.
FOOTPRINT = "\n".join(
    f'(pad "{n}" smd circle (at {x} {y}) (size 0.25 0.25))'
    for n, x, y in [("A1", -0.8, -0.8), ("A2", -0.4, -0.8), ("A4", 0.4, -0.8), ("A5", 0.8, -0.8),
                    ("E1", -0.8, 0.8), ("E5", 0.8, 0.8), ("B1", -0.8, -0.4), ("B5", 0.8, -0.4),
                    ("B2", -0.4, -0.4), ("B3", 0.0, -0.4), ("B4", 0.4, -0.4), ("1C3", 0.0, 0.0)])

DOC = ("## 6. The 0.4 mm ring\n\nOf the 9 signal balls the T1 uses outside the LPDDR4X interface, 2 are core balls "
       "(0.65 mm), 3 sit on the outer ring and escape on L1, 1 are inner-ring balls behind a gap (L1), and 3 are "
       "inner-ring balls behind an outer ball, which need a microvia.\n\n## 7. Next\n")


class RingTest(unittest.TestCase):
    def test_classes(self):
        c = ring.classify(ring.pads(FOOTPRINT))
        self.assertEqual(c["1C3"], "core")
        self.assertEqual(c["A1"], "outer")
        self.assertEqual(c["B5"], "outer")
        self.assertEqual(c["B2"], "inner-behind")
        self.assertEqual(c["B3"], "inner-gap")

    def test_used_balls_skip_unconnected_supplies_and_ddr(self):
        balls = {"A": {"net": "X"}, "B": {"net": None}, "C": {"net": "GND"}, "D": {"net": "DDR_A0_A"}}
        rows = {"A": {"function": "GPIO out", "domain": "VCCIO1"}, "B": {"function": "unused", "domain": "VCCIO1"},
                "C": {"function": "ground", "domain": "supply"}, "D": {"function": "LPDDR4_A0_A", "domain": "DDR PHY"}}
        self.assertEqual(ring.used_signal_balls(balls, rows), ["A"])

    def test_stated_counts(self):
        self.assertEqual(ring.stated_counts(DOC),
                         {"total": 9, "core": 2, "outer": 3, "inner-gap": 1, "inner-behind": 3})


if __name__ == "__main__":
    unittest.main()
