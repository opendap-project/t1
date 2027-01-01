"""zbudget.py: the component area's level keeps the L2 parts out of the board-to-seat gap (interface §8)."""

import os
import sys
import tomllib
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import zbudget as Z  # noqa: E402


class ZBudget(unittest.TestCase):
    def test_every_l2_part_has_a_height(self):
        with open(Z.FLEX, "rb") as fh:
            listed = sorted(p["ref"] for p in tomllib.load(fh)["z"]["l2"])
        self.assertEqual(listed, Z.l2_parts())

    def test_the_window_is_open(self):
        w = Z.window()
        self.assertEqual((w["board_front"], w["seat"]), (4.8, 6.1))
        self.assertLessEqual(w["low"], w["high"], w)

    def test_the_window_lifts_the_l2_parts_clear_of_the_seat(self):
        # a flex with its back face at the seat would put MK401 1.368 mm into the 1.3 mm gap
        w = Z.window()
        self.assertGreater(w["l2_hang"], w["seat"] - w["board_front"])
        self.assertGreaterEqual(w["low"] - w["l2_hang"], w["seat"])

if __name__ == "__main__":
    unittest.main()
