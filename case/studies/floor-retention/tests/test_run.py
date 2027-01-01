"""run.py: the ledges in front of the pocket floor's sheet, from the core's plan and the board export."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import run  # noqa: E402


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = run.load()
        cls.p, cls.facts = run.core_plan()
        cls.r = run.evaluate(cls.c, cls.p, cls.facts)

    def test_no_back_part_within_the_clearance_of_a_ledge(self):
        cl = self.c["ledge"]["part_clearance_mm"]
        for q in run.back_parts(self.p, self.facts):
            b = q["box"]
            for e in self.r["pieces"]:
                x = e["box"]
                near = b[0] - cl < x[2] and x[0] < b[2] + cl and b[1] - cl < x[3] and x[1] < b[3] + cl
                if near:
                    self.assertGreaterEqual(q["bottom"], e["z"][1] + cl - 1e-9, q["ref"])

    def test_every_seat_behind_the_sheet_is_notched(self):
        sheet = self.p["pocket_floor"][0]["box"]
        seats = {f["id"] for f in self.p["features"] if f["id"].startswith("cover-seat") and
                 f["box"][1] < sheet[3] and sheet[1] < f["box"][3]}
        self.assertEqual(seats, {n["id"] for n in self.r["notches"]})

    def test_the_liner_face_does_not_move(self):
        self.assertEqual(self.r["z"][0], self.p["pocket_floor_levels"]["liner_top"])

    def test_bearing_counts_only_where_the_sheet_is(self):
        for e, n in zip(self.r["pieces"], self.r["lengths"]):
            self.assertLessEqual(n, e["box"][3] - e["box"][1] + 1e-9)
            self.assertGreaterEqual(n, 0.0)

    def test_retention_passes_and_stiffness_is_reported(self):
        self.assertTrue(self.r["verdict"])
        self.assertFalse(self.r["bend_ok"])

    def test_no_stub_within_the_clearance_of_a_back_part(self):
        s = self.c["stops"]
        top = self.p["board"]["back"] - s["board_clearance_mm"]
        cl = s["part_clearance_mm"]
        for st in self.r["rigid"]["stubs"]:
            x0, y0, x1, y1 = st["box"]
            for q in run.back_parts(self.p, self.facts):
                b = q["box"]
                if q["bottom"] < top + cl:
                    self.assertFalse(b[0] - cl < x1 and x0 < b[2] + cl and b[1] - cl < y1 and y0 < b[3] + cl,
                                     (st, q["ref"]))

    def test_a_stop_each_side_and_the_load_inside(self):
        g = self.r["rigid"]
        self.assertEqual({st["side"] for st in g["stubs"]}, {-1, 1})
        self.assertGreaterEqual(g["margin"], self.c["stops"]["margin_mm"])

    def test_margin_is_negative_outside_the_polygon(self):
        sq = [(0, 0), (10, 0), (10, 10), (0, 10)]
        self.assertAlmostEqual(run.stops.margin(sq, (5, 5)), 5)
        self.assertLess(run.stops.margin(sq, (12, 5)), 0)

    def test_the_contacts_stay_in_their_working_range(self):
        w = self.c["springs"]["working_mm"]
        for lo, hi in self.r["rigid"]["heights"].values():
            self.assertGreaterEqual(lo, w[0])
            self.assertLessEqual(hi, w[1])

    def test_the_pack_span_runs_between_the_corner_stubs(self):
        s = self.r["rigid"]["span"]
        self.assertGreater(s["span"], 45)
        self.assertLess(s["load_x"], s["span"])
        adr = s["rows"][0]
        self.assertEqual(adr[2], 30)

    def test_the_seating_push_is_the_pack_mass_times_the_shock_with_margin(self):
        s, c = self.r["rigid"]["span"], self.c["seating"]
        for m, net, ei1, ei2, total in s["seating"]:
            self.assertAlmostEqual(net, c["margin"] * c["acceleration_m_s2"] * m / 1000, places=3)
            self.assertAlmostEqual(ei1 / net, s["per_net"][0], delta=1)
            self.assertLessEqual(total, self.c["load"]["force_n"])

    def test_patches_over_the_stops_leave_the_pack_only_the_contacts(self):
        ov = self.r["rigid"]["span"]["over"]
        self.assertEqual(ov["load"], 6 * self.c["seating"]["contact_force_n"])
        self.assertAlmostEqual(ov["room"], 0.1, places=3)
        self.assertTrue(ov["hooks_ok"])
        for m, net, total, brg, foams in ov["rows"]:
            self.assertEqual(list(foams), sorted(foams, reverse=True))

    def test_one_foam_layer_or_a_spring_pushes_each_stop(self):
        ov = self.r["rigid"]["span"]["over"]
        self.assertEqual([f["ok"] for f in ov["foams"]], [True, False])
        self.assertTrue(ov["spring"]["ok"])
        self.assertGreater(ov["spring"]["rate_max"], 0)

    def test_grown_stubs_stay_out_of_the_strip_bands(self):
        for s in self.r["rigid"]["stubs"]:
            name = "left" if s["side"] < 0 else "right"
            for k0, k1 in self.c["stops"]["keep_out_y_mm"][name]:
                self.assertTrue(s["box"][3] <= k0 + 1e-9 or s["box"][1] >= k1 - 1e-9, s)

    def test_no_third_stop_fits_at_the_terminal_end_in_the_core(self):
        tr = self.r["rigid"]["terminal"]
        self.assertTrue(all(b - a < 1.0 for a, b in tr["runs"]))
        self.assertIn("J4701", tr["blockers"])

    def test_results_current(self):
        with open(run.RESULTS, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), run.report(self.r))


if __name__ == "__main__":
    unittest.main()
