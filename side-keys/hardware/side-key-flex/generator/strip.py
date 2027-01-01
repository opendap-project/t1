"""A side-key strip's schematic (schematic engine plugin API 1): the tail that mates the board's FH35C-9S and the
strip's switches, from ../strips.toml; the project's folder (left/ or right/) names the strip. Spec:
side-keys/docs/specs/side-key-flex.md §2. Run by `odw sch generate side-keys/hardware/side-key-flex/<side>/schematic.toml`.

Nothing here is edited by hand afterwards: change the data and run it again."""

from __future__ import annotations

import os
import sys
import tomllib
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts as strip_parts  # noqa: E402

sys.path.insert(0, os.path.join(HERE, "..", "pcb"))
import layout  # noqa: E402  the nut's land and the locks, from the case's data

API = 1
RAILS = ["GND"]
BASE = 6900          # the switches keep the board's references (SW6901 to SW6904, spec §1)


def load(api):
    with open(api.source("../strips.toml"), "rb") as fh:
        return tomllib.load(fh)


def build(proj, api):
    api.configure(rails=RAILS, catalog=types.SimpleNamespace(parts=strip_parts.PARTS, fields=strip_parts.fields,
                                                             compact=strip_parts.compact))
    side = os.path.basename(os.path.normpath(api.config_dir))
    data = load(api)
    lo, dt = api.layout, api.drawtables
    title = "%s side-key strip" % side.capitalize()
    root = proj.sheet("side-key-%s.kicad_sch" % side, "root", title,
                      "The tail to the board's FH35C-9S and the strip's switches", "A4")
    tail = proj.sheet("tail.kicad_sch", "blk.skf-tail", "Tail",
                      "J201: the tail that mates the board's FH35C-9S, contact n to contact n", "A4")
    keys = proj.sheet("switches.kicad_sch", "blk.skf-switches", "Switches",
                      "The strip's EVQ-P7 switches, each line to ground when pressed", "A4")
    proj.number([root, tail, keys])
    tail.base = int(tail.page) * 100
    keys.base = BASE
    for s, draw in ((tail, draw_tail), (keys, draw_switches)):
        draw(s, api, data, side)
        dt.finalize_tables(s)
        api.drawparts.local_flags(s)
        root.child(s, 0, 0, w=50.8)
    proj.resolve()
    proj.layout_children()
    lo.layout_rows(root, [("Tail", [tail]), ("Switches", [keys])])
    lo.check_reading(root)
    proj.assign_paths()
    lo.draw_root(root, ["1. The %s side-key strip (side-keys/docs/specs/side-key-flex.md): one 2-layer" % side,
                        "   polyimide circuit, generated from strips.toml. The board's nets keep their names.",
                        "2. The pull-ups and the debounce are on the board (board schematic, buttons)."])
    api.render(proj)
    classes, pats = api.files.netclasses(api.source("../../rules/side-key-flex-netclasses.toml"), {"LS": ["/*"]})
    tv = {"OPENDAP_PROJECT": "T1 " + title, "OPENDAP_BASE_VARIANT": "full"}
    api.write("side-key-%s.kicad_pro" % side, api.files.project_file(
        classes, pats, "${ODAP_LIBS_DIR}/kicad/drawing-sheets/opendap.kicad_wks", {}, tv, {}))
    api.write("sym-lib-table", api.files.sym_table())
    api.write("fp-lib-table", api.files.fp_table())
    api.write("../lib/footprints/%s.pretty/%s.kicad_mod" % (layout.NUT_LIB, layout.NUT_FP),
              layout.nut_footprint(layout.load()))


def draw_tail(s, api, data, side):
    dp, lo, dt = api.drawparts, api.layout, api.drawtables
    contacts = data["contacts"][side]
    fl = lo.Flow(s)
    m = s.mark()
    g = lo.Group(s, "Tail, 9 contacts (spec §2)")
    gnd = [c for c, n in contacts.items() if n == "GND"]
    pins = {c: ("" if n == "GND" else (n or None)) for c, n in contacts.items()}
    pl = dp.ic(s, "Connector", "Conn_01x09_Pin", 101.6, 101.6, pins, prefix="J",
               extra={"Footprint": data["common"]["tail_footprint"], "Constraints": "FFX-01 to FFX-11, FFX-25",
                      "Stiffener_t": str(data["common"]["pi_t"]),
                      "Description": "Flex tail mating a Hirose FH35C-9S-0.3SHW (no part: the flex itself)"})
    xc = dp.side_collector(s, pl, gnd, "GND", 25.4)
    s.flag_at(xc, pl.pos(pl.pin(gnd[-1]))[1] + 2.54, "right", 5.08)
    g.add((pl.bbox[0], pl.bbox[1], xc + 15.24, pl.bbox[3] + 7.62))
    fl.place(m, g.close())
    s.iface_rows = [[n, "Output", "Switch line, to ground when pressed"] for n in contacts.values()
                    if n and n != "GND"]
    s.rail_rows = [["GND", "Body (1, 3, 5, 7, 9)", "The L2 plane under the lines (spec §3)"]]
    dt.corner_notes(s, [
        "1. Contact n of the tail meets contact n of the board's FH35C-9S (spec §2). Contacts with no",
        "   conductor (pad only): " + ", ".join(c for c, n in contacts.items() if not n) + ".",
    ])


def draw_switches(s, api, data, side):
    dp, lo, dt = api.drawparts, api.layout, api.drawtables
    fl = lo.Flow(s)
    for w in data[side]["switches"]:
        m = s.mark()
        g = lo.Group(s, "%s key, %s (spec §1)" % (w["name"], w["key"]))
        s.counters["SW"] = int(w["ref"][2:]) - BASE - 1           # the board's reference
        dp.part(s, "Switch", "SW_Push", 101.6, 101.6, {"1": w["net"], "2": "GND"}, key=w["key"], prefix="SW",
                extra={"Constraints": "FFX-36 (steel 0.3 under the courtyard)"})
        g.add((101.6 - 7.62 - len(w["net"]) * 1.27, 101.6 - 7.62, 101.6 + 15.24, 101.6 + 7.62))
        fl.place(m, g.close())
    full = layout.load()
    for i, _ in enumerate(layout.locks(full, side), 1):
        m = s.mark()
        g = lo.Group(s, "Lock nut %d (spec §6)" % i)
        dp.part(s, "Mechanical", "MountingHole", 101.6, 101.6, {}, key="strip-nut", prefix="H",
                extra={"Constraints": "Consigned from the case (part id strip-nut); reflowed with the switches"})
        g.add((101.6 - 7.62, 101.6 - 7.62, 101.6 + 15.24, 101.6 + 7.62))
        fl.place(m, g.close())
    s.iface_rows = [[w["net"], "Output", "%s key to ground when pressed" % w["name"]] for w in data[side]["switches"]]
    s.rail_rows = [["GND", "Tail (1, 3, 5, 7, 9)", "One terminal of every switch"]]
    dt.corner_notes(s, ["1. The EVQ-P7 is rated 10 µA at 2 V to 50 mA at 12 V DC (ANCTB21E p. 1)."])
