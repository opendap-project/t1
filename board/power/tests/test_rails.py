"""power/rails.toml agrees with the schematic and the power tree.

Run: python3 -m unittest discover -s board/power/tests
"""

from __future__ import annotations

import os
import re
import sys
import unittest

BOARD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(BOARD, "hardware", "t1-main-board", "generator"))

import powerdata  # noqa: E402

sys.path.insert(0, os.path.join(BOARD, "hardware"))
import consumes  # noqa: E402  board/hardware: the releases the board pins

sheettree = consumes.core_kicad("sheettree")   # the sheets the root reaches, block folders included

PROJECT = os.path.join(BOARD, "hardware", "t1-main-board")
POWER_TREE = os.path.join(BOARD, "docs", "specs", "power-tree.md")
POWER_SYMBOL = re.compile(r'\(lib_id "power:(?:VCC|GND)"\).*?\(property "Value" "([^"]*)"', re.S)


def schematic_rails():
    names = set()
    for rel in sheettree.files(os.path.join(PROJECT, "t1-main-board.kicad_sch")):
        with open(os.path.join(PROJECT, rel), encoding="utf-8") as fh:
            names.update(POWER_SYMBOL.findall(fh.read()))
    return names


def power_tree():
    with open(POWER_TREE, encoding="utf-8") as fh:
        return fh.read()


def rail_table_rows(doc):
    """§3 rows by rail name; a row naming several rails ("a, b") counts for each."""
    section = doc[doc.index("## 3. Rail table"):doc.index("### 3.1")]
    rows = {}
    for line in section.splitlines():
        if line.startswith("| ") and not line.startswith(("| Rail ", "|---")):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            for name in re.split(r",\s*", cells[0]):
                rows[name.split(" ")[0]] = cells
    return rows


def norm(volts):
    return volts.replace("–", "-").replace(" ", "").lower()


class RailsTest(unittest.TestCase):
    def test_schema(self):
        data = powerdata.load()
        self.assertTrue(data["rail"])

    def test_rails_are_the_schematic_power_symbols(self):
        self.assertEqual(set(powerdata.RAILS), schematic_rails())

    def test_every_rail_is_named_in_the_power_tree(self):
        doc = power_tree()
        missing = [r for r in powerdata.RAILS if r != "GND"
                   and not re.search(r"(?<![\w])" + re.escape(r) + r"(?![\w])", doc)]
        self.assertEqual(missing, [])

    def test_table_voltages_agree_with_power_tree_section_3(self):
        rows = rail_table_rows(power_tree())
        compared, wrong = 0, []
        for r in powerdata.DATA["rail"]:
            if "table" in r and r["name"] in rows:
                compared += 1
                volts, doc_volts = norm(r["voltage"]), norm(rows[r["name"]][2])
                if volts not in doc_volts and volts.rstrip("v") not in doc_volts:
                    wrong.append((r["name"], r["voltage"], rows[r["name"]][2]))
        self.assertGreater(compared, 20)
        self.assertEqual(wrong, [])

    def test_rk809_outputs_are_rails_in_the_table(self):
        sources = {r["name"]: r.get("source", "") for r in powerdata.DATA["rail"]}
        for pin, rail in powerdata.LDOS.items():
            if rail:
                self.assertIn("RK809", sources[rail], f"pin {pin} drives {rail}")


if __name__ == "__main__":
    unittest.main()
