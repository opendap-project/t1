"""Incremental placement (incremental.py): a change places only the parts it touches.

The synthetic board of test_placement.py is placed in full once; each test then changes one input
(a height, a courtyard, a part added or removed, an explicit move) and places it again
incrementally from the first result. Every part the change does not touch keeps its position to
the cell; the changed part is kept where it still fits and placed again otherwise; a part that
finds no room fails with the smallest set of placed parts it would have to move.
"""

import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import incremental
import netlist
import placement
from test_placement import GEOM, NET

HEIGHTS = {"U900": 0.8, "C900": 0.5, "C901": 0.5, "C902": 1.25, "TP900": 0.04}

NET_PLUS = (NET.replace('(tstamps "e")))', '(tstamps "e"))\n  (comp (ref "C903") (value "100 nF") (footprint "Lib:C0402")'
                        ' (fields (field (name "Block") "blk.tpm")) (tstamps "f")))')
            .replace('(name "GND")', '(name "GND") (node (ref "C903") (pin "2"))')
            .replace('(name "/TPM_VDD")', '(name "/TPM_VDD") (node (ref "C903") (pin "1"))'))


def _full(net=NET, geom=GEOM, heights=HEIGHTS):
    nl = netlist.parse(net)
    p = placement.Placer(nl, geom, heights)
    placed, failed = p.run({})
    assert not failed, failed
    return {"positions": {r: [q.x, q.y, q.rot, q.side, q.zone] for r, q in placed.items()},
            "signatures": incremental.signatures(p)}


def _incr(kept, net=NET, geom=GEOM, heights=HEIGHTS, move=()):
    nl = netlist.parse(net)
    p = placement.Placer(nl, geom, heights)
    report = incremental.run(p, kept, {}, move=move)
    return p, report


def _pos(p):
    return {r: (q.x, q.y, q.rot, q.side) for r, q in p.placed.items()}


def _kept(kept):
    return {r: (v[0], v[1], v[2], v[3]) for r, v in kept["positions"].items()}


class Incremental(unittest.TestCase):
    def setUp(self):
        self.kept = _full()

    def test_no_change_keeps_every_position(self):
        p, report = _incr(self.kept)
        self.assertEqual(_pos(p), _kept(self.kept))
        self.assertEqual(report["placed_again"], {})
        self.assertEqual(report["new"], [])

    def test_a_part_grown_past_its_height_zone_moves_alone(self):
        # U900 at 1.3 mm no longer fits the front (PCB-Z-03, 1.0 mm): only it is placed again
        h = dict(HEIGHTS, U900=1.3)
        self.assertEqual(self.kept["positions"]["U900"][3], "F")
        p, report = _incr(self.kept, heights=h)
        self.assertEqual(sorted(report["placed_again"]), ["U900"])
        self.assertEqual(p.placed["U900"].side, "B")
        rest = {r: v for r, v in _pos(p).items() if r != "U900"}
        self.assertEqual(rest, {r: v for r, v in _kept(self.kept).items() if r != "U900"})

    def test_a_changed_part_that_still_fits_stays(self):
        # a smaller courtyard: the part changed, its place is still legal, nothing moves
        geom = copy.deepcopy(GEOM)
        geom["Lib:TP"]["courtyard"] = [-0.8, -0.8, 0.8, 0.8]
        p, report = _incr(self.kept, geom=geom)
        self.assertEqual(report["placed_again"], {})
        self.assertEqual(_pos(p), _kept(self.kept))
        self.assertIn("TP900", report["changed"])

    def test_a_grown_courtyard_that_meets_a_neighbour_moves_only_itself(self):
        # C901's courtyard grows over the parts around it: C901 is placed again, the others stay
        geom = copy.deepcopy(GEOM)
        geom["Lib:C0402b"] = dict(GEOM["Lib:C0402"], courtyard=[-4.0, -4.0, 4.0, 4.0])
        net = NET.replace('(ref "C901") (value "100 nF") (footprint "Lib:C0402")',
                          '(ref "C901") (value "100 nF") (footprint "Lib:C0402b")')
        p, report = _incr(self.kept, net=net, geom=geom)
        self.assertEqual(sorted(report["placed_again"]), ["C901"])
        rest = {r: v for r, v in _pos(p).items() if r != "C901"}
        self.assertEqual(rest, {r: v for r, v in _kept(self.kept).items() if r != "C901"})

    def test_a_new_part_is_placed_and_nothing_else_moves(self):
        p, report = _incr(self.kept, net=NET_PLUS, heights=dict(HEIGHTS, C903=0.5))
        self.assertEqual(report["new"], ["C903"])
        self.assertIn("C903", p.placed)
        self.assertEqual({r: v for r, v in _pos(p).items() if r != "C903"}, _kept(self.kept))

    def test_a_removed_part_leaves_the_rest_in_place(self):
        kept = copy.deepcopy(self.kept)
        kept["positions"]["C999"] = [20.0, 30.0, 0, "F", "CORE"]
        p, report = _incr(kept)
        self.assertEqual(report["removed"], ["C999"])
        self.assertEqual(_pos(p), _kept(self.kept))

    def test_an_explicit_move_places_that_part_again(self):
        p, report = _incr(self.kept, move=("C901",))
        self.assertEqual(sorted(report["placed_again"]), ["C901"])
        self.assertEqual({r: v for r, v in _pos(p).items() if r != "C901"},
                         {r: v for r, v in _kept(self.kept).items() if r != "C901"})

    def test_a_moved_part_with_a_plan_target_goes_to_its_target(self):
        import plan
        base, _ = _incr(self.kept, move=("C901",))
        b = base.placed["C901"]
        tgt = (round(b.x + 4.0, 2), round(b.y + 4.0, 2))
        saved = plan.PART_TARGET.get("C901")
        plan.PART_TARGET["C901"] = (tgt, b.side, "test target")
        try:
            p, _report = _incr(self.kept, move=("C901",))
            q = p.placed["C901"]
            dist = lambda u: ((u.x - tgt[0]) ** 2 + (u.y - tgt[1]) ** 2) ** 0.5
            self.assertLess(dist(q), dist(b))
        finally:
            if saved is None:
                plan.PART_TARGET.pop("C901")
            else:
                plan.PART_TARGET["C901"] = saved

    def test_no_room_fails_with_the_smallest_set_to_move(self):
        nl = netlist.parse(NET)
        p = placement.Placer(nl, GEOM, dict(HEIGHTS, U900=1.3))
        p.search = lambda *a, **k: None          # the board has no free room left for it
        with self.assertRaises(incremental.NoRoom) as cm:
            incremental.run(p, self.kept, {})
        err = cm.exception
        self.assertEqual(sorted(err.parts), ["U900"])
        need = err.parts["U900"]
        self.assertIsNotNone(need["move"])
        self.assertNotIn("U900", need["move"])
        # moving exactly that set makes the reported spot legal
        for r in need["move"]:
            p.uncommit(r)
        x, y, rot, side = need["at"]
        m = p.mask(p.zones_of("U900"), side, p.h["U900"], False, False)
        self.assertTrue(p.fits("U900", x, y, side, rot, m))
        self.assertIn("U900", str(err))

    def test_unknown_signatures_keep_legal_parts_and_report_conflicts(self):
        # a result written before signatures existed: parts legal where they stand are kept
        kept = {"positions": self.kept["positions"]}
        p, report = _incr(kept)
        self.assertEqual(_pos(p), _kept(self.kept))
        # two parts whose courtyards now cross, with no record of which changed: the build stops
        geom = copy.deepcopy(GEOM)
        geom["Lib:C0402"]["courtyard"] = [-1.5, -1.5, 1.5, 1.5]
        with self.assertRaises(incremental.Conflict) as cm:
            _incr(kept, geom=geom)
        self.assertTrue({"C900", "C901"} & set(cm.exception.pairs_refs()))

    def test_incremental_is_deterministic(self):
        h = dict(HEIGHTS, U900=1.3)
        a, _ = _incr(self.kept, heights=h)
        b, _ = _incr(self.kept, heights=h)
        self.assertEqual(_pos(a), _pos(b))


class UnderBga(unittest.TestCase):
    """A BGA capacitor placed again goes to the ball a full run gives it (place_under_bga(only))."""

    def _stub(self):
        from types import SimpleNamespace as N
        comps = {"U1": N(ref="U1", block="blk.x", nets={"/R", "GND"}, pins={"1": "/R", "2": "/R", "3": "/R"})}
        for i in range(3):
            comps["C%d" % i] = N(ref="C%d" % i, block="blk.x", nets={"/R", "GND"}, pins={})
        calls = []
        stub = N(nl=N(components=comps), placed={"U1": None},
                 local=lambda ref: {"courtyard": (0, 0, 1, 1)},
                 pad_xy=lambda ref, pin: (float(pin), 0.0),
                 place_part=lambda ref, target=None, sides=(): calls.append((ref, target)) or True)
        return stub, calls

    def test_only_places_the_named_capacitors_at_their_full_run_targets(self):
        old = placement.plan.UNDER_BGA
        placement.plan.UNDER_BGA = {"blk.x": "U1"}
        try:
            full, fcalls = self._stub()
            placement.Placer.place_under_bga(full)
            part, pcalls = self._stub()
            placement.Placer.place_under_bga(part, only={"C2"})
        finally:
            placement.plan.UNDER_BGA = old
        self.assertEqual([c[0] for c in pcalls], ["C2"])
        self.assertEqual(pcalls[0], dict((r, (r, t)) for r, t in fcalls)["C2"])


if __name__ == "__main__":
    unittest.main()
