"""Read what the board export publishes out of the board file, with pcbnew (KiCad's Python 3.9): the outline, the
thickness, and each footprint's reference, part number, side, position, rotation, placed courtyard box, holes and
3D models (heights.py takes the height from them on the host Python, export.py). Writes the raw JSON.

    python3 export_read.py BOARD.kicad_pcb OUT.json     (KiCad's Python, ODAP_LIBS_DIR set)
"""
import json
import os
import sys

import pcbnew



def _box(b):
    return [pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()), pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom())]


def _field(fp, name):
    """A footprint field's text, "" when the footprint has none (KiCad 9 and 10 have no GetFieldByName)."""
    for f in fp.GetFields():
        if f.GetName() == name:
            return f.GetText()
    return ""


def footprint(fp):
    back = fp.GetLayer() == pcbnew.B_Cu
    if hasattr(fp, "BuildCourtyardCaches"):   # a board file KiCad has not checked has no courtyard cache yet
        fp.BuildCourtyardCaches()
    cy = fp.GetCourtyard(pcbnew.B_CrtYd if back else pcbnew.F_CrtYd)
    if cy.OutlineCount():
        court = _box(cy.BBox())
    else:  # no courtyard drawn: the pads grown by 0.25 mm (fpgeom.py's rule)
        pads = list(fp.Pads())
        b = pads[0].GetBoundingBox()
        for p in pads[1:]:
            b.Merge(p.GetBoundingBox())
        court = [v + d for v, d in zip(_box(b), (-0.25, -0.25, 0.25, 0.25))]
    holes = []
    for p in fp.Pads():
        if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) and fp.GetReference().startswith(("H", "DH")):
            pos = p.GetPosition()
            holes.append({"at": [pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)],
                          "drill": pcbnew.ToMM(min(p.GetDrillSize().x, p.GetDrillSize().y)),
                          "slot": [pcbnew.ToMM(p.GetDrillSize().x), pcbnew.ToMM(p.GetDrillSize().y)]
                          if p.GetDrillSize().x != p.GetDrillSize().y else None,
                          "plated": p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH})
    fpid = fp.GetFPIDAsString()
    mpn = _field(fp, "MPN")
    geom = {"models": [{"file": m.m_Filename, "offset_z": m.m_Offset.z, "scale_z": m.m_Scale.z,
                        "rot_x": m.m_Rotation.x, "rot_y": m.m_Rotation.y} for m in fp.Models() if m.m_Show]}
    pos = fp.GetPosition()
    return {"ref": fp.GetReference(), "value": fp.GetValue(), "mpn": mpn, "fpid": fpid,
            "side": "back" if back else "front", "at": [pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)],
            "rot": fp.GetOrientationDegrees(), "courtyard": court, "geom": geom, "holes": holes}


def outline(board):
    """The Edge.Cuts outline's box, from the shapes' geometry (their stroke width left out)."""
    xs, ys = [], []
    for d in board.GetDrawings():
        if d.GetLayer() != pcbnew.Edge_Cuts:
            continue
        if d.GetShape() in (pcbnew.SHAPE_T_RECT, pcbnew.SHAPE_T_SEGMENT):
            pts = [d.GetStart(), d.GetEnd()]
        else:
            b = d.GetBoundingBox()
            w = d.GetWidth() // 2
            pts = [pcbnew.VECTOR2I(b.GetLeft() + w, b.GetTop() + w), pcbnew.VECTOR2I(b.GetRight() - w, b.GetBottom() - w)]
        xs += [pcbnew.ToMM(p.x) for p in pts]
        ys += [pcbnew.ToMM(p.y) for p in pts]
    return [min(xs), min(ys), max(xs), max(ys)]


def corner_radius(board):
    """The Edge.Cuts outline's corner radius: the smallest of its arcs' radii (0 for square corners)."""
    radii = [pcbnew.ToMM(d.GetRadius()) for d in board.GetDrawings()
             if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_ARC]
    return round(min(radii), 4) if radii else 0.0


def main():
    path, out = sys.argv[1], sys.argv[2]
    board = pcbnew.LoadBoard(path)
    raw = {"board": os.path.splitext(os.path.basename(path))[0],
           "thickness": pcbnew.ToMM(board.GetDesignSettings().GetBoardThickness()),
           "outline": outline(board),
           "corner_radius": corner_radius(board),
           "footprints": [footprint(fp) for fp in board.GetFootprints()]}
    with open(out, "w") as fh:
        json.dump(raw, fh, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
