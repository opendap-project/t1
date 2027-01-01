# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""The anchor-joint matrix: its stack agrees with the records it cites, its arithmetic by hand, and its pick."""

import json
import math
import os
import sys
import tomllib
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import study  # noqa: E402

ROOT = study.ROOT


def envelope():
    env = tomllib.load(open(os.path.join(ROOT, "product", "records", "envelope.toml"), "rb"))
    z, back = env["body"]["thickness_mm"] / 2, {}
    for layer in env["layer"]:
        z -= layer["thickness_mm"]
        back[layer["id"]] = round(z, 3)
    return env, back


class Stack(unittest.TestCase):
    def setUp(self):
        self.c = study.load()

    def test_against_the_envelope(self):
        env, back = envelope()
        st = self.c["stack"]
        self.assertEqual(st["body_mm"], env["body"]["thickness_mm"])
        self.assertAlmostEqual(sum(layer["thickness_mm"] for layer in env["layer"]), st["body_mm"])
        self.assertEqual(st["head_seat_z_mm"], back["pocket-floor"])
        self.assertEqual(st["seat_z_mm"], back["display"])
        self.assertEqual(st["battery_layer_mm"], next(l["thickness_mm"] for l in env["layer"] if l["id"] == "battery"))

    def test_board_and_interface(self):
        facts = json.load(open(os.path.join(ROOT, "board", "export", "t1-main-board.facts.json")))
        st = self.c["stack"]
        self.assertAlmostEqual(st["board_back_z_mm"] + facts["board"]["thickness"], st["board_front_z_mm"], places=3)
        iface = tomllib.load(open(os.path.join(ROOT, "interfaces", "faceplate", "interface.toml"), "rb"))
        self.assertEqual(iface["mechanical"]["anchors"]["z_mm"], [st["board_front_z_mm"], st["seat_z_mm"]])

    def test_the_sleeve_spans_the_gap(self):
        o = next(o for o in self.c["option"] if o["key"] == "sleeve-174ph-down")
        self.assertEqual(o["thread_z_mm"], [self.c["stack"]["board_front_z_mm"], self.c["stack"]["seat_z_mm"]])
        self.assertAlmostEqual(o["ceiling_z_mm"], self.c["stack"]["seat_z_mm"] - self.c["design"]["display_clearance_mm"])


class Arithmetic(unittest.TestCase):
    def setUp(self):
        self.c = study.load()
        self.opt = {o["key"]: o for o in self.c["option"]}

    def test_js15(self):
        self.assertEqual(study.js15(self.c, 3.0), 0.20)
        self.assertEqual(study.js15(self.c, 6.0), 0.24)

    def test_sleeve_by_hand(self):
        """M2 x 3, RSS sqrt(0.1^2 + 0.05^2 + 0.05^2 + 0.2^2) = 0.235: the tip's top at 6.0 puts its bottom at
        6.0 - 0.469 = 5.531, engaged 5.531 - 4.8 = 0.73."""
        s = study.best_screw(self.c, self.opt["sleeve-174ph-down"])
        self.assertEqual(s["length"], 3.0)
        rss = math.sqrt(0.01 + 0.0025 + 0.0025 + 0.04)
        self.assertAlmostEqual(s["hi"] - s["lo"], 2 * rss, places=2)
        self.assertLessEqual(s["hi"], 6.0)
        self.assertAlmostEqual(s["engaged"], 0.72, delta=0.015)

    def test_shear_areas_by_hand(self):
        """D1 = 2 - 1.0825 x 0.4 = 1.567, d2 = 1.740: external pi 1.567 (0.5 + 0.57735 x 0.173 / 0.4) = 3.69;
        internal pi 2 (0.5 + 0.57735 x 0.260 / 0.4) = 5.50 mm2 per mm."""
        ext, inner = study.shear_areas(self.c)
        self.assertAlmostEqual(ext, 3.69, places=2)
        self.assertAlmostEqual(inner, 5.50, places=2)

    def test_the_screw_fails_first_in_17_4ph(self):
        r = study.evaluate(self.c, self.opt["sleeve-174ph-down"])
        self.assertEqual(r["weakest"], "the screw's thread")
        self.assertGreaterEqual(r["ratio"], 1.5)
        self.assertGreaterEqual(r["proof_nm"], self.c["design"]["hand_torque_nm"])

    def test_the_seat_by_hand(self):
        """62 MPa x pi / 4 x (4.0^2 - 2.7^2) = 424 N, 0.170 N m: under the hand torque, over the 0.08 N m spec; the
        100 N clamp loads it to 14.6 MPa."""
        self.assertAlmostEqual(study.bearing(self.c), 424.1, delta=0.5)
        self.assertAlmostEqual(study.torque(self.c, study.bearing(self.c)), 0.170, places=3)
        # the claim: a seat that has yielded still takes the clamp, so the clamp's stress stays well under the yield
        self.assertLess(self.c["design"]["clamp_n"] / study.bearing_area(self.c), 0.25 * 62)

    def test_the_case_bore_is_the_studys(self):
        core = tomllib.load(open(os.path.join(ROOT, "case", "core", "core.toml"), "rb"))["board_mount"]
        self.assertEqual(core["bore_mm"], self.c["design"]["boss_bore_mm"])

    def test_soft_sleeves_fail_first(self):
        for key in ("sleeve-steel", "sleeve-brass", "nonmetal-top"):
            self.assertEqual(study.evaluate(self.c, self.opt[key])["weakest"], "the sleeve's thread")

    def test_the_antenna_tier_at_the_top_anchors(self):
        self.assertEqual(study.evaluate(self.c, self.opt["sleeve-174ph"])["antenna_mm"], 2.0)
        self.assertEqual(study.evaluate(self.c, self.opt["sleeve-174ph-down"])["antenna_mm"], 2.73)
        self.assertEqual(study.evaluate(self.c, self.opt["sleeve-174ph"])["verdict"], "fail")

    def test_the_nut_above_the_seat_breaks_t1_031(self):
        for key in ("nut-207", "nut-236"):
            r = study.evaluate(self.c, self.opt[key])
            self.assertFalse(r["z_ok"])

    def test_the_pick(self):
        rows = study.rank(self.c)
        self.assertEqual(rows[0]["key"], "sleeve-174ph-down")
        self.assertEqual(rows[0]["verdict"], "pass")
        self.assertEqual(sorted(r["key"] for r in rows if r["verdict"] == "pass"), ["sleeve-174ph-down", "sleeve-a4"])

    def test_the_case_sinks_the_picked_seat(self):
        core = tomllib.load(open(os.path.join(ROOT, "case", "core", "core.toml"), "rb"))["board_mount"]
        s = study.best_screw(self.c, self.opt["sleeve-174ph-down"])
        self.assertAlmostEqual(core["counterbore_depth_mm"], s["cb"])
        self.assertEqual(core["boss_length_tolerance_mm"], self.c["tolerance"]["boss_f"])

    def test_the_interface_records_the_screw(self):
        iface = tomllib.load(open(os.path.join(ROOT, "interfaces", "faceplate", "interface.toml"), "rb"))
        f = iface["mechanical"]["anchors"]["fastener"]
        s = study.best_screw(self.c, self.opt["sleeve-174ph-down"])
        self.assertEqual(f["screw_length_mm"], [s["length"], s["length"]])
        self.assertLessEqual(f["torque_n_m"][1], study.evaluate(self.c, self.opt["sleeve-174ph-down"])["first_nm"] / 3)

    def test_results_current(self):
        self.assertEqual(study.main(["study.py", "--check"]), 0)


if __name__ == "__main__":
    unittest.main()
