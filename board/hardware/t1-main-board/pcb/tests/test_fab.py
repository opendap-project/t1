"""fab.py: tools' fab-package.sh with the T1's project, stack-up, notes and title."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

import fab  # noqa: E402


class Tests(unittest.TestCase):
    def test_command_has_the_t1_arguments_then_the_caller_s(self):
        cmd = fab.command(["--variant", "production", "--skip-checks"], "/tools")
        self.assertEqual(cmd[0], "/tools/electronics/pcb/fab-package.sh")
        self.assertTrue(cmd[1].endswith("t1-main-board.kicad_pro"))
        self.assertEqual(cmd[cmd.index("--title") + 1], "OpenDAP T1 main board")
        for flag in ("--stackup", "--notes"):
            self.assertTrue(os.path.isfile(cmd[cmd.index(flag) + 1]), flag)
        self.assertTrue(cmd[cmd.index("--stackup") + 1].endswith("stackup-v3.toml"))
        self.assertEqual(cmd[-3:], ["--variant", "production", "--skip-checks"])


if __name__ == "__main__":
    unittest.main()
