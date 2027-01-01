"""The case core planner and its checks, on a small envelope, core.toml and board facts of their own."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import check  # noqa: E402
import hatposes  # noqa: E402
import hatroute  # noqa: E402
import plan  # noqa: E402

ENV = {"body": {"width_mm": 62.5, "height_mm": 95.0, "thickness_mm": 25.0}, "case": {"wall_mm": 1.2, "corner_radius_mm": 5.0, "board_clearance_mm": 0.5},
       "layer": [{"id": i, "thickness_mm": t} for i, t in (
           ("lens-oca", 0.9), ("display", 5.5), ("display-gap", 1.3), ("board", 1.2), ("back-components", 1.5),
           ("pocket-floor", 0.4), ("battery", 12.3), ("back-cover", 1.5), ("hat-features", 0.4))]}

CORE = {
    "shell": {"edge_radius_mm": 0.8},
    "board_mount": {"screw": "M2", "boss_od_mm": 5.0, "bore_mm": 2.4, "rib_mm": 1.2, "counterbore_wall_mm": 0.6,
                    "counterbore_wall_min_mm": 0.5},
    "floor": {"pocket": [-25.65, -28.55, 25.65, 38.55], "relief_clearance_mm": 0.3},
    "shelf": {"footprint": [6.0, -45.0, 21.0, -34.0], "pads": [[10.5, -39.5]], "pad_window_mm": 2.5},
    "faceplate_mount": {"anchors": "board_holes", "screw": "M2", "standoff_od_mm": 4.6, "access_radius_mm": 2.2,
                        "columns": [], "column_candidates": ["TL", "TR", "BL", "BR"], "column_od_mm": 3.6,
                        "column_inset_mm": 2.1, "search_step_mm": 0.25, "search_slide_mm": 20.0,
                        "display_clearance_mm": 0.2, "part_clearance_mm": 0.2},
    "openings": {"clearance_mm": 0.3},
}


def part(ref, side, box, h, edges=None):
    t = 1.046
    z = [0.0, h] if side == "front" else [round(-t - h, 4), -t]
    return {"ref": ref, "side": side, "box": box, "height": h, "z": z, "edges": edges or {}}


FACTS = {
    "board": {"outline": [-29.55, -45.8, 29.55, 45.8], "thickness": 1.046},
    "holes": [{"ref": "H3", "at": [-26.8, -27.0], "drill": 2.2}],
    "parts": [part("C1", "back", [0, 0, 1, 1], 1.0),                    # under the pocket, 1.0 mm: clear
              part("L1", "back", [10, 10, 14, 14], 2.1),                # 2.1 mm in the pocket: relieved
              part("H3", "front", [-28.2, -28.4, -25.4, -25.6], 0.0),
              part("J1", "back", [-5, -45.795, 5, -36.6], 3.3, {"bottom": 0.005})],
}
FACTS["edge_parts"] = [p for p in FACTS["parts"] if p["edges"]]
FACTS["display"] = [-27.23, -39.97, 27.23, 42.97]


class Planes(unittest.TestCase):
    def test_stack(self):
        P = plan.planes(ENV)
        self.assertEqual(P["lens-oca"], (12.5, 11.6))
        self.assertEqual(P["display-gap"], (6.1, 4.8))
        self.assertEqual(P["pocket-floor"], (2.1, 1.7))
        self.assertEqual(P["back"], -12.5)


class Plan(unittest.TestCase):
    def setUp(self):
        self.p = plan.plan(CORE, ENV, FACTS)
        self.f = {f["id"]: f for f in self.p["features"]}

    def test_board_planes(self):
        self.assertEqual(self.p["board"], {"front": 4.8, "back": 3.754, "outline": FACTS["board"]["outline"]})

    def test_order(self):
        ids = [f["id"] for f in self.p["features"]]
        self.assertEqual(ids[:2], ["shell", "cavity"])
        self.assertLess(ids.index("floor"), ids.index("relief-L1"))

    def test_boss_and_ribs(self):
        b = self.f["boss-H3"]
        self.assertEqual((b["at"], b["r"], b["z"]), ([-26.8, -27.0], 2.5, [1.7, 3.754]))
        self.assertIn("rib-H3-side", self.f)
        self.assertNotIn("rib-H3-end", self.f)           # inside the floor's y range

    def test_no_rib_refills_a_bore(self):
        """Features apply in order: every cut at a hole comes after every add there."""
        ids = [f["id"] for f in self.p["features"]]
        refs = [f["hole"] for f in self.p["features"] if f["id"] == "boss-%s" % f.get("hole")]
        self.assertTrue(refs)
        for ref in refs:
            adds = [i for i, f in enumerate(self.p["features"]) if f.get("hole") == ref and f["op"] == "add"]
            self.assertLess(max(adds), ids.index("boss-%s-hole" % ref))

    def test_a_boss_as_wide_as_the_counterbore_starts_at_its_floor(self):
        core = dict(CORE, board_mount=dict(CORE["board_mount"], counterbore_od_mm=4.2, counterbore_depth_mm=1.06,
                                           boss_od_by_hole_mm={"H3": 4.2}))
        f = {x["id"]: x for x in plan.plan(core, ENV, FACTS)["features"]}
        self.assertEqual((f["boss-H3"]["r"], f["boss-H3"]["z"][0]), (2.1, 2.76))
        self.assertIn("boss-H3-counterbore", f)            # still clears the ribs round the head

    def test_head_seat_wall(self):
        """A 4.2 counterbore in a 5.0 boss: 0.4 mm of wall, grown to 0.6 (a 5.4 collar) when no back part comes down
        into the counterbore's band within it; a part 0.3 mm off the counterbore leaves the seat open."""
        bm = {"counterbore_od_mm": 4.2, "counterbore_depth_mm": 1.06, "counterbore_wall_mm": 0.6,
              "counterbore_wall_min_mm": 0.5}
        h = {"ref": "H9", "at": [0.0, 0.0]}
        zb = lambda z: round(4.8 + z, 4)
        part = lambda x0, z0: {"ref": "U1", "side": "back", "z": [z0, -1.046], "box": [x0, -1.0, x0 + 2.0, 1.0]}
        s = plan.head_seat(bm, h, 5.0, {"parts": []}, zb, 2.76)
        self.assertEqual((s["form"], s["wall"], s["od"]), ("collar", 0.6, 5.4))
        s = plan.head_seat(bm, h, 5.0, {"parts": [part(2.4, -3.0)]}, zb, 2.76)      # reaches z 1.8, 0.3 off
        self.assertEqual((s["form"], s["by"]), ("open", "U1"))
        s = plan.head_seat(bm, h, 5.0, {"parts": [part(2.4, -1.5)]}, zb, 2.76)      # bottom z 3.3: above the band
        self.assertEqual(s["form"], "collar")
        self.assertEqual(plan.head_seat(bm, h, 4.2, {"parts": []}, zb, 2.76)["form"], "open")

    def test_counterbore(self):
        core = dict(CORE, board_mount=dict(CORE["board_mount"], counterbore_od_mm=4.2, counterbore_depth_mm=1.06))
        f = {f["id"]: f for f in plan.plan(core, ENV, FACTS)["features"]}
        self.assertEqual((f["boss-H3-counterbore"]["r"], f["boss-H3-counterbore"]["z"]), (2.1, [1.7, 2.76]))
        self.assertNotIn("boss-H3-counterbore", self.f)   # the fixture has none

    def test_relief_only_where_needed(self):
        self.assertIn("relief-L1", self.f)
        self.assertNotIn("relief-C1", self.f)

    def test_opening(self):
        o = self.f["opening-J1-bottom"]
        self.assertEqual(o["box"][0], -5.3)
        self.assertEqual(o["z"], [round(4.8 - 1.046 - 3.3 - 0.3, 4), round(4.8 - 1.046 + 0.3, 4)])

    def test_no_columns_built(self):
        self.assertFalse([f for f in self.f if f.startswith("column-")])
        self.assertEqual(self.p["board_corner_relief"], [])
        self.assertEqual(self.p["board_outline"]["notches"], [])
        self.assertEqual(self.p["board_outline"]["corner_radius"], 3.3)

    def test_column_search_recorded(self):
        s = {c["column"]: c for c in self.p["column_search"]}
        self.assertEqual(sorted(s), ["column-BL", "column-BR", "column-TL", "column-TR"])
        self.assertEqual(s["column-TR"]["chosen"], [27.95, 44.97])     # 42.97 + 0.2 + 1.8: the display's top edge

    def test_column_slides_past_a_part(self):
        facts = copy.deepcopy(FACTS)
        facts["parts"].append(part("U9", "back", [26.0, 43.0, 29.0, 46.0], 1.0))
        s = {c["column"]: c for c in plan.plan(CORE, ENV, facts)["column_search"]}["column-TR"]
        self.assertEqual(s["candidates"][0]["met"], ["U9"])
        self.assertLessEqual(s["chosen"][0], 26.0 - 1.8 - 0.2)

    def test_anchors(self):
        a = self.p["faceplate_anchors"]
        self.assertEqual([(x["hole"], x["od"], x["z"]) for x in a], [("H3", 4.6, [4.8, 6.1])])

    def test_deterministic(self):
        self.assertEqual(plan.dumps(self.p), plan.dumps(plan.plan(CORE, ENV, FACTS)))


class Check(unittest.TestCase):
    def setUp(self):
        self.p = plan.plan(CORE, ENV, FACTS)
        self.rows = check.check(self.p, FACTS)

    def verdict(self, obj, feat):
        return [r[3] for r in self.rows if r[0] == obj and r[1] == feat]

    def test_contains(self):
        rr = {"kind": "rrect", "size": [10, 10], "radius": 2, "z": [0, 1]}
        self.assertTrue(check.contains(rr, 0, 0, 0.5))
        self.assertFalse(check.contains(rr, 4.9, 4.9, 0.5))     # outside the rounded corner
        self.assertTrue(check.contains(rr, 4.9, 0, 0.5))

    def test_relieved_part_passes(self):
        self.assertEqual(self.verdict("L1", "floor"), [])

    def test_hole_part_passes(self):
        self.assertNotIn("fail", [r[3] for r in self.rows if r[0] == "H3"])

    def test_board_rows(self):
        self.assertEqual(self.verdict("board", "walls"), ["pass"])
        self.assertEqual(self.verdict("parts", "board outline"), ["pass"])

    def test_anchor_rows(self):
        self.assertEqual(self.verdict("H3", "faceplate standoff"), ["pass"])
        self.assertEqual(self.verdict("H3", "screw access from the back"), ["pass"])
        facts = copy.deepcopy(FACTS)
        facts["parts"].append(part("Q1", "back", [-27.5, -26.0, -26.0, -24.0], 3.0))
        facts["parts"].append(part("Q2", "front", [-25.0, -27.5, -24.0, -26.5], 0.5))
        rows = check.check(plan.plan(CORE, ENV, facts), facts)
        self.assertIn(("H3", "screw access from the back", 0.0, "fail", "blocked by Q1"), rows)
        self.assertIn(("H3", "faceplate standoff", 0.0, "fail", "meets Q2"), rows)

    def test_floor_hits_tall_part_without_relief(self):
        core = copy.deepcopy(CORE)
        core["floor"]["relief_clearance_mm"] = 0.3
        p = plan.plan(core, ENV, FACTS)
        p["features"] = [f for f in p["features"] if f["id"] != "relief-L1"]
        rows = check.check(p, FACTS)
        self.assertIn("fail", [r[3] for r in rows if r[0] == "L1" and r[1] == "floor"])

    def test_battery_layer(self):
        pocket = CORE["floor"]["pocket"]
        rows = check.check(self.p, FACTS, 2.2, pocket, ["J9"], [])
        l1 = [r for r in rows if r[0] == "L1" and r[1] == "battery layer"]
        self.assertEqual(l1[0][2], 0.046)                           # 3.754 - 2.1 = 1.654 vs the floor's 1.7
        self.assertEqual(l1[0][3], "fail")
        rows = check.check(self.p, FACTS, 2.2, pocket, ["J9"], ["L1"])
        self.assertEqual([r[3] for r in rows if r[0] == "L1" and r[1] == "battery layer"], ["pass"])

    def test_opening_holds_part(self):
        self.assertEqual(self.verdict("J1", "opening-J1-bottom"), ["pass"])


HAT = {"board_receptacle": "J9", "thickness_mm": 0.28, "mated_stack_mm": 1.5, "device_stack_mm": 1.5, "stiffener_mm": 0.2,
       "width_mm": 22.7, "design_radius_mm": 4.2, "min_radius_mm": 2.8, "speaker_height_mm": 2.7}


class HatRoute(unittest.TestCase):
    def setUp(self):
        self.core = dict(copy.deepcopy(CORE), hat_cable=HAT)
        self.core["shelf"]["footprint"] = [20.0, -45.0, 28.0, -40.0]          # the speaker out of the cable's way
        self.facts = copy.deepcopy(FACTS)
        self.facts["parts"] = [part("J9", "back", [-7.0, -33.44, 7.0, -28.57], 1.6)]
        self.facts["edge_parts"] = []
        self.p = plan.plan(self.core, ENV, self.facts)

    def test_fold_radius_from_the_height(self):
        ri, verdict, _ = hatroute.candidates(self.core, self.p, self.facts)
        # leg 1: 3.754 - 1.5 - 0.14; leg 2: -10.6 + 1.5 + 0.14; r = (z1 - z2 - t) / 2
        self.assertAlmostEqual(ri["z1"], 2.114, places=3)
        self.assertAlmostEqual(ri["z2"], -8.96, places=3)
        self.assertAlmostEqual(ri["r"], 5.397, places=3)
        self.assertEqual(verdict, "design")

    def test_a_free_band_passes(self):
        _, _, rows = hatroute.candidates(self.core, self.p, self.facts)
        self.assertEqual(rows[0]["met"], [])

    def test_a_back_part_in_the_fold_fails(self):
        self.facts["parts"].append(part("L9", "back", [0.0, -37.0, 3.0, -35.0], 3.0))
        _, _, rows = hatroute.candidates(self.core, self.p, self.facts)
        self.assertIn("L9", rows[0]["met"])

    def test_the_bend_radius_sets_the_room_along_y(self):
        _, verdict, rows = hatroute.candidates(self.core, self.p, self.facts, bend=2.8)
        self.assertEqual(verdict, "absolute")
        self.assertAlmostEqual(rows[0]["fold_y"][1] - rows[0]["fold_y"][0], 3.08, places=3)

    def test_the_sweep_reaches_the_wall(self):
        rows = hatroute.sweep(self.core, self.p, self.facts, lo=20.0, hi=20.0)
        self.assertIn("wall", rows[0]["met"])


class HatPoses(unittest.TestCase):
    def setUp(self):
        self.core = dict(copy.deepcopy(CORE), hat_cable=HAT)
        self.core["shelf"]["footprint"] = [20.0, -45.0, 28.0, -40.0]
        self.core["shelf"]["pad_refs"] = ["TP9"]
        self.facts = copy.deepcopy(FACTS)
        self.facts["parts"] = [part("J9", "back", [-7.0, -33.44, 7.0, -28.57], 1.6),
                               part("C9", "back", [-2.0, -37.0, 0.0, -36.0], 2.0),
                               part("TP9", "back", [23.0, -43.0, 25.0, -41.0], 0.04)]
        self.facts["edge_parts"] = []
        self.p = plan.plan(self.core, ENV, self.facts)

    def test_towards_the_pocket_meets_the_battery(self):
        e = hatposes.evaluate(self.core, self.p, self.facts, 0.0, -31.0, "+y", 22.7)
        self.assertIn("battery", e["hard"])

    def test_a_part_in_the_fold_is_moved_not_fatal(self):
        e = hatposes.evaluate(self.core, self.p, self.facts, 0.0, -31.0, "-y", 22.7, bend=2.8)
        self.assertEqual(e["hard"], [])
        self.assertEqual(e["soft"], ["C9"])

    def test_the_speaker_is_hard_unless_movable(self):
        e = hatposes.evaluate(self.core, self.p, self.facts, 18.0, -36.0, "-y", 22.7)
        self.assertIn("speaker", e["hard"])
        s = hatposes.setting(self.core, self.p, self.facts, speaker="soft")
        e = hatposes.evaluate(self.core, self.p, self.facts, 18.0, -36.0, "-y", 22.7, s=s)
        self.assertNotIn("speaker", e["hard"])
        self.assertIn("speaker", e["soft"])

    def test_a_cable_narrower_than_the_header_is_refused(self):
        e = hatposes.evaluate(self.core, self.p, self.facts, 0.0, -31.0, "-y", 12.0)
        self.assertEqual(e["hard"], ["cable narrower than the header"])

    def test_a_speaker_home_avoids_the_cable(self):
        cand = {"at": [0.0, -31.0], "exit": "-y", "width": 22.7, "r": 2.8}
        homes = hatposes.speaker_homes(self.core, self.p, self.facts, cand, step=1.0)
        self.assertTrue(homes)
        fold = hatposes.volumes(hatposes.setting(self.core, self.p, self.facts, "soft"), 0.0, -31.0, "-y", 22.7, 2.8)
        for h in homes:
            b, f = h["box"], fold["fold"][0]
            self.assertFalse(b[0] < f[2] and f[0] < b[2] and b[1] < f[3] and f[1] < b[3])

    def test_the_s_route_needs_only_a_slot_at_the_board(self):
        e = hatposes.evaluate(self.core, self.p, self.facts, 0.0, -31.0, "-y", 22.7, bend=2.8, route="outward")
        s = hatposes.setting(self.core, self.p, self.facts)
        v = hatposes.volumes(s, 0.0, -31.0, "-y", 22.7, 2.8, "outward")
        top = v["bend-top"][0]
        self.assertAlmostEqual(top[3] - top[1], 1.0 + 2.8 + 0.28, places=3)     # straight + r + t along the exit
        self.assertLess(v["device"][0][3], top[1] + 1e-9)                       # the piece lies beyond the bends
        self.assertIn("C9", e["soft"])

    def test_the_s_route_needs_a_bend_radius(self):
        s = hatposes.setting(self.core, self.p, self.facts)
        self.assertIsNone(hatposes.volumes(s, 0.0, -31.0, "-y", 22.7, None, "outward"))

    def test_search_orders_by_moved_set(self):
        rows = hatposes.search(self.core, self.p, self.facts, 22.7, 2.8, step=2.0)
        self.assertTrue(rows)
        self.assertEqual([len(r["soft"]) for r in rows], sorted(len(r["soft"]) for r in rows))


if __name__ == "__main__":
    unittest.main()
