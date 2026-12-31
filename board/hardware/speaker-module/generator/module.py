"""The T1 speaker module board's schematic (schematic engine plugin API 1): the speaker's two spring lands, the two
spring pins to the main board and the location holes (the box's pegs), from ../module.toml. Run by
`odw sch generate board/hardware/speaker-module/schematic.toml`.

Nothing here is edited by hand afterwards: change the data and run it again."""

from __future__ import annotations

import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pcb"))
import layout  # noqa: E402

API = 1
RAILS = []
PATTERNS = {"SPK": ["*/SPK_P", "*/SPK_N"]}
NONE = {"Datasheet": "~", "Manufacturer": "~", "MPN": "~"}


def build(proj, api):
    api.configure(rails=RAILS, catalog=types.SimpleNamespace(parts={}, fields=lambda *a, **k: {},
                                                             compact=lambda key, *a: key))
    dp, dt, lo, files = api.drawparts, api.drawtables, api.layout, api.files
    data = layout.load()
    root = proj.sheet("speaker-module.kicad_sch", "root", "T1 speaker module",
                      "The speaker's springs to the main board's pads (board ADR 0035)", "A4")
    sh = proj.sheet("lands.kicad_sch", "blk.t1-speaker-module-lands", "Speaker lands",
                    "TP201-TP202: the speaker's spring contact lands, back face", "A4")
    ph = proj.sheet("pins.kicad_sch", "blk.t1-speaker-module-pins", "Pins and holes",
                    "J301-J302 spring pins to the main board, H301-H303 holes over the box's pegs", "A4")
    proj.number([root, sh, ph])
    for s in proj.sheets:
        s.base = int(s.page) * 100
    draw_lands(sh, api, data)
    draw_pins(ph, api, data)
    for x in (sh, ph):
        dt.finalize_tables(x)
        dp.local_flags(x)
        root.child(x, 0, 0, w=50.8)
    proj.resolve()
    proj.layout_children()
    lo.layout_rows(root, [("Speaker lands", [sh]), ("Pins and holes", [ph])])
    lo.check_reading(root)
    proj.assign_paths()
    lo.draw_root(root, ["1. The T1 speaker module board (board ADR 0035), generated from module.toml: it carries",
                        "   the speaker's output from its spring contacts to the main board's TP5501 and TP5502."])
    api.render(proj)
    classes, pats = files.netclasses(api.source("../rules/speaker-module-netclasses.toml"), PATTERNS)
    tv = {"OPENDAP_PROJECT": "T1 speaker module", "OPENDAP_BASE_VARIANT": "full"}
    api.write("speaker-module.kicad_pro", files.project_file(
        classes, pats, "${ODAP_LIBS_DIR}/kicad/drawing-sheets/opendap.kicad_wks", {}, tv, {}))
    api.write("sym-lib-table", files.sym_table())
    api.write("fp-lib-table", files.fp_table())
    for name, text in sorted(layout.footprints(data).items()):
        api.write("../lib/footprints/%s.pretty/%s.kicad_mod" % (layout.LIB, name), text)


def draw_lands(s, api, data):
    dp, lo = api.drawparts, api.layout
    fl = lo.Flow(s)
    sp = data["speaker"]
    for net, sign in (("SPK_P", "+"), ("SPK_N", "-")):
        m = s.mark()
        g = lo.Group(s, "Speaker spring land (%s)" % sign)
        dp.part(s, "Connector", "TestPoint", 101.6, 101.6, {"1": net}, prefix="TP", value="SpringLand", in_bom=False,
                extra=dict(NONE, Footprint=layout.LAND_FP,
                           Description="%s spring contact land (%s), back face" % (sp["mpn"], sign)))
        g.add((96.52, 93.98, 111.76, 104.14))
        fl.place(m, g.close())
    s.iface_rows = [["SPK_P, SPK_N", "Output to the speaker's springs ((+) and (-), data sheet p. 2)", "Open"]]
    s.rail_rows = [["-", "-", "-"]]
    api.drawtables.corner_notes(s, [
        "1. TP201 and TP202 are bare gold lands on the back face: the speaker's springs press on them (no part).",
    ])


def draw_pins(s, api, data):
    dp, lo = api.drawparts, api.layout
    fl = lo.Flow(s)
    pins = data["pins"]
    for net in ("SPK_P", "SPK_N"):
        m = s.mark()
        g = lo.Group(s, "Spring pin to the main board (%s)" % net)
        dp.part(s, "Connector", "TestPoint", 101.6, 101.6, {"1": net}, prefix="J", value=pins["mpn"], in_bom=True,
                extra={"Footprint": layout.PIN_FP, "Datasheet": "https://www.mill-max.com", "Manufacturer":
                       pins["manufacturer"], "MPN": pins["mpn"], "Description": "Spring-loaded pin, SMT, front face"})
        g.add((96.52, 93.98, 111.76, 104.14))
        fl.place(m, g.close())
    for _ in data["holes"]["at_mm"]:
        m = s.mark()
        g = lo.Group(s, "Location hole")
        dp.part(s, "Mechanical", "MountingHole", 101.6, 101.6, {}, prefix="H", value="LocationHole", in_bom=False,
                extra=dict(NONE, Footprint=layout.HOLE_FP, Description="Location hole over a speaker box peg"))
        g.add((96.52, 96.52, 111.76, 106.68))
        fl.place(m, g.close())
    s.iface_rows = [["SPK_P, SPK_N", "Input from the main board's class-D output (TP5501, TP5502)", "Open"]]
    s.rail_rows = [["-", "-", "-"]]
    api.drawtables.corner_notes(s, [
        "1. J301 and J302 are Mill-Max 0919-0 spring pins on the front face; they press on the main board's pads.",
    ])
