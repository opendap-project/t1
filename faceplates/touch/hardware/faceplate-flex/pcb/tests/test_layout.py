"""The flex board's plan (pcb/layout.py, pcb/escape.py) against the spec: the tail on the main board's J5301, the
outline in the body, the parts off the display footprint, the DSI pairs (FFX-12 to FFX-15) and the escapes."""

import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.dirname(HERE)
REPO = os.path.normpath(os.path.join(PCB, *[os.pardir] * 5))
sys.path.insert(0, PCB)
sys.path.insert(0, os.path.join(REPO, "interfaces"))
import build  # noqa: E402
import escape  # noqa: E402
import footbus  # noqa: E402
import headbus  # noqa: E402
import interfaces  # noqa: E402
import layout  # noqa: E402
import neckbus  # noqa: E402
import supplies  # noqa: E402


def dev(p):
    return (p[0] - 100.0, 100.0 - p[1])


def seg_point(a, b, p):
    (ax, ay), (bx, by), (px, py) = a, b, p
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)


def seg_seg(a, b, c, d):
    """Distance between segments ab and cd: 0 where they cross."""
    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1, d2, d3, d4 = cross(c, d, a), cross(c, d, b), cross(a, b, c), cross(a, b, d)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and 0 not in (d1, d2, d3, d4):
        return 0.0
    return min(seg_point(a, b, c), seg_point(a, b, d), seg_point(c, d, a), seg_point(c, d, b))


def inside(pt, poly):
    x, y = pt
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


class Plan(unittest.TestCase):
    maxDiff = None
    @classmethod
    def setUpClass(cls):
        cls.data = layout.mating.load()
        cls.j5301 = build.j5301()
        pins = {"J301": {str(n): "GND" if n in (10, 13, 16, 19, 20) else None for n in range(1, 21)},
                "J302": {str(n): None for n in range(1, 7)}}
        for n, net in ((2, "BL_LEDK"), (4, "BL_LEDA"), (6, "FP_VCI"), (7, "FP_1V8"), (9, "LCD_RST_1V8"),
                       (14, "DSI_CLK_P"), (15, "DSI_CLK_N"), (17, "DSI_D0_P"), (18, "DSI_D0_N")):
            pins["J301"][str(n)] = net
        for n, net in ((1, "TP_RST_N"), (2, "TP_INT"), (3, "I2C_SDA"), (4, "I2C_SCL"), (5, "GND"), (6, "FP_3V3")):
            pins["J302"][str(n)] = net
        pins = {r: {k: (v or "unconnected-%s-%s" % (r, k)) for k, v in p.items()} for r, p in pins.items()}
        cls.plan = layout.plan(cls.data, cls.j5301, pins=pins)
        cls.tracks = cls.plan["route"]["tracks"]

    def test_tail_lands_on_j5301(self):
        j201 = [f for f in self.plan["footprints"] if f["ref"] == "J201"][0]
        self.assertAlmostEqual(j201["at"][0], self.j5301[0], places=6)
        self.assertAlmostEqual(j201["at"][1], self.j5301[1] + self.data["pcb"]["tail_tip_from_connector"], places=6)
        self.assertEqual(j201["angle"], 0)

    def test_outline_in_the_body(self):
        x0, y0, x1, y1 = self.data["pcb"]["cavity"]
        for it in self.plan["outline"]:
            for k in ("start", "end"):
                x, y = dev(it[k])
                self.assertTrue(x0 <= x <= x1 and y0 <= y <= y1, (x, y))

    def test_parts_off_the_display(self):
        # interface §8, D18: only the tail enters the gap; every part outside the display footprint (centre and a
        # 0.5 mm margin here; KiCad's courtyards are checked against it by the build's DRC review)
        x0, y0, x1, y1 = interfaces.display_rect()
        for ref, (x, y, _, _) in self.data["pcb"]["parts"].items():
            self.assertFalse(x0 - 0.5 < x < x1 + 0.5 and y0 - 0.5 < y < y1 + 0.5, ref)

    def test_dsi_lengths_ffx14(self):
        lens = self.plan["route"]["lengths"]
        for name, (lp, ln) in lens.items():
            self.assertLessEqual(abs(lp - ln), 0.1, name)
        self.assertLessEqual(abs(lens["/DSI_CLK"][0] - lens["/DSI_D0"][0]), 0.3)

    def test_dsi_on_l2_only_in_the_twist(self):
        twist = [a["poly"] for a in self.plan["areas"] if a["name"] == "FFX_DSI_TWIST"][0]
        for t in self.tracks:
            if t["net"].startswith("/DSI_") and t["layer"] == "B.Cu":
                for p in t["points"]:
                    self.assertTrue(inside(p, twist), (t["net"], dev(p)))

    def test_dsi_lines_never_meet(self):
        # any two DSI lines of different nets on one layer keep at least the pair's own gap (150 um edge to edge)
        # past the tail's connector area; inside it the fab's 3 mil (the fingers' 0.3 mm pitch rules, FFX-05)
        segs = [(t["net"], t["layer"], a, b) for t in self.tracks if t["net"].startswith("/DSI_")
                for a, b in zip(t["points"], t["points"][1:])]
        tail_end = layout.TAIL_AREA_END
        for i, (n1, l1, a1, b1) in enumerate(segs):
            for n2, l2, a2, b2 in segs[i + 1:]:
                if n1 != n2 and l1 == l2:
                    d = min(seg_point(a1, b1, a2), seg_point(a1, b1, b2), seg_point(a2, b2, a1), seg_point(a2, b2, b1))
                    near = max(dev(a1)[1], dev(b1)[1], dev(a2)[1], dev(b2)[1]) > tail_end
                    lim = layout.DSI_W + (0.0762 if near else layout.DSI_GAP)
                    self.assertGreaterEqual(d, lim - 1e-3, (n1, n2, dev(a1), dev(a2)))

    def test_head_bus(self):
        # spec §4.1: six lines on L2 from the foot to the head, 0.1 mm wide (clearances: test_hand_copper_clearance)
        bus = [t for t in self.tracks if t["layer"] == "B.Cu" and t["net"] in headbus.NETS
               and max(dev(q)[1] for q in t["points"]) > 40.0]
        self.assertEqual(sorted(t["net"] for t in bus), sorted(headbus.NETS))
        self.assertEqual({t["width_mm"] for t in bus}, {headbus.W})

    def test_neck_bus(self):
        # spec §4.1: the eight low-speed lines between the supplies and the foot bus cross the neck on L1 in one band,
        # west to east at the tail becoming north to south, and the microphone's end at its parts
        x = -5.0
        band = sorted(((dev(a)[1] + dev(b)[1]) / 2, t["net"]) for t in self.tracks if t["layer"] == "F.Cu"
                      for a, b in zip(t["points"], t["points"][1:])
                      if t["net"] in neckbus.NETS and min(dev(a)[0], dev(b)[0]) < x < max(dev(a)[0], dev(b)[0]))
        self.assertEqual([n for _, n in reversed(band)], list(neckbus.NETS))
        parts = self.data["pcb"]["parts"]
        ends = {t["net"]: dev(t["points"][-1]) for t in self.tracks if t["layer"] == "F.Cu"
                and t["net"] in ("MIC_1V8", "PRIV_IND") and dev(t["points"][-1])[1] < -41.0}
        ux, uy = parts["U402"][:2]
        rx, ry = parts["R402"][:2]
        self.assertAlmostEqual(math.dist(ends["MIC_1V8"], (ux + 0.2, uy + 0.2)), 0.0, places=6)   # VIN (A2)
        self.assertAlmostEqual(math.dist(ends["PRIV_IND"], (rx - 0.51, ry)), 0.0, places=6)       # pad 2, west

    def test_sda_branch(self):
        # spec §4.1: SDA reaches the FH12-6S's pin 3 by the foot bus, and its head bus lane from that pin's stub via
        # through one branch via and an L1 run between the connector's shell and its stubs' vias
        kx, ky = self.data["pcb"]["parts"]["J302"][:2]
        stub = (kx - 1.25 + 0.5 * 2, ky + 0.5)
        vias = [dev(v["at"]) for v in self.plan["route"]["vias"] if v["net"] == "I2C_SDA"]

        def at(p, q):
            return abs(p[0] - q[0]) < 1e-6 and abs(p[1] - q[1]) < 1e-6
        self.assertTrue(any(at(v, stub) for v in vias))
        branch = [t for t in self.tracks if t["net"] == "I2C_SDA" and t["layer"] == "F.Cu"
                  and at(dev(t["points"][-1]), stub) and dev(t["points"][0])[1] > stub[1]]
        self.assertEqual(len(branch), 1)
        self.assertTrue(any(at(v, dev(branch[0]["points"][0])) for v in vias))
        lane = [t for t in self.tracks if t["net"] == "I2C_SDA" and t["layer"] == "B.Cu"
                and at(dev(t["points"][0]), dev(branch[0]["points"][0]))]
        self.assertEqual(len(lane), 1)
        self.assertGreater(max(dev(q)[1] for q in lane[0]["points"]), 40.0)       # up the arm to the head

    def test_foot_bus(self):
        # spec §4.1: under the FH12-20S's pin row, north to south, SDA, the LCD reset, the touch lines, the LCD
        # reset's 1.8 V side and SCL on L2; along the foot's bottom edge the touch lines and SCL, SCL outermost
        def order(x):
            at = {}
            for t in self.tracks:
                if t["layer"] != "B.Cu":
                    continue
                for a, b in zip(t["points"], t["points"][1:]):
                    (ax, ay), (bx, by) = dev(a), dev(b)
                    if ay < -40.0 and abs(ay - by) < 1e-6 and min(ax, bx) < x < max(ax, bx):
                        at[t["net"]] = ay
            return [n for n, _ in sorted(at.items(), key=lambda kv: -kv[1])]
        # (FP_1V8 from pin 7 to the level shifter is the router's since J301 moved east of the tail)
        jx = self.data["pcb"]["parts"]["J301"][0]
        under = [n for n in order(jx - 6.0) if n not in ("GND",) + supplies.NETS]   # west of pin 1, past SDA's via
        self.assertEqual(under, ["I2C_SDA", "LCD_RST_N", "TP_INT", "TP_RST_N", "LCD_RST_1V8", "I2C_SCL"])
        bottom = [n for n in order(-16.0) if n in footbus.STRIP]
        self.assertEqual(bottom, list(reversed(footbus.STRIP)))

    def test_fp_3v3_crossing(self):
        # spec §4.1: FP_3V3 crosses under the low-speed lines on L2 and over the supplies' bundle on L1 to the level
        # shifter's pad 1 (U301 at rotation 270), 0.5 mm wide (FFX-18)
        mine = [t for t in self.tracks if t["net"] == "FP_3V3" and t["width_mm"] == supplies.W_3V3
                and dev(t["points"][0])[1] > -36.5 and dev(t["points"][-1])[1] < -35.5]
        self.assertEqual(sorted(t["layer"] for t in mine), ["B.Cu", "F.Cu"])
        f = next(t for t in mine if t["layer"] == "F.Cu")
        ux, uy = self.data["pcb"]["parts"]["U301"][:2]
        end = dev(f["points"][-1])
        self.assertAlmostEqual(end[0], ux + 0.65, places=4)
        self.assertAlmostEqual(end[1], uy + 1.1, places=4)

    def test_fh12_supplies_on_l2(self):
        # spec §4.1: the FH12-20S's four supplies cross to L2 past the fan-out and reach its stubs there, BL_LEDK
        # and BL_LEDA swapped (clearances: test_hand_copper_clearance)
        l2 = {t["net"]: t for t in self.tracks if t["layer"] == "B.Cu" and t["net"] in supplies.NETS
              and dev(t["points"][0])[1] > -38.0}
        self.assertEqual(sorted(l2), sorted(supplies.NETS))
        ends = {n: dev(t["points"][-1]) for n, t in l2.items()}
        self.assertEqual(sorted(supplies.NETS, key=lambda n: ends[n][0]), list(supplies.NETS))

    def test_hand_copper_clearance(self):
        # every hand-drawn line and via keeps 0.1 mm (the fab's 3 mil with margin) to every other net's, on its layer;
        # 0.2 mm beside BL_LEDA (FFX-24). DSI pairs keep their own rules (FFX-12): skipped against each other.
        segs = [(t["net"], t["layer"], t["width_mm"], a, b) for t in self.tracks
                for a, b in zip(t["points"], t["points"][1:])]
        vias = [(v["net"], tuple(v["at"])) for v in self.plan["route"]["vias"]]
        r = layout.VIA_PAD / 2

        def need(n1, n2):
            return 0.2 if "BL_LEDA" in (n1, n2) else 0.1
        bad = []
        for i, (n1, l1, w1, a, b) in enumerate(segs):
            box = (min(a[0], b[0]) - 1, max(a[0], b[0]) + 1, min(a[1], b[1]) - 1, max(a[1], b[1]) + 1)
            for n2, l2, w2, c, d in segs[i + 1:]:
                if n2 == n1 or l2 != l1 or (n1.startswith("DSI_") and n2.startswith("DSI_")):
                    continue
                if max(c[0], d[0]) < box[0] or min(c[0], d[0]) > box[1] or max(c[1], d[1]) < box[2] \
                        or min(c[1], d[1]) > box[3]:
                    continue
                if seg_seg(a, b, c, d) - (w1 + w2) / 2 < need(n1, n2) - 1e-6:
                    bad.append((n1, n2, l1, dev(a)))
            for n2, q in vias:
                if n2 != n1 and seg_point(a, b, q) - w1 / 2 - r < need(n1, n2) - 1e-6:
                    bad.append((n1, n2, "via", dev(q)))
        for i, (n1, p) in enumerate(vias):
            for n2, q in vias[i + 1:]:
                if n2 != n1 and math.hypot(p[0] - q[0], p[1] - q[1]) - 2 * r < need(n1, n2) - 1e-6:
                    bad.append((n1, n2, "via-via", dev(p)))
        self.assertEqual(bad, [])

    def test_dsi_width(self):
        for t in self.tracks:
            if t["net"].startswith("/DSI_"):
                self.assertEqual(t["width_mm"], 0.089)

    def test_ground_vias_clear_the_pairs(self):
        # pcbway-flex: hole to copper 0.20 mm; a 0.15 mm hole and an 89 um trace: 0.3195 mm centre to centre
        vias = [v for v in self.plan["route"]["vias"] if v["net"] == "GND" and -35 < dev(v["at"])[1] < 0]  # the tail's
        self.assertEqual(len(vias), 8)                  # contacts 4, 7, 10, 13, 16, 19, 36, 39 (contact 1: router)
        for v in vias:
            for t in self.tracks:                       # a 0.35 mm pad keeps pcbway-flex 3 mil to any other track
                if t["net"] != "GND" and t["layer"] == "F.Cu":
                    d = min(seg_point(a, b, v["at"]) for a, b in zip(t["points"], t["points"][1:]))
                    self.assertGreaterEqual(d, 0.175 + 0.0762 + t["width_mm"] / 2 - 1e-6, (t["net"], dev(v["at"])))
            for t in self.tracks:
                if t["net"].startswith("/DSI_") and t["layer"] == "F.Cu":
                    d = min(seg_point(a, b, v["at"]) for a, b in zip(t["points"], t["points"][1:]))
                    self.assertGreaterEqual(d, 0.3195 - 1e-6, (t["net"], dev(v["at"])))

    def test_supply_fanout_widths_and_gaps(self):
        wide = [t for t in self.tracks if t["net"] in escape.SUPPLY_W and t["width_mm"] > escape.NARROW
                and dev(t["points"][-1])[1] >= layout.TAIL_AREA_END - 1e-6
                and dev(t["points"][0])[1] >= layout.TAIL_AREA_END - 1e-6]   # the tail's fan-out
        self.assertEqual(sorted({t["net"] for t in wide}), sorted(escape.SUPPLY_W))
        for t in wide:
            self.assertEqual(t["width_mm"], escape.SUPPLY_W[t["net"]])
            self.assertLess(dev(t["points"][-1])[1], dev(t["points"][0])[1])
        xs = sorted((dev(t["points"][0])[0], t["net"], t["width_mm"]) for t in wide)
        for (xa, na, wa), (xb, nb, wb) in zip(xs, xs[1:]):
            need = 0.2 if "BL_LEDA" in (na, nb) else 0.15
            self.assertGreaterEqual(round(xb - xa - wa / 2 - wb / 2, 6), need, (na, nb))

    def test_every_used_finger_escapes(self):
        tail = layout.tailnets.tail_nets(self.data)
        ends = {(round(dev(t["points"][0])[0], 3), round(dev(t["points"][0])[1], 3)) for t in self.tracks}
        for n, net in tail.items():
            if net:
                f = layout.finger(n, (self.j5301[0] - 100, 100 - self.j5301[1] -
                                      self.data["pcb"]["tail_tip_from_connector"]))
                self.assertIn((round(f[0], 3), round(f[1], 3)), ends, n)


if __name__ == "__main__":
    unittest.main()
