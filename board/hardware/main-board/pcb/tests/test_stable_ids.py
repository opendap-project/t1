# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""stable_ids.py: every item kicad_write.py creates takes a UUID from what it is, never from how many items
were created before it, so a change to one item leaves the rest of the saved board byte for byte."""

import difflib
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, PCB)
sys.path.insert(0, os.path.abspath(os.path.join(PCB, "..", "..")))

import stable_ids  # noqa: E402


class Keys(unittest.TestCase):
    def test_footprint_from_its_reference(self):
        self.assertEqual(stable_ids.footprint_uuid("C6301"), stable_ids.footprint_uuid("C6301"))
        self.assertNotEqual(stable_ids.footprint_uuid("C6301"), stable_ids.footprint_uuid("C6302"))

    def test_children_follow_the_footprint(self):
        a = stable_ids.child_uuid("C6301", "pad", "1", 0)
        self.assertEqual(a, stable_ids.child_uuid("C6301", "pad", "1", 0))
        self.assertNotEqual(a, stable_ids.child_uuid("C6302", "pad", "1", 0))
        self.assertNotEqual(a, stable_ids.child_uuid("C6301", "pad", "2", 0))
        self.assertNotEqual(a, stable_ids.child_uuid("C6301", "field", "1", 0))

    def test_board_items_from_their_content(self):
        sig = ("zone", "PCB-Z-10", ("B.Cu",), ((0, 0), (1, 0), (1, 1)))
        self.assertEqual(stable_ids.board_uuid(sig, 0), stable_ids.board_uuid(sig, 0))
        self.assertNotEqual(stable_ids.board_uuid(sig, 0), stable_ids.board_uuid(sig, 1))


def kicad_python():
    try:
        import kicadcli
        py = os.environ.get("KICAD_PY", kicadcli.app() + "/Contents/Frameworks/Python.framework/Versions/Current/bin/python3")
    except Exception:  # noqa: BLE001 - no KiCad on this host
        return None
    return py if os.path.exists(py) else None


SPEC = {
    "copper_layers": 2,
    "stackup": {"thickness": 1.6, "finish": "ENIG", "layers": [
        {"name": "F.Cu", "type": "copper", "thickness": 0.035},
        {"name": "dielectric 1", "type": "core", "thickness": 1.5, "material": "FR4", "epsilon_r": 4.5},
        {"name": "B.Cu", "type": "copper", "thickness": 0.035}]},
    "title_block": {"title": "stable ids"},
    "outline": [0, 0, 40, 30], "corner_radius": 1.0,
    "drawings": [{"rect": [2, 2, 10, 10], "layer": "Dwgs.User"}],
    "texts": [],
    "rule_areas": [{"name": "A", "layers": ["F.Cu"], "rect": [12, 2, 20, 10], "no_tracks": True}],
    "footprints": [
        {"ref": "U1", "fpid": "T:U1", "value": "x", "x": 5, "y": 20, "rot": 0, "side": "F",
         "placeholder": {"courtyard": [-1, -1, 1, 1]}},
        {"ref": "U2", "fpid": "T:U2", "value": "x", "x": 15, "y": 20, "rot": 90, "side": "B",
         "placeholder": {"courtyard": [-2, -1, 2, 1]}}],
    "holes": [{"ref": "H1", "x": 35, "y": 5, "d": 2.2}, {"ref": "H2", "x": 35, "y": 25, "d": 2.2}],
}


@unittest.skipUnless(kicad_python(), "KiCad's Python not found")
class AddedZone(unittest.TestCase):
    def write(self, spec, out):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump(spec, fh)
        try:
            env = dict(os.environ, ODAP_LIBS_DIR=os.environ.get("ODAP_LIBS_DIR", "/nonexistent"))
            subprocess.run([kicad_python(), os.path.join(PCB, "kicad_write.py"), fh.name, out], check=True,
                           capture_output=True, text=True, env=env)
        finally:
            os.unlink(fh.name)
        with open(out, encoding="utf-8") as f:
            return f.read().splitlines()

    def test_a_new_zone_changes_only_its_own_lines(self):
        with tempfile.TemporaryDirectory() as d:
            before = self.write(SPEC, os.path.join(d, "a.kicad_pcb"))
            more = json.loads(json.dumps(SPEC))
            more["rule_areas"].insert(0, {"name": "NEW", "layers": ["B.Cu"], "rect": [22, 2, 30, 10], "no_vias": True})
            after = self.write(more, os.path.join(d, "b.kicad_pcb"))
        removed = [ln for ln in difflib.ndiff(before, after) if ln.startswith("- ")]
        added = "\n".join(ln[2:] for ln in difflib.ndiff(before, after) if ln.startswith("+ "))
        self.assertEqual(removed, [])
        self.assertIn('(name "NEW")', added)
        self.assertNotIn("\t(footprint ", added)
        self.assertNotIn("(pad ", added)
        self.assertEqual(added.count("\t(zone\n"), 1)

    def test_the_same_spec_writes_the_same_board(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.write(SPEC, os.path.join(d, "a.kicad_pcb")),
                             self.write(SPEC, os.path.join(d, "b.kicad_pcb")))


if __name__ == "__main__":
    unittest.main()
