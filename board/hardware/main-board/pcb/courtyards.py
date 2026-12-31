"""Courtyards by IPC-7351 density level (placement v1 decision 18).

The board's chip resistors and capacitors use KiCad's stock lands, whose courtyards sit 0.25 mm
or more outside the land (IPC-7351 nominal, level B). From 0603 up, the board takes density
level C (least): the courtyard is the land and body grown by 0.1 mm, "for miniature devices ...
highest component packing density" (IPC Review, January 2005, Fig. 1: courtyard excess A 0.5,
B 0.25, C 0.1 mm for chips 0603 and larger). The lands, body, silk and model stay as KiCad draws
them; only the courtyard changes. Two neighbours at level C stand 0.2 mm apart, pad to pad: the
assembler confirms that spacing in its DFM review (UNVERIFIED).

The generator writes these lands into the project library (`T1_Main_Board:<stock name>`,
generator/localparts.py) from the installed KiCad library, and the parts catalog points the
chips at them (generator/parts.py), so the board, the schematic and the library carry one
courtyard. Pure Python.
"""

from __future__ import annotations

import math
import re

GRID = 0.01                 # courtyard on the 0.01 mm grid, as libs' kigen draws its own
LEVEL_C_EXCESS = 0.1        # IPC-7351 level C, chips >= 0603 (IPC Review Jan 2005, Fig. 1)
LEVEL_C = re.compile(r"^(Resistor_SMD|Capacitor_SMD|Inductor_SMD):(R|C|L)_(0603_1608|0805_2012|1206_3216|1210_3225)Metric$")
LOCAL_LIB = "T1_Main_Board"

_NUM = r"(-?[0-9.]+)"
_PAD = re.compile(r'\(pad "[^"]*" smd \w+\s*\(at ' + _NUM + " " + _NUM + r"\)\s*\(size " + _NUM + " " + _NUM + r"\)")
_RECT = re.compile(r"\(fp_rect\s*\(start " + _NUM + " " + _NUM + r"\)\s*\(end " + _NUM + " " + _NUM +
                   r"\)\s*\(stroke\s*\(width [0-9.]+\)\s*\(type \w+\)\s*\)\s*\(fill \w+\)\s*\(layer \"([^\"]+)\"\)")


def policy(fpid: str):
    """The courtyard excess in mm the board draws for this stock footprint, or None (the library's)."""
    return LEVEL_C_EXCESS if LEVEL_C.match(fpid or "") else None


def board_fpid(fpid: str) -> str:
    """The footprint the board uses: a stock chip under the level C policy comes from the project
    library under its stock name; every other footprint is used as it is."""
    return LOCAL_LIB + ":" + fpid.split(":", 1)[1] if policy(fpid) is not None else fpid


def grown(box, excess):
    """A box (x0, y0, x1, y1) grown by `excess` on every side, rounded outward to the grid."""
    def out(v, sgn):
        k = v / GRID
        return round((math.floor(k + 1e-6) if sgn < 0 else math.ceil(k - 1e-6)) * GRID, 4)
    return [out(box[0] - excess, -1), out(box[1] - excess, -1), out(box[2] + excess, 1), out(box[3] + excess, 1)]


def _num(v):
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def level_c(text: str, excess: float = LEVEL_C_EXCESS) -> str:
    """A stock two-terminal chip land (.kicad_mod text, KiCad 10 format) with its courtyard redrawn
    at `excess` around the pads and the fabrication body (outline centre lines). Raises when the
    land is not the expected shape: rotation-free SMD pads, one courtyard and one body rectangle."""
    box = None
    for x, y, w, h in ((float(a) for a in m) for m in _PAD.findall(text)):
        b = [x - w / 2, y - h / 2, x + w / 2, y + h / 2]
        box = b if box is None else [min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3])]
    rects = {layer: m for m in _RECT.finditer(text) for layer in [m.group(5)]}
    if box is None or "F.CrtYd" not in rects or "F.Fab" not in rects or len(_RECT.findall(text)) != 2:
        raise ValueError("not a stock two-terminal chip land")
    fab = [float(rects["F.Fab"].group(i)) for i in range(1, 5)]
    box = [min(box[0], fab[0]), min(box[1], fab[1]), max(box[2], fab[2]), max(box[3], fab[3])]
    cy = grown(box, excess)
    m = rects["F.CrtYd"]
    old = [float(m.group(i)) for i in range(1, 5)]
    if (cy[2] - cy[0]) * (cy[3] - cy[1]) >= (old[2] - old[0]) * (old[3] - old[1]):
        raise ValueError("level C courtyard not smaller than the library's")
    seg = m.group(0)
    seg = seg.replace("(start %s %s)" % (m.group(1), m.group(2)), "(start %s %s)" % (_num(cy[0]), _num(cy[1])), 1)
    seg = seg.replace("(end %s %s)" % (m.group(3), m.group(4)), "(end %s %s)" % (_num(cy[2]), _num(cy[3])), 1)
    out = text[:m.start()] + seg + text[m.end():]
    out = re.sub(r'\(generator "[^"]*"\)', '(generator "t1-main-board-generator")', out, count=1)
    out = re.sub(r'\(descr "([^"]*)"\)', lambda d: '(descr "%s; courtyard at IPC-7351 level C, %s mm (T1 main board, '
                 'placement v1 decision 18)")' % (d.group(1), _num(excess)), out, count=1)
    return out
