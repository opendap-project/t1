"""The tail meets the board's FH35C contact for contact, computed from the geometry: the libs tail and land pattern,
the main board's PCB (where J5301 sits and which way it faces) and the tail's entry and face (flex.toml). Without
KiCad."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(PROJECT, "generator"))
import mating  # noqa: E402

DATA = mating.load()


class Tail(unittest.TestCase):
    def test_finger_rows_are_the_libs_tail(self):
        # 26 fingers nearest the tip (odd), 25 behind (even), 0.6 mm pitch within a row, 0.3 mm stagger
        f = mating.tail_fingers()
        self.assertEqual(sorted(f), list(range(1, 52)))
        self.assertEqual(f[1], (7.5, 0.475))
        self.assertEqual(f[2], (7.2, 1.475))
        self.assertEqual(f[51], (-7.5, 0.475))


class Board(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(PROJECT, DATA["connector"]["board_pcb"]), encoding="utf-8") as fh:
            self.pcb = fh.read()

    def test_every_finger_meets_its_contact(self):
        m = mating.board_mating(self.pcb, DATA)
        self.assertEqual(m, {n: n for n in range(1, 52)})

    def test_the_other_face_would_mirror(self):
        data = {"connector": dict(DATA["connector"], contacts_face="board")}
        m = mating.board_mating(self.pcb, data)
        self.assertEqual(m[1], 51)
        self.assertEqual(m[12], 40)

    def test_entry_is_the_fitting_side(self):
        # the fittings sit on the insertion side (catalog p. 3); on the board they are on the tail's entry side
        self.assertEqual(mating.fitting_side(self.pcb, DATA), DATA["connector"]["entry_toward_kicad_y"])

    def test_rows_hold_the_pairs(self):
        # each used DSI pair on one row of the connector and of the tail (pinout v2, product ADR 0009)
        f = mating.tail_fingers()
        for p, n in ((12, 14), (15, 17)):
            self.assertEqual(f[p][1], f[n][1])
            self.assertAlmostEqual(abs(f[p][0] - f[n][0]), 0.6)


if __name__ == "__main__":
    unittest.main()
