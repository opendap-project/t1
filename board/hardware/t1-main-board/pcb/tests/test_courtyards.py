"""courtyards: IPC-7351 level C courtyards on chips 0603 and larger (placement v1 decision 18)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import courtyards


class Tests(unittest.TestCase):
    def test_policy_covers_chips_0603_and_larger(self):
        for fpid in ("Capacitor_SMD:C_0603_1608Metric", "Resistor_SMD:R_0805_2012Metric",
                     "Capacitor_SMD:C_1206_3216Metric", "Inductor_SMD:L_1210_3225Metric"):
            self.assertEqual(courtyards.policy(fpid), 0.1, fpid)

    def test_policy_leaves_the_rest_to_the_library(self):
        for fpid in ("Capacitor_SMD:C_0402_1005Metric", "Resistor_SMD:R_0201_0603Metric",
                     "TestPoint:TestPoint_Pad_D1.0mm", "Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder",
                     "texas-instruments:Texas_DSE0006A_WSON-6_1.5x1.5mm_P0.5mm", ""):
            self.assertIsNone(courtyards.policy(fpid), fpid)

    def test_grown_rounds_outward_to_the_grid(self):
        # KiCad's C_0603_1608Metric land: pads 0.9 x 0.95 mm at +-0.775 mm -> box +-1.225 x +-0.475
        self.assertEqual(courtyards.grown([-1.225, -0.475, 1.225, 0.475], 0.1), [-1.33, -0.58, 1.33, 0.58])
        self.assertEqual(courtyards.grown([-1.0, -0.5, 1.0, 0.5], 0.1), [-1.1, -0.6, 1.1, 0.6])

    def test_board_fpid_takes_the_project_library(self):
        self.assertEqual(courtyards.board_fpid("Capacitor_SMD:C_0805_2012Metric"), "T1_Main_Board:C_0805_2012Metric")
        self.assertEqual(courtyards.board_fpid("Capacitor_SMD:C_0402_1005Metric"), "Capacitor_SMD:C_0402_1005Metric")
        self.assertEqual(courtyards.board_fpid("T1_Main_Board:C_0805_2012Metric"), "T1_Main_Board:C_0805_2012Metric")

    def test_level_c_redraws_only_the_courtyard(self):
        out = courtyards.level_c(STOCK_0603)
        self.assertIn("(start -1.33 -0.58)", out)
        self.assertIn("(end 1.33 0.58)", out)
        self.assertNotIn("(start -1.48 -0.73)", out)
        for keep in ('(start -0.8 -0.4)', '(at -0.775 0)', '(size 0.9 0.95)', '(start -0.14058 -0.51)', "C_0603_1608Metric.step"):
            self.assertIn(keep, out)
        self.assertIn("level C, 0.1 mm", out)

    def test_level_c_refuses_another_shape(self):
        with self.assertRaises(ValueError):
            courtyards.level_c(STOCK_0603.replace('(layer "F.Fab")', '(layer "F.SilkS")'))


# KiCad 10's Capacitor_SMD:C_0603_1608Metric, the parts the transform reads (properties left out)
STOCK_0603 = """(footprint "C_0603_1608Metric"
	(version 20260206)
	(generator "kicad-footprint-generator")
	(layer "F.Cu")
	(descr "Capacitor SMD 0603 (1608 Metric), square (rectangular) end terminal, IPC-7351 nominal")
	(fp_line
		(start -0.14058 -0.51)
		(end 0.14058 -0.51)
		(stroke
			(width 0.12)
			(type solid)
		)
		(layer "F.SilkS")
	)
	(fp_rect
		(start -1.48 -0.73)
		(end 1.48 0.73)
		(stroke
			(width 0.05)
			(type solid)
		)
		(fill no)
		(layer "F.CrtYd")
	)
	(fp_rect
		(start -0.8 -0.4)
		(end 0.8 0.4)
		(stroke
			(width 0.1)
			(type solid)
		)
		(fill no)
		(layer "F.Fab")
	)
	(pad "1" smd roundrect
		(at -0.775 0)
		(size 0.9 0.95)
		(layers "F.Cu" "F.Mask" "F.Paste")
		(roundrect_rratio 0.25)
	)
	(pad "2" smd roundrect
		(at 0.775 0)
		(size 0.9 0.95)
		(layers "F.Cu" "F.Mask" "F.Paste")
		(roundrect_rratio 0.25)
	)
	(model "${KICAD10_3DMODEL_DIR}/Capacitor_SMD.3dshapes/C_0603_1608Metric.step")
)
"""


if __name__ == "__main__":
    unittest.main()
