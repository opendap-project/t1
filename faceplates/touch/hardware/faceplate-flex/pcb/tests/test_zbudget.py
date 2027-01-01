"""zbudget.py: the foot's stiffener below the seat clears the board's parts under it (interface §8, amended
2027-01-01), every one of them has a listed height, and nothing of the flex hangs into the gap from L2."""

import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import zbudget as Z  # noqa: E402


def part(ref, mpn, box):
    return {"ref": ref, "mpn": mpn, "side": "front", "box": box}


class Stack(unittest.TestCase):
    def test_the_stack_from_the_sleeve_to_the_stiffener(self):
        # 1.3 + 0.268 - 0.05 - 0.168 - 0.0375 - 0.2 = 1.1125; every tolerance against it: 0.2225
        st = Z.stack()
        self.assertAlmostEqual(st["nominal"], 1.1125, places=4)
        self.assertAlmostEqual(st["low"], 0.89, places=4)

    def test_every_stack_row_cites_a_source(self):
        for s in Z.load()["z"]["stack"]:
            self.assertTrue(s["source"].strip(), s["name"])

    def test_the_four_unverified_tolerances_are_marked(self):
        z = Z.load()["z"]
        marked = [s["name"] for s in z["stack"] if "UNVERIFIED" in s["source"]]
        self.assertEqual(marked, ["tape, the flex to the channel's ceiling", "stiffener adhesive", "FR-4 stiffener"])
        self.assertIn("UNVERIFIED", z["solder"]["source"])

    def test_board_bow_is_stated_not_budgeted(self):
        self.assertIn("not budgeted", Z.load()["z"]["board_bow"])


class Parts(unittest.TestCase):
    def test_the_board_under_the_foot_passes(self):
        self.assertEqual(Z.failures(), [])
        refs = [r["ref"] for r in Z.rows()]
        self.assertIn("U5501", refs)                    # the amplifier the stiffener's east end covers

    def test_worst_case_by_hand(self):
        # U5501: 0.80 max + 0.05 solder max under 4.8 + 0.89 = 5.69: 0.04 clear
        r = next(r for r in Z.rows() if r["ref"] == "U5501")
        self.assertAlmostEqual(r["worst"], 0.04, places=3)
        self.assertAlmostEqual(r["nominal"], 0.3375, delta=0.001)

    def test_an_unlisted_part_fails(self):
        x0, y0, x1, y1 = Z.stiffener_box()
        facts = {"parts": [part("U9999", "NOT-LISTED", [x0 + 1, y0 + 1, x0 + 2, y0 + 2])]}
        self.assertEqual(Z.failures(facts=facts), ["U9999 (NOT-LISTED): MPN not in flex.toml [z.heights]"])

    def test_a_part_outside_the_stiffener_is_not_checked(self):
        x0, y0, x1, y1 = Z.stiffener_box()
        facts = {"parts": [part("U9999", "NOT-LISTED", [x1 + 1, y0, x1 + 2, y0 + 1])]}
        self.assertEqual(Z.failures(facts=facts), [])

    def test_a_tall_part_fails(self):
        data = copy.deepcopy(Z.load())
        data["z"]["heights"]["TALL"] = {"max_mm": 0.9, "source": "fixture"}
        x0, y0, _, _ = Z.stiffener_box(data)
        facts = {"parts": [part("U9998", "TALL", [x0 + 1, y0 + 1, x0 + 2, y0 + 2])]}
        self.assertEqual(Z.failures(data, facts), ["U9998 (TALL): worst case -0.060 mm"])


class Faces(unittest.TestCase):
    def test_nothing_on_l2(self):
        self.assertEqual(Z.l2_parts(), [])

    def test_the_l1_parts_stay_in_the_front_zone(self):
        fz = Z.front_zone()
        self.assertLessEqual(fz["top"], fz["limit"])


if __name__ == "__main__":
    unittest.main()
