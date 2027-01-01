# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""The stack at the faceplate anchors (faceplate ADR 0003 items 3 and 6): the threaded sleeve fills the gap, the
screw's tip stays under the display, nothing lies between the seat and the display (T1-031), the flex carries no part
inside an anchor's keep-out, and the board's parts under the keep-out stay under the frame's ring round the sleeve."""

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

    def test_the_sleeve_fills_the_gap(self):
        self.assertEqual(self.stack["sleeve"]["z_mm"], self.anchors["z_mm"])
        self.assertEqual(self.stack["sleeve"]["od_mm"], self.anchors["standoff_od_mm"])

    def test_the_tip_stays_under_the_display(self):
        """The anchor-joint matrix's tip range for the recorded screw stays under the ceiling, under the seat."""
        import importlib.util
        spec = importlib.util.spec_from_file_location("anchor_joint", TOUCH / "studies" / "anchor-joint" / "study.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        c = mod.load()
        s = mod.best_screw(c, next(o for o in c["option"] if o["key"] == "sleeve-174ph-down"))
        self.assertEqual(s["length"], self.stack["screw"]["length_mm"])
        self.assertLessEqual(s["hi"], self.stack["screw"]["tip_ceiling_z_mm"])
        self.assertLess(self.stack["screw"]["tip_ceiling_z_mm"], self.stack["seat_z_mm"])

    def test_no_flex_part_inside_a_keep_out(self):
        parts = flex_parts()
        self.assertTrue(parts, "no footprint read from the flex board")
        r = self.stack["keep_out_radius_mm"]
        for ref, x, y in parts:
            for ax, ay in self.anchors["at_mm"]:
                self.assertGreater(math.hypot(x - ax, y - ay), r, "%s inside the keep-out of (%g, %g)" % (ref, ax, ay))

    def test_the_stack_fits_the_envelope(self):
        """Every layer above the seat under the display lies within the device's thickness stack (T1-031): the seat
        is the display module's back face, so the envelope leaves no room above it under the display."""
        env = tomllib.loads((ROOT / "product" / "records" / "envelope.toml").read_text())
        z, back = env["body"]["thickness_mm"] / 2, {}
        for layer in env["layer"]:
            back[layer["id"]] = round(z - layer["thickness_mm"], 3)
            z -= layer["thickness_mm"]
        self.assertEqual(back["display"], self.stack["seat_z_mm"])
        self.assertTrue(all(layer["where"] in ("under", "beside") for layer in self.stack["layer"]))
        top = self.stack["seat_z_mm"] + sum(layer["mm"] for layer in self.stack["layer"] if layer["where"] == "under")
        self.assertLessEqual(round(top, 3), back["display"])

    def test_board_parts_under_the_keep_out_stay_under_the_seat(self):
        self.parts_under(self.stack["keep_out_radius_mm"], self.stack["seat_z_mm"])

    def test_board_parts_under_the_frames_ring_stay_under_it(self):
        self.parts_under(self.stack["ring_radius_mm"], self.stack["ring_bottom_z_mm"])

    def parts_under(self, r, ceiling):
        """Every front part of the board whose courtyard comes within r of an anchor stays board_clearance_mm under
        the ceiling (the seat, or the bottom of the frame's ring round the sleeve)."""
        facts = json.loads((ROOT / "board" / "export" / "t1-main-board.facts.json").read_text())
        room = ceiling - self.stack["board_front_z_mm"] - self.stack["board_clearance_mm"]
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
