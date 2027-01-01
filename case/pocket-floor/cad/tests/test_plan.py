"""The pocket floor's split (python3 -m unittest discover -s case/pocket-floor/cad/tests)."""
import importlib.util
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.join(HERE, "..")
REPO = os.path.abspath(os.path.join(CAD, "..", "..", ".."))
sys.path.insert(0, CAD)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(path))
    spec.loader.exec_module(mod)
    return mod


class Floor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        core = _load("core_plan_t", os.path.join(REPO, "case", "core", "cad", "plan.py"))
        c, e, f = core.inputs()
        cls.p = core.plan(c, e, f)
        cls.data = _load("floor_plan_t", os.path.join(CAD, "plan.py")).load()

    def test_levels_by_hand(self):
        """Datum A 3.748 less the 1.5 mm back parts is 2.248; the liner's face 0.15 under it, 2.098 (under the layer's
        2.1); the sheet 2.048 to 1.748, 0.2 under the parts."""
        self.assertEqual(self.p["pocket_floor_levels"], {"liner_top": 2.098, "sheet_top": 2.048, "sheet_bot": 1.748,
                                                         "layer_bot": 1.7})

    def test_the_layer_front_bounds_a_thinner_board(self):
        """Datum A 3.754 (the 1.046 mm board): 2.254 less 0.15 is above the layer, so the liner stays at 2.1."""
        fp = _load("floor_plan_t", os.path.join(CAD, "plan.py"))
        lv = fp.levels(fp.load(), {"pocket-floor": [2.1, 1.7]}, 3.754)
        self.assertEqual((lv["liner_top"], lv["sheet_top"]), (2.1, 2.05))

    def test_the_core_has_no_pc_floor(self):
        ids = [f["id"] for f in self.p["features"]]
        self.assertNotIn("floor", ids)
        self.assertTrue(any(i.startswith("floor-ledge-") for i in ids))

    def test_contacts_get_the_metal_clearance(self):
        """The contacts' reliefs: their courtyard grown 0.3 mm in the core, 0.5 mm in the sheet."""
        core = {f["id"]: f for f in self.p["features"]}
        for f in self.p["pocket_floor"]:
            if f["id"].startswith("sheet-relief-J70"):
                b, c = f["box"], core[f["id"][len("sheet-"):]]["box"]
                self.assertAlmostEqual(c[0] - b[0], 0.2, places=6)

    def test_pillars_reach_their_walls(self):
        ribs = [f for f in self.p["features"] if f["id"].startswith("datum-pillar-") and f["id"].endswith("-rib")]
        self.assertEqual(len(ribs), 2)
        for r in ribs:        # to a side wall, or to an end wall where that is nearer
            self.assertTrue(30.05 in (abs(r["box"][0]), abs(r["box"][2])) or
                            46.3 in (abs(r["box"][1]), abs(r["box"][3])), r)

    def test_ledges_stand_in_front_of_the_sheet(self):
        """Case ADR 0008: the ledges bear on the liner's face, in front of the sheet, not behind it."""
        lv = self.p["pocket_floor_levels"]
        ledges = [f for f in self.p["features"] if f["id"].startswith("floor-ledge-")]
        self.assertTrue(ledges)
        for f in ledges:
            self.assertEqual(f["z"][0], lv["liner_top"], f)

    def test_no_web_narrower_than_the_minimum(self):
        sb = self.p["pocket_floor"][0]["box"]
        web = self.data["sheet"]["min_web_mm"]
        for f in self.p["pocket_floor"][1:]:
            if f["kind"] == "box":
                b = f["box"]
                for gap in (b[0] - sb[0], sb[2] - b[2], b[1] - sb[1], sb[3] - b[3]):
                    self.assertFalse(0 < gap < web, (f["id"], gap))


if __name__ == "__main__":
    unittest.main()
