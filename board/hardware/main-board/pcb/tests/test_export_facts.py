"""The board facts of the export (export_facts.py): KiCad's frame to the device frame, the edges a part reaches, the
mounting holes, the document's shape and its determinism."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import export_facts as ef  # noqa: E402

RAW = {
    "board": "t1-main-board",
    "thickness": 1.046,
    "outer": {"front": 0.055, "back": 0.055},
    "outline": [70.45, 54.2, 129.55, 145.8],
    "corner_radius": 3.3,
    "footprints": [
        {"ref": "J4001", "value": "GT-3321667P-01", "mpn": "GT-3321667P-01",
         "fpid": "g-switch:G_Switch_GT-3321667P-01_Jack_4.4mm_5Pole_Horizontal", "side": "back",
         "at": [85.2, 138.65], "rot": 90.0, "courtyard": [79.0, 132.0, 91.4, 146.6],
         "height": 5.4, "height_source": "3D model", "holes": []},
        {"ref": "H1", "value": "MountingHole_2.2mm", "mpn": "", "fpid": "MountingHole:MountingHole_2.2mm_M2",
         "side": "front", "at": [73.95, 57.7], "rot": 0.0, "courtyard": [72.6, 56.35, 75.3, 59.05],
         "height": 0.0, "height_source": "no part", "holes": [{"at": [73.95, 57.7], "drill": 2.2, "plated": False}]},
        {"ref": "C1", "value": "100n", "mpn": "X", "fpid": "Capacitor_SMD:C_0201_0603Metric", "side": "front",
         "at": [100.0, 100.0], "rot": 0.0, "courtyard": [99.5, 99.7, 100.5, 100.3],
         "height": 0.33, "height_source": "3D model", "holes": []},
    ],
}


class Frame(unittest.TestCase):
    def test_point(self):
        self.assertEqual(ef.to_device((100.0, 100.0)), (0.0, 0.0))
        self.assertEqual(ef.to_device((129.55, 54.2)), (29.55, 45.8))

    def test_box(self):
        # KiCad y down: the box's top (small y) is the device's larger y
        self.assertEqual(ef.box_to_device([70.45, 54.2, 129.55, 145.8]), [-29.55, -45.8, 29.55, 45.8])

    def test_z(self):
        # z = 0 on the front face (F.Cu), +z towards the display; a back part hangs below the board
        self.assertEqual(ef.z_range("front", 1.0, 1.2), [0.0, 1.0])
        self.assertEqual(ef.z_range("back", 1.5, 1.2), [-2.7, -1.2])


class Edges(unittest.TestCase):
    OUT = [-29.55, -45.8, 29.55, 45.8]

    def test_reaches(self):
        self.assertEqual(ef.edges([-29.0, -10, -20, 10], self.OUT), {"left": 0.55})
        self.assertEqual(ef.edges([-5, 44.9, 5, 46.6], self.OUT), {"top": -0.8})
        self.assertEqual(ef.edges([-29.4, -45.7, -20, -40], self.OUT), {"left": 0.15, "bottom": 0.1})

    def test_inside(self):
        self.assertEqual(ef.edges([-5, -5, 5, 5], self.OUT), {})


class Document(unittest.TestCase):
    def setUp(self):
        self.doc = ef.document(RAW, "abc123")

    def test_head(self):
        d = self.doc
        self.assertEqual(d["schema"], ef.SCHEMA)
        self.assertEqual(d["source"], {"file": "t1-main-board.kicad_pcb", "sha256": "abc123"})
        self.assertEqual(d["board"]["outline"], [-29.55, -45.8, 29.55, 45.8])
        self.assertEqual(d["board"]["size"], [59.1, 91.6])
        self.assertEqual(d["board"]["corner_radius_mm"], 3.3)
        self.assertEqual(d["board"]["z"], [-1.046, 0.0])

    def test_parts_sorted_and_framed(self):
        refs = [p["ref"] for p in self.doc["parts"]]
        self.assertEqual(refs, ["C1", "H1", "J4001"])
        j = self.doc["parts"][2]
        self.assertEqual(j["at"], [-14.8, -38.65])
        self.assertEqual(j["box"], [-21.0, -46.6, -8.6, -32.0])
        self.assertEqual(j["z"], [-6.446, -1.046])
        self.assertEqual(j["edges"], {"bottom": -0.8})

    def test_holes(self):
        self.assertEqual(self.doc["holes"], [{"ref": "H1", "at": [-26.05, 42.3], "drill": 2.2, "plated": False}])

    def test_edge_parts(self):
        self.assertEqual([p["ref"] for p in self.doc["edge_parts"]], ["J4001"])

    def test_deterministic(self):
        self.assertEqual(ef.dumps(self.doc), ef.dumps(ef.document(RAW, "abc123")))
        self.assertTrue(ef.dumps(self.doc).endswith("\n"))


class Thickness(unittest.TestCase):
    def test_range_carries_the_fab_tolerance(self):
        b = ef.document(RAW, "abc")["board"]
        self.assertEqual(b["thickness"], 1.046)
        self.assertEqual(b["thickness_range"], [0.946, 1.146])     # PCB-S-01, the fab's +-0.10 mm


class StepFrame(unittest.TestCase):
    def test_seats_match_kicad_cli(self):
        # kicad-cli 10.0.7 on the T1 board: body z 0..0.936, front models from 1.021, back models up to -0.085
        st = ef.document(RAW, "abc")["step"]
        self.assertEqual(st["body_z"], [0.0, 0.936])
        self.assertEqual(st["seat_z"], {"front": 1.021, "back": -0.085})
        self.assertEqual(st["back_face_z"], -0.055)


class Step(unittest.TestCase):
    def test_stamp(self):
        a = "HEADER;\nFILE_NAME('t1-main-board.step','2026-12-31T07:17:34',('Pcbnew'),('Kicad'),'','',' ');\n"
        b = a.replace("2026-12-31T07:17:34", "2027-01-02T10:00:00")
        self.assertEqual(ef.stable_step(a), ef.stable_step(b))
        self.assertIn("'t1-main-board.step','%s'" % ef.STAMP, ef.stable_step(a))


class ComponentYaml(unittest.TestCase):
    def test_files_and_interfaces(self):
        import export
        y = export.component_yaml("v9.9.9", True)
        self.assertIn("name: board\nversion: v9.9.9\n", y)
        self.assertIn("  - name: faceplate\n", y)
        self.assertIn("  - name: hat-mount\n", y)
        self.assertIn("  - path: t1-main-board.step\n    domain: electronics\n", y)
        self.assertNotIn(".step", export.component_yaml("v9.9.9", False))


if __name__ == "__main__":
    unittest.main()
