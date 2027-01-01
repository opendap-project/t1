"""The faceplate interface data, its board map and the documents rendered from or checked against it.

Run from the t1 root: python3 -m unittest discover -s interfaces/tests
"""

import pathlib
import shutil
import sys
import tempfile
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
KICAD_PY = "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3"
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
         "interfaces/faceplate/power.toml", "interfaces/faceplate/priv-ind.toml")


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

    def test_anchors_are_the_board_holes(self):
        """The faceplate's anchors sit on the board's four mounting holes (CB-09), as the board export gives them;
        the datum holes (DH*, board ADR 0036) locate the board in the case and carry no anchor."""
        import json
        import tomllib
        iface = tomllib.loads((ROOT / "interfaces/faceplate/interface.toml").read_text())
        facts = json.loads((ROOT / "board/export/t1-main-board.facts.json").read_text())
        holes = sorted([round(v, 3) for v in h["at"]] for h in facts["holes"] if not h["ref"].startswith("DH"))
        self.assertEqual(sorted(iface["mechanical"]["anchors"]["at_mm"]), holes)

    def _anchor_errors(self, fastener):
        """Schema errors of the faceplate record with `fastener` added to its anchors (None: left out)."""
        import copy
        import json
        import tomllib
        import jsonschema
        schema = json.loads((ROOT / "interfaces/schemas/interface.schema.json").read_text())
        iface = copy.deepcopy(tomllib.loads((ROOT / "interfaces/faceplate/interface.toml").read_text()))
        if fastener is not None:
            iface["mechanical"]["anchors"]["fastener"] = fastener
        return [e.message for e in jsonschema.Draft202012Validator(schema).iter_errors(iface)]

    def test_anchor_fastener_is_optional_and_typed(self):
        self.assertEqual(self._anchor_errors(None), [])
        nut = {"joint": "captive-nut", "nut": "DIN 562 M2", "bore_mm": 2.2, "screw_length_mm": [8.0, 8.0],
               "torque_n_m": [0.04, 0.057], "status": "provisional", "source": "faceplate-touch ADR 0003"}
        self.assertEqual(self._anchor_errors(nut), [])

    def test_anchor_fastener_rejects_a_wrong_type_or_unit(self):
        self.assertTrue(self._anchor_errors({"joint": "glue", "status": "provisional", "source": "s"}))
        self.assertTrue(self._anchor_errors({"joint": "captive-nut", "bore_mm": "2.2", "status": "provisional",
                                             "source": "s"}))
        self.assertTrue(self._anchor_errors({"joint": "captive-nut", "torque_n_m": [0.04, -1.0],
                                             "status": "provisional", "source": "s"}))

    def test_anchor_fastener_ranges_in_order_and_a_nut_named(self):
        ok = {"fastener": {"joint": "captive-nut", "nut": "DIN 562 M2", "torque_n_m": [0.04, 0.057]}}
        self.assertEqual(interfaces.fastener_errors(ok), [])
        self.assertEqual(interfaces.fastener_errors({}), [])
        bad = {"fastener": {"joint": "captive-nut", "torque_n_m": [0.06, 0.04], "screw_length_mm": [8.0, 6.0]}}
        self.assertEqual(len(interfaces.fastener_errors(bad)), 3)

    def test_anchor_fastener_rejects_an_unknown_key(self):
        self.assertTrue(self._anchor_errors({"joint": "captive-nut", "bore": 2.2, "status": "provisional",
                                             "source": "s"}))
        self.assertTrue(self._anchor_errors({"joint": "captive-nut", "torque_nm": [0.04, 0.057],
                                             "status": "provisional", "source": "s"}))

    def test_counts(self):
        """51 contacts: 10 DSI, 21 low-speed, 7 power, 8 ground, 5 reserved (faceplate interface §1, pinout v2 §8.2)."""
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


# A two-row staggered FH35C land as the libs footprint draws it: odd contacts on one row, even on the other.
# by_row: the other numbering a footprint could carry, contacts 1-26 along one row and 27-51 along the other.
def _land(by_row=False):
    pads = []
    for c in range(1, 52):
        front = c <= 26 if by_row else c % 2 == 1
        x = (7.5 - 0.6 * (c - 1) if c <= 26 else 7.2 - 0.6 * (c - 27)) if by_row else 7.5 - 0.3 * (c - 1)
        pads.append('(pad "%d" smd rect (at %.3f %.3f) (size 0.3 0.8) (layers "F.Cu"))' % (c, x, 1.35 if front else -1.525))
    pads.append('(pad "" smd rect (at 8.2 1.075) (size 0.4 0.95) (layers "F.Cu"))')  # fitting nail: no contact
    return "(footprint \"x\"\n" + "\n".join(pads) + ")"


class Rows(unittest.TestCase):
    """Pinout v2 (t1 product ADR 0009): each DSI pair on one row of the FH35C, as the libs footprint numbers the rows."""

    def test_rows_read_from_the_libs_footprint(self):
        rows = interfaces.footprint_rows(interfaces.libs_footprint())
        self.assertEqual(sorted(rows), list(range(1, 52)))
        self.assertEqual(interfaces.row_errors(interfaces.load(), rows), [])

    def test_row_assignment_change_fails_loudly(self):
        """The libs numbering (odd contacts on the 26-land row) is UNVERIFIED: a footprint that changes it stops."""
        errors = interfaces.row_errors(interfaces.load(), interfaces.footprint_rows(_land(by_row=True)))
        self.assertTrue(any("row assignment" in e for e in errors), errors)

    def test_pairs_on_one_row_ground_beside(self):
        model = interfaces.load()
        self.assertEqual(interfaces.row_errors(model, interfaces.footprint_rows(_land())), [])
        pairs = interfaces.pairs(model)
        self.assertEqual(len(pairs), 5)
        for p, n in pairs.values():
            self.assertEqual((n - p) % 2, 0, (p, n))

    def test_v1_pairs_straddle(self):
        model = interfaces.load()
        for c in model["contacts"]:   # pinout v1: pairs on consecutive contacts
            c["line"] = {2: "DSI_D3+", 3: "DSI_D3−"}.get(c["contact"], c["line"] if not c["line"].startswith("DSI_D3")
                                                          else "GND")
            if c["line"] == "GND":
                c["group"] = "Ground"
        errors = interfaces.row_errors(model, interfaces.footprint_rows(_land()))
        self.assertTrue(any("DSI_D3" in e and "rows" in e for e in errors), errors)

    def test_power_between_a_pair_fails(self):
        model = interfaces.load()
        p, n = interfaces.pairs(model)["DSI_D0"]
        between = (p + n) // 2
        for c in model["contacts"]:
            if c["contact"] == between:
                c["line"], c["group"] = "FP_3V3", "Power"
        errors = interfaces.row_errors(model, interfaces.footprint_rows(_land()))
        self.assertTrue(any("between" in e for e in errors), errors)


class NegativeControls(unittest.TestCase):
    def test_stale_block(self):
        with Tree() as t:
            t.edit(FILES[3], "| 2 | I2C_SCL | I2C |", "| 2 | I2C_CLK | I2C |")
            self.assertEqual(t.run(), 1)
            self.assertEqual(t.run("render"), 0)
            self.assertEqual(t.run(), 0)

    def test_flex_line(self):
        with Tree() as t:
            t.edit(FILES[5], "| 25 | TP_INT |", "| 25 | TP_RST# |")
            self.assertEqual(t.run(), 1)

    def test_flex_pairs(self):
        with Tree() as t:
            t.edit(FILES[5], "same-row contacts: (3, 5)", "same-row contacts: (1, 3)")
            self.assertEqual(t.run(), 1)

    def test_identity_core(self):
        with Tree() as t:
            t.edit(FILES[3], "Contacts 2, 18 (I2C)", "Contacts 2, 18, 19 (I2C)")
            self.assertEqual(t.run(), 1)

    def test_reserved_with_net(self):
        with Tree() as t:
            t.edit(FILES[2], "contact = 47\n", 'contact = 47\nnet = "FP_X"\n')
            self.assertEqual(t.run(), 1)

    def test_ground_off_gnd(self):
        with Tree() as t:
            t.edit(FILES[2], 'contact = 1\nnet = "GND"', 'contact = 1\nnet = "FP_X"')
            self.assertEqual(t.run(), 1)



class KicadPython(unittest.TestCase):
    """The board's pcbnew scripts import interfaces through its geometry (KiCad 10's Python is 3.9, no tomllib)."""

    @unittest.skipUnless(pathlib.Path(KICAD_PY).is_file(), "KiCad is not installed")
    def test_display_rect_under_kicads_python(self):
        code = "import sys; sys.path.insert(0, sys.argv[1]); import interfaces; print(interfaces.display_rect())"
        r = subprocess.run([KICAD_PY, "-I", "-c", code, str(ROOT / "interfaces")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), str(interfaces.display_rect()))


if __name__ == "__main__":
    unittest.main()


class Display(unittest.TestCase):
    """The display footprint is one datum of the interface: the board's zones and the faceplate flex read it."""

    def test_rect_from_size_and_centre(self):
        x0, y0, x1, y1 = interfaces.display_rect()
        self.assertAlmostEqual(x1 - x0, 54.46)
        self.assertAlmostEqual(y1 - y0, 82.94)
        self.assertAlmostEqual((y0 + y1) / 2, 1.5)
        self.assertAlmostEqual((x0 + x1) / 2, 0.0)

    def test_marked_provisional(self):
        d = interfaces.load()["interface"]["mechanical"]["display"]
        self.assertEqual(d["status"], "provisional")
