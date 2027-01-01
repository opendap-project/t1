"""panel.py: tools' odw pcb panel on the T1's panel.toml, from the pinned tools."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

import panel  # noqa: E402


class Tests(unittest.TestCase):
    def test_command_runs_the_pinned_tools_on_panel_toml(self):
        cmd = panel.command(["--check"], "/tools")
        self.assertEqual(cmd[:2], ["/tools/electronics/bin/odw-pcb", "panel"])
        self.assertTrue(os.path.isfile(cmd[2]) and cmd[2].endswith("panel.toml"))
        self.assertEqual(cmd[3:], ["--check"])


if __name__ == "__main__":
    unittest.main()
