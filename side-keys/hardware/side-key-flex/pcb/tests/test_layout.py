"""layout.py against the side-key flex spec (board/docs/specs/side-key-flex.md §2, §5 to §7)."""

import math
import os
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
        self.assertEqual([round(v, 2) for v in spans], [18.0, 8.1])        # spec §7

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


if __name__ == "__main__":
    unittest.main()


class Locks(unittest.TestCase):
    def test_lands_sit_at_the_libs_land_positions(self):
        boxes = [b for n, b in L.lands(D, "right")]
        self.assertEqual(len(boxes), 4)
        ys = sorted({round(b[1], 3) for b in boxes})
        self.assertEqual(ys, [29.5 - 1.8 - 0.7, 29.5 + 1.8 - 0.7])
        xs = sorted({(round(b[0], 3), round(b[2], 3)) for b in boxes})
        self.assertEqual(xs, [(26.85, 27.9), (28.3, 29.35)])

    def test_a_hole_in_a_land_row_gap_is_measured_as_an_overlap(self):
        rows = L.lock_clearance(D, "left")
        self.assertTrue(all(r[1] < 0 for r in rows))          # spec §6 v0: every lock overlaps a land

    def test_a_hole_past_the_end_switch_passes(self):
        import copy
        d = copy.deepcopy(D)
        d["left"]["locks"] = [36.42 + 2.5 + 0.3 + 0.85]
        (row,) = L.lock_clearance(d, "left")
        self.assertAlmostEqual(row[1], 0.3, places=6)
        self.assertTrue(row[3])
