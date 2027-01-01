"""The case's FreeCAD builds hold OpenCASCADE to one thread (case/cad/occ_threads.py, exec'd before each writer)."""
import os
import re
import subprocess
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
CAP = os.path.join(REPO, "case", "cad", "occ_threads.py")
FREECADCMD = os.environ.get("FREECADCMD", "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd")


class Builds(unittest.TestCase):
    def test_every_build_runs_the_cap_first(self):
        for part in ("core", "speaker-box", "back-cover", "pocket-floor"):
            with open(os.path.join(REPO, "case", part, "cad", "build.py")) as fh:
                src = fh.read()
            self.assertIn('"cad", "occ_threads.py")', src, part)
            self.assertTrue(re.search(r'exec\(open\(%r\)\.read\(\)\); exec\(open\(%r\)\.read\(\)\)" % \(OCC_CAP,', src),
                            part)


@unittest.skipUnless(os.access(FREECADCMD, os.X_OK), "no freecadcmd")
class FreeCAD(unittest.TestCase):
    def test_the_pool_is_sized(self):
        code = "exec(open(%r).read()); print('capped', occ_threads(1))" % CAP
        r = subprocess.run(["nice", "-n", "10", FREECADCMD, "-c", code], capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr[-500:])
        self.assertIn("capped True", r.stdout)
        self.assertNotIn("could not be sized", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
