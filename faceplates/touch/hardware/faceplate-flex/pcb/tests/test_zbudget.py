"""zbudget.py: the foot and the neck in the board-to-seat gap (touch ADR 0005; interface §8, amended 2027-01-01) and
the head at the seat clear the board's parts under them, every one of them has a listed height, the gap's parts keep
under the board's height cap, the gap's L1 stays under the display's back, and nothing of the flex hangs from L2."""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import zbudget as Z  # noqa: E402

FOOT_SPOT = (-10.0, -44.0)        # inside the foot, well away from its edges
HEAD_SPOT = (-10.0, 45.0)         # inside the head's stiffener
# The main board's facts (board/export/t1-main-board.facts.json source.sha256) before its height keep-out under the
# flex: the only board on which the four parts' failures are expected.
BOARD_BEFORE_KEEPOUT = "a50405bd46d1ed7d34d8a707e0b5d834788037c6e818d5e9806dd1de8976f59f"


def part(ref, mpn, at, size=0.5):
    x, y = at
    return {"ref": ref, "mpn": mpn, "side": "front", "box": [x, y, x + size, y + size], "value": "", "height": 0.0}


def facts_with(*parts):
    """The board facts with only J5301 (it places the tail) and the given parts."""
    j = next(p for p in Z.board_facts()["parts"] if p["ref"] == "J5301")
    return {"parts": [j] + list(parts)}


class Stack(unittest.TestCase):
    def test_the_gap_stack_from_the_sleeve_to_the_steel(self):
        # 1.3 - 0.11 - 0.05 - 0.168 - 0.0375 - 0.1 = 0.8345 (z 5.6345); every tolerance against it: 0.2125
        st = Z.stack(name="gap")
        self.assertAlmostEqual(st["nominal"], 0.8345, places=4)
        self.assertAlmostEqual(st["low"], 0.622, places=4)

    def test_the_head_stack_from_the_sleeve_to_the_fr4(self):
        st = Z.stack(name="head")
        self.assertAlmostEqual(st["nominal"], 1.1125, places=4)
        self.assertAlmostEqual(st["low"], 0.89, places=4)

    def test_every_stack_row_cites_a_source(self):
        for name in Z.REGIONS:
            for s in Z.load()["z"][name]["stack"]:
                self.assertTrue(s["source"].strip(), s["name"])

    def test_the_unverified_tolerances_are_marked(self):
        z = Z.load()["z"]
        marked = [s["name"] for s in z["gap"]["stack"] if "UNVERIFIED" in s["source"]]
        self.assertEqual(marked, ["tape, the flex to that face", "stiffener adhesive", "stainless stiffener"])
        self.assertIn("UNVERIFIED", z["solder"]["source"])

    def test_board_bow_is_stated_not_budgeted(self):
        self.assertIn("not budgeted", Z.load()["z"]["board_bow"])


class Frame(unittest.TestCase):
    def test_the_frame_face_over_the_foot_is_the_stacks(self):
        # case/frame/frame.toml [flex] foot_face_z_mm: the face the foot is taped to, the stack's row under the seat
        import tomllib
        with open(os.path.join(os.path.dirname(Z.INTERFACE), "..", "..", "faceplates", "touch", "case", "frame",
                               "frame.toml"), "rb") as fh:
            face = tomllib.load(fh)["flex"]["foot_face_z_mm"]
        _, seat = Z.anchors_z()
        self.assertAlmostEqual(face, seat + Z.load()["z"]["gap"]["stack"][1]["mm"], places=4)


class Levels(unittest.TestCase):
    def test_the_levels_and_the_rise(self):
        # L2 5.772 in the gap, 6.15 at the seat; the S-bend at R 1.7 over 0.378: 1.56 mm, level by y -38.44
        lv = Z.levels()
        self.assertAlmostEqual(lv["gap_l2"], 5.772, places=4)
        self.assertAlmostEqual(lv["seat_l2"], 6.15, places=4)
        self.assertAlmostEqual(lv["run"], 1.558, places=3)
        self.assertLess(lv["rise_end_y"], Z.load()["z"]["gap"]["arm_y_max"])

    def test_a_rise_past_the_gap_region_fails(self):
        data = copy.deepcopy(Z.load())
        data["z"]["gap"]["arm_y_max"] = -39.0
        self.assertIn("the arm's rise ends at y -38.44, past the gap region's -39.00", Z.failures(data, facts_with()))


class Display(unittest.TestCase):
    def test_the_gap_l1_under_the_display_back(self):
        # L1 0.16 under the seat (frame 0.11 + tape 0.05), less their tolerances (0.1 + 0.01): 0.05 clear
        self.assertAlmostEqual(Z.display_clear(), 0.05, places=4)

    def test_l1_at_the_display_back_fails(self):
        data = copy.deepcopy(Z.load())
        data["z"]["gap"]["stack"][1]["mm"] = -0.0
        self.assertIn("the gap's L1 reaches 0.060 mm into the display's back", Z.failures(data, facts_with()))


class Parts(unittest.TestCase):
    def test_the_board_under_the_flex(self):
        # Expected to fail on exactly four parts while the board facts are the board before the main board's height
        # keep-out under the flex (touch ADR 0005: U5501, U4601, U5401 and C5401 move or get lower packages); any
        # other board is held to no failure at all, so the allowance ends by itself when the board changes.
        facts = Z.board_facts()
        failures = Z.failures(facts=facts)
        if facts["source"]["sha256"] == BOARD_BEFORE_KEEPOUT:
            self.assertEqual(sorted({f.split(" ")[0] for f in failures}), ["C5401", "U4601", "U5401", "U5501"])
            self.assertEqual(len(failures), 8)         # over the cap and a negative worst case, each
        else:
            self.assertEqual(failures, [])

    def test_a_cap_height_part_by_hand(self):
        # 0.55 max + 0.05 solder max under 4.8 + 0.622 = 5.422: 0.022 clear
        facts = facts_with(part("U9000", "TPD4E05U06DQAR", FOOT_SPOT))
        r = Z.rows(facts=facts, name="gap")
        self.assertEqual([x["ref"] for x in r], ["U9000"])
        self.assertAlmostEqual(r[0]["worst"], 0.022, places=3)
        self.assertEqual(Z.failures(facts=facts), [])

    def test_an_unlisted_part_fails(self):
        facts = facts_with(part("U9999", "NOT-LISTED", FOOT_SPOT))
        self.assertEqual(Z.failures(facts=facts), ["U9999 (NOT-LISTED): MPN not in flex.toml [z.heights]"])

    def test_a_part_off_the_flex_is_not_checked(self):
        facts = facts_with(part("U9999", "NOT-LISTED", (25.0, -44.0)))
        self.assertEqual(Z.failures(facts=facts), [])

    def test_the_arm_north_of_its_rise_is_not_the_gap(self):
        facts = facts_with(part("U9999", "NOT-LISTED", (-29.5, -20.0), size=0.3))
        self.assertEqual(Z.failures(facts=facts), [])

    def test_a_part_over_the_cap_fails(self):
        facts = facts_with(part("U9998", "MAX98357AETE+T", FOOT_SPOT))
        self.assertEqual(Z.failures(facts=facts), ["U9998 (MAX98357AETE+T): 0.80 mm over the gap cap of 0.55",
                                                   "U9998 (MAX98357AETE+T): worst case -0.228 mm under the gap"])

    def test_the_head_checks_its_parts(self):
        data = copy.deepcopy(Z.load())
        data["z"]["heights"]["TALL"] = {"max_mm": 0.9, "source": "fixture"}
        facts = facts_with(part("U9997", "TALL", HEAD_SPOT))
        self.assertEqual(Z.failures(data, facts), ["U9997 (TALL): worst case -0.060 mm under the head"])


class Faces(unittest.TestCase):
    def test_nothing_on_l2(self):
        self.assertEqual(Z.l2_parts(), [])

    def test_the_l1_parts_stay_in_the_front_zone(self):
        fz = Z.front_zone()
        self.assertLessEqual(fz["top"], fz["limit"])


if __name__ == "__main__":
    unittest.main()
