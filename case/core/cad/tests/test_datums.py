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

    def test_every_datum_pin_tip_stays_under_the_board_front(self):
        rows = datums.pin_tips(self.core, self.plan, self.facts)
        self.assertEqual([r[0] for r in rows], ["DH1", "DH2"])
        for ref, lo, hi, front, depth, ok in rows:
            self.assertLessEqual(hi, front, ref)
            self.assertGreaterEqual(depth, 0.5 - 1e-9, ref)
            self.assertTrue(ok, ref)

    def test_a_longer_pin_fails_the_tip_check(self):
        core = {"board_datum": dict(self.d, pin_tips=dict(self.d["pin_tips"], pins=[
            dict(self.d["pin_tips"]["pins"][1], length_mm=2.8)]))}
        self.assertFalse(datums.pin_tips(core, self.plan, self.facts)[0][-1])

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

    def test_recorded_sites_clear(self):
        """DH1 (the board placement's) passes the rules the search applies. DH2 is the board-datum study's diagonal
        site, off the pocket floor with its pillar carried by a rib to the nearest wall: the pillar is the one the
        pin tips' check draws."""
        self.assertTrue(datums.site_ok(self.core, self.plan, self.facts, self.d["pin_sites_mm"][0]))
        dh2 = next(q for q in self.d["pin_tips"]["pins"] if q["ref"] == "DH2")
        self.assertEqual(self.d["pin_sites_mm"][1], dh2["at_mm"])
        self.assertEqual(self.d["pin_press_d_mm"][1], dh2["d_mm"])

    def test_pin_load_by_hand(self):
        """3 N on 52.85 mm (H3 at x -26.05 to H4 at 26.8), 59.1 x 1.052 mm FR-4 at 20 GPa:
        3 * 52.85^3 / (48 * 20000 * 5.734) = 0.0805 mm."""
        simple, clamped, _ = datums.pin_load(self.core, self.facts)
        self.assertAlmostEqual(simple, 0.0805, places=3)
        self.assertAlmostEqual(clamped * 4, simple, places=3)

    def test_pillars_in_the_plan(self):
        ids = {f["id"] for f in self.plan["features"]}
        self.assertTrue({"datum-pillar-1", "datum-pillar-2", "datum-pillar-1-hole", "datum-pillar-2-hole"} <= ids)

    def test_area_arrays_in_span_below_the_peak(self):
        _, _, peak = datums.pin_load(self.core, self.facts)
        for ref, _, dist, ue in datums.area_arrays(self.core, self.facts):
            self.assertLessEqual(ue, peak + 0.1, ref)

    def test_dowel_stays_inside_the_board(self):
        """The dowel's top, at its longest, stays under the board's front face at the thinnest board, and at its
        shortest engages the board 0.5 mm or more."""
        dw = self.d["dowel"]
        back = self.plan["board"]["back"]
        t_min = self.facts["board"]["thickness_range"][0]
        top = back - dw["press_mm"] + dw["length_mm"]
        self.assertLess(top + dw["length_tol_mm"], back + t_min)
        self.assertGreaterEqual(top - dw["length_tol_mm"] - back, 0.5 - 1e-9)
        self.assertLess(dw["press_mm"], back - self.plan["planes"]["pocket-floor"][1])   # blind: the floor stays shut


if __name__ == "__main__":
    unittest.main()
