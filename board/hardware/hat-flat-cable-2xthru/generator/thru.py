"""The HAT flat cable 2x-thru board's schematic (schematic engine plugin API 1): two SMA jacks joined by the line,
and the mounting holes, from ../thru.toml and the fixture board's data. Run by
`odw sch generate board/hardware/hat-flat-cable-2xthru/schematic.toml`.

Nothing here is edited by hand afterwards: change the data and run it again."""

from __future__ import annotations

import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pcb"))
import layout  # noqa: E402

API = 1
RAILS = ["GND"]
PATTERNS = {"LEG_50SE": ["*/THRU"]}
HOLE = {"Datasheet": "~", "Manufacturer": "~", "MPN": "~"}


def build(proj, api):
    api.configure(rails=RAILS, catalog=types.SimpleNamespace(parts={}, fields=lambda *a, **k: {},
                                                             compact=lambda key, *a: key))
    dp, dt, lo, files = api.drawparts, api.drawtables, api.layout, api.files
    data = layout.load()
    root = proj.sheet("hat-flat-cable-2xthru.kicad_sch", "root", "HAT flat cable 2x-thru",
                      "Two fixture SMA transitions back to back (spec §14 C2)", "A3")
    sh = proj.sheet("thru.kicad_sch", "blk.hfc-2xthru", "Jacks and line",
                    "J201 and J202 joined by the 50 ohm line", "A3")
    hs = proj.sheet("holes.kicad_sch", "blk.hfc-2xthru-holes", "Mounting holes", "H301-H304", "A3")
    proj.number([root, sh, hs])
    for s in proj.sheets:
        s.base = int(s.page) * 100
    draw(sh, api, data)
    draw_holes(hs, api, data)
    for x in (sh, hs):
        dt.finalize_tables(x)
        dp.local_flags(x)
        root.child(x, 0, 0, w=50.8)
    proj.resolve()
    proj.layout_children()
    lo.layout_rows(root, [("Jacks and line", [sh]), ("Mounting holes", [hs])])
    lo.check_reading(root)
    proj.assign_paths()
    lo.draw_root(root, ["1. The 2x-thru board of the T1 HAT flat cable's coupon fixture (board/docs/specs/",
                        "   hat-flat-cable.md §14, C2), generated from thru.toml and the fixture's legs."])
    api.render(proj)
    classes, pats = files.netclasses(api.source("../rules/hat-flat-cable-fixture-netclasses.toml"), PATTERNS)
    tv = {"OPENDAP_PROJECT": "T1 HAT flat cable 2x-thru", "OPENDAP_BASE_VARIANT": "full"}
    api.write("hat-flat-cable-2xthru.kicad_pro", files.project_file(
        classes, pats, "${ODAP_LIBS_DIR}/kicad/drawing-sheets/opendap.kicad_wks", {}, tv, {}))
    api.write("sym-lib-table", files.sym_table())
    api.write("fp-lib-table", files.fp_table())
    fpid = data["mounting"]["footprint"]
    if layout.fx.board_fpid(fpid) != fpid:          # the fixture's normalised land, written identically
        api.write("../lib/footprints/%s.pretty/%s.kicad_mod" % (layout.fx.LOCAL_LIB, fpid.split(":", 1)[1]),
                  layout.fx._silklands().normalise(layout.fx.stock_text(fpid)))


def draw(s, api, data):
    dp, lo = api.drawparts, api.layout
    fl = lo.Flow(s)
    lib, name = data["fixture_data"]["sma"]["symbol"].split(":", 1)
    for side in ("left", "right"):
        m = s.mark()
        g = lo.Group(s, "SMA jack, %s edge" % side)
        p = dp.ic(s, lib, name, 101.6, 101.6, {"1": layout.LINE, "2": "GND"}, prefix="J")
        if side == "left":
            s.flag_mid(p, "2", "down")              # GND: the instruments' grounds, through the jacks' bodies
        g.add(p.bbox)
        fl.place(m, g.close())
    s.iface_rows = [["THRU", "Bidirectional, the 50 ohm line between the jacks", "Open"]]
    s.rail_rows = [["GND", "None", "the jacks' bodies and the pours"]]
    api.drawtables.corner_notes(s, [
        "1. THRU is two fixture legs back to back: twice a leg's length, with one neck at its centre twice the",
        "   legs' mean neck (pcb/layout.py), for the IEEE 370 2x-thru de-embedding of coupon C2.",
    ])


def draw_holes(s, api, data):
    dp, lo = api.drawparts, api.layout
    fl = lo.Flow(s)
    for _ in range(4):
        m = s.mark()
        g = lo.Group(s, "Mounting hole")
        dp.part(s, "Mechanical", "MountingHole", 101.6, 101.6, {}, prefix="H", value="MountingHole", in_bom=False,
                extra=dict(HOLE, Footprint=layout.fx.board_fpid(data["mounting"]["footprint"]),
                           Description="M3 mounting hole"))
        g.add((96.52, 96.52, 111.76, 106.68))
        fl.place(m, g.close())
    s.iface_rows = [["-", "-", "-"]]
    s.rail_rows = [["-", "-", "-"]]
    api.drawtables.corner_notes(s, ["1. M3 holes for the measurement bench's standoffs."])
