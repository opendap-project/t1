"""Write the planes of stage S0 (planes.py) into the board, with KiCad's Python (pcbnew).

    planes_write.py PLANES.json BOARD

PLANES.json is planes.planes(), written by build.py (geometry reads TOML with Python 3.11; pcbnew's
Python is 3.9). Removes every copper zone the stage owns (named after a plane in PLANES.json) and adds each plane again, so a
rerun gives the same board; fills nothing (the route stage fills every zone at its end).
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import uuid

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kicad_write import P, lid, mm  # noqa: E402

PLANES_NS = uuid.UUID("8e4f6a0c-2b7d-4f3e-a1c9-5b6d7e8f9a01")


def rect_poly(r):
    ps = pcbnew.SHAPE_POLY_SET()
    ps.NewOutline()
    x0, y0, x1, y1 = r
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ps.Append(P(x, y))
    return ps


def shape(ops):
    ps = pcbnew.SHAPE_POLY_SET()
    for op, r in ops:
        if op == "add":
            ps.BooleanAdd(rect_poly(r))
        else:
            ps.BooleanSubtract(rect_poly(r))
    ps.Simplify()
    return ps


def main():
    with open(sys.argv[1], "rb") as fh:
        raw = fh.read()
    plane_list = json.loads(raw)
    # reproducible UUIDs (KiCad writes zones in UUID order): each plane's from its name and layer, so a change
    # to one plane leaves the others' UUIDs, and the file's order, as they were; the seed covers the rest
    pcbnew.KIID.SeedGenerator(int.from_bytes(hashlib.sha256(raw).digest()[:4], "big") or 1)
    path = sys.argv[2]
    board = pcbnew.LoadBoard(path)
    names = {p["name"] for p in plane_list}
    for z in list(board.Zones()):
        if not z.GetIsRuleArea() and z.GetZoneName() in names:
            board.Remove(z)
    nets = board.GetNetsByName()
    for p in plane_list:
        z = pcbnew.ZONE(board)
        z.SetLayer(lid(board, p["layer"]))
        z.SetNet(nets[p["net"]])
        z.SetZoneName(p["name"])
        z.SetAssignedPriority(p["priority"])
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetMinThickness(mm(0.1))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.Outline().Append(shape(p["ops"]))
        z.SetUuid(pcbnew.KIID(str(uuid.uuid5(PLANES_NS, "plane|%s|%s" % (p["name"], p["layer"])))))
        board.Add(z)
    pcbnew.SaveBoard(path, board, True)  # the board only: the project file is the generator's
    print("planes: %d" % len(names))


if __name__ == "__main__":
    main()
