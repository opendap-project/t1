"""The touch faceplate frame's plan, checks and drawing checks (no FreeCAD)."""
import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import build  # noqa: E402
import drawing  # noqa: E402
import plan  # noqa: E402


class Frame(unittest.TestCase):
    def setUp(self):
        self.i = plan.inputs()
        self.p = plan.plan(self.i)

    def test_every_check_passes_and_the_record_is_current(self):
        self.assertFalse([c for c in build.checks(self.i, self.p) if c[3] is False])
        self.assertEqual(build.main(["--check"]), 0)

    def test_the_lands_reach_the_fit_line_of_the_pads(self):
        al = self.i["alignment"]
        lands = [f for f in self.p["features"] if f["id"].startswith("land-") and f["id"][5:].isdigit()]
        self.assertEqual(len(lands), len(al["pads"]))
        xs = [b for f in lands for b in (f["box"][0], f["box"][2])]
        self.assertAlmostEqual(max(xs) - min(xs), 60.1 - 2 * 0.2 - 0.05, places=6)

    def test_the_pocket_takes_the_largest_module_from_its_datum_walls(self):
        (w, h), _ = self.i["display"]
        b = self.p["facts"]["pocket"]
        tol = self.i["t"]["display"]["outline_tol_mm"]
        self.assertGreater(b[2] - b[0], w + tol)
        self.assertGreater(b[3] - b[1], h + tol)

    def test_the_microphones_bore_runs_from_the_foot_pocket_to_the_ledge_under_the_lens_port(self):
        bore = next(f for f in self.p["features"] if f["id"] == "mic-bore")
        foot = next(q for q in self.i["t"]["flex"]["pockets"] if q["name"] == "foot")
        self.assertEqual(bore["at"], self.p["facts"]["port"]["at"])
        self.assertLess(bore["z"][0], foot["top_z"])
        self.assertGreater(bore["z"][1], self.p["facts"]["ledge_z"])
        x, y = bore["at"]
        b = foot["box"]
        self.assertTrue(b[0] < x - bore["r"] and x + bore["r"] < b[2] and b[1] < y - bore["r"] and y + bore["r"] < b[3])

    def test_the_lens_port_meets_the_glass_rules_and_fails_at_the_band_edge(self):
        port = self.p["facts"]["port"]
        self.assertEqual(port["at"][0], 0.0)                  # FPT-024: centred below the display
        self.assertTrue(all(ok for _, _, _, ok in port["rows"]))
        moved = dict(self.i["t"]["lens"]["port"], at_mm=[0.0, -43.2])
        rows = plan.lens_port(moved, self.p["facts"]["lens"], self.i["lens_t"], self.p["facts"]["pocket"])["rows"]
        self.assertFalse(rows[1][3])                          # the flex's first place breaks the edge rule

    def test_the_fingers_press_the_smallest_module_and_take_the_largest(self):
        rows = {c[0]: c for c in build.checks(self.i, self.p)}
        self.assertTrue(rows["fingers: deflection at the largest module, under the slot"][3])
        d = self.i["t"]["display"]
        pk = self.p["facts"]["pocket"]
        f1 = next(f for f in self.p["features"] if f["id"] == "finger-1")
        smallest = self.i["display"][0][0] - d["outline_tol_mm"]
        self.assertAlmostEqual(pk[0] + smallest - f1["box"][0], d["fingers"]["press_min_mm"], places=6)
        self.assertAlmostEqual(pk[0], self.i["display"][1][0] - self.i["display"][0][0] / 2, places=6)

    def test_below_the_seat_only_the_rings(self):
        seat = self.p["facts"]["seat_z"]
        low = [f["id"] for f in self.p["features"] if f["op"] == "add" and f["z"][0] < seat]
        self.assertTrue(low and all(n.startswith("ring-") for n in low))
        cut = next(f for f in self.p["features"] if f["id"] == "display-pocket")
        full = self.i["t"]["anchors"].get("ring_full")
        self.assertEqual(cut["z"][0] >= seat, bool(full))     # a full ring stays under the display's corner

    def test_the_rings_bottom_is_the_anchor_stacks(self):
        self.assertAlmostEqual(self.p["facts"]["ring_z0"], plan.R(self.i["t"]["anchors"]["ring_bottom_from"]), 6)

    def test_the_rings_never_pass_the_frame_edge(self):
        e = self.p["facts"]["edge"]
        for f in self.p["features"]:
            if f["id"].startswith("ring-"):
                (x, y), r = f["at"], f["r"]
                self.assertLessEqual(abs(x) + r, e[0] + 1e-9)
                self.assertLessEqual(abs(y) + r, e[1] + 1e-9)

    def test_the_land_tolerances_hold_and_a_wider_slot_breaks_them(self):
        spec = drawing.sh.load_toml(drawing.SPEC)
        self.assertEqual(drawing.land_check(spec, self.i)[0], [])
        wide = copy.deepcopy(spec)
        row = next(c for c in wide["critical"] if c["name"] == "Land beams and slots")
        for t in row["tol"]:
            t["plus"] = t["minus"] = 0.06
        self.assertEqual(len(drawing.land_check(wide, self.i)[0]), 2)

    def test_the_drawing_is_current(self):
        self.assertEqual(drawing.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
