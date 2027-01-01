"""probe.py: tools' odw pcb probe on the board's probe.toml, and the coverage table it writes."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

import probe  # noqa: E402


class Tests(unittest.TestCase):
    def test_command_runs_the_pinned_tools_on_probe_toml(self):
        cmd = probe.command("/tools")
        self.assertEqual(cmd[:3], ["/tools/electronics/bin/odw-pcb", "probe", "--json"])
        self.assertTrue(os.path.isfile(cmd[cmd.index("--config") + 1]))
        self.assertTrue(cmd[-1].endswith("t1-main-board.kicad_pcb"))

    def test_table_names_the_probe_or_the_functional_test(self):
        text = probe.table({"nets": 2, "fail": 1, "rows": [
            {"net": "/b", "state": "fail", "targets": [], "why": "U1.A1: footprint not a target"},
            {"net": "/a", "state": "pass", "targets": ["R1.1", "C2.2"], "why": ""}]})
        self.assertEqual(text.splitlines(), ["net,coverage,targets,why", "/a,probe,R1.1 C2.2,",
                                             "/b,functional,,U1.A1: footprint not a target"])


if __name__ == "__main__":
    unittest.main()
