"""Write the HAT flat cable's board from layout.py's plan, with KiCad's Python (pcbnew; Python 3.9 compatible).

Usage (build.py runs it): <KiCad python> kicad_write.py PLAN.json OUT.kicad_pcb STACKUP.json

Sets the 4 copper layers and the flex role layers (CRAFT-201), Board Setup's coverlay web and opening (CRAFT-208,
pcbway-flex v2), places the headers from libs with their nets, draws tracks, vias, planes, the pour, rule areas,
stiffeners and the bend line, fills the zones, saves, writes the stack-up block into the file (pcbnew cannot) and
reads the board back.
"""

import json
import os
import re
import sys

import pcbnew

ROLE_NAMES = {"User.15": "F.Stiffener.Steel", "User.16": "B.Stiffener.Steel", "User.17": "Bend.Lines"}
ORIGIN = (50.0, 50.0)       # the cable's frame on the KiCad page


def mm(v):
    return pcbnew.FromMM(v)


def P(x, y):
    """A point of the cable's frame on the page, rounded to the nanometre (FromMM truncates: 130.45 mm would land
    1 nm off the placement grid)."""
    return pcbnew.VECTOR2I(int(round((x + ORIGIN[0]) * 1e6)), int(round((y + ORIGIN[1]) * 1e6)))


ALIASES = {"F.SilkS": "F_SilkS", "B.SilkS": "B_SilkS", "User.Comments": "Cmts_User", "User.Drawings": "Dwgs_User"}


def lid(board, name):
    i = board.GetLayerID(name)
    if i < 0 and name in ALIASES:
        i = getattr(pcbnew, ALIASES[name])
    if i < 0:
        raise SystemExit("no layer " + name)
    return i


def net(board, name, cache):
    if name is None:
        return None
    if name not in cache:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        cache[name] = n
    return cache[name]


def outline(board, w, length, r):
    """The outline: a rectangle with radiused corners (CRAFT-213), on Edge.Cuts."""
    edge = lid(board, "Edge.Cuts")

    def seg(a, b):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(*a))
        s.SetEnd(P(*b))
        s.SetLayer(edge)
        s.SetWidth(mm(0.05))
        board.Add(s)

    def arc(a, m, b):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(P(*a), P(*m), P(*b))
        s.SetLayer(edge)
        s.SetWidth(mm(0.05))
        board.Add(s)

    k = r * (1 - 0.7071067811865476)
    seg((r, 0), (w - r, 0))
    arc((w - r, 0), (w - k, k), (w, r))
    seg((w, r), (w, length - r))
    arc((w, length - r), (w - k, length - k), (w - r, length))
    seg((w - r, length), (r, length))
    arc((r, length), (k, length - k), (0, length - r))
    seg((0, length - r), (0, r))
    arc((0, r), (k, k), (r, 0))


def zone(board, z, cache):
    zz = pcbnew.ZONE(board)
    zz.SetLayer(lid(board, z["layer"]))
    zz.SetNet(net(board, z["net"], cache))
    o = zz.Outline()
    o.NewOutline()
    for x, y in z["poly"]:
        o.Append(P(x, y))
    zz.SetAssignedPriority(z["priority"])
    zz.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    zz.SetMinThickness(mm(0.2))              # CRAFT-50
    zz.SetLocalClearance(mm(0.1))            # the rules decide where they ask more (pcbnew's default is 0.5 mm)
    zz.SetZoneName(z["name"])
    board.Add(zz)


def area(board, a):
    zz = pcbnew.ZONE(board)
    zz.SetIsRuleArea(True)
    zz.SetLayerSet(pcbnew.LSET.AllCuMask())
    zz.SetZoneName(a["name"])
    for flag in ("Tracks", "Vias", "Pads", "ZoneFills", "Footprints"):
        getattr(zz, "SetDoNotAllow" + flag)(flag.lower() in a["keepout"])
    o = zz.Outline()
    o.NewOutline()
    for x, y in a["poly"]:
        o.Append(P(x, y))
    board.Add(zz)


def footprint(board, libs, f, spec, cache):
    lib, name = f["fpid"].split(":", 1)
    fp = pcbnew.FootprintLoad(os.path.join(libs, "footprints", lib + ".pretty"), name)
    if fp is None:
        raise SystemExit("footprint not found: " + spec["footprint"])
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
    fp.Value().SetVisible(False)
    fp.SetPosition(P(*f["at"]))
    fp.SetOrientationDegrees(f["angle"])
    for p in fp.Pads():
        n = f["pads"].get(p.GetNumber())
        if n:
            p.SetNet(net(board, n, cache))
    board.Add(fp)
    ref = fp.Reference()                     # on the silk, beside the header's power end (CRAFT-10, CRAFT-12)
    ref.SetLayer(lid(board, "F.SilkS"))
    ref.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
    ref.SetTextThickness(mm(0.15))
    ref.SetTextAngleDegrees(90)
    ref.SetPosition(P(f["at"][0] - 7.3, f["at"][1]))
    ref.SetVisible(True)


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


def main():
    plan_path, out, stack_path = sys.argv[1:4]
    with open(plan_path) as fh:
        spec = json.load(fh)
    with open(stack_path) as fh:
        stack = json.load(fh)
    pcbnew.KIID.SeedGenerator(spec.get("seed", 7))
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    layers = board.GetEnabledLayers()
    for u, name in ROLE_NAMES.items():
        layers.AddLayer(lid(board, u))
    board.SetEnabledLayers(layers)
    for u, name in ROLE_NAMES.items():
        board.SetLayerName(lid(board, u), name)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(stack["thickness"]))
    ds.m_SolderMaskMinWidth = mm(stack["coverlay_web"])
    ds.m_SolderMaskExpansion = mm(stack["coverlay_expansion"])
    tb = board.GetTitleBlock()
    tb.SetTitle(spec["title"]["title"])
    tb.SetCompany("The OpenDAP Project")
    tb.SetRevision(spec["title"]["rev"])
    tb.SetDate(spec["title"]["date"])
    outline(board, spec["width"], spec["length"], spec["corner_radius"])
    cache = {}
    libs = os.path.join(os.environ["ODAP_LIBS_DIR"], "kicad")
    for f in spec["footprints"]:
        footprint(board, libs, f, spec, cache)
    for t in spec["tracks"]:
        tr = pcbnew.PCB_TRACK(board)
        tr.SetStart(P(*t["start"]))
        tr.SetEnd(P(*t["end"]))
        tr.SetWidth(mm(t["width"]))
        tr.SetLayer(lid(board, t["layer"]))
        tr.SetNet(net(board, t["net"], cache))
        board.Add(tr)
    for v in spec["vias"]:
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(P(*v["at"]))
        via.SetDrill(mm(v["drill"]))
        via.SetWidth(mm(v["diameter"]))
        via.SetNet(net(board, v["net"], cache))
        board.Add(via)
    for z in spec["zones"]:
        zone(board, z, cache)
    for a in spec["areas"]:
        area(board, a)
    for s in spec["shapes"]:
        sh = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_RECT if s["kind"] == "rect" else pcbnew.SHAPE_T_SEGMENT)
        sh.SetStart(P(*s["start"]))
        sh.SetEnd(P(*s["end"]))
        sh.SetLayer(lid(board, s["layer"]))
        sh.SetWidth(mm(s["width"]))
        board.Add(sh)
    for t in spec["texts"]:
        tx = pcbnew.PCB_TEXT(board)
        tx.SetText(t["text"])
        tx.SetPosition(P(*t["at"]))
        tx.SetLayer(lid(board, t["layer"]))
        tx.SetTextSize(pcbnew.VECTOR2I(mm(t["size"]), mm(t["size"])))
        tx.SetTextThickness(mm(max(0.15, t["size"] * 0.15)))
        tx.SetTextAngleDegrees(t.get("angle", 0))
        if t.get("justify") == "left-top":
            tx.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
            tx.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_TOP)
        board.Add(tx)
    for dm in spec.get("dims", []):
        dim = pcbnew.PCB_DIM_ALIGNED(board, pcbnew.PCB_DIM_ALIGNED_T)
        dim.SetLayer(lid(board, "User.Drawings"))
        dim.SetStart(P(*dm["start"]))
        dim.SetEnd(P(*dm["end"]))
        dim.SetHeight(mm(dm["height"]))
        dim.SetUnits(pcbnew.EDA_UNITS_MM)
        dim.SetPrecision(pcbnew.DIM_PRECISION_X_XX)
        board.Add(dim)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.SetModified()
    pcbnew.SaveBoard(out, board)
    with open(out, encoding="utf-8") as fh:
        text = fh.read()
    text = re.sub(r"\n\t\t\(stackup\n.*?\n\t\t\)\n", "\n", text, flags=re.S)
    m = re.search(r"\n\t\(setup\n", text)
    text = text[:m.end()] + stackup_block(stack["layers"], stack["finish"]) + "\n" + text[m.end():]
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(text)
    b2 = pcbnew.LoadBoard(out)
    print("wrote %s: %d footprints, %d nets, %d tracks, %.3f mm" % (
        out, len(b2.GetFootprints()), b2.GetNetCount(), len(b2.GetTracks()),
        pcbnew.ToMM(b2.GetDesignSettings().GetBoardThickness())))


if __name__ == "__main__":
    main()
