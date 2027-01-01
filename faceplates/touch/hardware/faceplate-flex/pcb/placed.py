"""The faceplate flex as placed in the device (touch ADR 0005), for the interference set and the figures: the flat
export (t1-touch-faceplate-flex.step, L2 at z 0) with the foot and the neck at the gap's level, and the arm north of
its S-bend and the head lifted to the seat's, their parts with them. The levels and the rise come from flex.toml
[z] through pcb/zbudget.py levels(), the body's thickness from its stack's flex row (kicad-cli draws the dielectric
alone, 0.065 mm; the parts rise with the difference); the fold is drawn as a step where the rise ends (the S-bend is 0.378 mm over
1.56 mm, inside the frame's channel). FreeCAD writes it, on one OCC thread.

    python3 faceplates/touch/hardware/faceplate-flex/pcb/placed.py      # export/t1-touch-faceplate-flex-placed.step
"""

# SPDX-FileCopyrightText: 2027 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zbudget  # noqa: E402  the levels

ROOT = os.path.dirname(HERE)
COMPONENT = os.path.normpath(os.path.join(ROOT, "..", ".."))
EXPORT = os.path.join(COMPONENT, "export")
FLAT = os.path.join(EXPORT, "t1-touch-faceplate-flex.step")
NAME = "t1-touch-faceplate-flex-placed.step"
REPO = os.path.normpath(os.path.join(COMPONENT, "..", ".."))
OCC_CAP = os.path.join(REPO, "case", "cad", "occ_threads.py")      # one OCC thread
FREECADCMD = os.environ.get("FREECADCMD", "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd")
STAMP = "2027-01-01T00:00:00"

# Run inside FreeCAD: the flex body (the solid with the largest plan) is cut where the lifted boxes meet it, the
# parts whose centre lies in them lift whole, and the whole goes up to the gap's level.
WRITER = r'''
import json, os, Part, FreeCAD as App
a = json.load(open(os.environ["PLACED_ARGS"]))
shape = Part.read(a["flat"])
solids = shape.Solids
body = max(solids, key=lambda s: s.BoundBox.XLength * s.BoundBox.YLength)
# kicad-cli draws the body as the dielectric alone; the flex is drawn at its whole stack's thickness, its parts on it
base = min((f for f in body.Faces if abs(f.BoundBox.ZMax - body.BoundBox.ZMin) < 1e-6), key=lambda f: -f.Area)
thick = base.extrude(App.Vector(0, 0, a["thickness"]))
rise = App.Vector(0, 0, a["thickness"] - body.BoundBox.ZLength)
boxes = [Part.makeBox(x1 - x0, y1 - y0, 20.0, App.Vector(x0, y0, -10.0)) for x0, y0, x1, y1 in a["lifted"]]
region = boxes[0].fuse(boxes[1:]).removeSplitter() if len(boxes) > 1 else boxes[0]
up = App.Vector(0, 0, a["lift"])
out = []
for s in solids:
    if s.isSame(body):
        hi, lo = thick.common(region), thick.cut(region)
        hi.translate(up)
        out += [lo, hi]
        continue
    c = s.BoundBox.Center
    inside = any(x0 <= c.x <= x1 and y0 <= c.y <= y1 for x0, y0, x1, y1 in a["lifted"])
    t = s.copy()
    t.translate(rise)
    if inside:
        t.translate(up)
    out.append(t)
placed = Part.makeCompound(out)
placed.translate(App.Vector(0, 0, a["z"]))
placed.exportStep(a["out"])
json.dump({"solids": len(placed.Solids), "zmin": placed.BoundBox.ZMin, "zmax": placed.BoundBox.ZMax},
          open(a["props"], "w"))
'''


def args(data=None):
    """The FreeCAD writer's inputs: the gap's L2 level, the lift and the lifted boxes (device frame)."""
    data = data or zbudget.load()
    lv = zbudget.levels(data)
    p = data["pcb"]
    ax0, _, ax1, _ = p["arm"]
    hx0, hy0, hx1, hy1 = p["head"]
    far = 1.0                            # past the outline, so the boxes take its whole width
    bx = p["bend_centre"][0]             # the arm's inside corner curves round H1 east of ax1, up to H1's x
    lifted = [[ax0 - far, lv["rise_end_y"], max(ax1, bx), hy1 + far], [hx0 - far, hy0, hx1 + far, hy1 + far]]
    flex = next(s for s in data["z"]["gap"]["stack"] if s["name"] == "flex")
    return {"z": lv["gap_l2"], "lift": lv["lift"], "lifted": lifted, "thickness": -flex["mm"]}


def write(out=os.path.join(EXPORT, NAME)):
    with tempfile.TemporaryDirectory() as tmp:
        spec = dict(args(), flat=FLAT, out=os.path.join(tmp, "placed.step"), props=os.path.join(tmp, "props.json"))
        with open(os.path.join(tmp, "args.json"), "w") as fh:
            json.dump(spec, fh)
        with open(os.path.join(tmp, "writer.py"), "w") as fh:
            fh.write(WRITER)
        env = dict(os.environ, PLACED_ARGS=os.path.join(tmp, "args.json"))
        cmd = ["nice", "-n", "10", FREECADCMD, "-c",
               "exec(open(%r).read()); exec(open(%r).read())" % (OCC_CAP, os.path.join(tmp, "writer.py"))]
        r = subprocess.run(cmd, capture_output=True, text=True, env=env)
        if r.returncode != 0 or not os.path.exists(spec["props"]):
            sys.stderr.write(r.stdout[-2000:] + r.stderr[-2000:])
            raise SystemExit("placed: the FreeCAD writer failed")
        props = json.load(open(spec["props"]))
        with open(spec["out"], encoding="utf-8") as fh:
            text = fh.read()
    text = re.sub(r"FILE_NAME\('[^']*','[^']*'", "FILE_NAME('%s','%s'" % (NAME, STAMP), text, count=1)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(text)
    return props


def main():
    props = write()
    print("placed: faceplates/touch/export/%s (%d solids, z %.3f to %.3f)"
          % (NAME, props["solids"], props["zmin"], props["zmax"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
