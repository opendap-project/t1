"""Coupon C4 (spec §14): the mandrel jig's dimensioned data (board/verification/hat-flat-cable/c4-jig.toml) against
the cable it folds: its radii are the spec's, the fold's arc stays inside the cable's bend zone, and the clamps press
only the plain body, clear of the bend zone, the stiffeners and the headers' areas by HFC-26's margin."""

import math
import os
import sys
import tomllib
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import layout  # noqa: E402

JIG = os.path.join(HERE, "..", "..", "..", "..", "verification", "hat-flat-cable", "c4-jig.toml")
with open(JIG, "rb") as f:
    J = tomllib.load(f)
DATA = layout.cable_nets.load()
BOARD = layout.plan(DATA)
MARGIN = 1.0                                        # HFC-26: 1.0 mm either side of a bend zone or a stiffener edge


def setups():
    return J["setup"]


class Jig(unittest.TestCase):
    def test_radii_are_the_spec_design_and_absolute_minimum(self):
        self.assertEqual(sorted(s["mandrel_radius_mm"] for s in setups()), [2.8, 4.2])     # HFC-24, HFC-25
        self.assertIn(DATA["fold"][0]["radius_mm"], [s["mandrel_radius_mm"] for s in setups()])

    def test_fold_where_the_cable_folds(self):
        self.assertEqual(J["cable"]["fold_at_mm"], DATA["fold"][0]["at_mm"])
        self.assertEqual(J["cable"]["length_mm"], DATA["body"]["length_mm"])
        self.assertEqual(J["cable"]["width_mm"], BOARD["width"])

    def test_arc_inside_the_bend_zone(self):
        b0, b1 = [(min(p[1] for p in a["poly"]), max(p[1] for p in a["poly"]))
                  for a in BOARD["areas"] if a["name"].startswith("BEND")][0]
        for s in setups():
            half = math.pi * s["mandrel_radius_mm"] / 2
            a0, a1 = J["cable"]["fold_at_mm"] - half, J["cable"]["fold_at_mm"] + half
            self.assertTrue(b0 - 1e-3 <= a0 and a1 <= b1 + 1e-3, s["mandrel_radius_mm"])
            self.assertAlmostEqual(s["arc_mm"], round(2 * half, 2), places=2)

    def test_clamps_on_the_plain_body(self):
        stiff = [(s["start"][1], s["end"][1]) for s in BOARD["shapes"] if s["layer"] == "User.16"]
        hdr = [(min(p[1] for p in a["poly"]), max(p[1] for p in a["poly"]))
               for a in BOARD["areas"] if not a["name"].startswith("BEND")]
        for s in setups():
            half = math.pi * s["mandrel_radius_mm"] / 2
            bend = (J["cable"]["fold_at_mm"] - half, J["cable"]["fold_at_mm"] + half)
            self.assertEqual(len(s["clamp"]), 2)                        # one per leg
            for c in s["clamp"]:
                y0, y1 = c["from_mm"], c["to_mm"]
                self.assertLess(y0, y1)
                for z0, z1 in [bend] + stiff + hdr:
                    self.assertTrue(y1 <= z0 - MARGIN + 1e-6 or y0 >= z1 + MARGIN - 1e-6,
                                    (s["mandrel_radius_mm"], c, (z0, z1)))
                self.assertGreaterEqual(c["width_mm"], J["cable"]["width_mm"])

    def test_block_holds_each_leg_up_to_its_header(self):
        for s in setups():
            r = s["mandrel_radius_mm"]
            self.assertAlmostEqual(s["block"]["thickness_mm"], 2 * r)            # the legs lie on its faces
            flat = J["cable"]["fold_at_mm"] - math.pi * r / 2                   # each leg's flat run
            self.assertGreaterEqual(s["block"]["length_mm"], r + flat)          # past the cable's ends
            self.assertGreaterEqual(s["block"]["width_mm"], J["cable"]["width_mm"])
            self.assertGreater(s["block"]["relief_depth_mm"], DATA["stiffener"]["thickness_mm"])
            stiff_end = max(sh["end"][1] for sh in BOARD["shapes"] if sh["layer"] == "User.16" and sh["end"][1] < 50)
            relief = s["block"]["relief_from_end_mm"]
            self.assertGreater(relief, stiff_end)                               # the stiffener sits in the relief
            self.assertLess(relief, min(c["from_mm"] for c in s["clamp"]))     # the clamp presses on the flat face

    def test_headers_face_out(self):
        self.assertEqual(J["cable"]["header_face"], "outside")


if __name__ == "__main__":
    unittest.main()
