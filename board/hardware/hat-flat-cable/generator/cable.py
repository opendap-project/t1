"""The T1 HAT flat cable's schematic (schematic engine plugin API 1): the DF40C-50DP header at each end, contact n
to contact n (spec §3), each contact's net from the T1 HAT mount's contact map (interfaces/hat-mount/) through the
cable's net names (../cable.toml [nets]). Run by `odw sch generate board/hardware/hat-flat-cable/schematic.toml`.

Nothing here is edited by hand afterwards: change the data and run it again."""

from __future__ import annotations

import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nets as cable_nets  # noqa: E402

API = 1
RAILS = ["GND", "VBUS"]
# Net classes by net name (the classes are board/hardware/rules/hat-flat-cable-netclasses.toml's)
# the signal nets are hierarchical (/NAME), the rails global
PATTERNS = {"USB3_90D": ["/SSTX_*", "/SSRX_*"], "USB2_90D": ["/D_P", "/D_N"], "LS": ["/CC"], "PWR_VBUS": ["VBUS"]}


def build(proj, api):
    api.configure(rails=RAILS, catalog=types.SimpleNamespace(parts={}, fields=lambda *a, **k: {},
                                                             compact=lambda key, *a: key))
    dp, dt, lo, files = api.drawparts, api.drawtables, api.layout, api.files
    project = os.path.basename(os.path.normpath(api.config_dir))      # the folder: the cable's, or a coupon's
    data = cable_nets.load(cable_nets.project_cable(api.config_dir))
    by_contact = cable_nets.pad_nets(data)      # {land: net}: the line of the receptacle contact each land meets
    root = proj.sheet(project + ".kicad_sch", "root", "HAT flat cable",
                      "Two DF40C-50DP headers, land n to land n (spec §3)", "A3")
    ends = [proj.sheet("board-end.kicad_sch", "blk.hfc-board-end", "Board end",
                       "J201: mates the board's DF40C-50DS (blk.hat-signals)"),
            proj.sheet("device-end.kicad_sch", "blk.hfc-device-end", "Device-side end",
                       "J301: mates the device-side piece's DF40C-50DS")]
    proj.number([root, *ends])
    for s in proj.sheets:
        s.base = int(s.page) * 100
    for s in ends:
        draw(s, api, data, by_contact)
        dt.finalize_tables(s)
        dp.local_flags(s)
        root.child(s, 0, 0, w=50.8)
    proj.resolve()
    proj.layout_children()
    lo.layout_rows(root, [("Board end", [ends[0]]), ("Device-side end", [ends[1]])])
    lo.check_reading(root)
    proj.assign_paths()
    lo.draw_root(root, ["1. The T1 HAT flat cable (board/docs/specs/hat-flat-cable.md): one USB port, a",
                        "   DF40C-50DP header at each end, generated from cable.toml and the T1 HAT mount.",
                        *data.get("schematic_notes", [])])
    api.render(proj)
    classes, pats = files.netclasses(api.source("../rules/hat-flat-cable-netclasses.toml"), PATTERNS)
    tv = {"OPENDAP_PROJECT": data.get("project_title", "T1 HAT flat cable"), "OPENDAP_BASE_VARIANT": "full"}
    api.write(project + ".kicad_pro", files.project_file(
        classes, pats, "${ODAP_LIBS_DIR}/kicad/drawing-sheets/opendap.kicad_wks", {}, tv, {}))
    api.write("sym-lib-table", files.sym_table())
    api.write("fp-lib-table", files.fp_table())


def draw(s, api, data, by_contact):
    dp, lo = api.drawparts, api.layout
    fl = lo.Flow(s)
    lib, name = data["connector"]["symbol"].split(":", 1)
    m = s.mark()
    g = lo.Group(s, "DF40C-50DP-0.4V(51) header (spec §2; contact map: the T1 HAT mount)")
    pl = dp.ic(s, lib, name, 101.6, 101.6, {str(c): n for c, n in by_contact.items()}, prefix="J",
               extra={"Constraints": "HFC-12, HFC-16, HFC-18"})
    if s.block == "blk.hfc-board-end":     # VBUS and GND come from off the cable: their PWR_FLAGs, once
        for net in ("VBUS", "GND"):         # (ERC power_pin_not_driven)
            s.flag_mid(pl, str(min(k for k, n in by_contact.items() if n == net)), "up")
    g.add(pl.bbox)
    fl.place(m, g.close())
    s.iface_rows = [
        ["SSTX_P/N, SSRX_P/N", "Bidirectional", "USB 3 Gen 1, 90 Ω on L2 (HFC-02)"],
        ["D_P, D_N", "Bidirectional", "USB 2, 90 Ω on L2 (HFC-02)"],
        ["CC", "Bidirectional", "USB-C configuration channel, L2 (HFC-04)"],
        ["VBUS", "Supply, both directions", "15 contacts, L3 pour (HFC-13)"],
    ]
    s.rail_rows = [["VBUS", "None: a cable", "3.0 A continuous, 4.5 A fault ceiling (§9)"]]
    dt = api.drawtables
    dt.corner_notes(s, [
        "1. Land n of J201 joins land n of J301 (spec §3). Each land carries the T1 HAT mount's line of the",
        "   receptacle contact it meets: land n meets contact n + 1 (odd n) or n - 1 (even n), the DF40 mating",
        "   face to face; the device-side receptacle is placed so the cable leaves it over row " + cable_nets.device_receptacle_row(data) + ".",
        "2. Lands with no conductor (spare contacts and metal fittings): " + ", ".join(
            str(k) for k, n in by_contact.items() if n is None) + ".",
    ])
