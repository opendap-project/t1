"""Read every footprint's placement for route_scope.py, with KiCad's Python (pcbnew).

    route_scope_read.py BOARD OUT.json

Writes [{"ref", "at", "rot", "layer", "box", "pads": [{"number", "net", "box"}]}] in millimetres: the box is the
courtyard on the part's side joined with its lands' boxes.
"""

from __future__ import annotations

import json
import sys

import pcbnew


def _box(b):
    return [pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()), pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom())]


def _join(a, b):
    return [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]


def part(fp):
    back = fp.GetLayer() == pcbnew.B_Cu
    pads = [{"number": p.GetNumber(), "net": p.GetNetname(), "box": _box(p.GetBoundingBox())} for p in fp.Pads()]
    pos = fp.GetPosition()
    at = [pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)]
    box = at + at
    cy = fp.GetCourtyard(pcbnew.B_CrtYd if back else pcbnew.F_CrtYd)
    if cy.OutlineCount():
        box = _join(box, _box(cy.BBox()))
    for p in pads:
        box = _join(box, p["box"])
    return {"ref": fp.GetReference(), "at": at, "rot": fp.GetOrientationDegrees(), "layer": fp.GetLayer(),
            "box": box, "pads": pads}


def main():
    board = pcbnew.LoadBoard(sys.argv[1])
    for fp in board.GetFootprints():
        fp.BuildCourtyardCaches()
    with open(sys.argv[2], "w") as fh:
        json.dump([part(fp) for fp in board.GetFootprints()], fh)


if __name__ == "__main__":
    main()
