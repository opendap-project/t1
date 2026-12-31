"""Write the HAT flat cable fixture board from layout.py's plan, with KiCad's Python (pcbnew; Python 3.9 compatible).

Usage (build.py runs it): <KiCad python> kicad_write.py PLAN.json OUT.kicad_pcb STACKUP.json

A rigid 4-layer board: places the receptacle and the SMA jacks from libs and the pads and holes from KiCad's stock
libraries, draws the legs, the sense and CC tracks, the stitching vias, the pours and the rule areas that keep the
pours off the legs, fills the zones, saves, writes the stack-up block into the file (pcbnew cannot) and reads the
board back. The outline, net, zone and stack-up helpers are the HAT flat cable's (../../hat-flat-cable/pcb/).
"""

import json
import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "hat-flat-cable", "pcb"))
import kicad_write as cable  # noqa: E402

P, mm, lid, net = cable.P, cable.mm, cable.lid, cable.net
STOCK = os.environ.get("KICAD10_FOOTPRINT_DIR", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
LIBS_KEYS = ("hirose", "samtec")             # footprint libraries from libs; the rest are KiCad's stock


def area(board, a):
    zz = pcbnew.ZONE(board)
    zz.SetIsRuleArea(True)
    ls = pcbnew.LSET()
    for name in a["layers"]:
        ls.AddLayer(lid(board, name))
    zz.SetLayerSet(ls)
    zz.SetZoneName(a["name"])
    for flag in ("Tracks", "Vias", "Pads", "ZoneFills", "Footprints"):
        getattr(zz, "SetDoNotAllow" + flag)(flag.lower() in a["keepout"])
    o = zz.Outline()
    o.NewOutline()
    for x, y in a["poly"]:
        o.Append(P(x, y))
    board.Add(zz)


def footprint(board, libs, f, cache):
    lib, name = f["fpid"].split(":", 1)
    folder = (os.path.join(libs, "footprints") if lib in LIBS_KEYS else
              os.path.join(HERE, "..", "..", "lib", "footprints") if lib.startswith("T1_") else STOCK)
    fp = pcbnew.FootprintLoad(os.path.join(folder, lib + ".pretty"), name)
    if fp is None:
        raise SystemExit("footprint not found: " + f["fpid"])
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(f["ref"])
    fp.SetValue(f["value"])
    if f.get("path"):
        fp.SetPath(pcbnew.KIID_PATH(f["path"]))
        fp.SetSheetname(f.get("sheetname", ""))
        fp.SetSheetfile(f.get("sheetfile", ""))
    for k, v in sorted(f.get("fields", {}).items()):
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
    if f.get("ref_hidden"):
        fp.Reference().SetVisible(False)
    if f.get("exclude_from_bom") is not None:
        fp.SetExcludedFromBOM(f["exclude_from_bom"])
    board.Add(fp)
    if f.get("side") == "back":                  # on the back face, mirrored left to right (once on the board)
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    ref = fp.Reference()                         # upright (CRAFT-03), where the plan puts it (CRAFT-09, CRAFT-10)
    ref.SetTextAngleDegrees(f.get("ref_angle", 0))
    if f.get("ref_at"):
        ref.SetPosition(P(*f["ref_at"]))


def stackup_block(layers, finish):
    """The cable's stackup block with each layer's colour (mask and silk, CRAFT-71; fab-notes.toml)."""
    text = cable.stackup_block(layers, finish)
    for L in layers:
        if "color" in L:
            text = text.replace('(layer "%s" (type "%s")' % (L["name"], L["type"]),
                                '(layer "%s" (type "%s") (color "%s")' % (L["name"], L["type"], L["color"]))
    return text


def main():
    plan_path, out, stack_path = sys.argv[1:4]
    with open(plan_path) as fh:
        spec = json.load(fh)
    with open(stack_path) as fh:
        stack = json.load(fh)
    pcbnew.KIID.SeedGenerator(spec.get("seed", 11))
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(stack.get("copper_layers", 4))
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(stack["thickness"]))
    tb = board.GetTitleBlock()
    tb.SetTitle(spec["title"]["title"])
    tb.SetCompany("The OpenDAP Project")
    tb.SetRevision(spec["title"]["rev"])
    tb.SetDate(spec["title"]["date"])
    cable.outline(board, spec["width"], spec["height"], spec["corner_radius"])
    cache = {}
    libs = os.path.join(os.environ["ODAP_LIBS_DIR"], "kicad")
    for f in spec["footprints"]:
        footprint(board, libs, f, cache)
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
        cable.zone(board, z, cache)
    for a in spec["areas"]:
        area(board, a)
    for t in spec.get("texts", []):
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
