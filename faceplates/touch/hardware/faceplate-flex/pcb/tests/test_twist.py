"""The DSI polarity twist (ADR 0002, spec §4.1): why the flex needs one, and that it has exactly one per pair.

Two sets of lines that leave one connector row and reach another without crossing on one layer keep their order
as a ribbon does: walked along each row with the routing region ahead, the order at the far row is the reverse of
the order at the near row. The test takes the tail's DSI fingers (from the tail's mating data and the faceplate
interface's nets) and the FH12-20S's DSI contacts (from the schematic's pin map, the display spec), places J301 in
every orientation (front or back, 0/90/180/270 degrees), and shows that none of them keeps that order: one crossing
is needed in each. In the placement flex.toml uses (front, 0 degrees) the mismatch is exactly a polarity swap
inside each pair, which one twist per pair resolves; the plan then has exactly one L2 hop per pair, whole inside
the single FFX_DSI_TWIST area.
"""

import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.dirname(HERE)
sys.path.insert(0, PCB)
sys.path.insert(0, os.path.join(os.path.dirname(PCB), "generator"))
import flex  # noqa: E402  the schematic's FH12-20S pin map
import layout  # noqa: E402
import test_layout  # noqa: E402
from test_layout import dev, inside  # noqa: E402

PAIRS = (("DSI_CLK_P", "DSI_CLK_N"), ("DSI_D0_P", "DSI_D0_N"))
DSI = [n for p in PAIRS for n in p]


def order(points, normal):
    """The nets along a row, walked with the routing region ahead (normal: from the row into the region)."""
    tx, ty = -normal[1], normal[0]
    return [net for net, _ in sorted(points.items(), key=lambda kv: kv[1][0] * tx + kv[1][1] * ty)]


def place(local, normal, side, rot):
    """Device-frame pin positions and access normal of a connector placed on side (F/B) turned by rot degrees."""
    m = -1.0 if side == "B" else 1.0                    # seen from the display, a back-side part is mirrored in x
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def tf(x, y):
        x = m * x
        return (round(c * x - s * y, 9), round(s * x + c * y, 9))
    return {net: tf(*p) for net, p in local.items()}, tf(*normal)


def tail_row():
    data = layout.mating.load()
    nets = layout.tailnets.tail_nets(data)
    tip = (0.0, 0.0)
    return {nets[n]: layout.finger(n, tip) for n in nets if nets[n] in DSI}, (0.0, -1.0)   # the lines leave south


def j301_row():
    # FH12 lands at local y +1.85 (KiCad, y down): device -1.85; the escapes leave toward the display (escape.py)
    local = {net: (layout.FH12_PINS["J301"](int(n)), -1.85) for n, net in flex.FH12_20.items() if net in DSI}
    return local, (0.0, 1.0)


def swapped_polarity(seq):
    sw = {p: n for p, n in PAIRS}
    sw.update({n: p for p, n in PAIRS})
    return [sw[x] for x in seq]


class Crossing(unittest.TestCase):
    def test_every_orientation_needs_a_crossing(self):
        tail, tn = tail_row()
        want = list(reversed(order(tail, tn)))          # the order a planar ribbon would need at J301
        local, ln = j301_row()
        for side in ("F", "B"):
            for rot in (0, 90, 180, 270):
                pts, n = place(local, ln, side, rot)
                self.assertNotEqual(order(pts, n), want, (side, rot))

    def test_placed_orientation_is_a_polarity_swap_per_pair(self):
        tail, tn = tail_row()
        want = list(reversed(order(tail, tn)))
        local, ln = j301_row()
        pts, n = place(local, ln, "F", 0)
        got = order(pts, n)
        self.assertEqual(swapped_polarity(got), want)    # one twist per pair, the pair order kept


class Twist(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_layout.Plan.setUpClass.__func__(cls)

    def test_one_twist_per_pair_inside_one_area(self):
        twists = [a for a in self.plan["areas"] if a["name"] == "FFX_DSI_TWIST"]
        self.assertEqual(len(twists), 1)
        area = twists[0]["poly"]
        vias = self.plan["route"]["vias"]
        for p, n in PAIRS:
            l2 = [t for t in self.tracks if t["net"].endswith(n) and t["layer"] == "B.Cu"]
            self.assertEqual(len(l2), 1, n)              # one hop on L2 for N ...
            self.assertFalse([t for t in self.tracks if t["net"].endswith(p) and t["layer"] == "B.Cu"], p)
            hop = l2[0]["points"]
            ends = [v["at"] for v in vias if v["net"].endswith(n)]
            self.assertEqual(len(ends), 2, n)            # ... between exactly two vias
            self.assertEqual(sorted(map(tuple, ends)), sorted([tuple(hop[0]), tuple(hop[-1])]), n)
            for q in hop + ends:
                self.assertTrue(inside(q, area), (n, dev(q)))


if __name__ == "__main__":
    unittest.main()
