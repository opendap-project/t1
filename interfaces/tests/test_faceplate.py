"""The faceplate interface data, its board map and the documents rendered from or checked against it.

Run from the t1 root: python3 -m unittest discover -s interfaces/tests
"""

import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "interfaces"))
import interfaces  # noqa: E402

FILES = ("interfaces/faceplate/interface.toml", "interfaces/faceplate/contacts.toml",
         "board/hardware/pinout/faceplate-host.toml", "product/docs/specs/faceplate-interface.md",
         "board/docs/specs/pinout.md", "faceplates/touch/docs/specs/faceplate-flex.md",
         # the HAT mount, which the same run checks (test_hat_mount.py)
         "interfaces/hat-mount/interface.toml", "interfaces/hat-mount/contacts.toml", "interfaces/hat-mount/power.toml",
         "board/hardware/pinout/hat-mount-host.toml", "board/docs/specs/hat-flat-cable.md",
         *(f"interfaces/schemas/{n}.schema.json" for n in ("interface", "interface-contacts", "hat-mount-host",
                                                            "hat-port-power", "faceplate-power")),
         "interfaces/faceplate/power.toml")


class Tree:
    """A copy of the files the tool reads, to break one at a time."""

    def __enter__(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        for f in FILES:
            (self.dir / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / f, self.dir / f)
        return self

    def edit(self, f, old, new):
        p = self.dir / f
        text = p.read_text(encoding="utf-8")
        assert old in text, old
        p.write_text(text.replace(old, new, 1), encoding="utf-8")

    def run(self, mode="check"):
        return interfaces.run(mode, self.dir)

    def __exit__(self, *exc):
        shutil.rmtree(self.dir)


class FaceplateData(unittest.TestCase):
    def test_data_is_clean(self):
        self.assertEqual(interfaces.data_errors(interfaces.load()), [])

    def test_counts(self):
        """51 contacts: 10 DSI, 21 low-speed, 7 power, 8 ground, 5 reserved (faceplate interface §1, pinout v1 §8.2)."""
        groups = [c["group"] for c in interfaces.load()["contacts"]]
        self.assertEqual(len(groups), 51)
        self.assertEqual(groups.count("Display"), 10)
        self.assertEqual(groups.count("Power"), 7)
        self.assertEqual(groups.count("Ground"), 8)
        self.assertEqual(groups.count("Reserved"), 5)
        self.assertEqual(51 - 10 - 7 - 8 - 5, 21)

    def test_host_nets(self):
        nets = interfaces.host_nets()
        self.assertEqual(nets[1], "GND")
        self.assertIsNone(nets[47])
        self.assertEqual(nets[42], nets[43])

    def test_documents_current(self):
        self.assertEqual(interfaces.run("check"), 0)


class NegativeControls(unittest.TestCase):
    def test_stale_block(self):
        with Tree() as t:
            t.edit(FILES[3], "| 17 | I2C_SCL | I2C |", "| 17 | I2C_CLK | I2C |")
            self.assertEqual(t.run(), 1)
            self.assertEqual(t.run("render"), 0)
            self.assertEqual(t.run(), 0)

    def test_flex_line(self):
        with Tree() as t:
            t.edit(FILES[5], "| 24 | TP_INT |", "| 24 | TP_RST# |")
            self.assertEqual(t.run(), 1)

    def test_flex_pairs(self):
        with Tree() as t:
            t.edit(FILES[5], "consecutive contacts: (2, 3)", "consecutive contacts: (1, 3)")
            self.assertEqual(t.run(), 1)

    def test_identity_core(self):
        with Tree() as t:
            t.edit(FILES[3], "Contacts 17, 18 (I2C)", "Contacts 17, 18, 19 (I2C)")
            self.assertEqual(t.run(), 1)

    def test_reserved_with_net(self):
        with Tree() as t:
            t.edit(FILES[2], "contact = 47\n", 'contact = 47\nnet = "FP_X"\n')
            self.assertEqual(t.run(), 1)

    def test_ground_off_gnd(self):
        with Tree() as t:
            t.edit(FILES[2], 'contact = 1\nnet = "GND"', 'contact = 1\nnet = "FP_X"')
            self.assertEqual(t.run(), 1)


if __name__ == "__main__":
    unittest.main()
