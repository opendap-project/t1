"""Checks of the HAT flat cable's board plan against its spec (board/docs/specs/hat-flat-cable.md), without KiCad."""

import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ends  # noqa: E402
import layout  # noqa: E402

BOARD = layout.plan()
PAIRS = [("SSTX_P", "SSTX_N"), ("SSRX_P", "SSRX_N"), ("D_P", "D_N")]


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def seg_point(p, a, b):
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)))
    return dist(p, (ax + t * dx, ay + t * dy))


class Plan(unittest.TestCase):
    def test_same_plan_twice(self):
        self.assertEqual(BOARD, layout.plan())

    def test_outline(self):
        # §5: 22.7 mm body (HFC-28); cable.toml: 100 mm, the HFC-27 maximum
        self.assertAlmostEqual(BOARD["width"], 22.7)
        self.assertAlmostEqual(BOARD["length"], 100.0)

    def test_headers_on_grid_inside_the_outline(self):
        for f in BOARD["footprints"]:
            x, y = f["at"]
            for v in (x, y):
                self.assertAlmostEqual(round(v / layout.GRID) * layout.GRID, v, places=6)     # CRAFT-30
            self.assertGreaterEqual(x + layout.COURTYARD[0], 0)
            self.assertLessEqual(x + layout.COURTYARD[2], BOARD["width"] - layout.STIFF_EDGE)   # CRAFT-203

    def test_land_n_on_land_n_at_both_ends(self):
        a, b = BOARD["footprints"]
        self.assertEqual(a["pads"], b["pads"])          # §3: land n of one end joins land n of the other
        # each land carries the line of the receptacle contact it meets, row-swapped (test_mating.py)
        self.assertEqual(a["pads"]["4"], "VBUS")
        self.assertEqual(a["pads"]["3"], "GND")
        self.assertEqual(a["pads"]["33"], "CC")


class Pairs(unittest.TestCase):
    def test_lanes_in_the_pair_band_and_apart(self):
        lanes = sorted((x, n) for n, x in layout.Plan(layout.cable_nets.load(), {}).lanes.items())
        xs = [x for x, _ in lanes]
        self.assertGreaterEqual(xs[0] - 0.0425, 19.1 + 0.6)     # 0.65 mm margin less the trace's half width
        self.assertLessEqual(xs[-1] + 0.0425, 22.1 - 0.6)
        for (p, n) in PAIRS:
            d = dict((nm, x) for x, nm in lanes)
            self.assertAlmostEqual(d[n] - d[p], 0.085 + 0.140)  # §6: 85 / 140 um
        self.assertGreaterEqual(min(b - a for a, b in zip(xs, xs[1:])) - 0.085, 0.140 - 1e-9)

    def test_pair_members_take_their_vias_side_by_side(self):
        # HFC-07: both members of a pair take the same number of vias, side by side, at each end
        for p, n in PAIRS:
            vp = sorted(v["at"] for v in BOARD["vias"] if v["net"] == p)
            vn = sorted(v["at"] for v in BOARD["vias"] if v["net"] == n)
            self.assertEqual(len(vp), 2)
            self.assertEqual(len(vn), 2)
            for a, b in zip(sorted(vp, key=lambda t: t[1]), sorted(vn, key=lambda t: t[1])):
                self.assertAlmostEqual(a[1], b[1])

    def test_pairs_on_L2_outside_the_headers(self):
        conn = [a["poly"] for a in BOARD["areas"] if a["name"] == "HFC_CONNECTOR"]
        ys = [(min(p[1] for p in poly), max(p[1] for p in poly)) for poly in conn]
        for t in BOARD["tracks"]:
            if t["net"] in sum(PAIRS, ()) and t["layer"] != layout.L2:
                for pt in (t["start"], t["end"]):
                    self.assertTrue(any(y0 <= pt[1] <= y1 for y0, y1 in ys), t)

    def test_cc_clear_of_the_pairs(self):
        # HFC-04: CC 0.4 mm from the pairs, on the layer they share (L2) and through the vias
        cc = [t for t in BOARD["tracks"] if t["net"] == "CC" and t["layer"] == layout.L2]
        pair_vias = [v for v in BOARD["vias"] if v["net"] in sum(PAIRS, ())]
        for t in cc:
            for v in pair_vias:
                gap = seg_point(v["at"], t["start"], t["end"]) - t["width"] / 2 - v["diameter"] / 2
                self.assertGreaterEqual(gap, 0.4 - 1e-6, (t, v))


class Grounds(unittest.TestCase):
    def test_every_power_and_ground_land_has_its_own_via(self):
        # HFC-12 (every GND position) and HFC-16 (every power pad): a track from the land's centre to a via
        pads = BOARD["footprints"][0]["pads"]
        for f in BOARD["footprints"]:
            x0, y0 = f["at"]
            for c, net in pads.items():
                if net not in ("VBUS", "GND"):
                    continue
                n = int(c)
                centre = (round(x0 + layout.contact_x(n), 4), round(y0 + layout.contact_row(n) * layout.PAD_ROW_Y, 4))
                tracks = [t for t in BOARD["tracks"] if t["net"] == net and t["start"] == centre]
                self.assertEqual(len(tracks), 1, (f["ref"], c))
                path, end = tracks[0], None
                while True:          # follow the track to its end
                    end = path["end"]
                    nxt = [t for t in BOARD["tracks"] if t["net"] == net and t["start"] == end]
                    if not nxt:
                        break
                    path = nxt[0]
                self.assertTrue(any(v["at"] == end and v["net"] == net for v in BOARD["vias"]), (f["ref"], c))

    def test_fences_pitch_and_bend_keep_out(self):
        # HFC-11: <= 2.0 mm pitch; HFC-26: no via in a bend zone or 1.0 mm either side
        (b0, b1, _), = layout.Plan(layout.cable_nets.load(), {}).fold_zones()
        for v in BOARD["vias"]:
            self.assertFalse(b0 - 1.0 - 0.175 <= v["at"][1] <= b1 + 1.0 + 0.175, v)
        fence = sorted(v["at"][1] for v in BOARD["vias"] if abs(v["at"][0] - 0.5) < 1e-6)
        self.assertLessEqual(max(b - a for a, b in zip(fence, fence[1:]) if b < b0 or a > b1), 2.0)

    def test_vbus_pour_width(self):
        # HFC-13: VBUS >= 18.15 mm wide in the body
        pour = next(z for z in BOARD["zones"] if z["net"] == "VBUS")
        xs = sorted({p[0] for p in pour["poly"]})
        self.assertGreaterEqual(xs[-1] - xs[0], 18.15)


class Bend(unittest.TestCase):
    def test_bend_zone_named_for_the_craft_rules(self):
        names = [a["name"] for a in BOARD["areas"] if a["name"].startswith("BEND")]
        self.assertEqual(names, ["BEND1_R4.2_A180_S"])          # CRAFT-204, HFC-25

    def test_stiffeners_clear_of_the_bend(self):
        # HFC-21: stiffener edges >= 1.0 mm from any bend zone
        (b0, b1, _), = layout.Plan(layout.cable_nets.load(), {}).fold_zones()
        for s in BOARD["shapes"]:
            if s["layer"] == "User.16":
                ys = (s["start"][1], s["end"][1])
                self.assertTrue(max(ys) <= b0 - 1.0 or min(ys) >= b1 + 1.0, s)


class Lines(unittest.TestCase):
    def test_via_lines_clear_of_the_lands(self):
        # pcbway-flex v2: SMD pad to track 0.15 mm; the first line starts there
        pl = layout.Plan(layout.cable_nets.load(), {})
        first = ends.lines(pl)[0]
        self.assertAlmostEqual(first - pl.via_d / 2 - (layout.PAD_ROW_Y + layout.PAD_LEN / 2), layout.SMD_TO_TRACK)


if __name__ == "__main__":
    unittest.main()
