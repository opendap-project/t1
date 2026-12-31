"""Build the speaker box's body from its plan with FreeCAD (run by freecadcmd from build.py; FreeCAD 1.1).

The plan's features are applied in order: an "add" fuses its solid, a "cut" removes it. The back chamber is the union
of the features marked "air" less the body, the speaker and the front volume with its duct. Writes the body's STEP and a JSON with its volume, centre
of mass, bounding box and the chamber's volume.

    BOX_PLAN=plan.json BOX_STEP=out.step BOX_PROPS=props.json freecadcmd -c "exec(open('freecad_write.py').read())"
"""
import json
import os

import FreeCAD  # noqa: F401  (freecadcmd)
import Part
from FreeCAD import Vector


def solid(f):
    z0, z1 = f["z"]
    h = z1 - z0
    if f["kind"] == "cyl":
        return Part.makeCylinder(f["r"], h, Vector(f["at"][0], f["at"][1], z0))
    b = f["box"]
    s = Part.makeBox(b[2] - b[0], b[3] - b[1], h, Vector(b[0], b[1], z0))
    r = f.get("radius", 0)
    if r > 0:
        vertical = [e for e in s.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1e-6]
        s = s.makeFillet(r, vertical)
    return s


def main():
    with open(os.environ["BOX_PLAN"]) as fh:
        plan = json.load(fh)
    body = None
    air = None
    front = None
    for f in plan["features"]:
        s = solid(f)
        if f["op"] == "add":
            body = s if body is None else body.fuse(s)
        else:
            body = body.cut(s)
        if f.get("air"):
            air = s if air is None else air.fuse(s)
        if f.get("front"):
            front = s if front is None else front.fuse(s)
    body = body.removeSplitter()
    sp = plan["parts"]["speaker"]
    speaker = Part.makeBox(sp[3] - sp[0], sp[4] - sp[1], sp[5] - sp[2], Vector(sp[0], sp[1], sp[2]))
    air = air.cut(body).cut(speaker).cut(front)
    body.exportStep(os.environ["BOX_STEP"])
    bb = body.BoundBox
    vol = body.Volume
    solids = body.Solids
    com = Vector(0, 0, 0)
    for x in solids:
        com = com + x.CenterOfMass * (x.Volume / vol)
    props = {"solids": len(solids), "solid_volumes_mm3": sorted((round(x.Volume, 1) for x in solids), reverse=True), "volume_mm3": round(vol, 1), "air_mm3": round(air.Volume, 1),
             "center_of_mass_mm": [round(com.x, 3), round(com.y, 3), round(com.z, 3)],
             "bound_box_mm": [round(v, 3) for v in (bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax)],
             "valid": body.isValid()}
    with open(os.environ["BOX_PROPS"], "w") as fh:
        json.dump(props, fh, indent=1, sort_keys=True)


main()
