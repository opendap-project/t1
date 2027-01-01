#!/usr/bin/env python3
"""Build the side-key strips' boards, left/side-key-left.kicad_pcb and right/side-key-right.kicad_pcb, from their data.

Run with Python 3.11 or later (KiCad 10 installed), from anywhere:

    python3 side-keys/hardware/side-key-flex/pcb/build.py [left|right]            # the boards, route data applied
    python3 side-keys/hardware/side-key-flex/pcb/build.py [left|right] --route [--load-pause=HIGH:LOW]   # route/<side>.json
    python3 side-keys/hardware/side-key-flex/pcb/build.py [left|right] --check    # 0 when the committed boards are current
    python3 side-keys/hardware/side-key-flex/pcb/build.py [left|right] --drc      # and KiCad's DRC (composed rules)
    python3 side-keys/hardware/side-key-flex/pcb/build.py --budget                # the tail and lock budget, a matrix

Steps: layout.py computes each board from ../strips.toml; kicad_write.py writes it with KiCad's Python, with the
tail's hand-drawn stubs; the rest is route data (route/<side>.json, tools' odw route, from route/profile.toml and the
plan's keep-outs) applied on top; tools' odw pcb silk clips the footprints' silk. Every KiCad process runs with
ODAP_LIBS_DIR at the libs release side-keys/component.toml pins (env.py). Nothing here is edited by hand: change the data
and run it again; the same inputs give the same boards.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import env  # noqa: E402
import layout  # noqa: E402

NOTES = os.path.join(ROOT, "fab-notes.toml")
PROFILE = os.path.join(ROOT, "route", "profile.toml")

# The touch faceplate flex's stack-up v1, reused unchanged (spec §3; ../stackup.toml): the fab's 2-layer FPC D4,
# 0.156 mm; coverlay 12.5 um PI + 15 um adhesive each side; Board Setup's coverlay web and opening pcbway-flex v2.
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


def name(side):
    return "side-key-" + side


def project(side):
    return os.path.join(ROOT, side)


def board_path(side):
    return os.path.join(project(side), name(side) + ".kicad_pcb")


def route_data(side):
    return os.path.join(ROOT, "route", side + ".json")


def title_block(side):
    sch = toml(os.path.join(project(side), "schematic.toml"))
    return {"title": toml(NOTES)["titles"][side], "rev": sch["project"]["rev"], "date": sch["project"]["date"]}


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


def kicad_footprints():
    return os.environ.get("KICAD10_FOOTPRINT_DIR") or os.path.join(env.APP, "Contents", "SharedSupport", "footprints")


def fp_libs(side):
    """{library: folder} from the project's fp-lib-table, ${ODAP_LIBS_DIR} and ${KIPRJMOD} expanded."""
    import re
    with open(os.path.join(project(side), "fp-lib-table"), encoding="utf-8") as fh:
        rows = re.findall(r'\(lib \(name "([^"]+)"\)\(type "KiCad"\)\(uri "([^"]+)"\)', fh.read())
    var = {"ODAP_LIBS_DIR": env.libs_dir(), "KIPRJMOD": project(side), "KICAD10_FOOTPRINT_DIR": kicad_footprints()}
    return {n: re.sub(r"\$\{(\w+)\}", lambda m: var[m.group(1)], u) for n, u in rows}


def plan_and_netlist(side, tmp):
    """The plan with each footprint's symbol: library footprint, fields, path and pad nets (the schematic's)."""
    sch = os.path.join(project(side), name(side) + ".kicad_sch")
    net_p = os.path.join(tmp, name(side) + ".net")
    r = subprocess.run([env.cli(), "sch", "export", "netlist", "--format", "kicadsexpr", "-o", net_p, sch],
                       env=env.kicad_env(), capture_output=True, text=True)
    if r.returncode:
        sys.exit("netlist export failed:\n" + r.stdout + r.stderr)
    comps = env.netlist(net_p)
    data = layout.load()
    j = layout.tail_part(data, side)["ref"]
    plan = layout.plan(data, side, title_block(side), notes_text(), comps[j]["pins"])
    plan["vias"] = {v["name"]: {"drill_mm": v["drill_mm"], "diameter_mm": v["pad_mm"]} for v in toml(PROFILE)["via"]}
    libs = fp_libs(side)
    for f in plan["footprints"]:
        c = comps.get(f["ref"])
        if c is None:
            sys.exit("build: %s is not in the schematic" % f["ref"])
        f.update(pads=dict(c["pins"]), path=c["path"], value=c["value"], fpid=c["footprint"], fields=c["fields"],
                 sheetname=c["sheetname"], sheetfile=c["sheetfile"], exclude_from_bom=c["exclude_from_bom"],
                 dnp=c["dnp"])
        lib = f["fpid"].split(":", 1)[0]
        f["fplib"] = libs.get(lib) or os.path.join(kicad_footprints(), lib + ".pretty")
    missing = set(comps) - {f["ref"] for f in plan["footprints"]}
    if missing:
        sys.exit("build: no position for %s (strips.toml)" % ", ".join(sorted(missing)))
    return plan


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


def profile_with_keepouts(plan):
    """The profile text with a [[keepout]] per keep-out rule area of the plan, for odw route; the bend zone too
    (no via in it, CRAFT-205)."""
    with open(PROFILE, encoding="utf-8") as fh:
        text = fh.read().rstrip() + "\n"
    for a in plan["areas"]:
        keep = set(a["keepout"]) - {"zonefills"}
        if a["name"].startswith("BEND"):
            keep = {"vias"}
        if not keep:
            continue
        layers = ["F.Cu", "B.Cu"] if a["layers"] == "all" else [a["layers"]]
        kind = "keepout" if "tracks" in keep else "via_keepout"
        text += "\n# %s (layout.py)\n[[keepout]]\nlayers = %s\nkind = \"%s\"\npolygon_mm = [%s]\n" % (
            a["name"], json.dumps(layers), kind, ", ".join("[%.4f, %.4f]" % tuple(q) for q in a["poly"]))
    return text


def route_py():
    return os.path.join(env.tools_dir(), "electronics", "pcb", "route", "route.py")


def apply_route(side, board, plan, tmp):
    """route/<side>.json onto the board, after checking it was routed against this placement."""
    data = route_data(side)
    if not os.path.exists(data):
        return "no route data: the board has only the tail's stubs"
    with open(data) as fh:
        want = json.load(fh).get("placement_digest")
    kb = os.path.join(os.path.dirname(route_py()), "kicadboard.py")
    got = subprocess.run([env.kicad_python(), kb, "digest", board], env=env.kicad_env(), capture_output=True,
                         text=True).stdout.strip()
    if want != got:
        sys.exit("build: route/%s.json was routed against another placement; run build.py %s --route" % (side, side))
    prof_p = os.path.join(tmp, "profile.toml")
    with open(prof_p, "w") as fh:
        fh.write(profile_with_keepouts(plan))
    r = subprocess.run([sys.executable, route_py(), "apply", board, data, prof_p, "--keep-copper", "--fill"],
                       env=env.kicad_env(), capture_output=True, text=True)
    if r.returncode:
        sys.exit("odw route apply failed:\n" + r.stdout + r.stderr)
    return r.stdout.strip()


def silk(board):
    """The footprints' silk at 0.15 mm, clear of pads and via lands (tools' odw pcb silk, CRAFT-05, CRAFT-07)."""
    r = subprocess.run([sys.executable, os.path.join(env.tools_dir(), "electronics", "pcb", "silk", "silk.py"), board],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        sys.exit("odw pcb silk failed:\n" + r.stdout + r.stderr)
    return r.stdout.strip()


def write(side, out=None, quiet=False):
    out = out or board_path(side)
    pro = os.path.join(os.path.dirname(out), name(side) + ".kicad_pro")
    kept = open(pro, "rb").read() if os.path.exists(pro) else None
    with tempfile.TemporaryDirectory() as tmp:
        plan = plan_and_netlist(side, tmp)
        msg = [kicad_write(plan, out, tmp), apply_route(side, out, plan, tmp), silk(out)]
    if kept is not None:                                # the schematic generator owns the project file
        with open(pro, "wb") as fh:
            fh.write(kept)
    if not quiet:
        print("\n".join(m for m in msg if m))
    return plan


def route(side, passes="100", load_pause=None):
    """route/<side>.json: every line but the tail's stubs, which go in as protected wiring."""
    with tempfile.TemporaryDirectory() as tmp:
        plan = plan_and_netlist(side, tmp)
        wiring = {"tracks": plan["route"]["tracks"], "vias": plan["route"]["vias"]}
        plan["route"] = {"tracks": [], "vias": [], "lengths": {}}
        board = os.path.join(tmp, name(side) + ".kicad_pcb")
        for ext in (".kicad_pro", ".kicad_dru"):
            shutil.copyfile(os.path.join(project(side), name(side) + ext), os.path.join(tmp, name(side) + ext))
        kicad_write(plan, board, tmp)
        prof_p = os.path.join(tmp, "profile.toml")
        with open(prof_p, "w") as fh:
            fh.write(profile_with_keepouts(plan))
        w_p, out = os.path.join(tmp, "wiring.json"), os.path.join(tmp, "all.json")
        with open(w_p, "w") as fh:
            json.dump(wiring, fh)
        r = subprocess.run(["nice", "-n", "10", sys.executable, route_py(), "run", board, prof_p, "--stage", "all",
                            "--wiring", w_p, "--out", out, "--passes", passes]
                           + (["--load-pause", load_pause] if load_pause else []), env=env.kicad_env())
        if r.returncode:
            return r.returncode
        r = subprocess.run([sys.executable, route_py(), "merge", route_data(side), out], env=env.kicad_env())
    return r.returncode


def drc(side):
    with tempfile.TemporaryDirectory() as tmp:
        rpt = os.path.join(tmp, "drc.json")
        subprocess.run([env.cli(), "pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity", "-o",
                        rpt, board_path(side)], env=env.kicad_env(), capture_output=True, text=True)
        with open(rpt) as fh:
            rep = json.load(fh)
    return {"violations": rep.get("violations", []), "unconnected": rep.get("unconnected_items", []),
            "parity": rep.get("schematic_parity", [])}


def check(side):
    """0 when the committed board is what the data gives now, else 1 (the pre-commit hook)."""
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, name(side) + ".kicad_pcb")
        for ext in (".kicad_pro", ".kicad_dru"):
            shutil.copy(os.path.join(project(side), name(side) + ext), tmp)
        write(side, out, quiet=True)
        with open(out, "rb") as a, open(board_path(side), "rb") as b:
            same = a.read() == b.read()
    if not same:
        print("%s.kicad_pcb is stale: run side-keys/hardware/side-key-flex/pcb/build.py %s" % (name(side), side))
    return 0 if same else 1


def budget():
    """The tail budget (FFX-28) and the locks' clearance to the switch lands, both strips, as an evaluation matrix;
    0 when every row passes."""
    d, ok = layout.load(), True
    print("| strip | item | value | limit | result |\n|---|---|---|---|---|")
    for side in layout.SIDES:
        for item, value, limit, good in layout.budget(d, side) + layout.lock_clearance(d, side):
            ok &= good
            print("| %s | %s | %s | %s | %s |" % (side, item, value, limit, "pass" if good else "FAIL"))
    return 0 if ok else 1


def main(argv):
    if "--budget" in argv:
        return budget()
    sides = [a for a in argv if a in layout.SIDES] or list(layout.SIDES)
    code = 0
    for side in sides:
        if "--check" in argv:
            code |= check(side)
            continue
        if "--route" in argv:
            lp = [a.split("=", 1)[1] for a in argv if a.startswith("--load-pause=")]
            code |= route(side, load_pause=lp[0] if lp else None)
            if code:
                return code
        write(side)
        if "--drc" in argv:
            r = drc(side)
            print("%s DRC: %d violations, %d unconnected, %d parity" % (
                side, len(r["violations"]), len(r["unconnected"]), len(r["parity"])))
            for v in r["violations"][:20]:
                print("  %s %s: %s" % (v.get("severity"), v.get("type"), v.get("description")))
            code |= 1 if (r["unconnected"] or r["parity"] or any(v.get("severity") == "error" for v in
                                                                  r["violations"])) else 0
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
