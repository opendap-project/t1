"""The 2x-thru board's plan (pcb/layout.py): two fixture legs back to back between two of the fixture's SMA transitions."""

import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import layout  # noqa: E402

DATA = layout.load()
BOARD = layout.plan(DATA)


def length(tracks):
    return sum(math.hypot(t["end"][0] - t["start"][0], t["end"][1] - t["start"][1]) for t in tracks)


class Thru(unittest.TestCase):
    def test_twice_a_leg(self):
        leg, _ = layout.leg_facts(DATA)
        line = [t for t in BOARD["tracks"] if t["net"] == layout.LINE]
        self.assertLess(abs(length(line) - 2 * leg), DATA["board"]["grid_mm"] / 2)
        self.assertLess(abs(layout.check_length(DATA)), DATA["board"]["grid_mm"] / 2)

    def test_neck_twice_the_mean(self):
        _, neck = layout.leg_facts(DATA)
        fl = DATA["fixture_data"]["legs"]
        necked = [t for t in BOARD["tracks"] if t["width"] == fl["neck_width_mm"]]
        self.assertAlmostEqual(length(necked), 2 * neck, places=3)
        self.assertTrue(all(t["width"] in (fl["width_mm"], fl["neck_width_mm"]) for t in BOARD["tracks"]))

    def test_the_fixtures_transition_at_each_end(self):
        fx = layout.fx
        j1, j2 = BOARD["footprints"][:2]
        self.assertEqual(j1["at"][0], -fx.SMA_EDGE)
        self.assertAlmostEqual(j2["at"][0] - BOARD["width"], fx.SMA_EDGE)
        line = [t for t in BOARD["tracks"] if t["net"] == layout.LINE]
        self.assertAlmostEqual(line[0]["start"][0], fx.SMA_LAND_IN)
        self.assertAlmostEqual(BOARD["width"] - line[-1]["end"][0], fx.SMA_LAND_IN)

    def test_on_the_grid(self):
        g = DATA["board"]["grid_mm"]
        for f in BOARD["footprints"]:
            for v in f["at"]:
                self.assertAlmostEqual(round(v / g) * g, v, places=4, msg=f["ref"])


if __name__ == "__main__":
    unittest.main()
