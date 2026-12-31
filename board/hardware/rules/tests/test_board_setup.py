"""board_setup.py: the Board Setup minimums are the composed rules' floor.

Run: python3 -m unittest discover -s board/hardware/rules/tests
"""

from __future__ import annotations

import os
import sys
import unittest

RULES = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, RULES)
import board_setup  # noqa: E402

DRU = """(version 1)
# Source: fab.kicad_dru
(rule "fab clearance"
\t(layer outer)
\t(constraint clearance (min 3mil))
)
(rule "product clearance"
\t(constraint clearance (min 0.1mm))
)
(rule "laser drill"
\t(condition "A.Type == 'Via' && A.Via_Type == 'Micro'")
\t(constraint hole_size (min 0.1mm) (max 8mil))
)
(rule "mechanical drill"
\t(condition "A.Type == 'Pad' || (A.Type == 'Via' && A.Via_Type != 'Micro')")
\t(constraint hole_size (min 0.2mm) (max 6.5mm))
)
"""


class Floors(unittest.TestCase):
    def test_the_lowest_value_of_any_fab_rule(self):
        self.assertEqual(board_setup.minimums(DRU)["min_clearance"], 0.0762)

    def test_product_rules_set_no_floor(self):
        self.assertEqual(board_setup.minimums(DRU)["min_silk_clearance"], 0.0)

    def test_drills_split_by_via_type(self):
        m = board_setup.minimums(DRU)
        self.assertEqual((m["min_microvia_drill"], m["min_through_hole_diameter"]), (0.1, 0.2))

    def test_a_constraint_no_rule_sets_stays_zero(self):
        self.assertEqual(board_setup.minimums(DRU)["min_hole_to_hole"], 0.0)


class Project(unittest.TestCase):
    def test_the_project_carries_the_floor(self):
        self.assertEqual(board_setup.main(["board_setup.py", "--check"]), 0)


if __name__ == "__main__":
    unittest.main()
