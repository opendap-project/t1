"""makerlands: the makers' own lands on the board's stock chip and discrete footprints (placement v1 decision 23)."""

import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import makerlands

STOCK_0201 = '''(footprint "C_0201_0603Metric"
\t(descr "Capacitor SMD 0201 (0603 Metric), IPC-7351 nominal")
\t(pad "" smd roundrect
\t\t(at -0.345 0)
\t\t(size 0.318 0.36)
\t\t(layers "F.Paste")
\t\t(roundrect_rratio 0.25)
\t)
\t(pad "1" smd roundrect
\t\t(at -0.32 0)
\t\t(size 0.46 0.4)
\t\t(layers "F.Cu" "F.Mask")
\t\t(roundrect_rratio 0.25)
\t)
\t(pad "2" smd roundrect
\t\t(at 0.32 0)
\t\t(size 0.46 0.4)
\t\t(layers "F.Cu" "F.Mask")
\t\t(roundrect_rratio 0.25)
\t)
\t(embedded_fonts no)
)
'''
PAD = re.compile(r'\(pad "([^"]*)" smd \w+\s*\(at (\S+) (\S+)\)\s*\(size (\S+) (\S+)\)\s*\(layers ([^)]*)\)')


class Tests(unittest.TestCase):
    def test_chip_land_from_murata_letters(self):
        # a = gap, b = land length, c = land width: pad centres at +-(a + b) / 2
        p = makerlands.pads("Capacitor_SMD:C_0402_1005Metric")
        self.assertEqual(p["1"], (-0.435, 0.0, 0.42, 0.55))
        self.assertEqual(p["2"], (0.435, 0.0, 0.42, 0.55))

    def test_every_chip_land_inside_every_tolerance_row(self):
        # Murata GRM spec p. 27 Table 2 (reflow): (a, b, c) ranges of each dimension-tolerance row
        rows = {
            "Capacitor_SMD:C_0201_0603Metric": [((.2, .25), (.2, .3), (.25, .35)), ((.2, .25), (.25, .35), (.3, .4)), ((.23, .3), (.25, .35), (.3, .4))],
            "Capacitor_SMD:C_0402_1005Metric": [((.3, .5), (.35, .45), (.4, .6)), ((.4, .6), (.4, .5), (.5, .7))],
            "Capacitor_SMD:C_0603_1608Metric": [((.6, .8), (.6, .7), (.6, .8)), ((.7, .9), (.7, .8), (.8, 1.0))],
            "Capacitor_SMD:C_0805_2012Metric": [((1.2, 1.2), (.6, .6), (1.25, 1.25)), ((1.2, 1.2), (.6, .8), (1.2, 1.4)), ((1.0, 1.4), (.6, .8), (1.2, 1.4))],
            "Capacitor_SMD:C_1206_3216Metric": [((1.8, 2.0), (.9, 1.2), (1.5, 1.7)), ((1.9, 2.1), (1.0, 1.3), (1.7, 1.9))],
        }
        for fpid, rs in rows.items():
            abc = makerlands.CHIPS[fpid][0]
            for r in rs:
                for v, (lo, hi) in zip(abc, r):
                    self.assertTrue(lo - 1e-9 <= v <= hi + 1e-9, "%s %s outside %s" % (fpid, v, r))

    def test_apply_moves_pads_and_puts_paste_apertures_on_the_land(self):
        out = makerlands.apply("Capacitor_SMD:C_0201_0603Metric", STOCK_0201)
        pads = PAD.findall(out)
        # the paste-only aperture stays (the route's placement digest counts the pads), drawn on its land
        self.assertEqual([(p[0], p[1], p[3], p[4], p[5]) for p in pads], [
            ("", "-0.26", "0.28", "0.32", '"F.Paste"'),
            ("1", "-0.26", "0.28", "0.32", '"F.Cu" "F.Mask"'), ("2", "0.26", "0.28", "0.32", '"F.Cu" "F.Mask"')])

    def test_apply_adds_paste_where_the_land_has_no_aperture(self):
        stock = STOCK_0201.replace(STOCK_0201[STOCK_0201.index('\t(pad ""'):STOCK_0201.index('\t(pad "1"')], "")
        for p in PAD.findall(makerlands.apply("Capacitor_SMD:C_0201_0603Metric", stock)):
            self.assertIn('"F.Paste"', p[5])
        self.assertIn("placement v1 decision 23", makerlands.apply("Capacitor_SMD:C_0201_0603Metric", STOCK_0201))
        self.assertIn("roundrect_rratio", makerlands.apply("Capacitor_SMD:C_0201_0603Metric", STOCK_0201))

    def test_apply_refuses_a_land_it_does_not_know(self):
        bad = STOCK_0201.replace('(pad "2"', '(pad "3"')
        with self.assertRaises(ValueError):
            makerlands.apply("Capacitor_SMD:C_0201_0603Metric", bad)

    def test_discretes(self):
        self.assertEqual(makerlands.pads("Package_TO_SOT_SMD:SOT-23")["3"], (1.0, 0.0, 0.9, 0.8))
        p = makerlands.pads("Diode_SMD:D_SOD-323F")
        self.assertAlmostEqual(p["2"][0] - p["1"][0], 2.10)

    def test_sot23_mark_moves_clear_of_the_wider_pad_1(self):
        stock = ('(footprint "SOT-23"\n\t(descr "x")\n\t(fp_poly\n\t\t(pts\n\t\t\t(xy -1.3 -0.38)\n\t\t\t(xy -1.06 -0.05)\n'
                 '\t\t\t(xy -1.54 -0.05)\n\t\t)\n\t\t(stroke\n\t\t\t(width 0.12)\n\t\t)\n\t\t(fill yes)\n\t\t(layer "F.SilkS")\n\t)\n'
                 + "".join('\t(pad "%s" smd roundrect\n\t\t(at 0 0)\n\t\t(size 1 1)\n\t\t(layers "F.Cu" "F.Mask" "F.Paste")\n\t)\n' % n
                           for n in "123") + ")\n")
        out = makerlands.apply("Package_TO_SOT_SMD:SOT-23", stock)
        ys = [float(v) for v in re.findall(r"\(xy \S+ (\S+)\)", out)]
        top, bottom = min(ys) - 0.06, max(ys) + 0.06            # the 0.12 mm stroke
        p1, p2 = makerlands.pads("Package_TO_SOT_SMD:SOT-23")["1"], makerlands.pads("Package_TO_SOT_SMD:SOT-23")["2"]
        gap1, gap2 = top - (p1[1] + p1[3] / 2), (p2[1] - p2[3] / 2) - bottom
        self.assertGreaterEqual(gap1, 0.15 - 1e-9)                # CRAFT-07
        self.assertLess(gap1, gap2)                               # still nearer pin 1 (CRAFT-13)

    def test_crystal_keepout_is_a_rule_area(self):
        stock = '(footprint "X"\n\t(descr "x")\n\t(pad "1" smd rect\n\t\t(at 1.25 0)\n\t\t(size 1 1.8)\n\t\t(layers "F.Cu")\n\t)\n\t(embedded_fonts no)\n)\n'
        out = makerlands.apply("Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm", stock)
        self.assertIn("(tracks not_allowed)", out)
        self.assertIn("(vias not_allowed)", out)
        self.assertIn("(copperpour not_allowed)", out)
        self.assertIn("(xy -0.75 -0.75) (xy 0.75 -0.75) (xy 0.75 0.75) (xy -0.75 0.75)", out)
        self.assertIn("(at 1.25 0)", out)                       # the pads are the maker's already
        self.assertLess(out.index("(zone"), out.index("(embedded_fonts"))
        with self.assertRaises(ValueError):
            makerlands.apply("Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm", out)

    def test_board_fpid(self):
        self.assertEqual(makerlands.board_fpid("Capacitor_SMD:C_0201_0603Metric"), "T1_Main_Board:C_0201_0603Metric")
        self.assertEqual(makerlands.board_fpid("Resistor_SMD:R_0402_1005Metric"), "Resistor_SMD:R_0402_1005Metric")
        self.assertEqual(makerlands.apply("Resistor_SMD:R_0402_1005Metric", "x"), "x")


if __name__ == "__main__":
    unittest.main()
