"""The cable meets both receptacles land for contact, computed from the geometry (spec §3, contact numbering): the
libs land patterns, the main board's PCB (where its DF40C-50DS sits and which way it faces), the cable's plan and its
fold. Without KiCad."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(PROJECT, "generator"))
import layout  # noqa: E402
import mating  # noqa: E402
import nets  # noqa: E402

DATA = nets.load()
BOARD = layout.plan()
MAIN = os.path.join(PROJECT, "..", "main-board", "t1-main-board.kicad_pcb")
ROW_DP, ROW_DS = 1.355, 1.54                    # libs land patterns: the rows' distance from the centre


class FaceToFace(unittest.TestCase):
    def test_contact_n_never_meets_contact_n(self):
        # the libs numbering puts contact 1 at the same corner of both parts' own top views; face to face each sees
        # the other mirrored, so in no orientation do the numbers agree (only the middle column, 25 and 26, can)
        for h in "AB":
            for r in "AB":
                m = mating.mate(h, r)
                self.assertTrue(all(m[n] != n for n in m if n not in (25, 26)), (h, r))
                self.assertEqual(sorted(m.values()), list(range(1, 51)))
                self.assertTrue(all(m[m[n]] == n for n in m))          # the same pair seen from either side

    def test_body_over_opposite_rows_swaps_the_rows(self):
        self.assertEqual(mating.mate("B", "A")[3], 4)
        self.assertEqual(mating.mate("A", "A")[3], 47)


class BoardEnd(unittest.TestCase):
    def setUp(self):
        with open(MAIN, encoding="utf-8") as fh:
            self.pcb = fh.read()

    def test_cable_toml_row_is_the_main_boards(self):
        # cable.toml: the cable leaves the board's receptacle toward the bottom edge (device -y, KiCad +y)
        m, row = mating.board_end_from_pcb(self.pcb, DATA["mating"]["board_receptacle"], +1)
        self.assertEqual(row, DATA["mating"]["board_receptacle_row"])
        self.assertEqual(m, nets.board_mating(DATA))

    def test_every_land_meets_its_line_on_the_main_board(self):
        import re
        m, _ = mating.board_end_from_pcb(self.pcb, DATA["mating"]["board_receptacle"], +1)
        at = self.pcb.find('"Reference" "J4701"')
        block = self.pcb[self.pcb.rfind("\n\t(footprint ", 0, at):self.pcb.find("\n\t(footprint ", at)]
        board_net = {int(k): v for k, v in re.findall(r'\(pad "(\d+)" .*?\(net (?:\d+ )?"([^"]*)"', block, re.S)}
        expect = {"VBUS": "HAT_5V", "GND": "GND", "CC": "HAT_CC", "SSTX_P": "SSTX_C_P", "SSTX_N": "SSTX_C_N",
                  "SSRX_P": "SSRX_P", "SSRX_N": "SSRX_N", "D_P": "HAT_DP", "D_N": "HAT_DM"}
        pads = BOARD["footprints"][0]["pads"]
        for land, net in pads.items():
            got = board_net.get(m[int(land)], "")
            if net is None:
                self.assertTrue(got == "" or got.startswith("unconnected"), (land, got))
            else:
                self.assertIn(expect[net], got, (land, net, got))


class DeviceEnd(unittest.TestCase):
    def folded(self, x, y):
        """A point of the cable after its folds (cable.toml [[fold]]): turned about each fold's axis across the
        cable, so the far end comes back under the near one, its L1 facing the other way."""
        (f,) = DATA["fold"]
        self.assertEqual(f["angle_deg"], 180)
        return (x, 2 * f["at_mm"] - y) if y > f["at_mm"] else (x, y)

    def test_device_receptacle_row_through_the_fold(self):
        hdr = BOARD["footprints"][1]
        xc, yc = hdr["at"]
        lands = {n: self.folded(xc + mating.land(n)[0], yc + mating.land(n)[1] * ROW_DP) for n in range(1, 51)}
        cx, cy = self.folded(xc, yc)
        run = self.folded(xc, yc - 5.0)[1] - cy                  # the body's direction from J301, after the fold
        found = []
        for turn in (1, -1):                                     # the receptacle's two orientations, facing J301
            rec = {n: (cx + turn * mating.land(n)[0], cy + turn * mating.land(n)[1] * ROW_DS) for n in range(1, 51)}
            meets = {n: min(rec, key=lambda k: (rec[k][0] - p[0]) ** 2 + (rec[k][1] - p[1]) ** 2)
                     for n, p in lands.items()}
            if meets == nets.board_mating(DATA):
                over = "A" if (rec[3][1] - cy) * run > 0 else "B"
                found.append(over)
        self.assertEqual(found, [nets.device_receptacle_row(DATA)])
        self.assertEqual(found, ["B"])

    def test_end_to_end_line_n_to_line_n(self):
        lines = nets.contact_nets(DATA)
        board, pads = nets.board_mating(DATA), BOARD["footprints"]
        device = mating.mate(nets.HEADER_BODY_ROW[1], nets.device_receptacle_row(DATA))
        for land in range(1, 51):
            self.assertEqual(pads[0]["pads"][str(land)], lines[board[land]])
            self.assertEqual(pads[1]["pads"][str(land)], lines[device[land]])


if __name__ == "__main__":
    unittest.main()
