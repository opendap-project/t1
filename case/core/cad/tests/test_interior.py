"""The core's interior from the studies (interior.toml), the side keys' caps, the membrane's pocket and the speaker
insert's boss, as the plan builds them."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import plan  # noqa: E402


class Interior(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core, cls.env, cls.facts = plan.inputs()
        cls.p = plan.plan(cls.core, cls.env, cls.facts)
        cls.f = {f["id"]: f for f in cls.p["features"]}
        cls.adds, cls.sheet_cuts = plan.interior_features(cls.core)

    def test_the_plan_builds_the_interior(self):
        self.assertTrue(self.adds)
        for f in self.adds:
            self.assertIn(f["id"], self.f)
        sheet = {f["id"] for f in self.p["pocket_floor"]}
        for f in self.sheet_cuts:
            self.assertIn(f["id"], sheet)

    def test_the_studies_read_the_plan_without_it(self):
        p = plan.plan(self.core, self.env, self.facts, interior=False)
        ids = {f["id"] for f in p["features"]}
        for f in self.adds:
            self.assertNotIn(f["id"], ids)

    def test_no_relief_or_opening_for_the_leaving_switches(self):
        for ref in self.core["side_keys"]["leaving"]:
            self.assertFalse([i for i in self.f if i.startswith(("relief-" + ref, "opening-" + ref))], ref)

    def test_each_lock_has_its_boss_and_slot(self):
        for side in ("left", "right"):
            bosses = [i for i in self.f if i.startswith("strip-lock-boss-" + side)]
            slots = [i for i in self.f if i.startswith("strip-lock-slot-" + side)]
            self.assertEqual(len(bosses), len(slots))
            self.assertEqual(len(bosses), 2)          # one past each end switch: the pair holds it from turning
        self.assertFalse([i for i in self.f if i.startswith("strip-pin-")])


class Caps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core, env, facts = plan.inputs()
        cls.p = plan.plan(cls.core, env, facts)
        cls.f = {f["id"]: f for f in cls.p["features"]}
        cls.sk = cls.core["side_keys"]

    def test_the_skin_is_left_outside_the_counterbore(self):
        """Wall 1.2: the counterbore 0.6 deep from the inner face leaves the 0.6 skin (ADR 0009 item 3)."""
        half_w = self.p["body"][0] / 2
        for c in self.sk["caps"]:
            b = self.f["cap-%s-counterbore" % c["name"]]["box"]
            self.assertAlmostEqual(half_w - max(abs(b[0]), abs(b[2])), self.sk["cap_skin_mm"], places=4)

    def test_each_stop_sets_the_free_travel(self):
        """Action: 31.25 - 0.6 - 0.4 - 0.6 = 29.65; the others 29.90."""
        faces = {"action": 29.65, "volume": 29.9, "main": 29.9}
        for c in self.sk["caps"]:
            for end in ("low", "high"):
                b = self.f["cap-%s-stop-%s" % (c["name"], end)]["box"]
                self.assertAlmostEqual(min(abs(b[0]), abs(b[2])), faces[c["name"]], places=4)

    def test_the_stops_clear_the_strips(self):
        """The lugs stand 0.22 over the strip's flex (z 2.198), above the wall band's 0.2."""
        self.assertGreaterEqual(self.sk["stop_z_mm"][0] - 2.198, 0.2)

    def test_the_caps_sit_on_the_switches(self):
        self.assertEqual({c["y_mm"] for c in self.sk["caps"] if c["name"] != "volume"}, {33.87, 29.5})
        v = next(c for c in self.sk["caps"] if c["name"] == "volume")
        lo, hi = v["y_mm"] - v["length_mm"] / 2, v["y_mm"] + v["length_mm"] / 2
        self.assertTrue(lo < 21.65 < v["y_mm"] < 27.75 < hi)


class Speaker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        core, env, cls.facts = plan.inputs()
        cls.p = plan.plan(core, env, cls.facts)
        cls.f = {f["id"]: f for f in cls.p["features"]}

    def test_the_membrane_pocket_leaves_the_skin(self):
        """1.2 wall less the 0.34 pocket: 0.86."""
        b = self.f["membrane-pocket"]["box"]
        self.assertAlmostEqual(b[1] + self.p["body"][1] / 2, 0.86, places=4)

    def test_the_insert_boss_stops_under_the_back_parts(self):
        """C901's bottom at z 2.298 over the boss: its top 0.2 under it, at 2.098 (the speaker-screw study)."""
        b = self.f["speaker-insert-boss"]
        self.assertAlmostEqual(b["z"][1], 2.098, places=4)
        self.assertAlmostEqual(b["r"], 3.125, places=4)
        self.assertLess(self.f["speaker-insert-hole"]["z"][1], b["z"][1])


if __name__ == "__main__":
    unittest.main()
