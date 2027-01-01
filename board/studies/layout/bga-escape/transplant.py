#!/usr/bin/env python3
"""The study's escape as route data for the placed board (routing stage S1), with KiCad's Python.

    $PY studies/layout/bga-escape/transplant.py STUDY.kicad_pcb BOARD.kicad_pcb OUT.route.json

Run the study first on the placed board (ESCAPE_BOARD=BOARD, which also turns the decoupling model off), then
this: it moves the study's copper to the SoC's position on the board and renames every net after the board's
net on the same ball of the SoC. It keeps the escape (the SoC side's and the stripline's tracks, the stacked microvias, the ground
microvias, the through vias) and the rail planes (zones on L2 and L1); it leaves out the study's own ground
planes (the board's planes.py draws them) and its rule areas. A via becomes the board's route-profile via of
its layer span: through, or the ground and stacked microvias (l6-l5, l6-l4 on stack v3; l8-l7, l8-l6 on v4). Writes route data (opendap.route/v1, odw route apply) with the board's
placement digest (odw route's, from the tools release the board pins or ODAP_TOOLS_DIR) and prints a summary;
exits 1 when a study net has no board net or two. The board's pcb/route_stamp.py then replaces the digest with
the placement scope the build checks.
"""

import json
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from escape_study.config import CX, CY  # noqa: E402

sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "hardware")))
import consumes  # noqa: E402  the pinned tools checkout (ODAP_TOOLS_DIR overrides)

sys.path.insert(0, os.path.join(consumes.dir("tools"), "electronics", "pcb", "route"))
import kicadboard  # noqa: E402  odw route's placement digest

LAYERS = {pcbnew.F_Cu: "F.Cu", pcbnew.In1_Cu: "In1.Cu", pcbnew.In2_Cu: "In2.Cu", pcbnew.In3_Cu: "In3.Cu",
          pcbnew.In4_Cu: "In4.Cu", pcbnew.In5_Cu: "In5.Cu", pcbnew.In6_Cu: "In6.Cu", pcbnew.B_Cu: "B.Cu"}
KEEP_ZONES = {"In1.Cu", "F.Cu"}                        # the rail planes: L2, and L1 between the capacitors
# Per study copper-layer count: the escape's layers (the SoC side, its ground next to it, the stripline the stacked
# microvias reach) and the board's via names. Stack v3 (6): L6 B.Cu, L5 In4.Cu, L4 In3.Cu. Stack v4 (8): L8 B.Cu,
# L7 In6.Cu, L6 In5.Cu.
ESCAPE = {6: ("In4.Cu", "In3.Cu", "l6-l5", "l6-l4"), 8: ("In6.Cu", "In5.Cu", "l8-l7", "l8-l6")}


def mm(v):
    return round(pcbnew.ToMM(v), 6)


def mmi(v):
    return int(round(v * 1e6))


def core_area(board, layer, dx, dy):
    """The board's ZONE_CORE rule areas on a layer, minus its ZONE_CORRIDOR areas (board coordinates)."""
    core, corr = pcbnew.SHAPE_POLY_SET(), pcbnew.SHAPE_POLY_SET()
    for z in board.Zones():
        if z.GetIsRuleArea() and z.IsOnLayer(layer):
            if z.GetZoneName() == "ZONE_CORE":
                core.BooleanAdd(z.Outline())
            elif z.GetZoneName() == "ZONE_CORRIDOR":
                corr.BooleanAdd(z.Outline())
    core.BooleanSubtract(corr)
    return core


def net_map(study, board, ref):
    """study net -> board net, through the SoC's balls."""
    su, bu = study.FindFootprintByReference("U1"), board.FindFootprintByReference(ref)
    bnet = {p.GetNumber(): p.GetNetname() for p in bu.Pads()}
    out, clash = {}, {}
    for p in su.Pads():
        s = p.GetNetname()
        if not s:
            continue
        b = bnet.get(p.GetNumber(), "")
        if s in out and out[s] != b:
            clash.setdefault(s, {out[s]}).add(b)
        out.setdefault(s, b)
    return out, clash


def main():
    study_path, board_path, out_path = sys.argv[1:4]
    ref = os.environ.get("ESCAPE_REF", "U1301")
    study, board = pcbnew.LoadBoard(study_path), pcbnew.LoadBoard(board_path)
    c = board.FindFootprintByReference(ref).GetPosition()
    dx, dy = pcbnew.ToMM(c.x) - CX, pcbnew.ToMM(c.y) - CY
    su, bu = study.FindFootprintByReference("U1"), board.FindFootprintByReference(ref)
    sc = su.GetPosition()
    soff = {p.GetNumber(): (pcbnew.ToMM(p.GetPosition().x - sc.x), pcbnew.ToMM(p.GetPosition().y - sc.y))
            for p in su.Pads()}
    moved = [p.GetNumber() for p in bu.Pads() if p.GetNumber() in soff and max(
        abs(pcbnew.ToMM(p.GetPosition().x - c.x) - soff[p.GetNumber()][0]),
        abs(pcbnew.ToMM(p.GetPosition().y - c.y) - soff[p.GetNumber()][1])) > 1e-3]
    if moved:
        print("transplant: the study's %s balls are not where the board's are (%d differ, e.g. %s): run the study "
              "with ESCAPE_BOARD" % (ref, len(moved), moved[0]))
        return 1
    nets, clash = net_map(study, board, ref)
    unmapped = set()

    def net(n):
        if n in nets and nets[n]:
            return nets[n]
        if n == "GND":
            return "GND"
        unmapped.add(n)
        return None

    def pt(v):
        return [round(pcbnew.ToMM(v.x) + dx, 6), round(pcbnew.ToMM(v.y) + dy, 6)]

    gnd_l, mv_l, via_gnd, via_mv = ESCAPE[study.GetCopperLayerCount()]
    keep_tracks = {"B.Cu", gnd_l, mv_l, "In1.Cu"}   # the SoC side, ground dog-bones, the stripline, L2 joins; not L1
    tracks, vias, zones, micro = [], [], [], {}
    for t in study.GetTracks():
        n = net(t.GetNetname())
        if t.GetClass() == "PCB_VIA":
            top, bot = LAYERS[t.TopLayer()], LAYERS[t.BottomLayer()]
            if t.GetViaType() == pcbnew.VIATYPE_THROUGH:
                if n:
                    vias.append({"net": n, "via": "through", "at": pt(t.GetPosition())})
            else:
                micro.setdefault((tuple(pt(t.GetPosition())), n), set()).add((top, bot))
            continue
        layer = LAYERS[t.GetLayer()]
        if n and layer in keep_tracks:
            tracks.append({"net": n, "layer": layer, "width_mm": mm(t.GetWidth()),
                           "points": [pt(t.GetStart()), pt(t.GetEnd())]})
    skipped = 0
    for (at, n), spans in sorted(micro.items(), key=lambda kv: kv[0][0]):
        if not n:
            continue
        if spans == {(gnd_l, "B.Cu")} or spans == {("B.Cu", gnd_l)}:
            vias.append({"net": n, "via": via_gnd, "at": list(at)})
        elif {frozenset(s) for s in spans} == {frozenset(("B.Cu", gnd_l)), frozenset((gnd_l, mv_l))}:
            vias.append({"net": n, "via": via_mv, "at": list(at)})
        else:
            skipped += 1   # front-side stacks of the decoupling model (off on the placed board)
    allowed = core_area(board, pcbnew.In1_Cu, dx, dy)
    for z in study.Zones():
        if z.GetIsRuleArea() or z.GetNetname() == "GND":
            continue
        layer = LAYERS.get(z.GetLayer())
        n = net(z.GetNetname())
        if not n or layer not in KEEP_ZONES:
            continue
        o = z.Outline().CloneDropTriangulation()
        if layer == "In1.Cu":
            # L2 is the core's (PCB-S-25) and a corridor keeps it ground (PCB-S-18)
            o.Move(pcbnew.VECTOR2I(mmi(dx), mmi(dy)))
            o.BooleanIntersection(allowed)
            o.Move(pcbnew.VECTOR2I(-mmi(dx), -mmi(dy)))
            if o.OutlineCount() == 0:
                continue
        o.Fracture()   # holes folded into the outlines: route data carries plain rings
        rings = []
        for i in range(o.OutlineCount()):
            ch = o.Outline(i)
            rings.append([pt(ch.CPoint(j)) for j in range(ch.PointCount())])
        zones.append({"net": n, "layer": layer, "name": "S1_%s_%s" % (n.strip("/").replace("/", "_"),
                                                                       layer.replace(".", "_")),
                      "priority": z.GetAssignedPriority() + 1, "polygon_mm": rings})
    data = {"schema": "opendap.route/v1", "stage": "S1-escape", "tracks": tracks, "vias": vias, "zones": zones,
            "placement_digest": kicadboard.digest(board_path)}
    with open(out_path, "w") as fh:
        json.dump(data, fh, indent=1)
        fh.write("\n")
    print("S1 escape: %d tracks, %d vias, %d zones; %d microvias left out; unmapped %s; clashes %s" % (
        len(tracks), len(vias), len(zones), skipped, sorted(unmapped) or "none", clash or "none"))
    return 1 if unmapped or clash else 0


if __name__ == "__main__":
    sys.exit(main())
