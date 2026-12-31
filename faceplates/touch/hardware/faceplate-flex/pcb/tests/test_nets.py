"""The flex's tail nets from the faceplate interface's contact map and flex.toml [nets] (spec §4)."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(PROJECT, "generator"))
import nets  # noqa: E402


class TailNets(unittest.TestCase):
    def setUp(self):
        self.data = nets.load()
        self.tail = nets.tail_nets(self.data)

    def test_every_contact_once(self):
        self.assertEqual(sorted(self.tail), list(range(1, 52)))

    def test_33_contacts_used(self):
        # spec §4: 33 used (interface §7.5, PRIV_IND included), 18 pads without a conductor
        self.assertEqual(sum(1 for n in self.tail.values() if n), 33)

    def test_lines_by_contact(self):
        t = self.tail
        self.assertEqual((t[12], t[14], t[15], t[17]), ("DSI_D0_P", "DSI_D0_N", "DSI_CLK_P", "DSI_CLK_N"))
        self.assertEqual((t[2], t[18]), ("I2C_SCL", "I2C_SDA"))
        self.assertEqual(t[36], "GND")                     # FP_DET#: ground on the faceplate (interface §2.1)
        self.assertEqual(t[38], "PRIV_IND")                # indicator fitted: tied through 1 kΩ (interface v3.0 §2.1)
        self.assertEqual((t[42], t[43]), ("FP_3V3", "FP_3V3"))
        self.assertEqual((t[45], t[46]), ("BL_LEDK", "BL_LEDA"))

    def test_unused_and_reserved_have_no_net(self):
        for c in (3, 5, 6, 8, 9, 11, 20, 21, 22, 23, 24, 28, 37, 47, 48, 49, 50, 51):
            self.assertIsNone(self.tail[c], c)

    def test_a_line_the_interface_lacks_is_refused(self):
        bad = dict(self.data, nets=dict(self.data["nets"], NOT_A_LINE="X"))
        with self.assertRaises(ValueError):
            nets.tail_nets(bad)


if __name__ == "__main__":
    unittest.main()
