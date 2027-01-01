#!/usr/bin/env python3
"""The speaker module's board facts (opendap.board-facts/v1, the part tools' panel plan reads): the outline and its
corner radius, and every part's reference, side and placed courtyard box, in the board-facts frame (origin at the
board centre, +y towards the top edge), read from speaker-module.kicad_pcb with tools' S-expression model.

Usage:
    python3 board/hardware/speaker-module/pcb/facts.py [--check]

Writes speaker-module.facts.json beside the board, which ../panel.toml reads; --check exits 1 when the committed file
is not what the board gives. Pure Python, no KiCad; tools at the tag board/component.toml pins (hardware/consumes.py).
"""

from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
BOARD = os.path.join(PROJECT, "speaker-module.kicad_pcb")
OUT = os.path.join(PROJECT, "speaker-module.facts.json")
sys.path.insert(0, os.path.join(PROJECT, ".."))
import consumes  # noqa: E402  board/hardware: the pinned checkouts

sys.path.insert(0, os.path.join(consumes.dir("tools"), "core", "kicad"))
from sexpr import kid, kids, parse, val  # noqa: E402


def r4(v):
    return round(v + 0.0, 4)


def _pt(node, name):
    k = kid(node, name)
    return (float(k[1]), float(k[2])) if k else None


def edge_box(tree):
    """The Edge.Cuts shapes' bounding box (KiCad frame, y down), and the smallest arc radius (0 without arcs)."""
    pts, radii = [], []
    for s in tree[1:]:
        if isinstance(s, list) and s and s[0] in ("gr_line", "gr_arc", "gr_rect") and val(s, "layer") == "Edge.Cuts":
            ends = [p for p in (_pt(s, "start"), _pt(s, "end"), _pt(s, "mid")) if p]
            pts += ends
            if s[0] == "gr_arc":
                radii.append(_radius(*ends))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys)), (min(radii) if radii else 0.0)


def _radius(a, b, m):
    """The radius of the circle through three points."""
    ax, ay = a
    bx, by = b
    cx, cy = m
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    return math.hypot(ax - ux, ay - uy)


def _court_points(fp):
    """The courtyard's outline points in the footprint's own frame."""
    out = []
    for s in fp[1:]:
        if not (isinstance(s, list) and s and "CrtYd" in (val(s, "layer") or "")):
            continue
        if s[0] == "fp_circle":
            (cx, cy), (ex, ey) = _pt(s, "center"), _pt(s, "end")
            r = math.hypot(ex - cx, ey - cy)
            out += [(cx - r, cy - r), (cx + r, cy + r), (cx - r, cy + r), (cx + r, cy - r)]
        elif s[0] in ("fp_rect", "fp_line"):
            out += [_pt(s, "start"), _pt(s, "end")]
    return out


def part(fp, centre):
    """A footprint's facts: reference, side and its courtyard's box placed on the board (board-facts frame)."""
    at = kid(fp, "at")
    x, y = float(at[1]), float(at[2])
    a = math.radians(float(at[3])) if len(at) > 3 else 0.0
    ref = next(p[2] for p in kids(fp, "property") if p[1] == "Reference")
    placed = []
    for px, py in _court_points(fp):
        # KiCad: a footprint angle turns counter-clockwise on screen (y down)
        qx = x + px * math.cos(a) + py * math.sin(a)
        qy = y - px * math.sin(a) + py * math.cos(a)
        placed.append((qx - centre[0], centre[1] - qy))
    xs, ys = [p[0] for p in placed], [p[1] for p in placed]
    side = "back" if val(fp, "layer") == "B.Cu" else "front"
    return {"ref": ref, "side": side, "box": [r4(min(xs)), r4(min(ys)), r4(max(xs)), r4(max(ys))]}


def document(board=BOARD):
    with open(board, encoding="utf-8") as fh:
        tree = parse(fh.read())
    (x0, y0, x1, y1), radius = edge_box(tree)
    centre = ((x0 + x1) / 2, (y0 + y1) / 2)
    w, h = x1 - x0, y1 - y0
    parts = sorted((part(fp, centre) for fp in kids(tree, "footprint")), key=lambda p: p["ref"])
    return {"schema": "opendap.board-facts/v1", "source": os.path.basename(board),
            "board": {"outline": [r4(-w / 2), r4(-h / 2), r4(w / 2), r4(h / 2)], "corner_radius_mm": r4(radius)},
            "parts": parts}


def dumps(doc):
    return json.dumps(doc, indent=1, sort_keys=True) + "\n"


def main(argv):
    text = dumps(document())
    if "--check" in argv:
        with open(OUT, encoding="utf-8") as fh:
            ok = fh.read() == text
        if not ok:
            print("facts.py: %s is not current; run pcb/facts.py" % os.path.basename(OUT), file=sys.stderr)
        return 0 if ok else 1
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
