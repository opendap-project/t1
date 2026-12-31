"""The cable meets both receptacles land for contact (spec §3): its lands carry the lines of the T1 HAT mount's
[mating], and through the fold the device-side receptacle mates as that data says. The mating geometry itself and the
body end against the main board's PCB are the interface's checks (interfaces/tests/test_hat_mount.py). Without
KiCad."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(PROJECT, "generator"))
import layout  # noqa: E402
import nets  # noqa: E402
import df40 as mating  # noqa: E402  (t1 interfaces/df40.py, on the path through nets)

DATA = nets.load()
BOARD = layout.plan()
ROW_DP, ROW_DS = 1.355, 1.54                    # libs land patterns: the rows' distance from the centre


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
