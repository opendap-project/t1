"""The HAT flat cable coupon fixture board's schematic (schematic engine plugin API 1): the DF40C-50DS receptacle with
the T1 HAT mount's contact map, an SMA jack on each pair leg, the four-wire pads, the CC pad and the mounting holes,
from ../fixture.toml. Run by `odw sch generate board/hardware/hat-flat-cable-fixture/schematic.toml`.

Nothing here is edited by hand afterwards: change the data and run it again."""

from __future__ import annotations

import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pcb"))
import layout  # noqa: E402

API = 1
RAILS = ["GND", "VBUS"]
PATTERNS = {"LEG_50SE": ["*/SSTX_*", "*/SSRX_*", "*/D_P", "*/D_N"], "LS": ["*/CC"], "PWR_VBUS": ["VBUS"]}
TP = {"Datasheet": "~", "Manufacturer": "~", "MPN": "~"}


def build(proj, api):
    api.configure(rails=RAILS, catalog=types.SimpleNamespace(parts={}, fields=lambda *a, **k: {},
                                                             compact=lambda key, *a: key))
    dp, dt, lo, files = api.drawparts, api.drawtables, api.layout, api.files
    data = layout.load()
    root = proj.sheet("hat-flat-cable-fixture.kicad_sch", "root", "HAT flat cable fixture",
                      "DF40C-50DS receptacle to SMA jacks (spec §14)", "A3")
    sig = proj.sheet("signals.kicad_sch", "blk.hfc-fixture-signals", "Receptacle and jacks",
                     "J201 receptacle, an SMA jack on each pair leg", "A3")
    pwr = proj.sheet("power.kicad_sch", "blk.hfc-fixture-power", "Pads and holes",
                     "Four-wire VBUS and GND pads, the CC pad, mounting holes", "A3")
    proj.number([root, sig, pwr])
    for s in proj.sheets:
        s.base = int(s.page) * 100
    draw_signals(sig, api, data)
    draw_power(pwr, api, data)
    for sh in (sig, pwr):
        dt.finalize_tables(sh)
        dp.local_flags(sh)
        root.child(sh, 0, 0, w=50.8)
    proj.resolve()
    proj.layout_children()
    lo.layout_rows(root, [("Receptacle and jacks", [sig]), ("Pads and holes", [pwr])])
    lo.check_reading(root)
    proj.assign_paths()
    lo.draw_root(root, ["1. The coupon fixture board of the T1 HAT flat cable (board/docs/specs/hat-flat-cable.md",
                        "   §14, C2 and C3), generated from fixture.toml and the T1 HAT mount."])
    api.render(proj)
    classes, pats = files.netclasses(api.source("../rules/hat-flat-cable-fixture-netclasses.toml"), PATTERNS)
    tv = {"OPENDAP_PROJECT": "T1 HAT flat cable fixture", "OPENDAP_BASE_VARIANT": "full"}
    api.write("hat-flat-cable-fixture.kicad_pro", files.project_file(
        classes, pats, "${ODAP_LIBS_DIR}/kicad/drawing-sheets/opendap.kicad_wks", {}, tv, {}))
    api.write("sym-lib-table", files.sym_table())
    api.write("fp-lib-table", files.fp_table())
    for name, text in sorted(layout.local_lands(data).items()):
        api.write("../lib/footprints/%s.pretty/%s.kicad_mod" % (layout.LOCAL_LIB, name), text)


def draw_signals(s, api, data):
    dp, lo = api.drawparts, api.layout
    fl = lo.Flow(s)
    nets = layout.contact_nets(data)
    lib, name = data["receptacle"]["symbol"].split(":", 1)
    m = s.mark()
    g = lo.Group(s, "DF40C-50DS-0.4V(51) receptacle (contact map: the T1 HAT mount)")
    pins = {str(c): nets.get(c) for c in range(1, 51)}
    pl = dp.ic(s, lib, name, 101.6, 101.6, pins, prefix="J")
    for net in ("VBUS", "GND"):              # supplied from the bench through the force pads
        s.flag_mid(pl, str(min(c for c, n in nets.items() if n == net)), "up")
    g.add(pl.bbox)
    fl.place(m, g.close())
    lib, name = data["sma"]["symbol"].split(":", 1)
    for line in data["sma"]["order"]:
        m = s.mark()
        g = lo.Group(s, "SMA jack: " + line)
        p = dp.ic(s, lib, name, 101.6, 101.6, {"1": data["nets"][line], "2": "GND"}, prefix="J")
        g.add(p.bbox)
        fl.place(m, g.close())
    s.iface_rows = [
        ["SSTX_P/N, SSRX_P/N, D_P/N", "Bidirectional, 50 ohm leg to each SMA jack", "Open"],
        ["CC", "Bidirectional, to test pad TP305", "Open"],
        ["VBUS, GND", "Input: the bench supply on the pads (Pads and holes)", "Open"],
    ]
    s.rail_rows = [["VBUS", "None", "spec §14 C5: the bench supply, four-wire"]]
    api.drawtables.corner_notes(s, [
        "1. J201 contact n carries the T1 HAT mount's line n: the cable mates it as it mates the T1's receptacle",
        "   or the device-side piece's, so one board serves either end of the cable.",
        "2. Contacts with no conductor (spares, metal fittings): " + ", ".join(
            str(c) for c in range(1, 51) if c not in nets) + ".",
    ])


def draw_power(s, api, data):
    dp, lo = api.drawparts, api.layout
    fl = lo.Flow(s)
    pw = data["power"]
    for key, net, fp in (("vbus_force", "VBUS", pw["pad_footprint"]), ("vbus_sense", "VBUS", pw["sense_footprint"]),
                         ("gnd_sense", "GND", pw["sense_footprint"]), ("gnd_force", "GND", pw["pad_footprint"]),
                         ("cc_pad", "CC", pw["cc_footprint"])):
        m = s.mark()
        g = lo.Group(s, key.replace("_", " "))
        dp.part(s, "Connector", "TestPoint", 101.6, 101.6, {"1": net}, prefix="TP", value=key, in_bom=False,
                extra=dict(TP, Footprint=layout.board_fpid(fp), Description="Fixture pad: " + key.replace("_", " ")))
        g.add((96.52, 93.98, 111.76, 104.14))
        fl.place(m, g.close())
    for _ in data["mounting"]["holes"]:
        m = s.mark()
        g = lo.Group(s, "Mounting hole")
        dp.part(s, "Mechanical", "MountingHole", 101.6, 101.6, {}, prefix="H", value="MountingHole", in_bom=False,
                extra=dict(TP, Footprint=layout.board_fpid(data["mounting"]["footprint"]), Description="M3 mounting hole"))
        g.add((96.52, 96.52, 111.76, 106.68))
        fl.place(m, g.close())
    s.iface_rows = [
        ["VBUS, GND", "Input: force pads TP301, TP304; sense pads TP302, TP303", "Open"],
        ["CC", "Bidirectional, test pad TP305", "Open"],
    ]
    s.rail_rows = [["VBUS", "None", "spec §14 C5: the bench supply, four-wire"]]
    api.drawtables.corner_notes(s, ["1. The sense pads tap the receptacle's end lands (contacts 3 and 4) on their own tracks, clear of every pour."])
