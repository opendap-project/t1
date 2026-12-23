"""fabdocs: the stack-up drawing and the fab notes of the fab package (pure Python)."""

import os
import sys
import tomllib
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

import fabdocs  # noqa: E402

BOARD = os.path.join(HERE, "..", "..")
FACTS = {"variant": "(base)", "copper_layers": 6, "thickness_mm": 1.046, "finish": "ENIG", "vias": [],
         "vias_in_pads": 0, "tracks": 0,
         "dnp": [{"ref": "C5201", "value": "DNP", "side": "front", "fpid": "Capacitor_SMD:C_0201_0603Metric"}]}


def load(path):
    with open(path, "rb") as fh:
        return tomllib.load(fh)


class Tests(unittest.TestCase):
    def setUp(self):
        self.stack = load(os.path.join(BOARD, "..", "stackup", "stackup-v3.toml"))
        self.notes = load(os.path.join(BOARD, "fab-notes.toml"))

    def test_drill_pairs_come_from_the_build(self):
        self.assertEqual(fabdocs.drill_pairs(self.stack),
                         ["L1-L2 laser", "L2-L3 laser", "L6-L5 laser", "L5-L4 laser", "L1-L6 through"])

    def test_any_build_reads_its_via_chains(self):
        stack = {"build": "HDI 1+N+1, 8 layers, laser vias L1-L2 and L8-L7, through vias L1-L8"}
        self.assertEqual(fabdocs.drill_pairs(stack), ["L1-L2 laser", "L8-L7 laser", "L1-L8 through"])

    def test_drawing_has_every_layer_and_class(self):
        svg = fabdocs.stackup_svg(self.stack, "T1")
        for lay in self.stack["layer"]:
            self.assertIn(lay["name"], svg)
        for c in self.stack["class"]:
            self.assertIn(c["name"], svg)

    def test_notes_mark_what_the_fab_must_confirm(self):
        md = fabdocs.notes_md(self.notes, self.stack, FACTS, "r1", "t1-stackup.svg")
        self.assertIn("IPC-6012 Class 2. (PCB-S-08)\n", md)
        self.assertIn("**To confirm with the fab (Q3).**", md)
        self.assertIn("| C5201 | DNP | front |", md)
        self.assertIn("L5-L4 laser", md)
        for q in self.notes["question"]:
            self.assertIn("**%s.**" % q["id"], md)

    def test_a_note_must_confirm_a_listed_question(self):
        notes = dict(self.notes, note=[dict(self.notes["note"][0], confirm="Q99")])
        with self.assertRaises(ValueError):
            fabdocs.notes_md(notes, self.stack, FACTS, "r1", "s.svg")


if __name__ == "__main__":
    unittest.main()
