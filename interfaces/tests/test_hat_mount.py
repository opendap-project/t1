"""The T1 HAT mount data (interfaces/hat-mount/, RFC 0025), its board map and the blocks rendered from it.

Run from the t1 root: python3 -m unittest discover -s interfaces/tests (jsonschema for the schema checks).
"""

import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "interfaces"))
import hat_mount  # noqa: E402
import interfaces  # noqa: E402

DATA = ("interfaces/hat-mount/interface.toml", "interfaces/hat-mount/contacts.toml",
        "interfaces/hat-mount/power.toml", "board/hardware/pinout/hat-mount-host.toml")
OTHER = ("interfaces/faceplate/interface.toml", "interfaces/faceplate/contacts.toml",
         "board/hardware/pinout/faceplate-host.toml", "product/docs/specs/faceplate-interface.md",
         "board/docs/specs/pinout.md", "faceplates/touch/docs/specs/faceplate-flex.md",
         "board/docs/specs/hat-flat-cable.md", "interfaces/faceplate/power.toml")
SCHEMAS = tuple(f"interfaces/schemas/{n}.schema.json"
                for n in ("interface", "interface-contacts", "hat-mount-host", "hat-port-power", "faceplate-power"))
MANIFEST = hat_mount.libs_manifest()


class Tree:
    """A copy of the files the tool reads, to break one at a time."""

    def __enter__(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        for f in DATA + OTHER + SCHEMAS:
            (self.dir / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / f, self.dir / f)
        return self

    def edit(self, f, old, new):
        p = self.dir / f
        text = p.read_text(encoding="utf-8")
        assert old in text, old
        p.write_text(text.replace(old, new, 1), encoding="utf-8")

    def run(self, mode="check", manifest=MANIFEST):
        return interfaces.run(mode, self.dir, manifest)

    def __exit__(self, *exc):
        shutil.rmtree(self.dir)


class HatMountData(unittest.TestCase):
    def setUp(self):
        self.model = hat_mount.load(ROOT)

    def test_data_is_clean(self):
        self.assertEqual(hat_mount.data_errors(self.model), [])
        self.assertEqual(hat_mount.schema_errors(ROOT), [])
        self.assertEqual(hat_mount.part_errors(self.model, MANIFEST), [])

    def test_counts(self):
        """50 contacts: 4 metal fittings, 15 VBUS facing 15 GND, 5 pair grounds, 3 pairs, CC, 4 spare (42 used)."""
        groups = [c["group"] for c in self.model["contacts"]]
        self.assertEqual(len(groups), 50)
        self.assertEqual(hat_mount.power_counts(self.model), (15, 15))
        self.assertEqual(groups.count("Ground"), 20)
        self.assertEqual(groups.count("Pair"), 6)
        self.assertEqual(groups.count("Spare"), 4)
        self.assertEqual(groups.count("Fitting"), 4)
        self.assertEqual(50 - 4 - 4, 42)

    def test_margins(self):
        """0.20 A per contact (67 %) at 3.0 A, 0.30 A (100 %) at 4.5 A, 44 % and 66 % at the T1's trips."""
        got = [(round(per, 3), round(share * 100)) for _, _, per, share, _ in hat_mount.margins(self.model)]
        self.assertEqual(got, [(0.2, 67), (0.3, 100), (0.132, 44), (0.197, 66)])

    def test_nets(self):
        """The generator's map: the same nets the receptacle carried before the data moved (RFC 0025)."""
        nets = hat_mount.nets(ROOT)
        self.assertEqual([k for k, v in nets.items() if v is None], [1, 2, 36, 38, 40, 47, 49, 50])
        self.assertEqual({nets[n] for n in range(3, 32, 2)}, {"HAT_5V"})
        self.assertEqual({nets[n] for n in [*range(4, 33, 2), 33, 39, 42, 45, 48]}, {"GND"})
        self.assertEqual([nets[n] for n in (34, 35, 37, 41, 43, 44, 46)],
                         ["HAT_CC", "HAT_SSTX_C_P", "HAT_SSTX_C_N", "HAT_USB3_SSRX_P", "HAT_USB3_SSRX_N",
                          "HAT_DP_C", "HAT_DM_C"])

    def test_documents_current(self):
        self.assertEqual(interfaces.run("check"), 0)


class NegativeControls(unittest.TestCase):
    def test_stale_contact_table(self):
        with Tree() as t:
            t.edit(OTHER[6], "| 33 | GND | G |", "| 33 | VBUS | P, L3 |")
            self.assertEqual(t.run(), 1)
            self.assertEqual(t.run("render"), 0)
            self.assertEqual(t.run(), 0)

    def test_missing_contact(self):
        with Tree() as t:
            t.edit(DATA[1], '[[contact]]\ncontact = 47\nline = "spare"\ngroup = "Spare"\n', "")
            self.assertEqual(t.run(), 1)

    def test_power_counts_disagree(self):
        with Tree() as t:
            t.edit(DATA[1], 'contact = 4\nline = "GND"\ngroup = "Ground"\n',
                   'contact = 4\nline = "GND"\ngroup = "Ground"\nrole = "pair ground"\n')
            self.assertEqual(t.run(), 1)

    def test_margin_over_the_rule(self):
        with Tree() as t:
            t.edit(DATA[2], "max_a = 2.95", "max_a = 3.3")
            self.assertEqual(t.run(), 1)

    def test_line_without_net(self):
        with Tree() as t:
            t.edit(DATA[3], 'CC = "HAT_CC"\n', "")
            self.assertEqual(t.run(), 1)

    def test_unknown_datasheet(self):
        with Tree() as t:
            t.edit(DATA[2], '"onsemi/fusb302bmpx/datasheet"', '"onsemi/fusb302b01mpx/datasheet"')
            self.assertEqual(t.run(), 1)

    def test_datasheet_under_another_maker(self):
        with Tree() as t:
            t.edit(DATA[2], 'part = "onsemi/FUSB302B01MPX"', 'part = "texas-instruments/FUSB302B01MPX"')
            self.assertEqual(t.run(), 1)

    def test_schema(self):
        with Tree() as t:
            t.edit(DATA[2], 'voltage = "5 V"', 'voltage = ""')
            self.assertEqual(t.run(), 1)


if __name__ == "__main__":
    unittest.main()
