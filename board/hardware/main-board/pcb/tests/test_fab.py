"""fab.py: tools' odw pcb fab with the T1's project, stack-up, notes, title and panel."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

import fab  # noqa: E402


class Tests(unittest.TestCase):
    def test_command_has_the_t1_arguments_then_the_caller_s(self):
        cmd = fab.command(["--variant", "production", "--skip-checks"], "/tools", "/libs")
        self.assertEqual(cmd[:2], ["/tools/electronics/bin/odw-pcb", "fab"])
        self.assertTrue(cmd[2].endswith("t1-main-board.kicad_pro"))
        self.assertEqual(cmd[cmd.index("--title") + 1], "OpenDAP T1 main board")
        for flag in ("--stackup", "--notes", "--panel"):
            self.assertTrue(os.path.isfile(cmd[cmd.index(flag) + 1]), flag)
        self.assertTrue(cmd[cmd.index("--stackup") + 1].endswith("stackup-v4.toml"))
        self.assertEqual(cmd[-3:], ["--variant", "production", "--skip-checks"])

    def test_boards_adds_the_consignment_list(self):
        cmd = fab.command(["--boards", "5"], "/tools", "/libs")
        self.assertTrue(os.path.isfile(cmd[cmd.index("--consign") + 1]))
        self.assertEqual(cmd[cmd.index("--house") + 1], "/libs/kicad/design-rules/pcbway-assembly.toml")
        self.assertEqual(cmd[-2:], ["--boards", "5"])

    def test_without_boards_no_consignment(self):
        self.assertNotIn("--consign", fab.command([], "/tools", "/libs"))

    def test_every_consigned_mpn_is_placed(self):
        import re
        import tomllib
        with open(fab.CONSIGN, "rb") as fh:
            mpns = {ln["mpn"] for ln in tomllib.load(fh)["line"]}
        placed = set()
        for d, _, names in os.walk(fab.BOARD_DIR):
            for n in names:
                if n.endswith(".kicad_sch"):
                    with open(os.path.join(d, n), encoding="utf-8") as fh:
                        placed |= set(re.findall(r'^\s*\(property "MPN" "([^"]*)"', fh.read(), re.M))
        self.assertEqual(mpns - placed, set())


if __name__ == "__main__":
    unittest.main()
