"""The fab package's board-side pieces, with KiCad's Python (3.9): paste without the parts not fitted,
and the board facts the fab notes state.

Usage (fab.py runs it):
    fabboard.py BOARD.kicad_pcb OUT_DIR [--variant NAME]

Writes OUT_DIR/<name>.kicad_pcb, a copy of the board in which no part that is not fitted in the
variant (KiCad's DNP; the base population without --variant) has a pad or shape on F.Paste or
B.Paste, for kicad-cli to plot the two paste layers from (O-07: a stencil prints no paste where no
part is placed); and OUT_DIR/board-facts.json: the DNP list, the vias by layer pair and drill, the
vias in pads, the layer count, the thickness and the finish.
"""

from __future__ import annotations

import json
import math
import os
import re
import sys

import pcbnew

PASTE = (pcbnew.F_Paste, pcbnew.B_Paste)
_KEEP = []          # removed shapes stay referenced until the board is saved (SWIG)


def mm(v):
    return round(pcbnew.ToMM(v), 4)


def not_fitted(fp, variant):
    return bool(fp.GetDNPForVariant(variant)) if variant else bool(fp.IsDNP())


def strip_paste(board, variant):
    """Remove paste from every part not fitted; returns [{ref, side, pads}]."""
    out = []
    for fp in board.GetFootprints():
        if not not_fitted(fp, variant):
            continue
        n = 0
        for p in fp.Pads():
            ls = p.GetLayerSet()
            if any(ls.Contains(lay) for lay in PASTE):
                for lay in PASTE:
                    ls.RemoveLayer(lay)
                p.SetLayerSet(ls)
                n += 1
        for g in list(fp.GraphicalItems()):
            if g.GetLayer() in PASTE:
                fp.Remove(g)
                _KEEP.append(g)
                n += 1
        out.append({"ref": fp.GetReference(), "value": fp.GetValue(), "side": "back" if fp.IsFlipped() else "front",
                    "paste_items": n, "fpid": fp.GetFPIDAsString()})
    return sorted(out, key=lambda d: (re.sub(r"\d", "", d["ref"]), int(re.sub(r"\D", "", d["ref"]) or 0)))


def via_pairs(board):
    """Vias by (layer pair, drill): [{from, to, drill_mm, type, count}]."""
    by = {}
    for t in board.GetTracks():
        if t.GetClass() != "PCB_VIA":
            continue
        top, bot = t.TopLayer(), t.BottomLayer()
        key = (board.GetLayerName(top), board.GetLayerName(bot), mm(t.GetDrillValue()), str(t.GetViaType()))
        by[key] = by.get(key, 0) + 1
    return [{"from": a, "to": b, "drill_mm": d, "type": ty, "count": n} for (a, b, d, ty), n in sorted(by.items())]


def vias_in_pads(board):
    """Vias whose centre lies on an SMD pad's copper (via in pad, PCB-G-10)."""
    pads = [p for fp in board.GetFootprints() for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    n = 0
    for t in board.GetTracks():
        if t.GetClass() != "PCB_VIA":
            continue
        pos = t.GetPosition()
        for p in pads:
            if p.GetBoundingBox().Contains(pos) and p.HitTest(pos):
                n += 1
                break
    return n


def finish(path):
    with open(path, encoding="utf-8") as fh:
        m = re.search(r'\(copper_finish "([^"]*)"\)', fh.read())
    return m.group(1) if m else ""


def main(argv):
    if len(argv) < 3:
        print(__doc__.strip().split("\n\n")[1], file=sys.stderr)
        return 2
    src, out = argv[1], argv[2]
    variant = argv[argv.index("--variant") + 1] if "--variant" in argv else ""
    board = pcbnew.LoadBoard(src)
    facts = {
        "board": os.path.basename(src),
        "variant": variant or "(base)",
        "copper_layers": board.GetCopperLayerCount(),
        "thickness_mm": mm(board.GetDesignSettings().GetBoardThickness()),
        "finish": finish(src),
        "parts": sum(1 for fp in board.GetFootprints() if fp.GetPadCount() > 0),
        "vias": via_pairs(board),
        "vias_in_pads": vias_in_pads(board),
        "tracks": sum(1 for t in board.GetTracks() if t.GetClass() == "PCB_TRACK"),
    }
    facts["dnp"] = strip_paste(board, variant)
    os.makedirs(out, exist_ok=True)
    pcbnew.SaveBoard(os.path.join(out, os.path.basename(src)), board)
    with open(os.path.join(out, "board-facts.json"), "w", encoding="utf-8") as fh:
        json.dump(facts, fh, indent=1, sort_keys=True)
        fh.write("\n")
    print("fabboard: %d parts not fitted, %d paste items removed" % (
        len(facts["dnp"]), sum(d["paste_items"] for d in facts["dnp"])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
