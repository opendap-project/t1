# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import stagewiring  # noqa: E402

PATTERNS = [{"netclass": "PWR_MIC", "pattern": "MIC_*"}]
WIRING = {"tracks": [{"net": "GND", "layer": "B.Cu", "width_mm": 0.3, "points": [(0, 0), (1, 0)]},
                     {"net": "/LED_R", "layer": "B.Cu", "width_mm": 0.1, "points": [(0, 1), (1, 1), (1, 2)]},
                     {"net": "MIC_1V8", "layer": "F.Cu", "width_mm": 0.2, "points": [(0, 3), (2, 3)]}],
          "vias": [{"net": "/LED_R", "via": "flex", "at": (1, 2)}, {"net": "MIC_1V8", "via": "flex", "at": (2, 3)}]}


class Split(unittest.TestCase):
    def test_stage_keeps_its_nets_and_the_plane(self):
        keep, outs = stagewiring.split(WIRING, {"nets": ["class:PWR_MIC"]}, PATTERNS, {"GND"}, {"flex": 0.35})
        self.assertEqual(sorted(t["net"] for t in keep["tracks"]), ["GND", "MIC_1V8"])
        self.assertEqual([v["net"] for v in keep["vias"]], ["MIC_1V8"])
        # LED_R: two segments and a via become keep-outs, the via's on both layers
        self.assertEqual(len(outs), 3)
        self.assertEqual(outs[-1]["layers"], ["F.Cu", "B.Cu"])

    def test_grow(self):
        # a net that needs more than the router's clearance (FFX-24) gets wider keep-outs
        _, outs = stagewiring.split(WIRING, {"names": ["GND"]}, PATTERNS, set(), {"flex": 0.35}, {"/LED_R": 0.1})
        ys = [p[1] for p in outs[0]["polygon_mm"]]
        self.assertAlmostEqual(max(ys) - min(ys), 0.2)
        mic = [o for o in outs if o["layers"] == ["F.Cu"]][0]
        ys = [p[1] for p in mic["polygon_mm"]]
        self.assertAlmostEqual(max(ys) - min(ys), 0.2)

    def test_names_and_exclude(self):
        st = {"nets": ["*"], "exclude": ["class:PWR_MIC"]}
        self.assertTrue(stagewiring.in_stage(st, "/LED_R", None))
        self.assertFalse(stagewiring.in_stage(st, "MIC_1V8", "PWR_MIC"))
        self.assertTrue(stagewiring.in_stage({"names": ["/LED_R"]}, "/LED_R", None))
        self.assertFalse(stagewiring.in_stage({"names": ["/LED_R"]}, "/LED_G", None))

    def test_outline_covers_the_copper(self):
        poly = stagewiring.segment_poly((0, 0), (2, 0), 0.2)
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        self.assertAlmostEqual(min(xs), -0.1)
        self.assertAlmostEqual(max(xs), 2.1)
        self.assertAlmostEqual(min(ys), -0.1)
        self.assertAlmostEqual(max(ys), 0.1)
        for x, y in stagewiring.octagon((0, 0), 0.35):
            self.assertAlmostEqual((x * x + y * y) ** 0.5 * 0.9238795, 0.175, places=6)

    def test_toml(self):
        text = stagewiring.keepouts_toml([{"layers": ["B.Cu"], "kind": "keepout", "polygon_mm": [(0, 0), (1, 0)]}])
        self.assertIn('[[keepout]]\nlayers = ["B.Cu"]\nkind = "keepout"\npolygon_mm = [[0.0000, 0.0000], [1.0000', text)


if __name__ == "__main__":
    unittest.main()
