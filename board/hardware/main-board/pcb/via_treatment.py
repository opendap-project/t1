"""Mark each via of the board with its finish, with KiCad's Python (pcbnew).

    via_treatment.py BOARD

ADR 0031: a plated through via that touches an SMD pad or has its hole within 0.2 mm of one (PCB-D-10), or that
stands in the RK3566 escape area (rule area BGA_ESCAPE), is resin-filled and capped (IPC-4761 type VII); other
through vias stay open. The laser microvias are copper-filled and plated over by the build (stackup v4 §1) and are
marked filled and capped. The mark is what PCB-D-10 reads. Every via also gets teardrops (PCB-W-02). A rerun gives
the same board.
"""

from __future__ import annotations

import sys

import pcbnew

OPEN_VIA_TO_PAD = pcbnew.FromMM(0.2)   # PCB-D-10: an open via's hole to an SMD pad
ESCAPE_AREA = "BGA_ESCAPE"


def treated(via, smd_pads, escape):
    """Whether a through via needs the resin fill and cap."""
    pos = via.GetPosition()
    if any(z.Outline().Contains(pos) for z in escape):
        return True
    reach = via.GetDrillValue() // 2 + OPEN_VIA_TO_PAD
    return any(p.HitTest(pos, reach) for p in smd_pads)


def main(path):
    board = pcbnew.LoadBoard(path)
    smd = [p for fp in board.GetFootprints() for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    escape = [z for z in board.Zones() if z.GetIsRuleArea() and z.GetZoneName() == ESCAPE_AREA]
    n = {"filled": 0, "open": 0, "laser": 0}
    for t in board.GetTracks():
        if not isinstance(t, pcbnew.PCB_VIA):
            continue
        t.SetTeardropsEnabled(True)
        if t.GetViaType() != pcbnew.VIATYPE_THROUGH:
            fill = True
            n["laser"] += 1
        else:
            fill = treated(t, smd, escape)
            n["filled" if fill else "open"] += 1
        t.SetFillingMode(pcbnew.FILLING_MODE_FILLED if fill else pcbnew.FILLING_MODE_NOT_FILLED)
        t.SetCappingMode(pcbnew.CAPPING_MODE_CAPPED if fill else pcbnew.CAPPING_MODE_NOT_CAPPED)
    pcbnew.SaveBoard(path, board, True)  # the board only: the project file is the generator's
    print("via treatment: %(filled)d through vias resin-filled and capped, %(open)d open, %(laser)d laser vias "
          "copper-filled; teardrops on all" % n)


if __name__ == "__main__":
    main(sys.argv[1])
