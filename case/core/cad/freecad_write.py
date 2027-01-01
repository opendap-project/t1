"""Build the case core from its plan with FreeCAD (run by freecadcmd from build.py; FreeCAD 1.1).

The plan's features are applied in order, as its checks read them: an "add" fuses its solid, a "cut" removes it.
Writes the STEP (one body) and a JSON with the volume, the centre of mass and the bounding box.

    CASE_PLAN=plan.json CASE_STEP=out.step CASE_PROPS=props.json freecadcmd -c "exec(open('freecad_write.py').read())"
"""
import json
import os

import FreeCAD  # noqa: F401  (freecadcmd)
import Part
from FreeCAD import Vector


def solid(f):
    z0, z1 = f["z"]
    h = z1 - z0
    k = f["kind"]
    if k == "box":
        b = f["box"]
        r = f.get("radius_yz", 0.0)
        if r > 0 and abs(r - h / 2) < 1e-6 and b[3] - b[1] >= h - 1e-6:
            # a wall opening's outline rounded full at its ends: a disc, or a capsule along y (two cylinders along x
            # and the box between them), drawn exactly rather than as a fillet
            ax, zc = Vector(1, 0, 0), z0 + r
            ends = [Part.makeCylinder(r, b[2] - b[0], Vector(b[0], y, zc), ax) for y in (b[1] + r, b[3] - r)]
            s = ends[0]
            if b[3] - b[1] - 2 * r > 1e-6:
                s = s.fuse([ends[1], Part.makeBox(b[2] - b[0], b[3] - b[1] - 2 * r, h, Vector(b[0], b[1] + r, z0))])
            return s.removeSplitter()
        s = Part.makeBox(b[2] - b[0], b[3] - b[1], h, Vector(b[0], b[1], z0))
        if r > 0:                          # its edges along x rounded
            along_x = [e for e in s.Edges if abs(e.Vertexes[0].Point.x - e.Vertexes[1].Point.x) > 1e-6]
            s = s.makeFillet(min(r, (b[3] - b[1]) / 2 - 1e-3, h / 2 - 1e-3), along_x)
        return s
    if k == "cyl":
        return Part.makeCylinder(f["r"], h, Vector(f["at"][0], f["at"][1], z0))
    if k == "rrect":
        w, d = f["size"]
        s = Part.makeBox(w, d, h, Vector(-w / 2, -d / 2, z0))
        r = f["radius"]
        if r > 0:
            vertical = [e for e in s.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1e-6]
            s = s.makeFillet(r, vertical)
        return s
    raise ValueError(k)


def build(plan):
    shape = None
    for f in plan["features"]:
        s = solid(f)
        if f["op"] == "add":
            shape = s if shape is None else shape.fuse(s)
        else:
            shape = shape.cut(s)
    shape = shape.removeSplitter()
    return shape


def main():
    with open(os.environ["CASE_PLAN"]) as fh:
        plan = json.load(fh)
    shape = build(plan)
    solids = shape.Solids
    shape.exportStep(os.environ["CASE_STEP"])
    bb = shape.BoundBox
    vol = sum(x.Volume for x in solids)
    com = Vector(0, 0, 0)
    for x in solids:
        com = com + x.CenterOfMass * (x.Volume / vol)
    props = {"solids": len(solids), "volume_mm3": round(vol, 1),
             "solid_volumes_mm3": sorted((round(x.Volume, 1) for x in solids), reverse=True),
             "center_of_mass_mm": [round(com.x, 3), round(com.y, 3), round(com.z, 3)],
             "bound_box_mm": [round(v, 3) for v in (bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax)],
             "valid": shape.isValid()}
    with open(os.environ["CASE_PROPS"], "w") as fh:
        json.dump(props, fh, indent=1, sort_keys=True)


main()
