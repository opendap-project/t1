#!/usr/bin/env python3
"""Build the HAT flat cable's coupon fixture board, hat-flat-cable-fixture.kicad_pcb, from its data.

Run with Python 3.11 or later (KiCad 10 installed):

    python3 board/hardware/hat-flat-cable-fixture/pcb/build.py          # the board
    python3 board/hardware/hat-flat-cable-fixture/pcb/build.py --drc    # and KiCad's DRC with the composed rules
    python3 board/hardware/hat-flat-cable-fixture/pcb/build.py --check  # 0 when the committed board is current
    ... --project board/hardware/hat-flat-cable-2xthru                    # the 2x-thru board instead


Steps: layout.py computes the board from ../fixture.toml and the T1 HAT mount (with --project, the project's own
pcb/layout.py: the 2x-thru's, from the same legs); the schematic's netlist gives every
part its reference, symbol path and nets; kicad_write.py writes the board with KiCad's Python; --drc runs kicad-cli's
DRC with the project's composed rules. Every KiCad process runs with ODAP_LIBS_DIR at the libs release
board/component.toml pins. The same inputs give the same board.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, HW)
sys.path.insert(0, os.path.join(HW, "main-board", "pcb"))
import kicadcli  # noqa: E402  board/hardware: kicad-cli and the pinned libs
import layout  # noqa: E402

PROJECT = NAME = SCH = NOTES = BOARD = None


def configure(project):
    """Point the build at a project folder: this one, or one whose pcb/layout.py plans another board on the same
    stack-up and writer (the 2x-thru)."""
    global PROJECT, NAME, SCH, NOTES, BOARD, layout
    PROJECT = os.path.abspath(project)
    NAME = os.path.basename(PROJECT)
    SCH = os.path.join(PROJECT, NAME + ".kicad_sch")
    NOTES = os.path.join(PROJECT, "fab-notes.toml")
    BOARD = os.path.join(PROJECT, NAME + ".kicad_pcb")
    own = os.path.join(PROJECT, "pcb", "layout.py")
    if os.path.abspath(os.path.dirname(own)) != HERE:
        spec = importlib.util.spec_from_file_location(NAME.replace("-", "_") + "_layout", own)
        layout = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(layout)


import netlist as nlmod  # noqa: E402  the main board's KiCad netlist reader

sys.path.insert(0, os.path.join(HW, "hat-flat-cable", "pcb"))

_spec = importlib.util.spec_from_file_location("cable_build", os.path.join(HW, "hat-flat-cable", "pcb", "build.py"))
cable = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cable)                    # its netlist binding, DRC and note wrapping, shared

KICAD_PY = cable.KICAD_PY

# stackup.toml: the fab's 4-layers PCB Regular 1.6 mm (1 oz / 1 oz); the mask is assumed (20 um, Dk 3.5).
STACK = {
    "thickness": 1.61, "finish": "ENIG",
    "layers": [
        {"name": "F.SilkS", "type": "Top Silk Screen", "color": "White"},
        {"name": "F.Paste", "type": "Top Solder Paste"},
        {"name": "F.Mask", "type": "Top Solder Mask", "color": "Green", "thickness": 0.02, "material": "LPI", "epsilon_r": 3.5},
        {"name": "F.Cu", "type": "copper", "thickness": 0.035},
        {"name": "dielectric 1", "type": "prepreg", "thickness": 0.1855, "material": "7628 RC46%", "epsilon_r": 4.74},
        {"name": "In1.Cu", "type": "copper", "thickness": 0.035},
        {"name": "dielectric 2", "type": "core", "thickness": 1.03, "material": "FR4", "epsilon_r": 4.6},
        {"name": "In2.Cu", "type": "copper", "thickness": 0.035},
        {"name": "dielectric 3", "type": "prepreg", "thickness": 0.1855, "material": "7628 RC46%", "epsilon_r": 4.74},
        {"name": "B.Cu", "type": "copper", "thickness": 0.035},
        {"name": "B.Mask", "type": "Bottom Solder Mask", "color": "Green", "thickness": 0.02, "material": "LPI", "epsilon_r": 3.5},
        {"name": "B.Paste", "type": "Bottom Solder Paste"},
        {"name": "B.SilkS", "type": "Bottom Silk Screen", "color": "White"},
    ],
}


def stack():
    """The project's stack-up: its layout's STACK when it plans another build (the speaker module's 2 layers),
    else the fixture's."""
    return getattr(layout, "STACK", STACK)


def title_block():
    with open(os.path.join(PROJECT, "schematic.toml"), "rb") as fh:
        sch = tomllib.load(fh)
    with open(NOTES, "rb") as fh:
        title = tomllib.load(fh)["title"]
    return {"title": title, "rev": sch["project"]["rev"], "date": sch["project"]["date"]}


def notes_text():
    """fab-notes.toml as the board's fabrication-notes text (CRAFT-60): numbered by section, as the cable's."""
    with open(NOTES, "rb") as fh:
        notes = tomllib.load(fh)
    out, section, n = ["Fabrication notes"], None, 0
    for note in notes["note"]:
        if note["section"] != section:
            section = note["section"]
            out.append(section)
        n += 1
        out.append("%d. %s" % (n, note["text"].format(thickness_mm=stack()["thickness"])))
    return "\n".join(cable.wrap(s) for s in out)


def write(out=None, quiet=False):
    out = out or BOARD
    env = kicadcli.env()
    with tempfile.TemporaryDirectory() as tmp:
        plan_p, stack_p, net_p = (os.path.join(tmp, n) for n in ("plan.json", "stack.json", "fixture.net"))
        r = subprocess.run([kicadcli.cli(), "sch", "export", "netlist", "--format", "kicadsexpr", "-o", net_p, SCH],
                           env=env, capture_output=True, text=True)
        if r.returncode:
            sys.exit("netlist export failed:\n" + r.stdout + r.stderr)
        board = layout.plan(meta=title_block(), notes=notes_text())
        board["title"] = title_block()
        with open(plan_p, "w") as fh:
            json.dump(cable.with_netlist(board, nlmod.load(net_p)), fh)
        with open(stack_p, "w") as fh:
            json.dump(stack(), fh)
        r = subprocess.run([KICAD_PY, os.path.join(HERE, "kicad_write.py"), plan_p, out, stack_p], env=env,
                           capture_output=True, text=True)
    if r.returncode:
        sys.exit("kicad_write.py failed:\n" + r.stdout + r.stderr)
    if not quiet:
        print(r.stdout.strip())


def check():
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, NAME + ".kicad_pcb")
        write(out, quiet=True)
        with open(out, "rb") as a, open(BOARD, "rb") as b:
            same = a.read() == b.read()
    if not same:
        print(f"{NAME}.kicad_pcb is stale: run pcb/build.py")
    return 0 if same else 1


def main(argv):
    argv = list(argv)
    project = os.path.dirname(HERE)
    if "--project" in argv:
        i = argv.index("--project")
        project = argv[i + 1]
        del argv[i:i + 2]
    configure(project)
    if "--check" in argv:
        return check()
    write()
    if "--drc" in argv:
        rep = cable.drc(BOARD)
        counts = {}
        for v in rep["violations"]:
            counts[(v["severity"], v["type"])] = counts.get((v["severity"], v["type"]), 0) + 1
        for (sev, typ), n in sorted(counts.items()):
            print(f"  {sev:8} {typ}: {n}")
        for u in rep["unconnected"][:10]:
            print("  unconnected:", u.get("description"), [i.get("description") for i in u.get("items", [])])
        print(f"DRC: {len(rep['violations'])} violations, {len(rep['unconnected'])} unconnected, "
              f"{len(rep['parity'])} parity")
        return 1 if rep["violations"] or rep["unconnected"] or rep["parity"] else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
