"""The back cover's planner and checks (python3 -m unittest discover -s case/back-cover/cad/tests)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import check  # noqa: E402
import plan  # noqa: E402


class Cover(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cover, cls.core, cls.env = plan.inputs()
        cls.p = plan.plan(cls.cover, cls.core, cls.env)

    def test_every_check_passes(self):
        self.assertEqual([r for r in check.all_rows(self.cover, self.p) if r[3] != "pass"], [])

    def test_plate_is_the_back_cover_layer(self):
        plate = self.p["features"][0]
        self.assertEqual(plate["z"], [-12.1, -10.6])

    def test_strain_by_hand(self):
        """1.5 t y / L^2 with t 0.8, y 0.35, L 5.0 - 0.45."""
        m = plan.hook_mechanics(self.cover)
        self.assertAlmostEqual(m["strain"], 1.5 * 0.8 * 0.35 / 4.55 ** 2, places=9)

    def test_a_short_hook_overstrains(self):
        """A check that can fail: a 4.0 mm hook passes the permissible strain."""
        c = dict(self.cover, hook=dict(self.cover["hook"], length_mm=4.0))
        rows = check.mechanics(c)
        self.assertEqual(rows[0][3], "fail")

    def test_each_hook_has_a_recess_and_a_seat(self):
        n = len(self.cover["hook"]["sites"])
        ids = [f["id"] for f in self.p["core_features"]]
        self.assertEqual(sum(i.startswith("cover-recess-") for i in ids), n)
        self.assertEqual(sum(i.startswith("cover-seat-") for i in ids), n)

    def test_hook_nose_enters_its_recess(self):
        h = self.cover["hook"]
        for i in range(1, len(h["sites"]) + 1):
            nose = next(f for f in self.p["features"] if f["id"] == "hook-%d-nose" % i)
            rec = next(f for f in self.p["core_features"] if f["id"] == "cover-recess-%d" % i)
            a, b = nose["box"], rec["box"]
            # the nose reaches into the wall by its undercut and stays inside the recess
            self.assertTrue(b[0] <= a[0] + 1e-9 or b[2] >= a[2] - 1e-9, i)
            wall = next(f["wall"] for f in self.p["features"] if f["id"] == "hook-%d" % i)
            fr = self.p["frame"]
            face = {"left": -fr["hx"], "right": fr["hx"], "bottom": -fr["hy"], "top": fr["hy"]}[wall]
            k = 0 if wall in ("left", "right") else 1
            reach = max(abs(a[k] - face), abs(a[k + 2] - face)) if (a[k] - face) * (a[k + 2] - face) < 0 else 0
            self.assertAlmostEqual(reach, h["nose_depth_mm"], places=6)
            self.assertLessEqual(reach, h["nose_depth_mm"] + self.cover["core"]["recess_clearance_mm"])
            self.assertAlmostEqual(rec["z"][0], nose["z"][0], places=6)


if __name__ == "__main__":
    unittest.main()
