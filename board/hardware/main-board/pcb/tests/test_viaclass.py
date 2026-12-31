"""Filled thermal vias (placement decision 21): only PCB-V-01's copper clearance reaches the far side.

A QFN on the front carries one filled thermal via (geometry "vias") and one open through hole
(geometry "holes") in turn; a resistor stands under it on the back. A kept position may put the
resistor's body over the filled via while its pads stay clear (Placer.room_at), never its pads on
the via's land, and never its body over an open hole; the search (Placer.fits) still keeps
courtyards off both; checks.run reports a via over a pad.
"""

import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import checks
import netlist
import placement

NET = '''(export (version "E")
 (components
  (comp (ref "U900") (value "IC") (footprint "Lib:QFNV") (fields (field (name "Block") "blk.tpm")) (tstamps "a"))
  (comp (ref "R900") (value "10k") (footprint "Lib:R0402") (fields (field (name "Block") "blk.tpm")) (tstamps "b")))
 (nets
  (net (code "1") (name "GND") (node (ref "U900") (pin "1")) (node (ref "R900") (pin "2")))
  (net (code "2") (name "/X") (node (ref "U900") (pin "2")) (node (ref "R900") (pin "1")))))
'''

# the via land, grown by 0.13 mm, spans x -0.15..0.15 around the QFN's centre
VIA = [-0.15, -0.15, 0.15, 0.15]
GEOM = {
    "Lib:QFNV": {"courtyard": [-2.0, -2.0, 2.0, 2.0], "pad_pos": {"1": [0, 0], "2": [1.5, 0]}, "holes": [],
                 "vias": [VIA], "pad_rects": [[-1.0, -1.0, 1.0, 1.0], [1.3, -0.1, 1.7, 0.1]]},
    # a 0402 whose pads sit at x +-0.5: its body (courtyard) spans the middle, its pads do not
    "Lib:R0402": {"courtyard": [-0.95, -0.5, 0.95, 0.5], "pad_pos": {"1": [-0.5, 0], "2": [0.5, 0]}, "holes": [],
                  "pad_rects": [[-0.75, -0.3, -0.25, 0.3], [0.25, -0.3, 0.75, 0.3]]},
}
H = {"U900": 0.8, "R900": 0.4}


def _placer(geom):
    p = placement.Placer(netlist.parse(NET), geom, H)
    p.commit("U900", 5.0, 5.0, 0, "F", "CORE")
    return p


class ViaClass(unittest.TestCase):
    def test_body_over_a_filled_via_is_kept(self):
        p = _placer(GEOM)
        self.assertTrue(p.room_at("R900", 5.0, 5.0, "B", 0))       # pads at x 4.25..4.75 and 5.25..5.75

    def test_the_search_keeps_courtyards_off_a_filled_via(self):
        p = _placer(GEOM)
        m = p.mask(["CORE"], "B", 0.4, False, False)
        self.assertFalse(p.fits("R900", 5.0, 5.0, "B", 0, m))

    def test_a_pad_on_the_via_land_is_refused(self):
        p = _placer(GEOM)
        self.assertFalse(p.room_at("R900", 5.5, 5.0, "B", 0))      # pad 1 at x 4.75..5.25 over the land

    def test_an_open_hole_keeps_the_body_off(self):
        geom = copy.deepcopy(GEOM)
        geom["Lib:QFNV"]["holes"], geom["Lib:QFNV"]["vias"] = [VIA], []
        p = _placer(geom)
        self.assertFalse(p.room_at("R900", 5.0, 5.0, "B", 0))

    def test_uncommit_clears_the_via_and_pad_grids(self):
        p = _placer(GEOM)
        p.commit("R900", 5.0, 5.0, 0, "B", "CORE")
        p.uncommit("U900")
        p.uncommit("R900")
        self.assertEqual(p.via_occ["B"].count() + p.pad_occ["B"].count() + p.pad_occ["F"].count(), 0)

    def test_checks_report_a_via_over_a_pad(self):
        p = _placer(GEOM)
        p.commit("R900", 5.5, 5.0, 0, "B", "CORE")
        pl = {r: {"side": q.side, "zone": q.zone, "rect": q.rect, "zones": q.zones,
                  "holes": p.holes_at(r, q.x, q.y, q.side, q.rot), "vias": p.vias_at(r, q.x, q.y, q.side, q.rot),
                  "pads": p.pads_at(r, q.x, q.y, q.side, q.rot)} for r, q in p.placed.items()}
        f = checks.run(pl, H, p.zone_rects)
        self.assertIn(("PCB-V-01 thermal via to a pad", "U900", "R900 on B"), f)


if __name__ == "__main__":
    unittest.main()
