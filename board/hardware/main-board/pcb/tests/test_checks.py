import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import checks
import geometry as g
import zones


def zr():
    return {z: {"F": zones.zone_layer_rects()[z]["F.Cu"], "B": zones.zone_layer_rects()[z]["B.Cu"]} for z in g.ZONES}


def test_overlap_and_height_findings():
    placed = {
        "C1": {"side": "F", "zone": "CORE", "rect": (0, 10, 2, 11)},
        "C2": {"side": "F", "zone": "CORE", "rect": (1, 10.5, 3, 11.5)},       # overlaps C1
        "C3": {"side": "B", "zone": "CORE", "rect": (0, 10, 2, 11)},            # other side: no overlap
        "U9": {"side": "F", "zone": "CORE", "rect": (5, 10, 7, 12)},            # too tall for the front
    }
    heights = {"C1": 0.5, "C2": 0.5, "C3": 0.5, "U9": 1.2}
    f = checks.run(placed, heights, zr())
    rules = {(r, ref) for r, ref, _ in f}
    assert ("courtyard overlap", "C1") in rules
    assert ("PCB-Z-03", "U9") in rules
    assert not any(ref == "C3" for _, ref, _ in f)


def test_hole_ring_and_edge():
    hx, hy = g.HOLES[0]
    placed = {
        "C5": {"side": "F", "zone": "CORE", "rect": (hx + 2.0, hy - 0.5, hx + 3.0, hy + 0.5)},
        "R5": {"side": "F", "zone": "CORE", "rect": (g.HX - 0.2, 0, g.HX, 1)},
    }
    f = checks.run(placed, {"C5": 0.5, "R5": 0.3}, zr(), exempt_zone={"C5", "R5"})
    rules = {(r, ref) for r, ref, _ in f}
    assert ("PCB-H-05", "C5") in rules
    assert ("PCB-B-01", "R5") in rules


def test_bottom_band_keeps_pcb_z02_where_the_shelf_was():
    """PCB-Z-09's speaker shelf is withdrawn (ADR 0035): a 2.1 mm back part where it stood keeps PCB-Z-02."""
    placed = {"L1": {"side": "B", "zone": "POWER", "rect": (12.5, -40.5, 14.5, -38.5)}}
    f = checks.run(placed, {"L1": 2.1}, zr(), exempt_zone=set(placed))
    assert not any(ref == "L1" for _, ref, _ in f)


def test_the_speaker_chamber_limits_back_parts_to_6_5_mm():
    """PCB-Z-10: under the speaker box's back chamber a back part over 6.5 mm is a finding; the band beside it
    keeps PCB-Z-02's 14.2 mm."""
    x0, y0, x1, y1 = g.SPEAKER_CHAMBER
    placed = {"J1": {"side": "B", "zone": "POWER", "rect": (x0 + 1, y0 + 1, x0 + 3, y0 + 3)},
              "J2": {"side": "B", "zone": "POWER", "rect": (x1 + 1, y0 + 1, x1 + 3, y0 + 3)}}
    f = checks.run(placed, {"J1": 6.8, "J2": 6.8}, zr(), exempt_zone=set(placed))
    rules = {(r, ref) for r, ref, _ in f}
    assert ("PCB-Z-10", "J1") in rules
    assert not any(ref == "J2" for _, ref, _ in f)


def test_datum_holes_keep_their_rings():
    """A back courtyard within 1.4 mm of a datum hole's centre is a CB-09 finding; the front keeps 1.05 mm."""
    _r, x, y, _dx, _dy = g.DATUMS[0]
    placed = {"R1": {"side": "B", "zone": "POWER", "rect": (x + 1.2, y - 0.2, x + 1.6, y + 0.2)},
              "R2": {"side": "F", "zone": "POWER", "rect": (x + 1.2, y - 0.2, x + 1.6, y + 0.2)}}
    f = checks.run(placed, {"R1": 0.4, "R2": 0.4}, zr(), exempt_zone=set(placed))
    rules = {(r, ref) for r, ref, _ in f}
    assert ("CB-09 datum", "R1") in rules
    assert ("CB-09 datum", "R2") not in rules


def test_board_outline_from_the_body():
    """Outline = body less two walls less two clearances (PCB-M-02, ADR 0025); the pocket keeps its place."""
    assert abs(g.BW - (62.5 - 2 * 1.2 - 2 * 0.5)) < 1e-9 and abs(g.BH - (95.0 - 2 * 1.2 - 2 * 0.5)) < 1e-9
    assert abs(g.POCKET[1] - (-28.55)) < 1e-9 and abs(g.POCKET[3] - 38.55) < 1e-9


class _C:
    def __init__(self, fp, pins):
        self.footprint, self.pins = fp, pins


def test_probe_targets():
    geom = {"cap": {"pad_pos": {"1": [0, 0], "2": [1, 0]}}, "ic": {"pad_pos": {"1": [0, 0]}},
            "tp": {"pad_pos": {"1": [0, 0]}}}
    comps = {
        "C1": _C("cap", {"1": "VA", "2": "GND"}),       # a capacitor pad on VA: a probe target
        "U1": _C("ic", {"1": "VB"}),                    # an IC pad is not a target (BGA, fine pitch)
        "TP1": _C("tp", {"1": "VC"}),                   # a test pad is
        "C2": _C("cap", {"1": "VD", "2": "GND"}),       # not placed: no target
        "CN1": _C("cap", {"1": "VE"}),                  # an unknown prefix is not a passive
    }
    placed = {"C1", "U1", "TP1", "CN1"}
    f, t = checks.probe_targets(comps, geom, placed, ["VA", "VB", "VC", "VD", "VE"])
    assert {n for _, n, _ in f} == {"VB", "VD", "VE"}
    assert t["VA"] == ["C1.1"] and t["VC"] == ["TP1.1"]


class _P:
    def __init__(self, x, y, side):
        self.x, self.y, self.side = x, y, side


def test_hand_probe_targets():
    geom = {"c0201": {"pads": [-0.55, -0.2, 0.55, 0.2]}, "c0402": {"pads": [-0.76, -0.31, 0.76, 0.31]},
            "c0805": {"pads": [-1.0, -0.7, 1.0, 0.7]}, "tp": {"pads": [-0.4, -0.4, 0.4, 0.4]},
            "r1206": {"pads": [-1.9, -0.9, 1.9, 0.9]}}
    comps = {
        "C1": _C("c0201", {"1": "VA", "2": "GND"}),     # a 0201 land: not a hand target
        "C2": _C("c0402", {"1": "VB", "2": "GND"}),
        "C3": _C("c0805", {"1": "VB", "2": "GND"}),     # the larger land is chosen over C2
        "C4": _C("c0402", {"1": "VC", "2": "GND"}),     # under a lid: counts, reported
        "TP1": _C("tp", {"1": "VD"}),
        "R1": _C("r1206", {"1": "VD", "2": "X"}),       # a test pad wins
    }
    placed = {"C1": _P(0, 0, "F"), "C2": _P(0, 0, "F"), "C3": _P(0, 0, "B"), "C4": _P(5, 5, "B"),
              "TP1": _P(0, 0, "F"), "R1": _P(0, 0, "F")}
    f, t = checks.hand_probe_targets(comps, geom, placed, ["VA", "VB", "VC", "VD"], [("B", (4, 4, 6, 6))])
    assert [n for _, n, _ in f] == ["VA"] and t["VA"] is None
    assert t["VB"]["pad"] == "C3.1" and t["VD"]["pad"] == "TP1.1"
    assert t["VC"]["under_lid"] is True

def test_hand_probe_bound_takes_the_maker_0402_land_and_no_0201():
    # Murata's GRM15 land (makerlands, decision 23): 1.29 x 0.55 mm; Murata GRM03 0.80 x 0.32, KiCad R 0201 1.10 x 0.40
    geom = {"grm15": {"pads": [-0.645, -0.275, 0.645, 0.275]}, "grm03": {"pads": [-0.4, -0.16, 0.4, 0.16]},
            "r0201": {"pads": [-0.55, -0.2, 0.55, 0.2]}}
    comps = {"C1": _C("grm15", {"1": "VA", "2": "GND"}), "C2": _C("grm03", {"1": "VB", "2": "GND"}),
             "R1": _C("r0201", {"1": "VB", "2": "X"})}
    placed = {r: _P(0, 0, "F") for r in comps}
    f, t = checks.hand_probe_targets(comps, geom, placed, ["VA", "VB"])
    assert t["VA"]["pad"] == "C1.1" and [n for _, n, _ in f] == ["VB"]


class Tests(unittest.TestCase):
    pass


for _n, _f in list(globals().items()):
    if _n.startswith("test_") and callable(_f):
        setattr(Tests, _n, (lambda f: lambda self: f())(_f))
del _n, _f

