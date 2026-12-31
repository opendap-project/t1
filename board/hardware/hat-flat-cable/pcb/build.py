#!/usr/bin/env python3
"""Build the T1 HAT flat cable's board, hat-flat-cable.kicad_pcb, from its data.

Run with Python 3.11 or later (KiCad 10 installed):

    python3 board/hardware/hat-flat-cable/pcb/build.py          # the board
    python3 board/hardware/hat-flat-cable/pcb/build.py --drc    # and KiCad's DRC with the composed rules
    python3 board/hardware/hat-flat-cable/pcb/build.py --check  # 0 when the committed board is current
    python3 board/hardware/hat-flat-cable/pcb/build.py --project board/hardware/hat-flat-cable-c3 [--drc|--check]
                                                                # a coupon: its cable.toml extends the cable's

Steps: layout.py computes the board from ../cable.toml and the T1 HAT mount; kicad_write.py writes it with KiCad's
Python; --drc runs kicad-cli's DRC (the project's composed rules, hat-flat-cable.kicad_dru) and prints its counts.
Every KiCad process runs with ODAP_LIBS_DIR at the libs release board/component.toml pins. Nothing here is edited by
hand: change the data or the layout and run it again; the same inputs give the same board.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
HW = os.path.dirname(PROJECT)
sys.path.insert(0, HERE)
sys.path.insert(0, HW)
sys.path.insert(0, os.path.join(HW, "main-board", "pcb"))
import kicadcli  # noqa: E402  board/hardware: kicad-cli and the pinned libs
import layout  # noqa: E402
import netlist as nlmod  # noqa: E402  the main board's KiCad netlist reader

SCH = NOTES = BOARD = NAME = None


def use_project(folder):
    """Point the build at a project folder: the cable's (the default) or a coupon's, whose cable.toml extends it.
    Its files are named after the folder."""
    global PROJECT, SCH, NOTES, BOARD, NAME
    PROJECT = os.path.abspath(folder)
    NAME = os.path.basename(PROJECT)
    SCH = os.path.join(PROJECT, NAME + ".kicad_sch")
    NOTES = os.path.join(PROJECT, "fab-notes.toml")
    BOARD = os.path.join(PROJECT, NAME + ".kicad_pcb")


use_project(PROJECT)
KICAD_PY = os.environ.get("KICAD_PY", "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/"
                                      "Current/bin/python3")

# Spec §4: the fab's 4-layer FPC with a 20 um adhesive under L1, 0.275 mm (stackup.toml); Dk 3.5 assumed for the
# adhesive-based dielectrics (§4). Coverlay 12.5 um PI + 15 um adhesive each side. Board Setup's coverlay web and
# opening: pcbway-flex v2 (libs v0.3.21 README: 0.5 mm web, 0.10 mm per side, both provisional).
STACK = {
    "thickness": 0.275, "finish": "ENIG", "coverlay_web": 0.5, "coverlay_expansion": 0.10,
    "layers": [
        {"name": "F.SilkS", "type": "Top Silk Screen"},
        {"name": "F.Paste", "type": "Top Solder Paste"},
        {"name": "F.Mask", "type": "Top Solder Mask", "thickness": 0.0275, "material": "Polyimide coverlay"},
        {"name": "F.Cu", "type": "copper", "thickness": 0.018},
        {"name": "dielectric 1", "type": "core", "thickness": 0.058, "material": "Adhesive 20 / PI 25 / bond 13",
         "epsilon_r": 3.5},
        {"name": "In1.Cu", "type": "copper", "thickness": 0.012},
        {"name": "dielectric 2", "type": "core", "thickness": 0.051, "material": "Adhesive 13 / PI 25 / adhesive 13",
         "epsilon_r": 3.5},
        {"name": "In2.Cu", "type": "copper", "thickness": 0.012},
        {"name": "dielectric 3", "type": "core", "thickness": 0.051, "material": "Bond 13 / PI 25 / adhesive 13",
         "epsilon_r": 3.5},
        {"name": "B.Cu", "type": "copper", "thickness": 0.018},
        {"name": "B.Mask", "type": "Bottom Solder Mask", "thickness": 0.0275, "material": "Polyimide coverlay"},
        {"name": "B.Paste", "type": "Bottom Solder Paste"},
        {"name": "B.SilkS", "type": "Bottom Silk Screen"},
    ],
}


def title_block():
    """The title block from the schematic's settings and the fab notes' title (CRAFT-24)."""
    with open(os.path.join(PROJECT, "schematic.toml"), "rb") as fh:
        sch = tomllib.load(fh)
    with open(NOTES, "rb") as fh:
        title = tomllib.load(fh)["title"]
    return {"title": title, "rev": sch["project"]["rev"], "date": sch["project"]["date"]}


def notes_text():
    """fab-notes.toml as the board's fabrication-notes text (CRAFT-60, CRAFT-212): numbered by section."""
    with open(NOTES, "rb") as fh:
        notes = tomllib.load(fh)
    out, section, n = ["Fabrication notes"], None, 0
    for note in notes["note"]:
        if note["section"] != section:
            section = note["section"]
            out.append(section)
        n += 1
        out.append("%d. %s" % (n, note["text"].format(thickness_mm=STACK["thickness"])))
    return "\n".join(wrap(s) for s in out)


def wrap(s, width=100):
    """One note on lines of at most `width` characters, continuation lines indented."""
    words, lines, cur = s.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = "   " + w
        else:
            cur = (cur + " " + w) if cur else w
    lines.append(cur)
    return "\n".join(lines)


def with_netlist(board, nl):
    """Give the plan the schematic's references, symbol paths and net names: each pad takes its pin's net, and each
    track, via and zone the full name of the net layout.py calls by its short one (/CC for CC)."""
    full = {}
    for f in board["footprints"]:
        c = nl.components.get(f["ref"])
        if c is None:
            sys.exit(f"build: {f['ref']} is not in the schematic")
        for pad, short in f["pads"].items():
            name = c.pins.get(pad)
            if short and name and full.setdefault(short, name) != name:
                sys.exit(f"build: {short} is {full[short]} and {name} in the schematic")
            if short and not name:
                sys.exit(f"build: {f['ref']} pad {pad} is {short} in the layout and unconnected in the schematic")
        f.update(pads=dict(c.pins), path=c.path, value=c.value, fpid=c.footprint, fields=dict(c.fields),
                 sheetname=c.sheet_names.rstrip("/").rsplit("/", 1)[-1], sheetfile=c.sheet_file)
    for key in ("tracks", "vias", "zones"):
        for item in board[key]:
            item["net"] = full[item["net"]]
    return board


def write(out=None, quiet=False):
    out = out or BOARD
    env = kicadcli.env()
    with tempfile.TemporaryDirectory() as tmp:
        plan_p, stack_p = os.path.join(tmp, "plan.json"), os.path.join(tmp, "stack.json")
        net_p = os.path.join(tmp, "cable.net")
        r = subprocess.run([kicadcli.cli(), "sch", "export", "netlist", "--format", "kicadsexpr", "-o", net_p, SCH],
                           env=env, capture_output=True, text=True)
        if r.returncode:
            sys.exit("netlist export failed:\n" + r.stdout + r.stderr)
        with open(plan_p, "w") as fh:
            json.dump(with_netlist(layout.plan(layout.cable_nets.load(layout.cable_nets.project_cable(PROJECT)),
                                                  meta=title_block(), notes=notes_text()), nlmod.load(net_p)), fh)
        with open(stack_p, "w") as fh:
            json.dump(STACK, fh)
        r = subprocess.run([KICAD_PY, os.path.join(HERE, "kicad_write.py"), plan_p, out, stack_p], env=env,
                           capture_output=True, text=True)
    if r.returncode:
        sys.exit("kicad_write.py failed:\n" + r.stdout + r.stderr)
    if not quiet:
        print(r.stdout.strip())


def drc(board=None):
    board = board or BOARD
    with tempfile.TemporaryDirectory() as tmp:
        rpt = os.path.join(tmp, "drc.json")
        subprocess.run([kicadcli.cli(), "pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity",
                        "-o", rpt, board], env=kicadcli.env(), capture_output=True, text=True)
        with open(rpt) as fh:
            rep = json.load(fh)
    out = {"violations": rep.get("violations", []), "unconnected": rep.get("unconnected_items", []),
           "parity": rep.get("schematic_parity", [])}
    return out


def check():
    """0 when the committed board is what the data gives now, else 1 (the pre-commit hook)."""
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, NAME + ".kicad_pcb")
        write(out, quiet=True)
        with open(out, "rb") as a, open(BOARD, "rb") as b:
            same = a.read() == b.read()
    if not same:
        print(f"{NAME}.kicad_pcb is stale: run pcb/build.py --project {os.path.relpath(PROJECT)}")
    return 0 if same else 1


def main(argv):
    if "--project" in argv:
        use_project(argv[argv.index("--project") + 1])
    if "--check" in argv:
        return check()
    write()
    if "--drc" in argv:
        rep = drc()
        counts = {}
        for v in rep["violations"]:
            counts[(v["severity"], v["type"])] = counts.get((v["severity"], v["type"]), 0) + 1
        for (sev, typ), n in sorted(counts.items()):
            print(f"  {sev:8} {typ}: {n}")
        print(f"DRC: {len(rep['violations'])} violations, {len(rep['unconnected'])} unconnected, "
              f"{len(rep['parity'])} parity")
        return 1 if rep["violations"] or rep["unconnected"] or rep["parity"] else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
