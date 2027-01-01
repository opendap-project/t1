"""layout.py against the side-key flex spec (side-keys/docs/specs/side-key-flex.md §2, §5 to §7)."""

import math
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import layout as L  # noqa: E402

D = L.load()


def knob(angle):
    """The device direction of the libs land's knob (its +y on the page) once turned by `angle` (KiCad, CCW)."""
    a = math.radians(angle)
    px, py = math.sin(a), math.cos(a)           # page (0, 1) turned counter-clockwise as seen on screen
    return (round(px, 6), round(-py, 6))


class Strips(unittest.TestCase):
    def test_outlines_span_the_spec_and_carry_a_3_mm_tail(self):
        for side in L.SIDES:
            pts = L.outline(D, side)
            s = D[side]
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            self.assertEqual(min(ys), s["outline_y"][0])
            self.assertEqual(max(ys), s["outline_y"][1])
            wall = s["outline_x"][0] if s["sign"] < 0 else s["outline_x"][1]
            self.assertIn(wall, xs)
            tail_ys = sorted({p[1] for p in pts if abs(p[0]) < min(abs(v) for v in s["outline_x"]) - 1e-9})
            self.assertAlmostEqual(tail_ys[-1] - tail_ys[0], 3.0)             # FH35C-9S outline F (spec §2)

    def test_lengths_differ_so_the_strips_cannot_swap(self):
        spans = [D[s]["outline_y"][1] - D[s]["outline_y"][0] for s in L.SIDES]
        self.assertEqual([round(v, 2) for v in spans], [24.02, 16.6])       # spec §7 (wall-band inputs)

    def test_switches_face_the_wall(self):
        for side in L.SIDES:
            for w in L.switches(D, side):
                self.assertEqual(w["at"][0], D[side]["sign"] * 28.10)
                self.assertEqual(knob(w["angle"]), (D[side]["sign"], 0.0))

    def test_tail_runs_from_its_tip_toward_the_strip(self):
        for side in L.SIDES:
            t, j = L.tail(D, side), L.tail_part(D, side)
            self.assertAlmostEqual(abs(j["at"][0]), t["edge"] - t["length"])
            self.assertEqual(knob(j["angle"]), (D[side]["sign"], 0.0))          # footprint +y toward the strip

    def test_s_bend_is_the_spec_s(self):
        run, rise, arc = L.bend(D["common"])
        self.assertAlmostEqual(run, 2.6, places=1)                             # spec §5: 2.6 mm of run
        self.assertAlmostEqual(rise, 1.2, places=1)                            # 1.2 mm of rise
        self.assertGreater(arc, run)

    def test_budget_reports_the_mouth_that_holds_ffx_28(self):
        for side in L.SIDES:
            rows = {r[0]: r for r in L.budget(D, side)}
            mouth = [r for k, r in rows.items() if k.startswith("largest")][0]
            self.assertAlmostEqual(mouth[1], L.steel_edge(D, side) - (2 * D["common"]["bend_margin"] + L.bend(
                D["common"])[1 - 1]), places=3)


class Locks(unittest.TestCase):
    def test_lands_sit_at_the_libs_land_positions(self):
        boxes = [b for n, b in L.lands(D, "right")]
        self.assertEqual(len(boxes), 4)
        ys = sorted({round(b[1], 3) for b in boxes})
        self.assertEqual(ys, [29.5 - 1.8 - 0.7, 29.5 + 1.8 - 0.7])
        xs = sorted({(round(b[0], 3), round(b[2], 3)) for b in boxes})
        self.assertEqual(xs, [(26.85, 27.9), (28.3, 29.35)])

    def test_every_lock_clears_the_lands_and_the_outline(self):
        for side in L.SIDES:
            for item, value, limit, good in L.lock_clearance(D, side):
                self.assertTrue(good, "%s %s: %s < %s" % (side, item, value, limit))

    def test_a_nut_between_land_rows_is_measured_as_an_overlap(self):
        import copy
        d = copy.deepcopy(D)
        d["left"]["locks"] = [(27.75 + 33.87) / 2]
        worst = min(r[1] for r in L.lock_clearance(d, "left"))
        self.assertLess(worst, 0)

    def test_the_nut_envelope_keeps_its_gap_to_the_end_switch(self):
        # spec §6: the nut's centre 4.1 past the end switch's axis = 2.5 to the land's end + 0.3 + 1.3
        rows = [r for r in L.lock_clearance(D, "left") if "nut" in r[0] and "land" in r[0]]
        self.assertTrue(rows)
        self.assertAlmostEqual(min(r[1] for r in rows), 0.3, places=2)


class Nut(unittest.TestCase):
    """The strip nut (case/strip-nut, tapped plate, ADR 0009 item 6) on its land at every lock."""

    def test_a_nut_sits_on_every_lock_hole(self):
        for side in L.SIDES:
            plan = L.plan(D, side, None, None, D["contacts"][side])
            nuts = [f for f in plan["footprints"] if f["ref"].startswith("H")]
            self.assertEqual([f["ref"] for f in nuts], ["H6901", "H6902"])
            self.assertEqual(sorted(f["at"] for f in nuts), sorted(L.page(*p) for p in L.locks(D, side)))
            self.assertFalse([e for e in plan["outline"] if e.get("kind") == "circle"], "the hole is the land's NPTH")
            self.assertFalse([a for a in plan["areas"] if a["name"].startswith("OPEN_")])

    def test_the_land_is_the_envelope_around_the_lock_hole(self):
        text = L.nut_footprint(D)
        c = D["common"]
        npth = re.search(r'\(pad "" np_thru_hole rect \(at 0 0\) \(size ([0-9.]+) ([0-9.]+)\) \(drill ([0-9.]+)\)',
                         text)
        self.assertIsNotNone(npth, text)
        self.assertEqual([float(v) for v in npth.groups()], [c["nut_envelope"]] * 2 + [c["lock_hole"]])
        self.assertIn('(layers "F.Cu" "F.Mask")', text)

    def test_the_paste_keeps_back_from_the_thread_and_inside_the_land(self):
        c = D["common"]
        pts = L.nut_paste(D)
        self.assertEqual(len(pts), 4)
        k = c["nut_envelope"] / 2
        for poly in pts:
            for x, y in poly:
                self.assertGreaterEqual(math.hypot(x, y), c["lock_hole"] / 2 + L.NUT_PASTE_BACK - 1e-6)
                self.assertLessEqual(max(abs(x), abs(y)), k - L.NUT_PASTE_IN + 1e-6)
                self.assertGreaterEqual(min(abs(x), abs(y)), L.NUT_VENT / 2 - 1e-6)

    def test_the_courtyard_stays_outside_the_end_switch_s(self):
        # the nut's courtyard and the EVQ-P7's must not overlap (the lock is 4.1 from the end switch's axis)
        k = D["common"]["nut_envelope"] / 2 + L.NUT_COURT
        for side in L.SIDES:
            for hx, hy in L.locks(D, side):
                for w in D[side]["switches"]:
                    self.assertGreater(abs(hy - w["y"]) - k, D["common"]["courtyard"][0] / 2, (side, hy, w["ref"]))


class Bars(unittest.TestCase):
    def test_a_run_of_one_net_is_joined_and_a_signal_breaks_it(self):
        m = {"1": "GND", "2": "GND", "3": "GND", "4": "GND", "5": "GND", "6": "GND", "7": "A", "8": "", "9": "B"}
        self.assertEqual(L.bars(m), [("GND", 1.2, -0.3)])
        m = {"1": "GND", "2": "S", "3": "GND", "4": "", "5": "GND", "6": "T", "7": "GND", "8": "", "9": "GND"}
        self.assertEqual(L.bars(m), [("GND", 0.6, 0.0), ("GND", -0.6, -1.2)])


class Lines(unittest.TestCase):
    def _ends(self, side, nets):
        j = L.tail_part(D, side)
        return {n: L.local(j, x - math.copysign(L.EDGE_IN, x) if abs(x) > 1.1 else x,
                           L.STUB_END + (L.EDGE_IN if abs(x) > 1.1 else 0)) for n, (x, _) in
                ((n, L.PADS[p]) for p, n in nets.items())}

    def test_each_line_ends_on_its_switch_s_signal_land_and_keeps_off_the_edge(self):
        for side, nets in (("left", {"7": "VOLDN_N", "8": "SARADC_VOLUP", "9": "ACTION_BTN_N"}),
                           ("right", {"9": "PWRON_N"})):
            c, s = D["common"], D[side]
            got = L.lines(D, side, self._ends(side, nets))
            self.assertEqual(set(got), set(nets.values()))
            edge = min(abs(v) for v in s["outline_x"])
            for w in s["switches"]:
                x, y = got[w["net"]][-1]
                self.assertAlmostEqual(abs(x), c["switch_x"] - c["land_at"][1])
                self.assertAlmostEqual(min(abs(y - w["y"] - c["land_at"][0]), abs(y - w["y"] + c["land_at"][0])), 0)
                for x, y in got[w["net"]][2:]:
                    self.assertGreaterEqual(abs(x), edge + L.TURN_IN - 1e-9)


class Mouth(unittest.TestCase):
    def test_the_mouth_is_the_spec_s(self):
        import re
        spec = os.path.join(HERE, "..", "..", "..", "..", "docs", "specs", "side-key-flex.md")
        with open(spec, encoding="utf-8") as fh:
            row = [ln for ln in fh if ln.startswith("| Connector on the board's back")][0]
        found = {(float(a), float(b)) for a, b in re.findall(r"x \u2212?(\d+\.\d+) \u00b1 (\d+\.\d+)", row)}
        self.assertEqual(found, {(D["common"]["mouth_x"], D["common"]["mouth_tol"])})     # spec §7, both strips

    def test_budget_takes_the_worst_mouth(self):
        rows = {r[0]: r for r in L.budget(D, "left")}
        mouth = [r for k, r in rows.items() if k.startswith("largest")][0]
        self.assertEqual(mouth[2], 21.5)                                    # 21.0 + 0.5 (spec §7)


if __name__ == "__main__":
    unittest.main()
