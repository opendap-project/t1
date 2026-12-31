"""The fixture board's plan (pcb/layout.py), without KiCad: the receptacle's nets are the T1 HAT mount's contact
map, every leg ends on its SMA jack's centre land, all six legs are one length, no leg comes near another net, and
nothing stands in the cable's path."""

import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import layout  # noqa: E402

DATA = layout.load()
BOARD = layout.plan(DATA)
LEGS = DATA["sma"]["order"]


def seg_dist(a, b, c, d):
    """Shortest distance between segments ab and cd."""
    def pd(p, q, r):
        qx, qy = r[0] - q[0], r[1] - q[1]
        L = qx * qx + qy * qy
        t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - q[0]) * qx + (p[1] - q[1]) * qy) / L))
        return math.hypot(p[0] - q[0] - t * qx, p[1] - q[1] - t * qy)

    def cross(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    if cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0:
        return 0.0
    return min(pd(a, c, d), pd(b, c, d), pd(c, a, b), pd(d, a, b))


def leg_tracks(net):
    return [t for t in BOARD["tracks"] if t["net"] == net]


def length(tracks):
    return sum(math.hypot(t["end"][0] - t["start"][0], t["end"][1] - t["start"][1]) for t in tracks)


class Receptacle(unittest.TestCase):
    def test_nets_are_the_hat_mount_map(self):
        j1 = [f for f in BOARD["footprints"] if f["ref"] == "J201"][0]
        self.assertEqual(j1["pads"]["3"], "VBUS")
        self.assertEqual(j1["pads"]["4"], "GND")
        self.assertEqual(j1["pads"]["34"], "CC")
        self.assertEqual((j1["pads"]["35"], j1["pads"]["37"]), ("SSTX_P", "SSTX_N"))
        self.assertEqual((j1["pads"]["44"], j1["pads"]["46"]), ("D_P", "D_N"))
        self.assertNotIn("36", j1["pads"])                              # a spare: no net
        self.assertNotIn("1", j1["pads"])                               # a metal fitting


class Legs(unittest.TestCase):
    def test_each_leg_from_its_land_to_its_jack(self):
        for i, line in enumerate(LEGS):
            net = DATA["nets"][line]
            tr = leg_tracks(net)
            self.assertTrue(tr, net)
            start = layout.land_end(DATA, layout.CONTACT[line])
            end = layout.sma_land(DATA, i)
            pts = [tuple(t["start"]) for t in tr] + [tuple(t["end"]) for t in tr]
            self.assertIn(start, pts, net)
            self.assertIn(end, pts, net)

    def test_one_length(self):
        lengths = [length(leg_tracks(DATA["nets"][line])) for line in LEGS]
        self.assertLess(max(lengths) - min(lengths), DATA["legs"]["match_mm"], lengths)

    def test_corners_at_45_degrees(self):
        """CRAFT-42: no corner turns more than 45 degrees."""
        for line, pts in layout.legs(DATA).items():
            for a, b, c in zip(pts, pts[1:], pts[2:]):
                u, v = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
                cos = (u[0] * v[0] + u[1] * v[1]) / (math.hypot(*u) * math.hypot(*v))
                self.assertGreater(cos, math.cos(math.radians(45.5)), (line, a, b, c))

    def test_widths(self):
        for line in LEGS:
            ws = {t["width"] for t in leg_tracks(DATA["nets"][line])}
            self.assertEqual(ws, {DATA["legs"]["width_mm"], DATA["legs"]["neck_width_mm"]}, line)

    def test_clearance_between_nets(self):
        tr = [t for t in BOARD["tracks"] if t["layer"] == "F.Cu"]
        for i, a in enumerate(tr):
            for b in tr[i + 1:]:
                if a["net"] == b["net"]:
                    continue
                gap = seg_dist(a["start"], a["end"], b["start"], b["end"]) - (a["width"] + b["width"]) / 2
                self.assertGreaterEqual(gap, layout.CLEARANCE - 1e-6, (a, b))


class Placement(unittest.TestCase):
    def test_jacks_on_the_right_edge(self):
        smas = [f for f in BOARD["footprints"] if f["fpid"] == DATA["sma"]["footprint"]]
        self.assertEqual(len(smas), 6)
        ys = sorted(layout.sma_land(DATA, i)[1] for i in range(6))
        self.assertTrue(all(b - a >= DATA["sma"]["pitch_mm"] - 1e-6 for a, b in zip(ys, ys[1:])))

    def test_sense_pads_kelvin(self):
        """C5, C7: each sense pad is top-side only and no pour reaches it or its track (keep-out areas)."""
        refs = {f["ref"]: f for f in BOARD["footprints"]}
        names = {a["name"] for a in BOARD["areas"]}
        for ref, net in (("TP302", "VBUS"), ("TP303", "GND")):
            self.assertNotIn("THT", refs[ref]["fpid"])
            self.assertIn("SENSE_%s_PAD" % net, names)
            self.assertIn("SENSE_%s_0" % net, names)

    def test_cable_band_clear(self):
        cx = DATA["receptacle"]["at"][0]
        band = DATA["receptacle"]["cable_band_mm"]
        for f in BOARD["footprints"]:
            if f["ref"] != "J201":
                self.assertGreater(abs(f["at"][0] - cx), band, f["ref"])


if __name__ == "__main__":
    unittest.main()
