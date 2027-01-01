"""Write a side-key strip's board from layout.py's plan, with KiCad's Python (pcbnew; Python 3.9 compatible).

Usage (build.py runs it): <KiCad python> kicad_write.py PLAN.json OUT.kicad_pcb STACKUP.json

Sets the 2 copper layers and the flex role layers (CRAFT-201), Board Setup's coverlay web and opening (CRAFT-208),
the outline with its lock holes, the parts from libs with their nets, the hand-drawn tail stubs, the L2 plane, the
rule areas, the bend lines and the stiffeners; fills the zone, saves, writes the stack-up block into the file (pcbnew cannot) and
reads the board back. Every coordinate in the plan is already KiCad's page frame.
"""

import json
import re
import sys

import pcbnew

ROLE_NAMES = {"User.11": "F.Stiffener.PI", "User.12": "B.Stiffener.PI", "User.13": "F.Stiffener.FR4",
              "User.14": "B.Stiffener.FR4", "User.15": "F.Stiffener.Steel", "User.16": "B.Stiffener.Steel",
              "User.17": "Bend.Lines"}
ALIASES = {"F.SilkS": "F_SilkS", "B.SilkS": "B_SilkS", "User.Comments": "Cmts_User", "User.Drawings": "Dwgs_User"}


def mm(v):
    return pcbnew.FromMM(v)


def P(x, y):
    """A page point, rounded to the nanometre (FromMM truncates)."""
    return pcbnew.VECTOR2I(int(round(x * 1e6)), int(round(y * 1e6)))


def lid(board, name):
    for k, v in ROLE_NAMES.items():
        if name == v:
            name = k
    i = board.GetLayerID(name)
    if i < 0 and name in ALIASES:
        i = getattr(pcbnew, ALIASES[name])
    if i < 0:
        raise SystemExit("no layer " + name)
    return i


def net(board, name, cache):
    if not name:
        return None
    if name not in cache:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        cache[name] = n
    return cache[name]


def outline(board, items):
    edge = lid(board, "Edge.Cuts")
    for it in items:
        if it["kind"] == "circle":
            s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_CIRCLE)
            s.SetCenter(P(*it["centre"]))
            s.SetEnd(P(it["centre"][0] + it["radius"], it["centre"][1]))
        elif it["kind"] == "arc":
            s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
            s.SetArcGeometry(P(*it["start"]), P(*it["mid"]), P(*it["end"]))
        else:
            s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(P(*it["start"]))
            s.SetEnd(P(*it["end"]))
        s.SetLayer(edge)
        s.SetWidth(mm(0.05))
        board.Add(s)


def poly_outline(zz, pts):
    o = zz.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(P(x, y))


def zone(board, z, cache):
    zz = pcbnew.ZONE(board)
    zz.SetLayer(lid(board, z["layer"]))
    zz.SetNet(net(board, z["net"], cache))
    poly_outline(zz, z["poly"])
    zz.SetAssignedPriority(z["priority"])
    zz.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    zz.SetMinThickness(mm(0.2))              # CRAFT-50
    zz.SetLocalClearance(mm(0.15))           # the rules ask more where they need it (pcbnew's default is 0.5 mm)
    zz.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    zz.SetZoneName(z["name"])
    board.Add(zz)


def area(board, a):
    zz = pcbnew.ZONE(board)
    zz.SetIsRuleArea(True)
    if a["layers"] == "all":
        zz.SetLayerSet(pcbnew.LSET.AllCuMask())
    else:
        zz.SetLayer(lid(board, a["layers"]))
    zz.SetZoneName(a["name"])
    for flag in ("Tracks", "Vias", "Pads", "ZoneFills", "Footprints"):
        getattr(zz, "SetDoNotAllow" + flag)(flag.lower() in a["keepout"])
    poly_outline(zz, a["poly"])
    board.Add(zz)


def footprint(board, f, cache):
    lib, name = f["fpid"].split(":", 1)
    fp = pcbnew.FootprintLoad(f["fplib"], name)
    if fp is None:
        raise SystemExit("footprint not found: " + f["fpid"])
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(f["ref"])
    fp.SetValue(f["value"])
    fp.SetPath(pcbnew.KIID_PATH(f["path"]))
    fp.SetSheetname(f["sheetname"])
    fp.SetSheetfile(f["sheetfile"])
    fp.SetAllowSolderMaskBridges(True)       # one coverlay opening per land row (pcbway-flex v2 README)
    for k, v in sorted(f["fields"].items()):
        if k in ("Reference", "Value", "Footprint"):
            continue
        fp.SetField(k, v)
        fp.GetField(k).SetVisible(False)
    for k in ("Datasheet", "Description"):   # the schematic's, empty or not (schematic parity)
        if k not in f["fields"] and fp.GetField(k) is not None:
            fp.GetField(k).SetText("")
    attrs = fp.GetAttributes()
    attrs = (attrs | pcbnew.FP_EXCLUDE_FROM_BOM) if f["exclude_from_bom"] else (attrs & ~pcbnew.FP_EXCLUDE_FROM_BOM)
    fp.SetAttributes(attrs)
    fp.SetDNP(f["dnp"])
    fp.Value().SetVisible(False)
    for p in fp.Pads():
        p.SetNet(net(board, f["pads"].get(p.GetNumber()), cache))
    fp.SetPosition(P(*f["at"]))
    fp.SetOrientationDegrees(f["angle"])
    ref = fp.Reference()
    ref.SetTextSize(pcbnew.VECTOR2I(mm(0.5), mm(0.5)))
    ref.SetTextThickness(mm(0.1))
    ref.SetVisible(False)                    # the strip is too narrow for a legend: the assembly drawing names parts
    board.Add(fp)
    if f["side"] == "B":                     # flipped once on the board (pcbnew needs its layers)
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)


def stackup_block(layers, finish):
    out = ["\t\t(stackup"]
    for L in layers:
        parts = ['(layer "%s"' % L["name"], '(type "%s")' % L["type"]]
        if "thickness" in L:
            parts.append("(thickness %s)" % ("%.4f" % L["thickness"]).rstrip("0").rstrip("."))
        if "material" in L:
            parts.append('(material "%s")' % L["material"])
        if "epsilon_r" in L:
            parts.append("(epsilon_r %s)" % L["epsilon_r"])
            parts.append("(loss_tangent 0)")
        out.append("\t\t\t" + " ".join(parts) + ")")
    out.append('\t\t\t(copper_finish "%s")' % finish)
    out.append("\t\t\t(dielectric_constraints no)")
    out.append("\t\t)")
    return "\n".join(out)


def text(board, t):
    tx = pcbnew.PCB_TEXT(board)
    tx.SetText(t["text"])
    tx.SetPosition(P(*t["at"]))
    tx.SetLayer(lid(board, t["layer"]))
    tx.SetTextSize(pcbnew.VECTOR2I(mm(t["size"]), mm(t["size"])))
    tx.SetTextThickness(mm(t.get("thickness", max(0.08, t["size"] * 0.15))))
    if t.get("angle"):
        tx.SetTextAngleDegrees(t["angle"])
    if t["layer"].startswith("B."):
        tx.SetMirrored(True)                 # reads from its own side (CRAFT-04)
    if t.get("justify") == "left":
        tx.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    if t.get("justify") == "left-top":
        tx.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
        tx.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_TOP)
    board.Add(tx)


def main():
    plan_path, out, stack_path = sys.argv[1:4]
    with open(plan_path) as fh:
        spec = json.load(fh)
    with open(stack_path) as fh:
        stack = json.load(fh)
    pcbnew.KIID.SeedGenerator(spec.get("seed", 11))
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    layers = board.GetEnabledLayers()
    for u in ROLE_NAMES:
        layers.AddLayer(board.GetLayerID(u))
    board.SetEnabledLayers(layers)
    for u, name in ROLE_NAMES.items():
        board.SetLayerName(board.GetLayerID(u), name)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(stack["thickness"]))
    ds.m_SolderMaskMinWidth = mm(stack["coverlay_web"])
    ds.m_SolderMaskExpansion = mm(stack["coverlay_expansion"])
    tb = board.GetTitleBlock()
    tb.SetTitle(spec["title"]["title"])
    tb.SetCompany("The OpenDAP Project")
    tb.SetRevision(spec["title"]["rev"])
    tb.SetDate(spec["title"]["date"])
    outline(board, spec["outline"])
    cache = {}
    for f in spec["footprints"]:
        footprint(board, f, cache)
    for t in spec["route"]["tracks"]:
        for a, b in zip(t["points"], t["points"][1:]):
            tr = pcbnew.PCB_TRACK(board)
            tr.SetStart(P(*a))
            tr.SetEnd(P(*b))
            tr.SetWidth(mm(t["width_mm"]))
            tr.SetLayer(lid(board, t["layer"]))
            tr.SetNet(net(board, t["net"], cache))
            board.Add(tr)
    vias = spec["vias"]
    for v in spec["route"]["vias"]:
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(P(*v["at"]))
        via.SetDrill(mm(vias[v["via"]]["drill_mm"]))
        via.SetWidth(mm(vias[v["via"]]["diameter_mm"]))
        via.SetNet(net(board, v["net"], cache))
        board.Add(via)
    for z in spec["zones"]:
        zone(board, z, cache)
    for a in spec["areas"]:
        area(board, a)
    for s in spec["stiffeners"]:
        sh = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_POLY)
        sh.SetPolyPoints([P(*q) for q in s["poly"]])
        sh.SetLayer(lid(board, s["layer"]))
        sh.SetWidth(mm(0.05))
        sh.SetFilled(False)
        board.Add(sh)
    for b in spec.get("bend_lines", []):
        sh = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        sh.SetStart(P(*b[0]))
        sh.SetEnd(P(*b[1]))
        sh.SetLayer(lid(board, "Bend.Lines"))
        sh.SetWidth(mm(0.1))
        board.Add(sh)
    for t in spec["texts"]:
        text(board, t)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.SetModified()
    pcbnew.SaveBoard(out, board)
    with open(out, encoding="utf-8") as fh:
        txt = fh.read()
    txt = re.sub(r"\n\t\t\(stackup\n.*?\n\t\t\)\n", "\n", txt, flags=re.S)
    m = re.search(r"\n\t\(setup\n", txt)
    txt = txt[:m.end()] + stackup_block(stack["layers"], stack["finish"]) + "\n" + txt[m.end():]
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(txt)
    b2 = pcbnew.LoadBoard(out)
    print("wrote %s: %d footprints, %d nets, %d tracks, %.3f mm" % (
        out, len(b2.GetFootprints()), b2.GetNetCount(), len(b2.GetTracks()),
        pcbnew.ToMM(b2.GetDesignSettings().GetBoardThickness())))


if __name__ == "__main__":
    main()
