# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""The stack at the faceplate anchors (faceplate ADR 0003 item 6): the flex stays below the nut in z, carries no part
inside an anchor's keep-out, and the board's parts under the keep-out stay under the seat."""

import json
import math
import re
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
TOUCH = ROOT / "faceplates" / "touch" / "hardware"


def load():
    stack = tomllib.loads((TOUCH / "anchor-stack.toml").read_text())
    iface = tomllib.loads((ROOT / "interfaces" / "faceplate" / "interface.toml").read_text())
    return stack, iface["mechanical"]["anchors"]


def z_of(stack, name):
    """The (bottom, top) z of a layer."""
    z = stack["seat_z_mm"]
    for layer in stack["layer"]:
        if layer["name"] == name:
            return z, z + layer["mm"]
        z += layer["mm"]
    raise KeyError(name)


def flex_parts():
    """(ref, x, y) in the device frame of every footprint on the flex (KiCad page = (100 + x, 100 - y))."""
    text = (TOUCH / "faceplate-flex" / "faceplate-flex.kicad_pcb").read_text()
    out = []
    for m in re.finditer(r'\(footprint "[^"]*"\s*(?:\([^()]*\)\s*)*?\(at ([-\d.]+) ([-\d.]+)[^)]*\)(.*?)\(property "Reference" "([^"]+)"',
                         text, re.S):
        out.append((m.group(4), float(m.group(1)) - 100.0, 100.0 - float(m.group(2))))
    return out


class AnchorStackTest(unittest.TestCase):
    def setUp(self):
        self.stack, self.anchors = load()

    def test_the_seat_is_the_interfaces(self):
        self.assertEqual(self.stack["seat_z_mm"], self.anchors["z_mm"][1])
        self.assertEqual(self.stack["board_front_z_mm"], self.anchors["z_mm"][0])

    def test_the_nut_sits_above_the_flex_with_a_floor(self):
        _, flex_top = z_of(self.stack, "flex")
        _, adhesive_top = z_of(self.stack, "flex adhesive to the channel's ceiling")
        nut_bottom, _ = z_of(self.stack, "nut")
        self.assertGreater(flex_top, self.stack["seat_z_mm"])          # the flex stays in its channel, above the seat
        self.assertGreaterEqual(round(nut_bottom - adhesive_top, 3), 0.3)

    def test_the_nut_is_the_din_562_height(self):
        b, t = z_of(self.stack, "nut")
        self.assertAlmostEqual(t - b, 1.2)

    def test_no_flex_part_inside_a_keep_out(self):
        parts = flex_parts()
        self.assertTrue(parts, "no footprint read from the flex board")
        r = self.stack["keep_out_radius_mm"]
        for ref, x, y in parts:
            for ax, ay in self.anchors["at_mm"]:
                self.assertGreater(math.hypot(x - ax, y - ay), r, "%s inside the keep-out of (%g, %g)" % (ref, ax, ay))

    @unittest.expectedFailure
    def test_the_stack_fits_the_envelope(self):
        """Every layer above the seat lies within the device's thickness stack (T1-031): the seat is the display
        module's back face, so the envelope leaves no room above it at the anchors. Expected to fail while touch
        faceplate ADR 0003's anchor joint is open (its Notes): the layers exceed T1-031 by their sum. Remove the
        decorator when the joint is decided within the stack; an unexpected pass fails the run."""
        env = tomllib.loads((ROOT / "product" / "records" / "envelope.toml").read_text())
        z, back = env["body"]["thickness_mm"] / 2, {}
        for layer in env["layer"]:
            back[layer["id"]] = round(z - layer["thickness_mm"], 3)
            z -= layer["thickness_mm"]
        self.assertEqual(back["display"], self.stack["seat_z_mm"])
        top = self.stack["seat_z_mm"] + sum(layer["mm"] for layer in self.stack["layer"])
        self.assertLessEqual(round(top, 3), back["display"])

    def test_board_parts_under_the_keep_out_stay_under_the_seat(self):
        facts = json.loads((ROOT / "board" / "export" / "t1-main-board.facts.json").read_text())
        room = self.stack["seat_z_mm"] - self.stack["board_front_z_mm"] - self.stack["board_clearance_mm"]
        r = self.stack["keep_out_radius_mm"]
        for p in facts["parts"]:
            if p["side"] != "front" or p["ref"].startswith(("H", "DH", "FID")):
                continue
            x0, y0, x1, y1 = p["box"]
            for ax, ay in self.anchors["at_mm"]:
                d = math.hypot(max(x0 - ax, 0, ax - x1), max(y0 - ay, 0, ay - y1))
                if d < r:
                    self.assertLessEqual(p["z"][1], room, "%s under the keep-out of (%g, %g)" % (p["ref"], ax, ay))


if __name__ == "__main__":
    unittest.main()
