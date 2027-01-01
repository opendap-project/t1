"""Exposed-pad thermal microvias (ep_microvias.py): the RK809 pattern of the thermal study."""

import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import ep_microvias as ep  # noqa: E402

LAND, APERTURE, THROUGH = 0.275, 1.00, 0.454   # microvia land, paste aperture, the land's through-via pad


class Pattern(unittest.TestCase):
    def setUp(self):
        self.pts = ep.PADS[0]["points"]

    def test_the_studys_24_channel_points(self):
        self.assertEqual(len(self.pts), 24)
        self.assertIn((0.0, 0.725), self.pts)
        self.assertIn((-1.45, 2.175), self.pts)
        self.assertIn((2.175, 1.45), self.pts)

    def test_clear_of_the_apertures(self):
        centres = [-2.175, -0.725, 0.725, 2.175]
        for x, y in self.pts:
            for ax in centres:
                for ay in centres:
                    gap = max(abs(x - ax), abs(y - ay)) - APERTURE / 2 - LAND / 2
                    self.assertGreaterEqual(round(gap, 4), 0.0875, (x, y, ax, ay))

    def test_clear_of_the_through_vias(self):
        for x, y in self.pts:
            for tx in (-1.45, 0, 1.45):
                for ty in (-1.45, 0, 1.45):
                    self.assertGreaterEqual(round(math.hypot(x - tx, y - ty) - LAND / 2 - THROUGH / 2, 4), 0.36)

    def test_symmetric_under_the_lands_rotations_and_mirror(self):
        s = set(self.pts)
        self.assertEqual({(-y, x) for x, y in s}, s)
        self.assertEqual({(-x, y) for x, y in s}, s)


class Apply(unittest.TestCase):
    def test_added_once_at_the_part(self):
        route = {"vias": [{"net": "GND", "via": "through", "at": [95.2, 75.0]}]}
        pos = {"U1101": [-4.8, 25.0, 0, "B", "POWER"]}
        route, n = ep.apply(route, pos)
        self.assertEqual(n, 24)
        self.assertIn({"net": "GND", "via": "l8-l7", "at": [95.2, 75.725]}, route["vias"])
        self.assertEqual(ep.apply(route, pos)[1], 0)


if __name__ == "__main__":
    unittest.main()
