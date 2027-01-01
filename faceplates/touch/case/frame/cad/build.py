#!/usr/bin/env python3
"""Build the touch faceplate's frame (frame.toml) with the case core's FreeCAD writer: its STEP in the faceplate's
export/ and cad/checks.md (the plan's hash, its checks, the STEP's properties), so --check fails when the data moved
without a rebuild or a check fails.

    python3 faceplates/touch/case/frame/cad/build.py            plan, checks, STEP, checks.md
    python3 faceplates/touch/case/frame/cad/build.py --check    exit 1 when checks.md is stale or a check fails (no FreeCAD)
"""
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
EXPORT = os.path.join(REPO, "faceplates", "touch", "export")
CHECKS = os.path.join(HERE, "checks.md")
PROPS = os.path.join(HERE, "props.json")     # the export's mass and centre of gravity (export.py reads it)
STEP = "t1-touch-faceplate-frame.step"
ENVELOPE = "t1-touch-faceplate-display-envelope.step"   # the display module's envelope (plan.display_envelope)
WRITER = os.path.join(REPO, "case", "core", "cad", "freecad_write.py")
OCC_CAP = os.path.join(REPO, "case", "cad", "occ_threads.py")      # one OCC thread
FREECADCMD = os.environ.get("FREECADCMD", "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd")
STAMP = "2026-01-01T00:00:00"
MIN_WALL = 0.6          # the thinnest wall the frame keeps, the case core's thinnest skin (case core.toml, 0.6)
sys.path.insert(0, HERE)
import plan as planmod  # noqa: E402


def byid(p, i):
    return next(f for f in p["features"] if f["id"] == i)


def held(centre, r, pocket, n=3600):
    """The share of a sleeve's circumference outside the display's pocket, where the ring holds it."""
    out = 0
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = centre[0] + r * math.cos(a), centre[1] + r * math.sin(a)
        out += not (pocket[0] < x < pocket[2] and pocket[1] < y < pocket[3])
    return out / n


def finger_rows(i, p):
    """The display fingers: the wall their slots leave to the frame's edge, their force over the module's range and
    their strain at the largest module and bottomed in their slot (the lands' modulus and strain limit)."""
    d = i["t"]["display"]
    fg, e = d["fingers"], p["facts"]["edge"]
    length, thick, slot = fg["beam_mm"]
    study = planmod.sheet.load_toml(os.path.join(REPO, fg["modulus_from"]))
    opt = next(o for o in study["option"] if o["key"] == "f-fit-pads")
    emod, lim = opt["land_modulus_mpa"], opt["land_strain_max"]
    i_beam = (fg["z_mm"][1] - fg["z_mm"][0]) * thick ** 3 / 12
    lo, hi = fg["press_min_mm"], fg["press_min_mm"] + 2 * d["outline_tol_mm"]
    rows = []
    for n, f in enumerate(fg["at"], 1):
        s = byid(p, "finger-slot-%d" % n)["box"]
        ax = 1 if f["wall"] in ("top", "bottom") else 0
        outer = max(abs(s[ax]), abs(s[ax + 2]))
        rows.append(("finger %d: wall between its slot and the frame's edge" % n, e[ax] - outer, MIN_WALL,
                     e[ax] - outer >= MIN_WALL - 1e-9))
    rows += [("fingers: force on the smallest module (N)", 3 * emod * i_beam * lo / length ** 3, None, None),
             ("fingers: force on the largest module (N)", 3 * emod * i_beam * hi / length ** 3, None, None),
             ("fingers: deflection at the largest module, under the slot", hi, slot, hi < slot),
             ("fingers: strain bottomed in the slot (%)", 150 * slot * thick / length ** 2, 100 * lim,
              1.5 * slot * thick / length ** 2 <= lim + 1e-9)]
    return rows


def checks(i, p):
    """(name, value, limit, passes) for what the frame must keep."""
    fa, al = p["facts"], i["alignment"]
    pk, e, rows = fa["pocket"], fa["edge"], []
    half = [(i["cavity"][2] - i["cavity"][0]) / 2, (i["cavity"][3] - i["cavity"][1]) / 2]
    for n, pad in enumerate(al["pads"], 1):
        b = byid(p, "land-%d" % n)["box"]
        ax = 1 if pad["wall"] in ("top", "bottom") else 0
        face = max(abs(b[ax]), abs(b[ax + 2]))
        want = half[ax] - al["pad_mm"][1] - al["fit_mm"] / 2
        rows.append(("land %d's face, %s wall (mm from the centre)" % (n, pad["wall"]), face, want,
                     abs(face - want) < 1e-6))
        s = byid(p, "land-slot-%d" % n)["box"]
        inner = min(abs(s[ax]), abs(s[ax + 2]))
        wall = inner - (pk[2] if ax == 0 else (pk[3] if pad["wall"] == "top" else -pk[1]))
        rows.append(("land %d: wall between its slot and the display's pocket" % n, wall, MIN_WALL,
                     wall >= MIN_WALL - 1e-9))
    lens = byid(p, "lens-pocket")["size"]
    for name, v in (("ledge, sides", lens[0] / 2 - pk[2]), ("ledge, top", lens[1] / 2 - pk[3]),
                    ("ledge, bottom", lens[1] / 2 + pk[1]), ("wall beside the display's pocket", e[0] - pk[2])):
        rows.append((name, v, MIN_WALL, v >= MIN_WALL - 1e-9))
    rows += finger_rows(i, p)
    for n, (x, y) in enumerate(i["anchors"], 1):
        h = 1.0 if i["t"]["anchors"].get("ring_full") else held((x, y), i["sleeve_od"] / 2, pk)
        rows.append(("sleeve %d: share of its circumference the ring holds" % n, h, None, None))
    if fa.get("port"):
        rows += [("lens's port: " + n, v, lim, ok) for n, v, lim, ok in fa["port"]["rows"]]
    return rows


def head(i, p):
    digest = hashlib.sha256(json.dumps({"features": p["features"]}, sort_keys=True).encode()).hexdigest()
    fa = p["facts"]
    out = ["# The touch faceplate frame's build", "",
           "Generated by `build.py` from `../frame.toml` and the data it cites; do not edit.", "",
           "Plan sha256 %s: %d features. Outline %.2f x %.2f, R%.2f, z %.2f to %.2f (the seat to the front); the "
           "display's pocket %s; the lens's pocket a %.2f rim, the ledge at z %.2f, the lens %.2f x %.2f; the "
           "sleeves' rings from z %.2f. The display's envelope (its largest outline in the datum corner) %s, z %s." % (
               digest[:16], len(p["features"]), 2 * fa["edge"][0], 2 * fa["edge"][1], fa["radius"], fa["seat_z"],
               fa["top_z"], fa["pocket"], i["t"]["lens"]["rim_mm"], fa["ledge_z"], fa["lens"][0], fa["lens"][1],
               fa["ring_z0"], fa["display_envelope"]["box"], fa["display_envelope"]["z"]), "",
           "| Check | Value | Limit | Result |", "|---|---|---|---|"]
    for name, v, lim, ok in checks(i, p):
        out.append("| %s | %.3f | %s | %s |" % (name, v, "—" if lim is None else "%.3f" % lim,
                                               "recorded" if ok is None else ("pass" if ok else "fail")))
    return out


def write_step(features, name):
    """One valid solid from the plan's features, written to export/ under name with a fixed stamp; its properties."""
    with tempfile.TemporaryDirectory() as tmp:
        pj, sp, pp = (os.path.join(tmp, n) for n in ("plan.json", "part.step", "props.json"))
        with open(pj, "w") as fh:
            json.dump({"features": features}, fh, sort_keys=True)
        env_ = dict(os.environ, CASE_PLAN=pj, CASE_STEP=sp, CASE_PROPS=pp)
        cmd = ["nice", "-n", "10", FREECADCMD, "-c", "exec(open(%r).read()); exec(open(%r).read())" % (OCC_CAP, WRITER)]
        res = subprocess.run(cmd, capture_output=True, text=True, env=env_)
        if res.returncode != 0 or not os.path.exists(pp):
            sys.stderr.write(res.stdout[-2000:] + res.stderr[-2000:])
            raise SystemExit("build: the FreeCAD writer failed on %s" % name)
        props = json.load(open(pp))
        if props["solids"] != 1 or not props["valid"]:
            raise SystemExit("build: %s is not one valid solid: %s" % (name, props))
        with open(sp) as fh:
            text = fh.read()
        text = re.sub(r"FILE_NAME\('[^']*','[^']*'", "FILE_NAME('%s','%s'" % (name, STAMP), text, count=1)
        text = re.sub(r"PRODUCT\('Open CASCADE STEP translator[^']*',\s*'Open CASCADE STEP translator[^']*'",
                      "PRODUCT('%s','%s'" % (name, name), text)
        with open(os.path.join(EXPORT, name), "w") as fh:
            fh.write(text)
    return props


def main(argv):
    if set(argv) - {"--check"}:
        raise SystemExit(__doc__)
    i = planmod.inputs()
    p = planmod.plan(i)
    fa_env = p["facts"]["display_envelope"]
    out = head(i, p)
    fails = [c for c in checks(i, p) if c[3] is False]
    for c in fails:
        print("build: check fails: %s %.3f (limit %.3f)" % c[:3])
    if "--check" in argv:
        have = open(CHECKS).read() if os.path.exists(CHECKS) else ""
        if not have.startswith("\n".join(out)):
            print("build: %s is not what the data gives: python3 %s" % (CHECKS, __file__))
            return 1
        return 1 if fails else 0
    props = write_step(p["features"], STEP)
    env = write_step([fa_env], ENVELOPE)
    mass = round(props["volume_mm3"] / 1000.0 * i["t"]["density_g_cm3"], 1)
    with open(PROPS, "w") as fh:
        json.dump({"mass_g": mass, "center_of_gravity_mm": props["center_of_mass_mm"]}, fh, indent=1, sort_keys=True)
        fh.write("\n")
    out += ["", "STEP: one valid solid, %.1f mm³, bounding box %s; %.1f g at the provisional density (frame.toml)." % (
        props["volume_mm3"], props["bound_box_mm"], mass),
            "", "The display's envelope (%s): one valid solid, bounding box %s." % (ENVELOPE, env["bound_box_mm"])]
    with open(CHECKS, "w") as fh:
        fh.write("\n".join(out) + "\n")
    print("build: %s written" % STEP)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
