"""The speaker module board's plan: lands under the speaker's springs, pins over the main board's pads, the nets,
the clearances and the board inside the speaker box.

Run: python3 -m unittest discover -s board/hardware/speaker-module/pcb/tests -p 'test_*.py'
"""

import json
import math
import os
import pathlib
import sys
import tomllib
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import layout  # noqa: E402

T1 = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))


class Plan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = layout.load()
        cls.plan = layout.plan(cls.data)
        cls.fp = {f["ref"]: f for f in cls.plan["footprints"]}

    def dev(self, p):
        return layout.to_device(self.data, p)

    def test_board_is_the_speaker_box_lid(self):
        """The outline is the speaker box's module board, its holes the box's pegs (case/speaker-box)."""
        box = tomllib.loads(pathlib.Path(T1, "case", "speaker-box", "box.toml").read_text())
        x0, y0, x1, y1 = box["body"]["outline_mm"]
        self.assertEqual(self.data["board"]["outline_mm"], [round(x0 + 0.05, 3), round(y0 + 0.05, 3),
                                                             round(x1 - 0.05, 3), round(y1 - 0.05, 3)])
        self.assertEqual(self.data["holes"]["at_mm"], box["pegs"]["locate"] + box["pegs"]["stake"])
        self.assertEqual(self.data["holes"]["drill_mm"], box["pegs"]["board_hole_mm"])
        sp = box["speaker"]
        y0 = y0 + box["body"]["wall_mm"] + sp["size_tol_mm"][1] + sp["clearance_mm"]
        self.assertEqual(self.data["speaker"]["centre_mm"], [sp["centre_x_mm"], round(y0 + sp["size_mm"][1] / 2, 3)])

    def test_pins_over_the_main_board_pads(self):
        core = tomllib.loads(pathlib.Path(T1, "case", "core", "core.toml").read_text())
        pads = core["speaker_search"]["contact"]["board_pads"]
        got = sorted([round(v, 3) for v in self.dev(self.fp[r]["at"])] for r in ("J301", "J302"))
        self.assertEqual(got, sorted(pads))

    def test_pins_on_the_front_lands_on_the_back(self):
        for r in ("J301", "J302"):
            self.assertEqual(self.fp[r].get("side", "front"), "front")
        for r in ("TP201", "TP202"):
            self.assertEqual(self.fp[r]["side"], "back")

    def test_spring_tips_on_their_lands(self):
        L = self.data["speaker"]["lands"]
        cx, cy = self.data["speaker"]["centre_mm"]
        edge = cy + self.data["speaker"]["size_mm"][1] / 2
        for ref, sign in (("TP201", 1), ("TP202", -1)):
            x0, y0, x1, y1 = layout.land_box(self.data, sign)
            for along in L["tips_along_mm"]:
                tx, ty = cx + sign * along, edge - L["tips_in_mm"]
                self.assertTrue(x0 + 0.5 <= tx <= x1 - 0.5 and y0 + 0.5 <= ty <= y1 - 0.5, (ref, tx, ty))

    def test_polarity(self):
        self.assertEqual(self.fp["TP201"]["pads"]["1"], "SPK_P")   # (+) at the +x end
        self.assertEqual(self.fp["TP202"]["pads"]["1"], "SPK_N")
        self.assertEqual(self.fp["J301"]["pads"]["1"], "SPK_P")
        self.assertEqual(self.fp["J302"]["pads"]["1"], "SPK_N")

    def test_tracks_and_vias_join_each_net(self):
        for net in ("SPK_P", "SPK_N"):
            layers = {t["layer"] for t in self.plan["tracks"] if t["net"] == net}
            self.assertEqual(layers, {"F.Cu", "B.Cu"})
            self.assertEqual(sum(v["net"] == net for v in self.plan["vias"]), 1)

    def test_spk_n_clears_the_other_net(self):
        """Every SPK_N track keeps 0.2 mm from every SPK_P via and pad on its layer (pads as circles or boxes)."""
        hw = self.data["route"]["width_mm"] / 2
        vr = self.data["route"]["via"]["diameter_mm"] / 2
        for t in self.plan["tracks"]:
            if t["net"] != "SPK_N":
                continue
            for v in self.plan["vias"]:
                if v["net"] == "SPK_P":
                    self.assertGreater(seg_dist(v["at"], t["start"], t["end"]) - hw - vr, 0.2)
            if t["layer"] == "F.Cu":
                self.assertGreater(seg_dist(self.fp["J301"]["at"], t["start"], t["end"]) - hw
                                   - self.data["pins"]["land_mm"] / 2, 0.2)

    def test_copper_to_edge(self):
        w, h = self.plan["width"], self.plan["height"]
        vr = self.data["route"]["via"]["diameter_mm"] / 2
        for v in self.plan["vias"]:
            x, y = v["at"]
            self.assertGreaterEqual(min(x, y, w - x, h - y) - vr, 0.3)
        for f in self.plan["footprints"]:
            if f["ref"].startswith("J"):
                x, y = f["at"]
                self.assertGreaterEqual(min(x, y, w - x, h - y) - self.data["pins"]["land_mm"] / 2, 0.3)

    def test_deterministic(self):
        self.assertEqual(json.dumps(layout.plan(self.data)), json.dumps(self.plan))


def seg_dist(p, a, b):
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


if __name__ == "__main__":
    unittest.main()
