"""The board facts the export publishes (board/export/t1-main-board.facts.json), from what export_read.py reads out
of the board file with pcbnew. Pure Python.

Device frame (PCB-M-04, geometry.py): origin at the board centre, x across, y along, +y towards the top wall,
millimetres; KiCad draws the board centre at (100, 100) mm with its y down. z = 0 on the board's front face (F.Cu,
towards the display), +z towards the display, the board between z = -thickness and 0; a back part hangs below
-thickness. A part's box is its placed courtyard (the outline placement keeps clear, KLC F5.3), not its body; its
height is heights.py's (the 3D model, or the data sheet value that decides a height zone, with its source). The
STEP of the export carries the bodies.

A part "reaches" an edge when its box comes within EDGE_NEAR of the outline there: the edge parts (jacks, USB-C,
buttons, microSD, connectors at the edge) the case opens or relieves. A negative distance is an overhang past the
outline.
"""
import json
import re

SCHEMA = "opendap.board-facts/v1"
OX, OY = 100.0, 100.0          # geometry.py: KiCad's position of the board centre
EDGE_NEAR = 1.0                # mm: a box this close to the outline reaches that edge
ND = 4                         # decimals kept: 0.1 um, below every board grid


def _r(v):
    v = round(v, ND)
    return 0.0 if v == 0 else v


def to_device(p):
    return (_r(p[0] - OX), _r(OY - p[1]))


def box_to_device(b):
    """A KiCad box (x0, y0, x1, y1, y down) in the device frame (x0, y0, x1, y1, y up)."""
    return [_r(b[0] - OX), _r(OY - b[3]), _r(b[2] - OX), _r(OY - b[1])]


def z_range(side, height, thickness):
    if side == "front":
        return [0.0, _r(height)]
    return [_r(-thickness - height), _r(-thickness)]


def edges(box, outline):
    """{edge: distance mm} for each outline edge the box comes within EDGE_NEAR of (negative: past it)."""
    d = {"left": box[0] - outline[0], "bottom": box[1] - outline[1],
         "right": outline[2] - box[2], "top": outline[3] - box[3]}
    return {k: _r(v) for k, v in d.items() if v <= EDGE_NEAR}


def document(raw, sha256):
    outline = box_to_device(raw["outline"])
    t = raw["thickness"]
    parts, holes = [], []
    for f in sorted(raw["footprints"], key=lambda f: (f["ref"], f["fpid"])):
        box = box_to_device(f["courtyard"])
        h = f["height"]
        part = {
            "ref": f["ref"], "value": f["value"], "mpn": f["mpn"], "footprint": f["fpid"], "side": f["side"],
            "at": list(to_device(f["at"])), "rotation": _r(f["rot"]), "box": box,
            "height": None if h is None else _r(h), "height_source": f["height_source"],
            "z": None if h is None else z_range(f["side"], h, t),
            "edges": {} if f["ref"].startswith("H") and f["holes"] else edges(box, outline),
        }
        parts.append(part)
        for hole in f["holes"]:
            holes.append({"ref": f["ref"], "at": list(to_device(hole["at"])), "drill": _r(hole["drill"]),
                          "plated": bool(hole["plated"])})
    return {
        "schema": SCHEMA,
        "source": {"file": raw["board"] + ".kicad_pcb", "sha256": sha256},
        "frame": "device frame (PCB-M-04): origin at the board centre, +x across, +y towards the top wall; z = 0 on "
                 "the front face (F.Cu), +z towards the display; millimetres",
        "board": {"name": raw["board"], "outline": outline,
                  "size": [_r(outline[2] - outline[0]), _r(outline[3] - outline[1])],
                  "thickness": _r(t), "z": [_r(-t), 0.0]},
        "edge_near_mm": EDGE_NEAR,
        "holes": holes,
        "edge_parts": [{k: p[k] for k in ("ref", "mpn", "side", "at", "rotation", "box", "z", "edges")}
                       for p in parts if p["edges"]],
        "parts": parts,
    }


def dumps(doc):
    return json.dumps(doc, indent=1, sort_keys=True) + "\n"


STAMP = "2026-01-01T00:00:00"
_FILE_NAME = re.compile(r"FILE_NAME\('([^']*)','[^']*'")


def stable_step(text):
    """kicad-cli's STEP text with the export time in FILE_NAME fixed, so a rerun on the same board gives the same
    bytes."""
    return _FILE_NAME.sub(lambda m: "FILE_NAME('%s','%s'" % (m.group(1), STAMP), text, count=1)
