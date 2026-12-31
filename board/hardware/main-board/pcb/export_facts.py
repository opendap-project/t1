"""The board facts the export publishes (board/export/t1-main-board.facts.json), from what export_read.py reads out
of the board file with pcbnew. Pure Python.

Device frame (PCB-M-04, geometry.py): origin at the board centre, x across, y along, +y towards the top wall,
millimetres; KiCad draws the board centre at (100, 100) mm with its y down. z = 0 on the board's front face (F.Cu,
towards the display), +z towards the display, the board between z = -thickness and 0; a back part hangs below
-thickness. A part's box is its placed courtyard (the outline placement keeps clear, KLC F5.3), not its body; its
height is heights.py's (the 3D model, or the data sheet value that decides a height zone, with its source). The
STEP of the export carries the bodies. For an edge part whose body overhangs the outline (a jack, the USB-C, a
button), the courtyard can stop short of the body: the case side takes the body at the edge from the STEP.
A part's rotation is KiCad's orientation as drawn (degrees), for a back part too: not mirrored to the front view.

The thickness is the stack-up's nominal value; thickness_range adds the fab's +-0.10 mm (PCB-S-01, stack-up §1).
"step" places the STEP against the board: kicad-cli's board body is the dielectric and inner copper only (body_z,
z = 0 at its back), the outer copper and mask lie outside it (back_face_z is the board's back face), and each model is
seated KICAD_SEAT beyond the outer layers (seat_z), as kicad-cli 10.0.7 draws it.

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
THICKNESS_TOL = 0.10           # mm, the fab's board thickness tolerance (PCB-S-01, stack-up §1)
KICAD_SEAT = 0.030             # mm, kicad-cli 10.0.7: a model's seat beyond the outer copper and mask (measured)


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
            "edges": {} if f["ref"].startswith(("H", "DH")) and f["holes"] else edges(box, outline),
        }
        parts.append(part)
        for hole in f["holes"]:
            h = {"ref": f["ref"], "at": list(to_device(hole["at"])), "drill": _r(hole["drill"]),
                 "plated": bool(hole["plated"])}
            if hole.get("slot"):
                h["slot"] = [_r(v) for v in hole["slot"]]    # an oblong drill, x and y (a datum slot)
            holes.append(h)
    return {
        "schema": SCHEMA,
        "source": {"file": raw["board"] + ".kicad_pcb", "sha256": sha256},
        "frame": "device frame (PCB-M-04): origin at the board centre, +x across, +y towards the top wall; z = 0 on "
                 "the front face (F.Cu), +z towards the display; millimetres",
        "board": {"name": raw["board"], "outline": outline, "corner_radius_mm": _r(raw.get("corner_radius", 0.0)),
                  "size": [_r(outline[2] - outline[0]), _r(outline[3] - outline[1])],
                  "thickness": _r(t), "thickness_range": [_r(t - THICKNESS_TOL), _r(t + THICKNESS_TOL)],
                  "z": [_r(-t), 0.0]},
        "step": step_frame(t, raw["outer"]),
        "edge_near_mm": EDGE_NEAR,
        "holes": holes,
        "edge_parts": [{k: p[k] for k in ("ref", "mpn", "side", "at", "rotation", "box", "z", "edges")}
                       for p in parts if p["edges"]],
        "parts": parts,
    }


def step_frame(t, outer):
    """Where the STEP's board and models sit, in the STEP's own z (z = 0 at the back of kicad-cli's board body)."""
    body = t - outer["front"] - outer["back"]
    return {"body_z": [0.0, _r(body)], "back_face_z": _r(-outer["back"]), "front_face_z": _r(body + outer["front"]),
            "seat_z": {"front": _r(body + outer["front"] + KICAD_SEAT), "back": _r(-outer["back"] - KICAD_SEAT)},
            "source": "kicad-cli 10.0.7, measured on the T1 board's STEP"}


def dumps(doc):
    return json.dumps(doc, indent=1, sort_keys=True) + "\n"


STAMP = "2026-01-01T00:00:00"
_FILE_NAME = re.compile(r"FILE_NAME\('([^']*)','[^']*'")


def stable_step(text):
    """kicad-cli's STEP text with the export time in FILE_NAME fixed, so a rerun on the same board gives the same
    bytes."""
    return _FILE_NAME.sub(lambda m: "FILE_NAME('%s','%s'" % (m.group(1), STAMP), text, count=1)
