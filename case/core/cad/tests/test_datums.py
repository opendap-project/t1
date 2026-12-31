"""The board datum: each option's worst-case fit, its effect at the speaker pads, the pins' sites."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import datums  # noqa: E402
import plan  # noqa: E402


class Fit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core, env, cls.facts = plan.inputs()
        cls.plan = plan.plan(cls.core, env, cls.facts)
        cls.d = cls.core["board_datum"]

    def test_screw_fit_by_hand(self):
        """As built: (2.25 - 1.886)/2 + (2.15 - 1.886)/2 + 0.075 + 0.05 = 0.439 at each screw."""
        o = datums.option(self.d, "screws-case-bore")
        f = datums.fit(self.d, o)
        self.assertAlmostEqual(f["locator_mm"], 0.439, places=3)
        self.assertAlmostEqual(f["assembly_mm"], 2.10 - 0.05 - 1.981, places=3)

    def test_pin_fit_by_hand(self):
        """(1.15 - 0.994)/2 + 0.075 + 0.05 = 0.203; assembles with 1.05 - 1.0 = 0.05."""
        f = datums.fit(self.d, datums.option(self.d, "pins"))
        self.assertAlmostEqual(f["locator_mm"], 0.203, places=3)
        self.assertAlmostEqual(f["assembly_mm"], 0.05, places=3)

    def test_at_pads_grows_with_offset(self):
        a = datums.at_pads(0.2, 0.2, (-20, -27), (20, -27), (0, -27))
        b = datums.at_pads(0.2, 0.2, (-20, -27), (20, -27), (0, -37))
        self.assertAlmostEqual(a, 0.2)
        self.assertGreater(b, a)

    def test_chosen_passes_and_as_built_fails(self):
        rows = {r["key"]: r for r in datums.matrix(self.core, self.plan, self.facts)}
        self.assertFalse(rows["screws-case-bore"]["pass"])
        self.assertTrue(rows[self.d["chosen"]]["pass"])

    def test_pin_sites_clear(self):
        sites = datums.pin_sites(self.core, self.plan, self.facts)
        self.assertIsNotNone(sites)
        (a, b) = sites
        self.assertLess(a[0], 0)
        self.assertGreater(b[0], 0)
        for s in sites:
            self.assertTrue(datums.site_ok(self.core, self.plan, self.facts, s))

    def test_recorded_sites_are_the_search(self):
        got = datums.pin_sites(self.core, self.plan, self.facts)
        self.assertEqual([list(s) for s in got], self.d["pin_sites_mm"])

    def test_pillars_in_the_plan(self):
        ids = {f["id"] for f in self.plan["features"]}
        self.assertTrue({"datum-pillar-1", "datum-pillar-2", "datum-pillar-1-hole", "datum-pillar-2-hole"} <= ids)


if __name__ == "__main__":
    unittest.main()
