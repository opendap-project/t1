"""The committed board's silk is what tools' odw pcb silk (at the pinned tag) leaves: build.py runs it last."""

import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
for _k in [k for k in os.environ if k.startswith("GIT_")]:   # tests never inherit a hook's GIT_* (HL-64)
    del os.environ[_k]
import build  # noqa: E402


class Silk(unittest.TestCase):
    def test_board_silk_is_current(self):
        r = subprocess.run(build.silk_cmd(build.BOARD) + ["--check"], capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
