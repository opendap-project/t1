"""probe.toml: tools' odw pcb probe, at the pinned tag, finds every land of every net of each strip reachable by the
bare flex's flying probe (FFX-34, FFX-35): over the opposite face's stiffener, out of the bend margins."""

import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
for _k in [k for k in os.environ if k.startswith("GIT_")]:   # tests never inherit a hook's GIT_* (HL-64)
    del os.environ[_k]
import env  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))


class Probe(unittest.TestCase):
    def test_every_net_reaches_the_probe(self):
        for side in ("left", "right"):
            board = os.path.join(ROOT, side, "side-key-%s.kicad_pcb" % side)
            r = subprocess.run([os.path.join(env.tools_dir(), "electronics", "bin", "odw-pcb"), "probe", "--json",
                                "--config", os.path.join(ROOT, "probe.toml"), board],
                               capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
            self.assertEqual(r.returncode, 0, side + ": " + r.stdout[-2000:] + r.stderr[-2000:])
            d = json.loads(r.stdout)
            self.assertGreater(d["nets"], 1, side)
            self.assertEqual(d["fail"], 0, side)


if __name__ == "__main__":
    unittest.main()
