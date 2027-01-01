"""The flex in the case's envelope (pcb/envelope.py): inside the cavity with its rounded corners and clear of the
faceplate's anchor standoffs, each by flex.toml's envelope_clearance."""

import math
import os
import sys
import tomllib
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.dirname(HERE)
REPO = os.path.normpath(os.path.join(PCB, *[os.pardir] * 5))
sys.path.insert(0, PCB)
sys.path.insert(0, os.path.join(REPO, "interfaces"))
import build  # noqa: E402
import envelope  # noqa: E402
import layout  # noqa: E402


def anchors():
    with open(os.path.join(REPO, "interfaces", "faceplate", "interface.toml"), "rb") as f:
        a = tomllib.load(f)["mechanical"]["anchors"]
    return dict(zip(("H1", "H2", "H3", "H4"), (tuple(p) for p in a["at_mm"]))), a["standoff_od_mm"]


def square(x0, y0, x1, y1):
    """A square outline (page frame), as outline() gives it."""
    pts = [(x0, y0), (x0, y1), (x1, y1), (x1, y0), (x0, y0)]
    return [{"kind": "segment", "start": (100 + a[0], 100 - a[1]), "end": (100 + b[0], 100 - b[1])}
            for a, b in zip(pts, pts[1:])]


class Fixtures(unittest.TestCase):
    CAV = (-30.0, -46.0, 30.0, 46.0)

    def test_square_corner_past_the_rounded_wall(self):
        out = envelope.check(square(-29.8, -10, -20, 45.8), self.CAV, 3.8, {}, 3.6, 0.2)
        self.assertEqual([o["what"] for o in out], ["wall"])
        self.assertGreater(out[0]["short_by"], 1.0)         # the square corner reaches past the 3.8 mm arc

    def test_clear_of_a_standoff_by_the_clearance(self):
        items = square(-29.8, -10, -28.2, 10)
        self.assertEqual(envelope.check(items, self.CAV, 3.8, {"H": (-26.2, 0.0)}, 3.6, 0.2), [])
        out = envelope.check(items, self.CAV, 3.8, {"H": (-26.3, 0.0)}, 3.6, 0.2)
        self.assertEqual((out[0]["what"], out[0]["short_by"]), ("H", 0.1))

    def test_a_standoff_inside_the_flex_fails(self):
        out = envelope.check(square(-29.8, -10, -20, 10), self.CAV, 3.8, {"H": (-25.0, 0.0)}, 3.6, 0.2)
        self.assertEqual(out[0]["what"], "H")
        self.assertGreater(out[0]["short_by"], 1.8)

    def test_a_notch_concentric_with_a_standoff_measures_its_radius(self):
        # a quarter notch of radius 2.1 round (0, 0), page frame: the chords polygon() draws it with come closer
        # than 2.1, the arc itself does not, so a 3.8 mm standoff keeps exactly 0.2 mm
        r = 2.1
        q = [(-r, 0.0), (-r * math.cos(math.pi / 4), r * math.sin(math.pi / 4)), (0.0, r)]
        arc = {"kind": "arc", "start": (100 + q[0][0], 100 - q[0][1]), "mid": (100 + q[1][0], 100 - q[1][1]),
               "end": (100 + q[2][0], 100 - q[2][1])}
        self.assertAlmostEqual(envelope.item_dist((0.0, 0.0), arc), r, places=5)
        self.assertAlmostEqual(envelope.item_dist((-4.0, -1.0), arc), math.hypot(1.9, 1.0), places=5)


class Flex(unittest.TestCase):
    def test_the_flex_fits_the_envelope(self):
        data = layout.mating.load()
        j = build.j5301()
        tip = (j[0] - 100.0, 100.0 - (j[1] + data["pcb"]["tail_tip_from_connector"]))
        items = layout.outline(layout.geometry(data, tip))
        at, od = anchors()
        p = data["pcb"]
        self.assertEqual(envelope.check(items, p["cavity"], p["cavity_radius"], at, od, p["envelope_clearance"]), [])

    def test_the_bend_centre_is_h1(self):
        self.assertEqual(tuple(layout.mating.load()["pcb"]["bend_centre"]), anchors()[0]["H1"])


if __name__ == "__main__":
    unittest.main()
