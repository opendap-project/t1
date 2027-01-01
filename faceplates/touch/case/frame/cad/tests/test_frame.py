"""The touch faceplate frame's plan, checks and drawing checks (no FreeCAD)."""
import copy
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import build  # noqa: E402
import drawing  # noqa: E402
import plan  # noqa: E402


def plan_solid(p, x, y, z):
    """Whether the plan has material at (x, y, z): the last feature covering the point decides."""
    on = False
    for f in p["features"]:
        if not f["z"][0] <= z <= f["z"][1]:
            continue
        if f["kind"] == "box":
            b = f["box"]
            hit = b[0] <= x <= b[2] and b[1] <= y <= b[3]
        elif f["kind"] == "cyl":
            hit = (x - f["at"][0]) ** 2 + (y - f["at"][1]) ** 2 <= f["r"] ** 2
        else:
            w, h, r = f["size"][0] / 2, f["size"][1] / 2, f["radius"]
            dx, dy = max(abs(x) - (w - r), 0), max(abs(y) - (h - r), 0)
            hit = abs(x) <= w and abs(y) <= h and dx * dx + dy * dy <= r * r
        if hit:
            on = f["op"] == "add"
    return on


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

    def test_the_flex_pockets_leave_every_lands_beam_bump_and_slot_whole(self):
        """No flex pocket takes material a land keeps: its beam and bump (from the slot to the frame's edge) and the
        slot's inner wall (build.MIN_WALL), along the land from its end gap to its root, sampled against the plan
        without the pockets. The end gap itself may open into a pocket."""
        bare = dict(self.p, features=[f for f in self.p["features"] if not f["id"].startswith("flex-pocket-")])
        edge = self.p["facts"]["edge"]
        for n, pad in enumerate(self.i["alignment"]["pads"], 1):
            slot = next(f for f in self.p["features"] if f["id"] == "land-slot-%d" % n)["box"]
            end = next(f for f in self.p["features"] if f["id"] == "land-end-%d" % n)["box"]
            a = 0 if pad["wall"] in ("top", "bottom") else 1          # the land's length axis
            c = 1 - a
            lo, hi = (end[a + 2], slot[a + 2]) if abs(end[a] - slot[a]) < 1e-6 else (slot[a], end[a])
            out = 1 if slot[c] > 0 else -1                             # toward the frame's edge
            inner = slot[c + 2] if out < 0 else slot[c]
            across = sorted([inner - out * build.MIN_WALL, out * edge[c]])
            for k in range(1, 40):
                for j in range(1, 20):
                    u = lo + (hi - lo) * k / 40
                    v = across[0] + (across[1] - across[0]) * j / 20
                    x, y = (u, v) if a == 0 else (v, u)
                    for z in (6.7, 7.3, 7.9):
                        self.assertEqual(plan_solid(bare, x, y, z), plan_solid(self.p, x, y, z),
                                         "land %d at (%.2f, %.2f, %.1f)" % (n, x, y, z))

    def test_the_arms_inside_corner_relief_clears_its_fillet_by_the_channels_grow(self):
        """The flex's inside corner between the arm and the foot (the neck's band where it has one) is a fillet of the
        inner radius; the relief keeps the channel's grow beyond its tangent points."""
        pcb, g = self.i["pcb"], self.i["t"]["flex"]["grow_mm"]
        foot, arm = self.i["flex"][0], self.i["flex"][1]
        y = pcb.get("neck", {}).get("y_band", foot[3])
        b = next(f for f in self.p["features"] if f["id"] == "flex-channel-foot-corner")["box"]
        self.assertGreaterEqual(b[2] + 1e-9, arm[2] + pcb["inner_radius"] + g)
        self.assertGreaterEqual(b[3] + 1e-9, y + pcb["inner_radius"] + g)

    def test_the_display_envelope_is_the_largest_module_in_the_datum_corner_inside_the_pocket(self):
        env, pk = self.p["facts"]["display_envelope"], self.p["facts"]["pocket"]
        (w, h), tol = self.i["display"][0], self.i["t"]["display"]["outline_tol_mm"]
        b = env["box"]
        self.assertAlmostEqual(b[2] - b[0], w + tol, places=6)
        self.assertAlmostEqual(b[3] - b[1], h + tol, places=6)
        self.assertAlmostEqual(b[0], pk[0], places=6)       # the left datum wall
        self.assertAlmostEqual(b[3], pk[3], places=6)       # the top datum wall
        self.assertLess(b[2], pk[2])
        self.assertGreater(b[1], pk[1])
        self.assertEqual(env["z"], [self.p["facts"]["seat_z"], self.p["facts"]["ledge_z"]])

    def test_inside_the_display_envelope_the_frame_has_material_only_in_the_fingers_bumps(self):
        """The largest module against the frame (interfere.toml leaves this pair to the plan): every point just inside
        the envelope's sides and back, on a 0.1 grid, is empty but where a finger's bump stands."""
        env = self.p["facts"]["display_envelope"]
        (x0, y0, x1, y1), (z0, z1) = env["box"], env["z"]
        bumps = [f for f in self.p["features"] if re.fullmatch(r"finger-\d+", f["id"])]

        def in_bump(x, y, z):
            return any(b["box"][0] <= x <= b["box"][2] and b["box"][1] <= y <= b["box"][3] and
                       b["z"][0] <= z <= b["z"][1] for b in bumps)
        pts, e = [], 0.02
        zs = [z0 + e] + [z0 + (z1 - z0) * k / 20 for k in range(1, 20)] + [z1 - e]
        for k in range(int((x1 - x0) / 0.1) + 1):
            x = min(x0 + 0.1 * k, x1)
            pts += [(x, y0 + e, z) for z in zs] + [(x, y1 - e, z) for z in zs]
        for k in range(int((y1 - y0) / 0.1) + 1):
            y = min(y0 + 0.1 * k, y1)
            pts += [(x0 + e, y, z) for z in zs] + [(x1 - e, y, z) for z in zs]
        for k in range(0, int((x1 - x0) / 0.5) + 1):
            for j in range(0, int((y1 - y0) / 0.5) + 1):
                pts.append((min(x0 + 0.5 * k, x1 - e), min(y0 + 0.5 * j, y1 - e), z0 + e))
        hits = [q for q in pts if plan_solid(self.p, *q) and not in_bump(*q)]
        self.assertEqual(hits[:5], [])
        self.assertTrue(any(plan_solid(self.p, *q) for q in pts if in_bump(*q)))   # the bumps do reach it

    def test_the_interference_set_carries_the_display_and_finds_every_step(self):
        import tomllib
        path = os.path.join(os.path.dirname(HERE), "interfere.toml")
        with open(path, "rb") as fh:
            spec = tomllib.load(fh)
        names = {b["name"] for b in spec["body"]}
        self.assertTrue({"frame", "display", "flex", "core", "board"} <= names)
        for b in spec["body"]:
            self.assertTrue(os.path.isfile(os.path.join(os.path.dirname(path), b["step"])), b["step"])
        pairs = {(q["a"], q["b"]) for q in spec["pair"]}
        self.assertTrue({("display", "flex"), ("display", "board"), ("display", "core")} <= pairs)

    def test_the_foot_shelf_is_the_flex_face_south_of_the_display_over_the_foot_only(self):
        """The foot in the gap (flex option C): below the seat the frame has material only in the rings and, south of
        the display's pocket over the foot's x range, down to the foot's face; the foot's pockets open from it."""
        face, seat = self.i["t"]["flex"]["foot_face_z_mm"], self.p["facts"]["seat_z"]
        foot, g, pk = self.i["flex"][0], self.i["t"]["flex"]["grow_mm"], self.p["facts"]["pocket"]
        z = (face + seat) / 2
        self.assertTrue(plan_solid(self.p, -28.0, -45.0, z))               # over the foot, west of its pockets
        self.assertFalse(plan_solid(self.p, 0.0, -42.4, z))                # in the foot's pocket (the microphone)
        self.assertFalse(plan_solid(self.p, 0.0, pk[1] + 0.05, z))         # under the display
        self.assertFalse(plan_solid(self.p, foot[2] + g + 0.05, -45.0, z))  # east of the foot
        self.assertFalse(plan_solid(self.p, -28.0, -45.0, face - 0.02))
        self.assertTrue(plan_solid(self.p, -28.0, -45.0, seat + 0.1))      # no channel over the foot: the shelf holds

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
        self.assertTrue(low and all(n.startswith("ring-") or n == "foot-shelf" for n in low))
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
