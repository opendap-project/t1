#!/usr/bin/env python3
"""Every net's pads on the placed main board, and its escape end at the RK3566 (KiCad's Python).

    netpads.py BOARD OUT.json

For each net: its pads (reference, x, y, side) and, for a net with a ball of the RK3566, the point of its escape
copper (route stage S1) farthest from that ball: where the later stages take the net from. cuts.py reads it for
the demand of the later stages across the LPDDR4X route's cuts.
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later

import json
import math
import sys

import pcbnew

SOC = "U1301"


def mm(v):
    return round(pcbnew.ToMM(v), 4)


def main(board_path, out_path):
    b = pcbnew.LoadBoard(board_path)
    nets = {}
    soc_ball = {}
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        side = "B" if fp.IsFlipped() else "F"
        for p in fp.Pads():
            n = p.GetNetname()
            if not n:
                continue
            x, y = mm(p.GetPosition().x), mm(p.GetPosition().y)
            nets.setdefault(n, {"pads": [], "escape_end": None})["pads"].append([ref, x, y, side])
            if ref == SOC:
                soc_ball.setdefault(n, (x, y))
    far = {}
    for t in b.GetTracks():
        n = t.GetNetname()
        if n not in soc_ball:
            continue
        bx, by = soc_ball[n]
        pts = [t.GetStart(), t.GetEnd()] if t.GetClass() != "PCB_VIA" else [t.GetPosition()]
        for q in pts:
            x, y = mm(q.x), mm(q.y)
            dd = math.hypot(x - bx, y - by)
            if dd > far.get(n, (0, None))[0]:
                far[n] = (dd, [x, y])
    for n, (dd, xy) in far.items():
        nets[n]["escape_end"] = xy
    with open(out_path, "w") as fh:
        json.dump(nets, fh)
    print("netpads: %d nets, %d with an escape end" % (len(nets), len(far)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
