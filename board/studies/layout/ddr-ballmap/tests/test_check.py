# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""Fixture tests of check.py (python3 -m unittest discover -s studies/layout/ddr-ballmap/tests), and the check on the
committed board."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.dont_write_bytecode = True
import check  # noqa: E402

REF = {"second_rank": ["CS1n_A"], "row": [
    {"soc": "DQ0_A", "memory": "DQ0_A"}, {"soc": "DQ1_A", "memory": "DQ1_a"}, {"soc": "CS1n_A", "memory": "CS1_A"}]}
SOC = {"G2": "DDR_DQ0_A/DDR4_DQL0_A/LPDDR4_DQ0_A/DDR3_DQ0/LPDDR3_DQ15",
       "F2": "DDR_DQ1_A/DDR4_DQL2_A/LPDDR4_DQ1_A/DDR3_DQ1/LPDDR3_DQ14"}
DRAM = {"B2": "DQ0_A", "C2": "DQ1_A"}

SYM = '''(kicad_symbol_lib
\t(symbol "PART"
\t\t(pin bidirectional line (at 0 0 0) (length 2.54) (name "DQ0_A" (effects)) (number "B2" (effects)))
\t\t(pin bidirectional line (at 0 0 0) (length 2.54) (name "DQ1_A" (effects)) (number "C2" (effects)))
\t)
)'''


def pads(swap=False):
    soc = {"G2": "N0", "F2": "N1"}
    dram = {"B2": "N1", "C2": "N0"} if swap else {"B2": "N0", "C2": "N1"}
    return {"U1301": soc, "U2101": dram}


class Check(unittest.TestCase):
    def test_soc_function_is_the_lpddr4_alternative(self):
        self.assertEqual(check.soc_function(SOC["G2"]), "DQ0_A")
        self.assertIsNone(check.soc_function("VSS_5"))

    def test_symbol_pins(self):
        self.assertEqual(check.symbol_pins(SYM, "PART"), {"B2": "DQ0_A", "C2": "DQ1_A"})

    def test_straight_map_matches(self):
        rows, missing, unused = check.compare(pads(), SOC, DRAM, REF)
        self.assertEqual([r[4] for r in rows], ["match", "match"])
        self.assertEqual((missing, unused), ([], ["CS1n_A"]))

    def test_a_dq_swap_is_a_mismatch(self):
        rows, _, _ = check.compare(pads(swap=True), SOC, DRAM, REF)
        self.assertEqual([r[4] for r in rows], ["mismatch", "mismatch"])

    def test_a_missing_row_is_reported(self):
        p = pads()
        del p["U2101"]["C2"]
        _, missing, _ = check.compare(p, SOC, DRAM, REF)
        self.assertEqual(missing, ["DQ1_A"])


class Board(unittest.TestCase):
    def test_the_board_follows_the_reference(self):
        rows, missing, _ = check.run()
        self.assertEqual([r for r in rows if r[4] != "match"], [])
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
