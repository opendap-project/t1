"""The strips' paste apertures on the stencil the fab notes name: tools' stencil check (odw pcb stencil) at the
pinned tag passes every aperture at the notes' thickness and the area-ratio floor."""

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
import env  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))


def notes_thickness():
    """The stencil thickness the fab notes state (the Assembly note's "stencil <t> mm")."""
    with open(os.path.join(ROOT, "fab-notes.toml"), "rb") as fh:
        notes = tomllib.load(fh)["note"]
    found = [float(m.group(1)) for n in notes for m in [re.search(r"stencil ([0-9.]+) mm", n["text"])] if m]
    assert len(found) == 1, found
    return found[0]


class Stencil(unittest.TestCase):
    def test_every_aperture_releases_at_the_notes_thickness(self):
        t = notes_thickness()
        # the script itself: tools v0.5.85's odw-pcb wrapper runs it with -P, which hides its own folder's step.py
        script = os.path.join(env.tools_dir(), "electronics", "pcb", "stencil", "stencil.py")
        for side in ("left", "right"):
            r = subprocess.run([sys.executable, script, "--thickness", str(t), "--json",
                                os.path.join(ROOT, side, "side-key-%s.kicad_pcb" % side)],
                               capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
            self.assertEqual(r.returncode, 0, side + ": " + r.stdout[-2000:] + r.stderr[-2000:])
            d = json.loads(r.stdout)
            self.assertGreater(d["apertures"], 0, side)
            self.assertEqual(d["fail"], 0, side)


if __name__ == "__main__":
    unittest.main()
