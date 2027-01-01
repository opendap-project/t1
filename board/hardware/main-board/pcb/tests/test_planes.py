"""planes.py: the ground planes of routing stage S0 (stackup v4 §3, §4.2; PCB-S-18)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import planes  # noqa: E402
import zones  # noqa: E402


def by_name():
    return {p["name"]: p for p in planes.planes()}


class Planes(unittest.TestCase):
    def test_four_ground_planes_on_l5_l7_l2_l3(self):
        p = by_name()
        self.assertEqual({n: (q["layer"], q["net"]) for n, q in p.items()},
                         {"GND_L5": ("In4.Cu", "GND"), "GND_L7": ("In6.Cu", "GND"), "GND_L2": ("In1.Cu", "GND"),
                          "GND_L3": ("In2.Cu", "GND")})

    def test_l5_and_l7_are_the_full_outline(self):
        self.assertEqual(by_name()["GND_L5"]["ops"], [("add", planes.OUTLINE)])
        self.assertEqual(by_name()["GND_L7"]["ops"], [("add", planes.OUTLINE)])

    def test_l2_leaves_the_core_and_keeps_the_corridors(self):
        ops = by_name()["GND_L2"]["ops"]
        subs = [r for op, r in ops if op == "sub"]
        self.assertEqual(subs, list(zones.zone_layer_rects()["CORE"]["In1.Cu"]))
        adds = [r for op, r in ops if op == "add"][1:]
        self.assertEqual(adds, [r for _, r in sorted(zones.corridors().items())])
        self.assertEqual(ops[0], ("add", planes.OUTLINE))

    def test_l3_leaves_the_power_zone(self):
        subs = [r for op, r in by_name()["GND_L3"]["ops"] if op == "sub"]
        self.assertEqual(subs, list(zones.zone_layer_rects()["POWER"]["In2.Cu"]))
        self.assertTrue(subs)


if __name__ == "__main__":
    unittest.main()
