"""Coupon C3 (spec §14): the cable's plan on hardware/hat-flat-cable-c3/cable.toml, which extends the cable's."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import layout  # noqa: E402

C3 = os.path.join(HERE, "..", "..", "..", "hat-flat-cable-c3", "cable.toml")
CABLE = layout.cable_nets.load()
DATA = layout.cable_nets.load(C3)
BOARD = layout.plan(DATA)


class Coupon(unittest.TestCase):
    def test_only_the_length_and_the_fold_differ(self):
        self.assertEqual(DATA["body"]["length_mm"], 40.0)              # §14 C3; HFC-27's minimum
        self.assertEqual(DATA["fold"], [])                              # measured flat
        for key in ("connector", "pairs", "cc", "vias", "stiffener", "mating", "nets"):
            self.assertEqual(DATA[key], CABLE[key], key)
        self.assertEqual({k: v for k, v in DATA["body"].items() if k != "length_mm"},
                         {k: v for k, v in CABLE["body"].items() if k != "length_mm"})

    def test_same_ends_as_the_cable(self):
        cable = layout.plan()
        self.assertEqual([f["pads"] for f in BOARD["footprints"]], [f["pads"] for f in cable["footprints"]])
        self.assertEqual(BOARD["footprints"][0]["at"], cable["footprints"][0]["at"])
        self.assertAlmostEqual(BOARD["footprints"][1]["at"][1], 40.0 - (100.0 - cable["footprints"][1]["at"][1]))

    def test_no_bend_zone(self):
        self.assertFalse([a for a in BOARD["areas"] if a["name"].startswith("BEND")])

    def test_legend_on_one_line_each_and_inside_the_body(self):
        texts = [t for t in BOARD["texts"] if t["layer"] == "F.SilkS"]
        self.assertEqual(texts[0]["text"], "OpenDAP T1 HAT flat cable")   # plan() without the notes' title
        y = texts[0]["at"][1]
        self.assertTrue(BOARD["footprints"][0]["at"][1] < y < BOARD["footprints"][1]["at"][1])


if __name__ == "__main__":
    unittest.main()
