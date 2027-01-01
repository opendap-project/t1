"""The SoC ball map (hardware/pinout/pinout.csv) and the expander map (expander.toml) agree with their
schema, with pinout v1 §3 and with the generator.

Run: python3 -m unittest discover -s board/interfaces/soc-balls/tests
"""

from __future__ import annotations

import csv
import os
import re
import sys
import tomllib
import unittest

BOARD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(BOARD, "hardware", "main-board", "generator"))

import pinout  # noqa: E402

COLUMNS = ["ball", "pad", "function", "domain", "voltage", "net", "block", "reset_state", "notes"]
BALL = re.compile(r"1?[A-Z]{1,2}\d{1,2}")
PINOUT_DOC = os.path.join(BOARD, "docs", "specs", "pinout.md")
RAILS = os.path.join(BOARD, "power", "rails.toml")
EXPANDER_SHEET = os.path.join(BOARD, "hardware", "main-board", "gpio-expander.kicad_sch")


def csv_rows():
    with open(pinout.CSV, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        return reader.fieldnames, list(reader)


def section_3():
    with open(PINOUT_DOC, encoding="utf-8") as fh:
        doc = fh.read()
    return doc[doc.index("## 3. Ball"):doc.index("## 4.")]


def plain(cell):
    return re.sub(r"[`*]", "", cell).strip()


def table_rows(text, first):
    """(header, cells) for every row of the tables whose first header cell is `first`."""
    header = None
    for line in text.splitlines():
        if line.startswith("#"):
            header = None
        elif line.startswith(f"| {first} |"):
            header = [c.strip() for c in line.strip().strip("|").split("|")]
        elif header and line.startswith("| "):
            yield dict(zip(header, (c.strip() for c in line.strip().strip("|").split("|"))))


class BallMapTest(unittest.TestCase):
    def test_csv_schema(self):
        fields, rows = csv_rows()
        self.assertEqual(fields, COLUMNS)
        balls = [r["ball"] for r in rows]
        self.assertEqual(len(balls), len(set(balls)), "a ball is listed twice")
        for r in rows:
            self.assertRegex(r["ball"], BALL)
            for col in ("pad", "function", "domain", "voltage", "net", "reset_state"):
                self.assertTrue(r[col], f"{r['ball']}: empty {col}")
            self.assertTrue(r["block"].startswith("blk."), f"{r['ball']}: block {r['block']!r}")

    def test_supply_rails_in_voltages_are_rails(self):
        with open(RAILS, "rb") as fh:
            rails = {r["name"] for r in tomllib.load(fh)["rail"]}
        named = {m for r in csv_rows()[1] for m in re.findall(r"\((?:[^,()]*, )?(v[a-z0-9_]+)\)", r["voltage"])}
        self.assertTrue(named)
        self.assertEqual(sorted(named - rails), [])

    def test_section_3_agrees_with_the_csv(self):
        rows = {r["ball"]: r for r in csv_rows()[1]}
        wrong, seen = [], 0
        for d in table_rows(section_3(), "Ball"):
            for ball in re.split(r",\s*", plain(d["Ball"])):
                seen += 1
                r = rows.get(ball)
                if r is None:
                    wrong.append((ball, "not in the CSV"))
                    continue
                if "Pad" in d and plain(d["Pad"]) not in (r["pad"], r["pad"].split("/")[-1]):
                    wrong.append((ball, "pad", plain(d["Pad"]), r["pad"]))
                if "Domain" in d and not plain(d["Domain"]).startswith(r["domain"]):
                    wrong.append((ball, "domain", plain(d["Domain"]), r["domain"]))
                if "Net" in d and plain(d["Net"]).split(" ")[0] != r["net"]:
                    wrong.append((ball, "net", plain(d["Net"]), r["net"]))
                if plain(d.get("Block", "")) and not plain(d["Block"]).startswith(r["block"]):
                    wrong.append((ball, "block", plain(d["Block"]), r["block"]))
        self.assertGreater(seen, 150)
        self.assertEqual(wrong, [])

    def test_every_gpio_ball_is_in_section_3(self):
        listed = {b for d in table_rows(section_3(), "Ball") for b in re.split(r",\s*", plain(d["Ball"]))}
        gpio = [r["ball"] for r in csv_rows()[1] if r["function"].startswith("GPIO")]
        self.assertEqual(sorted(set(gpio) - listed), [])


class ExpanderTest(unittest.TestCase):
    def setUp(self):
        self.exp = pinout.expander()

    def test_no_port_can_drive_the_thermal_backstop(self):
        """Board ADR 0037 item 4: the expander reads the backstop's readback (THERM_TRIP_N, behind its own FET) as
        an input; no port is on THERM_TRIP, so software configuring a port as an output cannot hold it low."""
        nets = {p.get("net"): p for p in self.exp["port"]}
        self.assertNotIn("THERM_TRIP", nets)
        self.assertEqual(nets["THERM_TRIP_N"]["direction"], "in")

    def test_matches_the_pinout_table(self):
        sec = section_3()
        heading = re.search(r"### Expander lines \((\S+), (\S+) (0x[0-9a-f]+)\)", sec)
        self.assertEqual(heading.groups(), ("TCA6416A", self.exp["bus"], self.exp["address"]))
        doc = {}
        for d in table_rows(sec, "Port"):
            m = re.match(r"`([A-Z0-9_]+)`(?: \(= `([A-Z0-9_]+)`\))?", d["Net"])
            doc[d["Port"]] = (m.group(1) if m else None, m.group(2) if m else None, d["Direction"],
                              d["Default (board pull)"], d["Block"].strip("`").replace("—", "") or None)
        data = {p["port"]: (p.get("net"), p.get("alias"), p["direction"], p["default"], p.get("block"))
                for p in self.exp["port"]}
        self.assertEqual(data, doc)

    def test_interrupt_and_nets_reach_the_generated_sheet(self):
        nets = {r["net"] for r in csv_rows()[1]}
        self.assertIn(self.exp["interrupt"], nets)
        with open(EXPANDER_SHEET, encoding="utf-8") as fh:
            sheet = fh.read()
        missing = [n for n in self.exp["ports"].values() if n and f'"{n}"' not in sheet]
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
