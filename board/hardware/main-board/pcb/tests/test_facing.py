"""facing.py: a part's balls on an interface face the part at its other end."""

import json
import os
import sys
import unittest
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

import facing  # noqa: E402
import plan  # noqa: E402

# A at the origin with pins 1, 2 (signal, at x = +1) and 3 (GND, at x = -1); B at x = +10, C at x = -10.
PADS = {("A", "1"): (1.0, 0.0), ("A", "2"): (1.0, 0.5), ("A", "3"): (-1.0, 0.0),
        ("A", "4"): (-1.0, 0.2), ("A", "5"): (-1.0, -0.2),
        ("B", "1"): (10.0, 0.0), ("B", "2"): (10.0, 0.5), ("B", "3"): (10.0, 1.0),
        ("C", "1"): (-10.0, 0.0), ("C", "2"): (-10.0, 0.2), ("C", "3"): (-10.0, -0.2)}
NETS = {"S1": [("A", "1"), ("B", "1")], "S2": [("A", "2"), ("B", "2")], "GND": [("A", "3"), ("B", "3")],
        "T1": [("A", "4"), ("C", "1")], "T2": [("A", "5"), ("C", "2")], "vcc_x": [("A", "3"), ("C", "3")]}
NL = SimpleNamespace(nets=NETS)
CENTRES = {"A": (0.0, 0.0), "B": (10.0, 0.0), "C": (-10.0, 0.0)}


def pad_xy(ref, pin):
    return PADS[(ref, pin)]


def rows(intents):
    return facing.check(NL, pad_xy, CENTRES.get, intents)


class Facing(unittest.TestCase):
    def test_balls_toward_the_partner_pass(self):
        (r,) = rows([("A", "B", "bus")])
        self.assertEqual((r["nets"], r["ok"]), (2, True))
        self.assertAlmostEqual(r["mm"], 1.0)

    def test_balls_away_from_the_partner_fail(self):
        (r,) = rows([("C", "A", "bus")])          # C's pins sit at its centre: no direction, not facing
        self.assertFalse(r["ok"])
        (r,) = rows([("A", "C", "bus")])          # A's T pins at x = -1, C at -10: facing
        self.assertTrue(r["ok"])

    def test_power_and_ground_are_not_an_interface(self):
        (r,) = rows([("A", "B", "bus")])
        self.assertEqual(r["nets"], 2)            # S1, S2: not GND

    def test_mirrored_part_fails(self):
        mirrored = dict(PADS)
        for k, (x, y) in PADS.items():
            if k[0] == "A":
                mirrored[k] = (-x, y)
        (r,) = facing.check(NL, lambda ref, pin: mirrored[(ref, pin)], CENTRES.get, [("A", "B", "bus")])
        self.assertFalse(r["ok"])
        self.assertAlmostEqual(r["mm"], -1.0)

    def test_an_intent_without_shared_nets_fails(self):
        (r,) = rows([("B", "C", "none")])
        self.assertEqual((r["nets"], r["ok"]), (0, False))


class Order(unittest.TestCase):
    """Two groups of one interface keep their order across it: channel A beside channel A."""

    PADS = {("S", "1"): (1.0, 1.0), ("S", "2"): (1.0, -1.0), ("M", "1"): (9.0, 1.0), ("M", "2"): (9.0, -1.0)}
    NL = SimpleNamespace(nets={"X_A": [("S", "1"), ("M", "1")], "X_B": [("S", "2"), ("M", "2")]})
    C = {"S": (0.0, 0.0), "M": (10.0, 0.0)}

    def run_(self, pads):
        return facing.order(self.NL, lambda r, p: pads[(r, p)], self.C.get, [("S", "M", "ch", "_A$", "_B$")])

    def test_parallel_groups_pass(self):
        (r,) = self.run_(self.PADS)
        self.assertTrue(r["ok"])

    def test_crossed_groups_fail(self):
        crossed = dict(self.PADS)
        crossed[("M", "1")], crossed[("M", "2")] = (9.0, -1.0), (9.0, 1.0)
        (r,) = self.run_(crossed)
        self.assertFalse(r["ok"])


class Board(unittest.TestCase):
    """The committed placement: every must interface plan.FACING names faces its partner."""

    def test_every_intent_faces_its_partner(self):
        with open(os.path.join(HERE, "..", "placement-result.json")) as fh:
            res = json.load(fh)
        got = {(r["part"], r["partner"]): r for r in res.get("interface_facing", [])}
        self.assertEqual(set(got), {(a, b) for a, b, *_ in plan.FACING})
        self.assertEqual([k for k, r in sorted(got.items()) if r["must"] and not r["ok"]], [])

    def test_every_order_holds(self):
        with open(os.path.join(HERE, "..", "placement-result.json")) as fh:
            res = json.load(fh)
        got = res.get("interface_order", [])
        self.assertEqual(len(got), len(plan.FACING_ORDER))
        self.assertEqual([r for r in got if not r["ok"]], [])


if __name__ == "__main__":
    unittest.main()
