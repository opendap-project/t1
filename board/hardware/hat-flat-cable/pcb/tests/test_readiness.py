"""The fab readiness of every project pcb/fab.py builds (the cable, its coupon C3, the fixture board, the 2x-thru
and the speaker module), as the flexes have it: every net reaches the bare board's flying probe (probe.toml, tools'
odw pcb probe), every paste aperture releases at the stencil thickness the fab notes state (tools' stencil check),
and every consigned part (consign.toml) is placed on the board, which --boards N turns into the consignment list."""

import json
import os
import re
import subprocess
import sys
import tomllib
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
for _k in [k for k in os.environ if k.startswith("GIT_")]:   # tests never inherit a hook's GIT_* (HL-64)
    del os.environ[_k]
import fab  # noqa: E402

HW = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
PROJECTS = ("hat-flat-cable", "hat-flat-cable-c3", "hat-flat-cable-fixture", "hat-flat-cable-2xthru",
            "speaker-module")


def board(p):
    return os.path.join(HW, p, p + ".kicad_pcb")


def stencil_mm(p):
    """The stencil thickness the project's fab notes state (one note's "stencil <t> mm")."""
    with open(os.path.join(HW, p, "fab-notes.toml"), "rb") as fh:
        notes = tomllib.load(fh).get("note", [])
    found = {float(m.group(1)) for n in notes for m in [re.search(r"[Ss]tencil ([0-9.]+) mm", n["text"])] if m}
    return found


def tool(*parts):
    return os.path.join(fab.tools_dir(), "electronics", "pcb", *parts)


class Readiness(unittest.TestCase):
    def test_every_net_reaches_the_probe(self):
        for p in PROJECTS:
            with self.subTest(p):
                cfg = os.path.join(HW, p, "probe.toml")
                self.assertTrue(os.path.isfile(cfg), cfg)
                r = subprocess.run([sys.executable, tool("probe", "probe.py"), "--json", "--config", cfg, board(p)],
                                   capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
                self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])
                d = json.loads(r.stdout)
                self.assertGreater(d["nets"], 0)
                self.assertEqual(d["fail"], 0)

    def test_every_aperture_releases_at_the_notes_stencil(self):
        # stencil.py itself: the odw-pcb wrapper at the board's tools pin runs it with -P, which hides its step.py
        for p in PROJECTS:
            with self.subTest(p):
                t = stencil_mm(p)
                self.assertEqual(len(t), 1, "fab notes of %s state one stencil thickness: %s" % (p, t))
                r = subprocess.run([sys.executable, tool("stencil", "stencil.py"), "--thickness", str(t.pop()),
                                    "--json", board(p)],
                                   capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
                self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])
                self.assertEqual(json.loads(r.stdout)["fail"], 0)

    def test_every_consigned_part_is_placed(self):
        for p in PROJECTS:
            with self.subTest(p):
                path = os.path.join(HW, p, "consign.toml")
                self.assertTrue(os.path.isfile(path), path)
                with open(path, "rb") as fh:
                    mpns = {ln["mpn"] for ln in tomllib.load(fh)["line"]}
                placed = set()
                for n in os.listdir(os.path.join(HW, p)):
                    if n.endswith(".kicad_sch"):
                        with open(os.path.join(HW, p, n), encoding="utf-8") as fh:
                            placed |= set(re.findall(r'\(property "MPN" "([^"~]+)"', fh.read()))
                self.assertTrue(mpns)
                self.assertEqual(mpns - placed, set())
                self.assertEqual(placed - mpns, set(), "a bought part not consigned: say why in consign.toml")

    def test_boards_adds_the_project_s_consignment_list(self):
        for p in PROJECTS:
            with self.subTest(p):
                cmd = fab.command(["--boards", "5"], "/tools", os.path.join(HW, p), libs="/libs")
                self.assertEqual(cmd[cmd.index("--consign") + 1], os.path.join(HW, p, "consign.toml"))
                self.assertEqual(cmd[cmd.index("--house") + 1], "/libs/kicad/design-rules/pcbway-assembly.toml")
                self.assertEqual(cmd[-2:], ["--boards", "5"])

    def test_a_project_with_a_panel_passes_it(self):
        for p in PROJECTS:
            with self.subTest(p):
                cmd = fab.command([], "/tools", os.path.join(HW, p), libs="/libs")
                panel = os.path.join(HW, p, "panel.toml")
                if os.path.exists(panel):
                    self.assertEqual(cmd[cmd.index("--panel") + 1], panel)
                else:
                    self.assertNotIn("--panel", cmd)
        self.assertTrue(os.path.exists(os.path.join(HW, "speaker-module", "panel.toml")))


def notes(p):
    with open(os.path.join(HW, p, "fab-notes.toml"), "rb") as fh:
        return tomllib.load(fh)


class MixedPanel(unittest.TestCase):
    """The fixture board and the 2x-thru share one panel the fab draws (the panel tool takes identical boards only):
    each asks for it, names the other, and keeps the jacks' edges free of rails and tabs."""

    PAIR = {"hat-flat-cable-fixture": ("OpenDAP T1 HAT cable 2x-thru", "right edge"),
            "hat-flat-cable-2xthru": ("OpenDAP T1 HAT cable fixture", "two short edges")}

    def test_each_asks_for_the_shared_panel_and_the_jack_edges_free(self):
        for p, (other, edges) in self.PAIR.items():
            with self.subTest(p):
                asks = [q for q in notes(p)["question"] if "one panel" in q["text"]]
                self.assertEqual(len(asks), 1)
                text = asks[0]["text"]
                self.assertIn(other, text)
                self.assertIn("no rail or tab", text)
                self.assertIn(edges, text)
                self.assertFalse(os.path.exists(os.path.join(HW, p, "panel.toml")))


class FlexArray(unittest.TestCase):
    """The cable and coupon C3 come in the fab's own flex array (the panel tool takes no flex), both together: each
    asks for it, names the other and the size of both, and keeps tabs off the stiffened ends and the bend."""

    def test_each_asks_for_the_fab_s_array_with_the_other(self):
        for p, other in (("hat-flat-cable", "coupon C3"), ("hat-flat-cable-c3", "the cable")):
            with self.subTest(p):
                asks = [q for q in notes(p)["question"] if "flex array" in q["text"]]
                self.assertEqual(len(asks), 1)
                text = asks[0]["text"]
                for part in (other, "22.7 x 100.0 mm", "22.7 x 40.0 mm", "stiffen", "bend"):
                    self.assertIn(part, text)
                self.assertFalse(os.path.exists(os.path.join(HW, p, "panel.toml")))


if __name__ == "__main__":
    unittest.main()
