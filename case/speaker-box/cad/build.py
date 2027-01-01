#!/usr/bin/env python3
"""Build the T1 speaker box from its data: the plan (plan.py), the checks (check.py), the body's solid (FreeCAD,
freecad_write.py), its STEP in case/export/ and the STEP interference against the board's and the core's exports
(odw mech interfere).

    python3 case/speaker-box/cad/build.py            plan, checks, STEP, interference; writes checks.md
    python3 case/speaker-box/cad/build.py --check    exit 1 when checks.md is not what the data gives (no FreeCAD)

FreeCAD runs at nice 10, one process (freecadcmd, $FREECADCMD).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import check  # noqa: E402
import plan as planner  # noqa: E402

REPO = planner.REPO
EXPORT = os.path.join(REPO, "case", "export")
CHECKS = os.path.join(HERE, "checks.md")
STEP = "t1-speaker-box.step"
CORE_STEP = os.path.join(EXPORT, "t1-case-core.step")
BOARD_STEP = os.path.join(REPO, "board", "export", "t1-main-board.step")
FREECADCMD = os.environ.get("FREECADCMD", "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd")
OCC_CAP = os.path.join(os.path.dirname(os.path.dirname(HERE)), "cad", "occ_threads.py")  # one OCC thread
STAMP = "2026-01-01T00:00:00"


def low_priority():
    cmd = ["nice", "-n", "10"]
    if sys.platform == "darwin" and os.path.exists("/usr/sbin/taskpolicy"):
        cmd = ["/usr/sbin/taskpolicy", "-b"] + cmd
    return cmd


def stable_step(text, name):
    text = re.sub(r"FILE_NAME\('[^']*','[^']*'", "FILE_NAME('%s','%s'" % (name, STAMP), text, count=1)
    return re.sub(r"PRODUCT\('Open CASCADE STEP translator[^']*',\s*'Open CASCADE STEP translator[^']*'",
                  "PRODUCT('%s','%s'" % (name, name), text)


def board_back(facts):
    """Datum A: the board's front face at the board layer's top (the envelope record), less the board's thickness
    (board export), as the case core's plan sets it."""
    import tomllib
    with open(os.path.join(REPO, "product", "records", "envelope.toml"), "rb") as f:
        env = tomllib.load(f)
    z = env["body"]["thickness_mm"] / 2
    for layer in env["layer"]:
        if layer["id"] == "board":
            return round(z - facts["board"]["thickness"], 4)
        z -= layer["thickness_mm"]
    raise ValueError("the envelope has no board layer")


def table(rows):
    out = ["| Check | Value | Limit | Verdict | Note |", "|---|---|---|---|---|"]
    out += ["| %s | %s | %s | %s | %s |" % r for r in rows]
    return out


def dfm(box):
    m = box["mount"]
    return ["", "## Design for manufacturing", "",
            "| Item | Low scale (prototype, small batches) | High scale (production) |", "|---|---|---|",
            "| Body | Machined %s, the critical dimensions in one setup (±%.3f) | Moulded %s; the critical dimensions "
            "±%.3f in a precision mould; the duct and the dowel holes in the mould's pull direction (no side action) |"
            % (box["body"]["material"], box["body"]["critical_tol_mm"]["low"], box["body"]["material"],
               box["body"]["critical_tol_mm"]["high"]),
            "| Module board | The speaker module board (board ADR 0035), the box's lid | Same, panelised |",
            "| Assembly | Adhesive ring on the rim; speaker dropped in onto the locators; adhesive frame on the walls; "
            "module board over the pegs; three pegs heat-staked with a soldering-iron tip; gasket on the -y face; the "
            "box onto the core's two dowels, one %s screw from the back | Same steps by fixture; die-cut adhesives "
            "and gasket from a reel; a heat-staking press; an automatic screwdriver |" % m["screw"],
            "| Yield risk | The springs' window (two adhesive layers and one critical dimension); the staked pegs' "
            "seal; the gasket's compression | Same; a leak test of the closed box at incoming inspection |",
            "| Rework and repair | Back cover off, one screw: the box drops off its dowels without touching the "
            "board; the speaker is replaced by cutting the stakes and re-staking under a new board, or with a new box "
            "| Same |", "",
            "Ingress (IP65 aimed at, never a blocker): the box is closed on its own (adhesive frame, staked pegs, "
            "tented vias on the module board); its only opening is the duct, sealed to the core's slit by the "
            "gasket around the acoustic membrane on the wall's inner face."]


def interfere(tmp, p):
    odw = shutil.which("odw")
    if not odw:
        return ["odw not found: the STEP interference check did not run."]
    core_dir = os.path.join(REPO, "case", "core", "cad")
    sys.path.insert(0, core_dir)
    facts = json.load(open(os.path.join(REPO, "board", "export", "t1-main-board.facts.json")))
    lift = round(board_back(facts) - facts["step"]["seat_z"]["back"], 4)
    spec = os.path.join(tmp, "interfere.toml")
    box_step = os.path.join(EXPORT, STEP)
    with open(spec, "w") as fh:
        fh.write('schema = "opendap.interfere-spec/v1"\n'
                 '[[body]]\nname = "box"\nstep = "%s"\n'
                 '[[body]]\nname = "board"\nstep = "%s"\ntranslate = [0, 0, %s]\nsplit = true\n'
                 '[[body]]\nname = "core"\nstep = "%s"\n'
                 '[[pair]]\na = "box"\nb = "board"\nclearance_mm = 0.2\n'
                 '[[pair]]\na = "box"\nb = "core"\nclearance_mm = 0.0\n' % (box_step, BOARD_STEP, lift, CORE_STEP))
    rep = os.path.join(tmp, "interfere.json")
    r = subprocess.run([odw, "mech", "interfere", spec, "--report", rep], capture_output=True, text=True)
    if r.returncode not in (0, 1) or not os.path.exists(rep):
        return ["odw mech interfere did not run (exit %d): %s" % (r.returncode, (r.stderr or r.stdout).strip()[:200])]
    res = json.load(open(rep))
    out = ["| Pair | Item box (mm) | Volume (mm³) | Distance (mm) | Verdict |", "|---|---|---|---|---|"]
    for row in sorted(res["rows"], key=lambda r: (r["verdict"], r["b"]["bbox"])):
        bb = row["b"]["bbox"]
        out.append("| %s | %s | %.3f | %s | %s |" % (row.get("pair", row["b"].get("body", "")),
                                                   ", ".join("%.2f" % v for v in bb), row["volume_mm3"],
                                                   "" if row["distance_mm"] is None else "%.3f" % row["distance_mm"],
                                                   row["verdict"]))
    out += ["", "%d fail, %d tight." % (res["fail"], res["tight"])]
    return out


def report(box, core, facts, p, measured=None):
    rows = check.all_rows(box, core, facts, p, board_back(facts), measured)
    lv = p["levels"]
    out = ["# Speaker box checks", "",
           "Generated by `case/speaker-box/cad/build.py` from `case/speaker-box/box.toml`, the case core's data and the "
           "board export; do not edit.", "",
           "The box: main body x %.2f to %.2f, y %.2f to %.2f, z %.2f to %.2f (the walls' tops); extension to x %.2f, "
           "ear to x %.2f. Module board z %.2f to %.2f; speaker front face %.3f; seat rim %.3f." % (
               box["body"]["outline_mm"][0], box["body"]["outline_mm"][2], box["body"]["outline_mm"][1],
               box["body"]["outline_mm"][3], lv["bottom"], lv["wall_top"], p["x_end"],
               p["x_end"] + box["mount"]["ear_mm"]["length"], lv["board_under"], lv["board_top"],
               box["speaker"]["front_z_mm"], lv["rim_top"]), "",
           "Core interface: dowels at (%.2f, %.2f) round and (%.2f, %.2f) slot, %s screw at (%.2f, %.2f); lugs %s." % (
               tuple(p["sites"]["dowel_round"]) + tuple(p["sites"]["dowel_slot"]) + (box["mount"]["screw"],) +
               tuple(p["sites"]["screw"]) + ("; ".join("%s x %.2f to %.2f, y %.2f to %.2f, z %.2f to %.2f" % (
                   l["id"], l["box"][0], l["box"][2], l["box"][1], l["box"][3], l["z"][0], l["z"][1])
                   for l in p["lugs"]),)), "",
           "## Checks", ""]
    out += table(rows)
    out += dfm(box)
    return out, rows


def main(argv):
    if set(argv) - {"--check"}:
        raise SystemExit(__doc__)     # an unknown argument never starts a FreeCAD build
    box, core, facts = planner.inputs()
    p = planner.plan(box, core, facts)
    if "--check" in argv:
        out, _ = report(box, core, facts, p)
        text = "\n".join(out[:out.index("## Checks")])
        have = open(CHECKS).read() if os.path.exists(CHECKS) else ""
        if not have.startswith(text):
            print("build: %s is not what the data gives: python3 %s" % (CHECKS, __file__))
            return 1
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        pj, sp, pp = (os.path.join(tmp, n) for n in ("plan.json", "box.step", "props.json"))
        with open(pj, "w") as fh:
            json.dump(p, fh, sort_keys=True)
        env_ = dict(os.environ, BOX_PLAN=pj, BOX_STEP=sp, BOX_PROPS=pp)
        code = "exec(open(%r).read()); exec(open(%r).read())" % (OCC_CAP, os.path.join(HERE, "freecad_write.py"))
        r = subprocess.run(low_priority() + [FREECADCMD, "-c", code], capture_output=True, text=True, env=env_)
        if r.returncode != 0 or not os.path.exists(pp):
            sys.stderr.write(r.stdout[-2000:] + r.stderr[-2000:])
            raise SystemExit("build: the FreeCAD writer failed")
        props = json.load(open(pp))
        if props["solids"] != 1 or not props["valid"]:
            raise SystemExit("build: the body is not one valid solid: %s" % props)
        with open(sp) as fh:
            text = stable_step(fh.read(), STEP)
        with open(os.path.join(EXPORT, STEP), "w") as fh:
            fh.write(text)
        out, rows = report(box, core, facts, p, props["air_mm3"])
        out += ["", "## STEP interference", "",
                "The body's STEP (one valid solid, %.1f mm³) against the board's STEP (clearance 0.2 mm) and the "
                "core's STEP (contact allowed: the lugs are its seats)." % props["volume_mm3"], ""]
        out += interfere(tmp, p)
    with open(CHECKS, "w") as fh:
        fh.write("\n".join(out) + "\n")
    print("build: %d rows, %d fail; checks in %s" % (len(rows), sum(r[3] == "fail" for r in rows), CHECKS))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
