"""silklands and silkgeom: silk at 0.15 mm, clear of the pads and inside the courtyard (CRAFT-05, -07, -13)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import silkgeom  # noqa: E402
import silklands as sl  # noqa: E402

LAND = """(footprint "D_TEST"
\t(layer "F.Cu")
\t(fp_line (start -1.61 -0.85) (end -1.61 0.85) (stroke (width 0.12) (type solid)) (layer "F.SilkS") (uuid "a"))
\t(fp_line (start -1.61 -0.85) (end 1.05 -0.85) (stroke (width 0.12) (type solid)) (layer "F.SilkS") (uuid "b"))
\t(fp_line (start -1.61 0.85) (end 1.05 0.85) (stroke (width 0.12) (type solid)) (layer "F.SilkS") (uuid "c"))
\t(fp_circle (center 0 0) (end 0.1 0) (stroke (width 0) (type solid)) (fill yes) (layer "F.SilkS") (uuid "d"))
\t(fp_rect (start -0.9 -0.7) (end 0.9 0.7) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"))
\t(fp_rect (start -1.6 -0.95) (end 1.6 0.95) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))
\t(pad "1" smd roundrect (at -1.1 0) (size 0.5 0.5) (layers "F.Cu" "F.Paste" "F.Mask"))
\t(pad "2" smd roundrect (at 1.1 0) (size 0.5 0.5) (layers "F.Cu" "F.Paste" "F.Mask"))
)
"""


def strokes(text):
    return [(k, n) for k, _s, _e, n in sl._items(text) if k != "pad" and sl._layer(n) in sl.SILK
            and not sl._filled(n)]


class Geometry(unittest.TestCase):
    def test_clear_line_is_kept_whole(self):
        self.assertEqual(silkgeom.line_keep((0, 1), (2, 1), 0.15, [(0, 0, 1, 0.5)], 0.15, 0.15),
                         [((0, 1), (2, 1))])

    def test_line_is_cut_around_a_pad(self):
        pieces = silkgeom.line_keep((-2, 0), (2, 0), 0.15, [(-0.25, -0.25, 0.25, 0.25)], 0.15, 0.15)
        self.assertEqual(len(pieces), 2)
        self.assertLessEqual(pieces[0][1][0], -0.25 - 0.225 + 1e-9)
        self.assertGreaterEqual(pieces[1][0][0], 0.25 + 0.225 - 1e-9)

    def test_line_stays_inside_the_box(self):
        pieces = silkgeom.line_keep((-2, 0), (2, 0), 0.15, [], 0.15, 0.15, inside=(-1, -1, 1, 1))
        self.assertAlmostEqual(pieces[0][0][0], -0.925, places=2)
        self.assertAlmostEqual(pieces[0][1][0], 0.925, places=2)


class Lands(unittest.TestCase):
    def setUp(self):
        self.out = sl.normalise(LAND)

    def test_every_stroke_is_at_the_craft_width(self):
        self.assertTrue(sl.needs(LAND))
        self.assertFalse(sl.needs(self.out))
        for _k, n in strokes(self.out):
            self.assertGreaterEqual(sl._width(n), sl.WIDTH)

    def test_strokes_keep_clear_of_pads_and_inside_the_courtyard(self):
        items = sl._items(self.out)
        pads = [sl.pad_box(n) for k, _s, _e, n in items if k == "pad"]
        cy = sl.courtyard(items)
        for _k, n in strokes(self.out):
            a, b = sl._xy(n, "start"), sl._xy(n, "end")
            h = sl._width(n) / 2
            for p in (a, b):
                self.assertTrue(cy[0] + h - 1e-9 <= p[0] <= cy[2] - h + 1e-9, p)
                self.assertTrue(cy[1] + h - 1e-9 <= p[1] <= cy[3] - h + 1e-9, p)
            self.assertEqual(silkgeom.line_keep(a, b, sl._width(n), pads, sl.CLEARANCE - 0.006, 0.0), [(a, b)])

    def test_cathode_bar_moves_in_and_still_marks_pin_1(self):
        bars = [n for _k, n in strokes(self.out) if sl._xy(n, "start")[0] == sl._xy(n, "end")[0]]
        self.assertTrue(bars)
        self.assertTrue(all(abs(sl._xy(n, "start")[0] + 1.525) < 1e-6 for n in bars))
        items = sl._items(self.out)
        lands = [(str(n[1]), sl.pad_box(n)) for k, _s, _e, n in items if k == "pad"]
        body = sl._fab_body(items)
        self.assertTrue(any(sl.is_mark(sl._centre(sl._bbox_of(n)), body, lands, "1") for n in bars))

    def test_filled_marks_are_left_alone_and_the_result_is_stable(self):
        self.assertIn("(fill yes)", self.out)
        self.assertEqual(sl.normalise(self.out), self.out)

    def test_stock_ids_map_back(self):
        self.assertEqual(sl.stock_of("Capacitor_SMD:C_0402_1005Metric"), "Capacitor_SMD:C_0402_1005Metric")
        self.assertEqual(sl.stock_of(""), "")


if __name__ == "__main__":
    unittest.main()
