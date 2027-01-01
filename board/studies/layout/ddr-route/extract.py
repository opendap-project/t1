#!/usr/bin/env python3
"""Read the placed main board for the LPDDR4X route (KiCad's Python): the obstacles on L6 (B.Cu) and L4 (In3.Cu)
inside the window, the DDR nets' end pads and the escape copper the board already carries (stage S1).

    extract.py BOARD OUT.json

Pads are circles (round) or capsules (a rectangle's long axis over its full length, its half width as radius:
the capsule covers the rectangle). Tracks are capsules, vias circles on each layer they land on.
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later

import json
import math
import sys

import pcbnew

LAYERS = {"B.Cu": 0, "In3.Cu": 1}
WINDOW = (88.0, 54.0, 126.0, 101.0)     # KiCad mm: the core zone around the SoC and the LPDDR4X, up to its top (y 54.2)
SOC, DRAM = "U1301", "U2101"
DDR = "LPDDR4X memory/DDR_"


def mm(v):
    return round(pcbnew.ToMM(v), 4)


def inside(x, y, m=0.0):
    return WINDOW[0] - m <= x <= WINDOW[2] + m and WINDOW[1] - m <= y <= WINDOW[3] + m


def pad_shapes(p):
    """[(layer, kind, geometry)] of a pad on the routing layers."""
    out = []
    x, y = mm(p.GetPosition().x), mm(p.GetPosition().y)
    for name, li in LAYERS.items():
        lid = p.GetBoard().GetLayerID(name)
        if not p.IsOnLayer(lid):
            continue
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            if not p.FlashLayer(lid):
                if p.GetDrillSize().x:
                    out.append((li, "circle", [x, y, mm(p.GetDrillSize().x) / 2]))
                continue
        sx, sy = mm(p.GetSize(lid).x) / 2, mm(p.GetSize(lid).y) / 2
        if p.GetShape(lid) == pcbnew.PAD_SHAPE_CIRCLE or abs(sx - sy) < 1e-6 and p.GetShape(lid) != pcbnew.PAD_SHAPE_RECT:
            out.append((li, "circle", [x, y, max(sx, sy)]))
            continue
        a = math.radians(p.GetOrientation().AsDegrees())
        if sx >= sy:
            dx, dy, r = sx * math.cos(a), -sx * math.sin(a), sy
        else:
            dx, dy, r = sy * math.sin(a), sy * math.cos(a), sx
        if p.GetShape(lid) in (pcbnew.PAD_SHAPE_RECT, pcbnew.PAD_SHAPE_ROUNDRECT, pcbnew.PAD_SHAPE_TRAPEZOID,
                               pcbnew.PAD_SHAPE_CUSTOM, pcbnew.PAD_SHAPE_CHAMFERED_RECT):
            r = r if p.GetShape(lid) != pcbnew.PAD_SHAPE_CUSTOM else max(sx, sy)
        out.append((li, "seg", [round(x - dx, 4), round(y - dy, 4), round(x + dx, 4), round(y + dy, 4), r]))
    return out


def main(board_path, out_path):
    b = pcbnew.LoadBoard(board_path)
    obs = []           # {layer, kind, geom, net, what}
    ends = {}          # net -> {"soc": [...], "dram": [...]}
    dram_balls = []    # every LPDDR4X ball: x, y, radius, net, number
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        for p in fp.Pads():
            x, y = mm(p.GetPosition().x), mm(p.GetPosition().y)
            if not inside(x, y, 2.0):
                continue
            net = p.GetNetname()
            for li, kind, geom in pad_shapes(p):
                obs.append({"layer": li, "kind": kind, "geom": geom, "net": net, "what": "pad " + ref})
            if ref == DRAM:
                dram_balls.append([x, y, mm(p.GetSize(pcbnew.B_Cu).x) / 2, net, p.GetNumber()])
            if DDR in net and ref in (SOC, DRAM) and p.IsOnLayer(pcbnew.B_Cu):
                ends.setdefault(net, {"soc": [], "dram": []})["soc" if ref == SOC else "dram"].append(
                    [x, y, mm(p.GetSize(pcbnew.B_Cu).x) / 2, p.GetNumber()])
    for t in b.GetTracks():
        net = t.GetNetname()
        if isinstance(t, pcbnew.PCB_VIA):
            x, y = mm(t.GetPosition().x), mm(t.GetPosition().y)
            if not inside(x, y, 1.0):
                continue
            top, bot = t.TopLayer(), t.BottomLayer()
            for name, li in LAYERS.items():
                lid = b.GetLayerID(name)
                if t.GetViaType() == pcbnew.VIATYPE_THROUGH or (min(top, bot) <= lid <= max(top, bot)) or \
                        lid in (top, bot) or t.IsOnLayer(lid):
                    obs.append({"layer": li, "kind": "circle", "geom": [x, y, mm(t.GetWidth(lid)) / 2],
                                "net": net, "what": "via"})
        else:
            name = t.GetLayerName()
            if name not in LAYERS:
                continue
            x1, y1, x2, y2 = mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y)
            if not (inside(x1, y1, 1.0) or inside(x2, y2, 1.0)):
                continue
            obs.append({"layer": LAYERS[name], "kind": "seg", "geom": [x1, y1, x2, y2, mm(t.GetWidth()) / 2],
                        "net": net, "what": "track"})
    areas = []
    for z in b.Zones():
        bb = z.GetBoundingBox()
        r = [mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())]
        if z.GetIsRuleArea():
            areas.append({"name": z.GetZoneName(), "rect": r,
                          "layers": [n for n in LAYERS if z.IsOnLayer(b.GetLayerID(n))],
                          "no_tracks": z.GetDoNotAllowTracks(), "no_vias": z.GetDoNotAllowVias()})
        else:
            for n, li in LAYERS.items():
                if z.IsOnLayer(b.GetLayerID(n)):
                    obs.append({"layer": li, "kind": "rect", "geom": r, "net": z.GetNetname(), "what": "zone"})
    dram = b.FindFootprintByReference(DRAM)
    fab = [mm(v) for v in (dram.GetBoundingBox(False, False).GetLeft(), dram.GetBoundingBox(False, False).GetTop(),
                            dram.GetBoundingBox(False, False).GetRight(), dram.GetBoundingBox(False, False).GetBottom())]
    with open(out_path, "w") as fh:
        json.dump({"window": WINDOW, "obstacles": obs, "ends": ends, "areas": areas,
                   "dram_at": [mm(dram.GetPosition().x), mm(dram.GetPosition().y)], "dram_box": fab,
                   "dram_balls": dram_balls}, fh)
    print("extract: %d obstacles, %d DDR nets, %d rule areas" % (len(obs), len(ends), len(areas)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
