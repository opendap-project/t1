#!/usr/bin/env python3
"""The figures of the prototype's assembly instructions: one Blender scene per step that adds a part with a STEP
export, built from the components' export/ STEP files.

Usage:
    python3 product/assembly/figures.py [--check]

instructions.toml says which parts have a model ([model.<part>]: its export's STEP file) and, per page, what the
figure shows ([page.figure]: the models the step adds, the models already in place, the side it is seen from and how
far the added models stand off, exploded toward the viewer). freecadcmd tessellates each STEP (figures_mesh.py) and
Blender builds product/assembly/figures/step-NN.blend (figures_scene.py): the models in place in light grey, the
added ones in the design system's info blue, outlined, on white. odw render prints each scene's iso view
(product/outputs.toml), and instructions.py places it on the step's page.

A .blend file is not byte-reproducible, so figures.json records what each scene was built from (the hashes of the
STEP files, the figure's entry and these scripts): --check compares that record only, and fails when a scene is
missing or was built from something else. Regenerating needs FreeCAD 1.1 and Blender 5.2 ($ODAP_FREECADCMD,
$ODAP_BLENDER).
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(HERE, "instructions.toml")
OUT = os.path.join(HERE, "figures")
RECORD = os.path.join(OUT, "figures.json")
SCRIPTS = ("figures.py", "figures_mesh.py", "figures_scene.py")
SIDES = ("front", "back")


class FigureError(Exception):
    pass


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def files(model):
    """A model's STEP files: file is one path, or a list of them drawn as one part (the two side-key strips)."""
    f = model.get("file", "")
    return f if isinstance(f, list) else [f]


def plan(doc, repo=REPO):
    """{figure name: entry}: per page with a figure, the models it adds and keeps, its side and stand-off, and the
    hashes it is built from. Raises FigureError on a model with no file or a figure naming no model."""
    models = doc.get("model", {})
    for k, m in models.items():
        for f in files(m):
            if not (isinstance(f, str) and "export" in f.split("/")[1:-1] and f.endswith(".step")):
                raise FigureError("model %s: %r is not a STEP file in a component's export/" % (k, f))
            if not os.path.isfile(os.path.join(repo, f)):
                raise FigureError("model %s: no %s" % (k, f))
        off = m.get("offset_mm", [0.0, 0.0, 0.0])
        if not (isinstance(off, list) and len(off) == 3 and all(isinstance(v, (int, float)) for v in off)):
            raise FigureError("model %s: offset_mm is [x, y, z]" % k)
    out = {}
    scripts = {s: sha(os.path.join(HERE, s)) for s in SCRIPTS}
    for n, page in enumerate(doc["page"], 1):
        fig = page.get("figure")
        if not fig:
            continue
        unknown = [k for k in fig["added"] + fig.get("context", []) if k not in models]
        if unknown or not fig["added"]:
            raise FigureError("page %d (%s): no model %s" % (n, page["step"], unknown or "added"))
        if fig.get("side", "front") not in SIDES:
            raise FigureError("page %d: side is one of %s" % (n, ", ".join(SIDES)))
        used = fig["added"] + fig.get("context", [])
        out["step-%02d" % n] = {
            "added": fig["added"], "context": fig.get("context", []), "side": fig.get("side", "front"),
            "explode_mm": fig.get("explode_mm", 0.0),
            "models": {k: dict(models[k], sha256=[sha(os.path.join(repo, f)) for f in files(models[k])])
                       for k in used},
            "scripts": scripts}
    return out


def freecadcmd():
    for c in (os.environ.get("ODAP_FREECADCMD"), "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd",
              shutil.which("freecadcmd")):
        if c and os.access(c, os.X_OK):
            return c
    raise FigureError("freecadcmd not found (install FreeCAD 1.1 or set ODAP_FREECADCMD)")


def blender():
    for c in (os.environ.get("ODAP_BLENDER"), "/Applications/Blender.app/Contents/MacOS/Blender",
              shutil.which("blender")):
        if c and os.access(c, os.X_OK):
            return c
    raise FigureError("blender not found (install Blender 5.2 or set ODAP_BLENDER)")


def build(figs, repo=REPO):
    """Tessellate the models once, then write every scene."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    with tempfile.TemporaryDirectory() as tmp:
        models = {}
        for f in figs.values():
            models.update(f["models"])
        jobs = [{"part": k, "files": [os.path.join(repo, f) for f in files(m)],
                 "min_solid_mm3": m.get("min_solid_mm3", 0.0), "offset_mm": m.get("offset_mm", [0.0, 0.0, 0.0]),
                 "out": os.path.join(tmp, k + ".stl")} for k, m in sorted(models.items())]
        with open(os.path.join(tmp, "mesh.json"), "w") as fh:
            json.dump(jobs, fh)
        subprocess.run([freecadcmd(), os.path.join(HERE, "figures_mesh.py")], check=True, env={
            **env, "FIG_JOBS": os.path.join(tmp, "mesh.json")}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        scenes = [dict(f, name=n, meshes=tmp, out=os.path.join(OUT, n + ".blend")) for n, f in sorted(figs.items())]
        with open(os.path.join(tmp, "scenes.json"), "w") as fh:
            json.dump(scenes, fh)
        os.makedirs(OUT, exist_ok=True)
        subprocess.run([blender(), "--background", "--factory-startup", "--disable-autoexec", "--python",
                        os.path.join(HERE, "figures_scene.py"), "--", os.path.join(tmp, "scenes.json")],
                       check=True, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)


def main(argv):
    check = "--check" in argv
    with open(DATA, "rb") as fh:
        doc = tomllib.load(fh)
    try:
        figs = plan(doc)
    except FigureError as e:
        print("figures.py: %s" % e, file=sys.stderr)
        return 2
    rec = {}
    if os.path.isfile(RECORD):
        with open(RECORD, encoding="utf-8") as fh:
            rec = json.load(fh)
    have = sorted(f[:-6] for f in os.listdir(OUT) if f.endswith(".blend")) if os.path.isdir(OUT) else []
    stale = [n for n in figs if rec.get(n) != figs[n] or n not in have] + [n for n in have if n not in figs]
    if check:
        for n in stale:
            print("figures.py: figures/%s.blend is not current: run python3 product/assembly/figures.py" % n,
                  file=sys.stderr)
        return 1 if stale or set(rec) != set(figs) else 0
    todo = {n: figs[n] for n in figs if n in stale}
    if todo:
        try:
            build(todo)
        except (FigureError, subprocess.CalledProcessError) as e:
            print("figures.py: %s" % e, file=sys.stderr)
            return 1
    for n in have:
        if n not in figs:
            os.remove(os.path.join(OUT, n + ".blend"))
    with open(RECORD, "w", encoding="utf-8") as fh:
        json.dump(figs, fh, indent=1, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
