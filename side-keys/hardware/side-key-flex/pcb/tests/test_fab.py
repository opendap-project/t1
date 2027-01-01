"""fab.py: tools' odw pcb fab with a strip's project, stack-up, notes and title; --boards adds the consignment list."""

import os
import re
import sys
import tomllib
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import fab  # noqa: E402


class Tests(unittest.TestCase):
    def test_command_has_the_strip_s_arguments_then_the_caller_s(self):
        for side in fab.SIDES:
            cmd = fab.command(side, ["--skip-checks"], "/tools", "/libs")
            self.assertEqual(cmd[:2], ["/tools/electronics/bin/odw-pcb", "fab"])
            self.assertTrue(cmd[2].endswith("side-key-%s.kicad_pro" % side))
            self.assertNotIn("--consign", cmd)
            self.assertEqual(cmd[-1], "--skip-checks")

    def test_boards_adds_the_consignment_list(self):
        cmd = fab.command("left", ["--boards", "5"], "/tools", "/libs")
        self.assertTrue(os.path.isfile(cmd[cmd.index("--consign") + 1]))
        self.assertEqual(cmd[cmd.index("--house") + 1], "/libs/kicad/design-rules/pcbway-assembly.toml")
        self.assertEqual(cmd[-2:], ["--boards", "5"])

    def test_every_consigned_mpn_is_placed_on_a_strip(self):
        with open(fab.CONSIGN, "rb") as fh:
            mpns = {ln["mpn"] for ln in tomllib.load(fh)["line"]}
        placed = set()
        for side in fab.SIDES:
            folder = os.path.join(fab.ROOT, side)
            for n in os.listdir(folder):
                if n.endswith(".kicad_sch"):
                    with open(os.path.join(folder, n), encoding="utf-8") as fh:
                        placed |= set(re.findall(r'^\s*\(property "MPN" "([^"]*)"', fh.read(), re.M))
        self.assertTrue(mpns)
        self.assertEqual(mpns - placed, set())


if __name__ == "__main__":
    unittest.main()
