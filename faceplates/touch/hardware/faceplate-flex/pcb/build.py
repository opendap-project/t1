#!/usr/bin/env python3
"""Build the touch faceplate flex's board, faceplate-flex.kicad_pcb, from its data.

Run with Python 3.11 or later (KiCad 10 installed), from anywhere:

    python3 faceplates/touch/hardware/faceplate-flex/pcb/build.py          # the board, route data applied
    python3 faceplates/touch/hardware/faceplate-flex/pcb/build.py --drc    # and KiCad's DRC (composed rules)
    python3 faceplates/touch/hardware/faceplate-flex/pcb/build.py --check  # 0 when the committed board is current
    python3 faceplates/touch/hardware/faceplate-flex/pcb/build.py --route  # route the other lines: route/route.json

Steps: layout.py computes the board from ../flex.toml, the tail's geometry and the main board's J5301 (the tail lands
where the main board places its connector); kicad_write.py writes it with KiCad's Python, with the hand-drawn DSI
pairs (spec §4.1); the other lines are route data (route/route.json, tools' odw route, from route/profile.toml and
the plan's keep-outs) applied on top. --route writes route/route.json: the DSI pairs go to the router as protected
wiring. Every KiCad process runs with ODAP_LIBS_DIR at the libs release faceplates/touch/component.toml pins
(env.py). Nothing here is edited by hand: change the data or the layout and run it again; the same inputs give the
same board.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import env  # noqa: E402
import layout  # noqa: E402
import stagewiring  # noqa: E402

NAME = "faceplate-flex"
SCH = os.path.join(PROJECT, NAME + ".kicad_sch")
BOARD = os.path.join(PROJECT, NAME + ".kicad_pcb")
NOTES = os.path.join(PROJECT, "fab-notes.toml")
ROUTE = os.path.join(PROJECT, "route")
PROFILE = os.path.join(ROUTE, "profile.toml")
ROUTE_DATA = os.path.join(ROUTE, "route.json")
STAGES = ("head", "foot", "power")                   # route/profile.toml [[stage]], in routing order

# Stack-up v1 (../stackup.toml): the fab's 2-layer FPC D4, 0.156 mm on base copper; the adhesive Dk assumed 3.5
# (UNVERIFIED). Coverlay 12.5 um PI + 15 um adhesive each side. Board Setup's coverlay web and opening: pcbway-flex
# v2 (0.5 mm web, 0.10 mm per side, both provisional).
STACK = {
    "thickness": 0.156, "finish": "ENIG", "coverlay_web": 0.5, "coverlay_expansion": 0.10,
    "layers": [
        {"name": "F.SilkS", "type": "Top Silk Screen"},
        {"name": "F.Paste", "type": "Top Solder Paste"},
        {"name": "F.Mask", "type": "Top Solder Mask", "thickness": 0.0275, "material": "Polyimide coverlay"},
        {"name": "F.Cu", "type": "copper", "thickness": 0.018},
        {"name": "dielectric 1", "type": "core", "thickness": 0.065, "material": "Adhesive 20 / PI 25 / adhesive 20",
         "epsilon_r": 3.43},
        {"name": "B.Cu", "type": "copper", "thickness": 0.018},
        {"name": "B.Mask", "type": "Bottom Solder Mask", "thickness": 0.0275, "material": "Polyimide coverlay"},
        {"name": "B.Paste", "type": "Bottom Solder Paste"},
        {"name": "B.SilkS", "type": "Bottom Silk Screen"},
    ],
}


def toml(path):
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def j5301():
    """J5301's origin on the main board's page (flex.toml [connector] board_pcb)."""
    data = layout.mating.load()
    pcb = os.path.normpath(os.path.join(PROJECT, data["connector"]["board_pcb"]))
    with open(pcb, encoding="utf-8") as fh:
        text = fh.read()
    ref = text.index('(property "Reference" "%s"' % data["connector"]["board_ref"])
    head = text.rfind("\n\t(footprint ", 0, ref)
    m = re.search(r"\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", text[head:ref])
    if m is None or float(m.group(3) or 0) != 0:
        sys.exit("build: J5301 is not at rotation 0 on the main board; layout.py assumes it")
    return float(m.group(1)), float(m.group(2))


def title_block():
    sch = toml(os.path.join(PROJECT, "schematic.toml"))
    return {"title": toml(NOTES)["title"], "rev": sch["project"]["rev"], "date": sch["project"]["date"]}


def wrap(s, width=100):
    words, lines, cur = s.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = "   " + w
        else:
            cur = (cur + " " + w) if cur else w
    lines.append(cur)
    return "\n".join(lines)


def notes_text():
    """fab-notes.toml as the board's fabrication-notes text (CRAFT-60, CRAFT-212): numbered by section."""
    out, section, n = ["Fabrication notes"], None, 0
    for note in toml(NOTES)["note"]:
        if note["section"] != section:
            section = note["section"]
            out.append(section)
        n += 1
        out.append("%d. %s" % (n, note["text"].format(thickness_mm=STACK["thickness"])))
    return "\n".join(wrap(s) for s in out)


def fp_libs():
    """{library: folder} from the project's fp-lib-table, ${ODAP_LIBS_DIR} and ${KIPRJMOD} expanded; a library it does
    not list is KiCad's own (KiCad.app's footprints folder, KICAD10_FOOTPRINT_DIR)."""
    with open(os.path.join(PROJECT, "fp-lib-table"), encoding="utf-8") as fh:
        rows = re.findall(r'\(lib \(name "([^"]+)"\)\(type "KiCad"\)\(uri "([^"]+)"\)', fh.read())
    var = {"ODAP_LIBS_DIR": env.libs_dir(), "KIPRJMOD": PROJECT, "KICAD10_FOOTPRINT_DIR": kicad_footprints()}
    return {n: re.sub(r"\$\{(\w+)\}", lambda m: var[m.group(1)], u) for n, u in rows}


def kicad_footprints():
    return os.environ.get("KICAD10_FOOTPRINT_DIR") or os.path.join(env.APP, "Contents", "SharedSupport", "footprints")


def with_netlist(board, comps):
    """Each footprint takes its symbol's library footprint, fields, path and pad nets; a track, via or zone net the
    plan names must be one of the schematic's."""
    nets, libs = set(), fp_libs()
    for f in board["footprints"]:
        c = comps.get(f["ref"])
        if c is None:
            sys.exit("build: %s is not in the schematic" % f["ref"])
        f.update(pads=dict(c["pins"]), path=c["path"], value=c["value"], fpid=c["footprint"], fields=c["fields"],
                 sheetname=c["sheetname"], sheetfile=c["sheetfile"],
                 exclude_from_bom=c["exclude_from_bom"], dnp=c["dnp"])
        lib = f["fpid"].split(":", 1)[0]
        f["fplib"] = libs.get(lib) or os.path.join(kicad_footprints(), lib + ".pretty")
        nets.update(c["pins"].values())
    missing = set(comps) - {f["ref"] for f in board["footprints"]}
    if missing:
        sys.exit("build: no position for %s (flex.toml [pcb.parts])" % ", ".join(sorted(missing)))
    full = {}
    for n in nets:
        full.setdefault(n.rsplit("/", 1)[-1], set()).add(n)
    for item in board["route"]["tracks"] + board["route"]["vias"] + board["zones"]:
        if item["net"] in nets:
            continue
        cands = full.get(item["net"].rsplit("/", 1)[-1], set())
        if len(cands) != 1:
            sys.exit("build: the plan's net %s is not one net of the schematic" % item["net"])
        item["net"] = next(iter(cands))
    return board


def profile():
    """route/profile.toml as data."""
    return toml(PROFILE)


GROW = {"BL_LEDA": 0.2}  # FFX-24: 0.2 mm beside BL_LEDA: 0.1 mm over the router's 0.15 mm on each side, as it keeps a
                         # little under its clearance from a keep-out


def profile_with_keepouts(plan):
    """The profile text with a [[keepout]] per keep-out rule area of the plan, for odw route."""
    with open(PROFILE, encoding="utf-8") as fh:
        text = fh.read().rstrip() + "\n"
    for a in plan["areas"]:
        if not set(a["keepout"]) - {"zonefills"}:        # a zone-fill keep-out is the plane's, not the router's
            continue
        layers = ["F.Cu", "B.Cu"] if a["layers"] == "all" else [a["layers"]]
        kind = "keepout" if "vias" in a["keepout"] else "wire_keepout"
        text += "\n# %s (layout.py)\n[[keepout]]\nlayers = %s\nkind = \"%s\"\npolygon_mm = [%s]\n" % (
            a["name"], json.dumps(layers), kind, ", ".join("[%.4f, %.4f]" % tuple(q) for q in a["poly"]))
    for poly in plan["edge_keepouts"]:
        text += "\n[[keepout]]\nlayers = [\"F.Cu\", \"B.Cu\"]\nkind = \"keepout\"\npolygon_mm = [%s]\n" % (
            ", ".join("[%.4f, %.4f]" % tuple(q) for q in poly))
    return text


def plan_and_netlist(tmp):
    net_p = os.path.join(tmp, NAME + ".net")
    r = subprocess.run([env.cli(), "sch", "export", "netlist", "--format", "kicadsexpr", "-o", net_p, SCH],
                       env=env.kicad_env(), capture_output=True, text=True)
    if r.returncode:
        sys.exit("netlist export failed:\n" + r.stdout + r.stderr)
    comps = env.netlist(net_p)
    pins = {ref: {pad: n.rsplit("/", 1)[-1] for pad, n in comps[ref]["pins"].items()} for ref in ("J301", "J302")}
    plan = layout.plan(layout.mating.load(), j5301(), meta=title_block(), notes=notes_text(), pins=pins)
    plan["vias"] = {v["name"]: {"drill_mm": v["drill_mm"], "diameter_mm": v["pad_mm"]} for v in profile()["via"]}
    return with_netlist(plan, comps)


def kicad_write(plan, out, tmp):
    plan_p, stack_p = os.path.join(tmp, "plan.json"), os.path.join(tmp, "stack.json")
    with open(plan_p, "w") as fh:
        json.dump(plan, fh)
    with open(stack_p, "w") as fh:
        json.dump(STACK, fh)
    r = subprocess.run([env.kicad_python(), os.path.join(HERE, "kicad_write.py"), plan_p, out, stack_p],
                       env=env.kicad_env(), capture_output=True, text=True)
    if r.returncode:
        sys.exit("kicad_write.py failed:\n" + r.stdout + r.stderr)
    return r.stdout.strip()


def route_py():
    return os.path.join(env.tools_dir(), "electronics", "pcb", "route", "route.py")


def apply_route(board, plan, tmp):
    """route/route.json onto the board, after checking it was routed against this placement."""
    if not os.path.exists(ROUTE_DATA):
        return "no route data: the board has only the DSI pairs"
    with open(ROUTE_DATA) as fh:
        want = json.load(fh).get("placement_digest")
    kb = os.path.join(os.path.dirname(route_py()), "kicadboard.py")
    got = subprocess.run([env.kicad_python(), kb, "digest", board], env=env.kicad_env(), capture_output=True,
                         text=True).stdout.strip()
    if want != got:
        sys.exit("build: route/route.json was routed against another placement; run build.py --route")
    prof_p = os.path.join(tmp, "profile.toml")
    with open(prof_p, "w") as fh:
        fh.write(profile_with_keepouts(plan))
    r = subprocess.run([sys.executable, route_py(), "apply", board, ROUTE_DATA, prof_p, "--keep-copper", "--fill"],
                       env=env.kicad_env(), capture_output=True, text=True)
    if r.returncode:
        sys.exit("odw route apply failed:\n" + r.stdout + r.stderr)
    return r.stdout.strip()


def write(out=None, quiet=False):
    out = out or BOARD
    pro = os.path.join(os.path.dirname(out), NAME + ".kicad_pro")
    kept = open(pro, "rb").read() if os.path.exists(pro) else None
    with tempfile.TemporaryDirectory() as tmp:
        plan = plan_and_netlist(tmp)
        msg = [kicad_write(plan, out, tmp), apply_route(out, plan, tmp)]
    if kept is not None:                                # KiCad saves the project beside the board: the schematic
        with open(pro, "wb") as fh:                     # generator owns it (odw sch generate --check)
            fh.write(kept)
    if not quiet:
        print("\n".join(m for m in msg if m))
    return plan


def router_env():
    """Freerouting settings odw route does not pass yet, through its environment (stopgap until the route profile
    carries them): no stagnation fallback, whose auto-neckdown narrows lines that odw route then writes at their
    class width; no fan-out pass, which leaves stubs off pads the hand-drawn copper already reaches; the fab's hole to
    copper (0.2 mm)."""
    e = env.kicad_env()
    e["FREEROUTING__ROUTER__AUTOROUTER__STAGNATION_PASS_LIMIT"] = "100000"
    e["FREEROUTING__ROUTER__HOLE_CLEARANCE_UM"] = "200"
    e["FREEROUTING__ROUTER__FANOUT__ENABLED"] = "false"
    return e


def route(passes="100"):
    """route/route.json: every line but the hand-drawn copper (the DSI pairs, the escapes and the L2 buses), which
    goes in as protected wiring. In the route profile's stages, each with the earlier ones' copper protected: the
    head's lines and the 3V3 supply first, through the arm, then the rest."""
    with tempfile.TemporaryDirectory() as tmp:
        plan = plan_and_netlist(tmp)
        wiring = {"tracks": plan["route"]["tracks"], "vias": plan["route"]["vias"]}
        plan["route"] = {"tracks": [], "vias": [], "lengths": {}}
        board = os.path.join(tmp, NAME + ".kicad_pcb")
        for ext in (".kicad_pro", ".kicad_dru"):          # the net classes and rules odw route reads
            shutil.copyfile(os.path.join(PROJECT, NAME + ext), os.path.join(tmp, NAME + ext))
        kicad_write(plan, board, tmp)
        base = profile_with_keepouts(plan)
        prof = profile()
        stages = {s["name"]: s for s in prof["stage"]}
        planes = {p["net"] for p in prof.get("plane", [])}
        pads = {v["name"]: v["pad_mm"] for v in prof["via"]}
        with open(os.path.join(PROJECT, NAME + ".kicad_pro"), encoding="utf-8") as fh:
            patterns = json.load(fh)["net_settings"]["netclass_patterns"]
        outs = []
        for st in STAGES:
            # stopgap (stagewiring.py): the other nets' copper as keep-outs, not as net-less wiring
            mine, keepouts = stagewiring.split(wiring, stages[st], patterns, planes, pads, GROW)
            prof_p = os.path.join(tmp, "profile-%s.toml" % st)
            with open(prof_p, "w") as fh:
                fh.write(base + stagewiring.keepouts_toml(keepouts))
            w_p = os.path.join(tmp, "wiring-%s.json" % st)
            with open(w_p, "w") as fh:
                json.dump(mine, fh)
            out = os.path.join(tmp, "%s.json" % st)
            r = subprocess.run(["nice", "-n", "10", sys.executable, route_py(), "run", board, prof_p, "--stage", st,
                                "--wiring", w_p, "--out", out, "--passes", passes], env=router_env())
            if r.returncode:
                return r.returncode
            with open(out) as fh:
                data = json.load(fh)
            wiring = {"tracks": wiring["tracks"] + data["tracks"], "vias": wiring["vias"] + data["vias"]}
            outs.append(out)
        r = subprocess.run([sys.executable, route_py(), "merge", ROUTE_DATA] + outs, env=env.kicad_env())
    return r.returncode


def drc(board=None):
    board = board or BOARD
    with tempfile.TemporaryDirectory() as tmp:
        rpt = os.path.join(tmp, "drc.json")
        subprocess.run([env.cli(), "pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity", "-o",
                        rpt, board], env=env.kicad_env(), capture_output=True, text=True)
        with open(rpt) as fh:
            rep = json.load(fh)
    return {"violations": rep.get("violations", []), "unconnected": rep.get("unconnected_items", []),
            "parity": rep.get("schematic_parity", [])}


def check():
    """0 when the committed board is what the data gives now, else 1 (the pre-commit hook)."""
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, NAME + ".kicad_pcb")
        for ext in (".kicad_pro", ".kicad_dru"):          # the text variables (board properties), the fill's rules
            shutil.copy(os.path.join(PROJECT, NAME + ext), tmp)
        write(out, quiet=True)
        with open(out, "rb") as a, open(BOARD, "rb") as b:
            same = a.read() == b.read()
    if not same:
        print("%s.kicad_pcb is stale: run faceplates/touch/hardware/faceplate-flex/pcb/build.py" % NAME)
    return 0 if same else 1


def main(argv):
    if "--check" in argv:
        return check()
    if "--route" in argv:
        code = route()
        if code:
            return code
    write()
    if "--drc" in argv:
        rep = drc()
        counts = {}
        for v in rep["violations"]:
            counts[(v["severity"], v["type"])] = counts.get((v["severity"], v["type"]), 0) + 1
        for (sev, typ), n in sorted(counts.items()):
            print("  %-8s %s: %d" % (sev, typ, n))
        print("DRC: %d violations, %d unconnected, %d parity" % (len(rep["violations"]), len(rep["unconnected"]),
                                                                  len(rep["parity"])))
        return 1 if rep["violations"] or rep["unconnected"] or rep["parity"] else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
