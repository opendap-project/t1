#!/usr/bin/env python3
"""The T1 main board's fab package: tools' fab-package.sh, then the board's own pieces.

Usage:
    python3 hardware/t1-main-board/pcb/fab.py [--out DIR] [--variant NAME] [--skip-checks]

1. Runs tools' `electronics/pcb/fab-package.sh` (the `/opendap:fab-package` engine: ERC, DRC,
   Gerbers, drill, pick-and-place, BOM, PDFs, STEP, IPC-2581, interactive BOM) into DIR (default
   `hardware/t1-main-board/fab/t1-main-board-<git describe>/`; `fab/` is never committed).
2. Replots F.Paste and B.Paste from a copy of the board without paste on the parts not fitted in
   the variant (fabboard.py; KiCad's gerber export has no such option), and rezips the Gerbers.
3. Writes `<board>-stackup.svg` and `.pdf` (stack-up, via structure and impedance table, from
   hardware/stackup/stackup-v3.toml) and `<board>-fab-notes.md` (../fab-notes.toml and the board).
4. Rewrites MANIFEST.txt.

Finds tools as `public/tools` in the workspace, or $ODAP_TOOLS_DIR. KICAD_CLI and KICAD_PY
override the KiCad 10 paths, as for build.py. Exit status: 0 package written, 1 a step failed.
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
BOARD_DIR = os.path.dirname(HERE)
NAME = "t1-main-board"
PRO = os.path.join(BOARD_DIR, NAME + ".kicad_pro")
PCB = os.path.join(BOARD_DIR, NAME + ".kicad_pcb")
STACKUP = os.path.join(BOARD_DIR, "..", "stackup", "stackup-v3.toml")
NOTES = os.path.join(BOARD_DIR, "fab-notes.toml")
KICAD_APP = "/Applications/KiCad/KiCad.app/Contents"
KICAD_CLI = os.environ.get("KICAD_CLI", KICAD_APP + "/MacOS/kicad-cli")
KICAD_PY = os.environ.get("KICAD_PY", KICAD_APP + "/Frameworks/Python.framework/Versions/Current/bin/python3")

sys.path.insert(0, HERE)
import fabdocs  # noqa: E402


def tools_dir():
    env = os.environ.get("ODAP_TOOLS_DIR")
    if env:
        return env
    d = BOARD_DIR
    while d != os.path.dirname(d):
        if os.path.exists(os.path.join(d, "repos.tsv")) and os.path.isdir(os.path.join(d, "public", "tools")):
            return os.path.join(d, "public", "tools")
        d = os.path.dirname(d)
    raise SystemExit("fab.py: tools not found: set ODAP_TOOLS_DIR")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stdout + r.stderr)
        raise SystemExit("fab.py: failed: %s" % " ".join(cmd[:3]))
    return r.stdout


def arg(argv, flag):
    return argv[argv.index(flag) + 1] if flag in argv else ""


def paste(out, variant):
    """Replot both paste layers without the parts not fitted; returns the board facts."""
    with tempfile.TemporaryDirectory() as tmp:
        cmd = [KICAD_PY, os.path.join(HERE, "fabboard.py"), PCB, tmp] + (["--variant", variant] if variant else [])
        print(run(cmd).strip().splitlines()[-1])
        gdir = os.path.join(out, "gerbers")
        run([KICAD_CLI, "pcb", "export", "gerbers", "--layers", "F.Paste,B.Paste", "--output", gdir + "/",
             os.path.join(tmp, NAME + ".kicad_pcb")])
        with open(os.path.join(tmp, "board-facts.json"), encoding="utf-8") as fh:
            facts = json.load(fh)
    zipf = os.path.join(out, NAME + "-gerbers.zip")
    if os.path.exists(zipf):
        os.remove(zipf)
    shutil.make_archive(zipf[:-4], "zip", os.path.join(out, "gerbers"))
    return facts


def documents(out, facts, rev):
    with open(STACKUP, "rb") as fh:
        stack = tomllib.load(fh)
    with open(NOTES, "rb") as fh:
        notes = tomllib.load(fh)
    svg = os.path.join(out, NAME + "-stackup.svg")
    with open(svg, "w", encoding="utf-8") as fh:
        fh.write(fabdocs.stackup_svg(stack, notes["title"]))
    conv = shutil.which("rsvg-convert")
    if conv:
        run([conv, "-f", "pdf", "-o", svg[:-4] + ".pdf", svg])
    else:
        print("WARNING: rsvg-convert not found: the stack-up is SVG only (brew install librsvg)", file=sys.stderr)
    with open(os.path.join(out, NAME + "-fab-notes.md"), "w", encoding="utf-8") as fh:
        fh.write(fabdocs.notes_md(notes, stack, facts, rev, os.path.basename(svg)))


def manifest(out):
    path = os.path.join(out, "MANIFEST.txt")
    with open(path, encoding="utf-8") as fh:
        head = fh.read().split("\n\n", 1)[0]
    files = sorted(os.path.relpath(os.path.join(d, f), out) for d, _s, fs in os.walk(out) for f in fs
                   if f not in ("MANIFEST.txt", "kicad-cli.log"))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(head + "\n\n" + "\n".join("./" + f for f in files) + "\n")


def main(argv):
    variant, skip = arg(argv, "--variant"), "--skip-checks" in argv
    rev = subprocess.run(["git", "-C", BOARD_DIR, "describe", "--tags", "--always", "--dirty"],
                         capture_output=True, text=True).stdout.strip() or "untracked"
    out = os.path.abspath(arg(argv, "--out") or os.path.join(BOARD_DIR, "fab", "%s-%s" % (NAME, rev)))
    script = os.path.join(tools_dir(), "electronics", "pcb", "fab-package.sh")
    r = subprocess.run([script, PRO, "--out", out] + (["--skip-checks"] if skip else []))
    if r.returncode != 0:
        return 1
    facts = paste(out, variant)
    documents(out, facts, rev + ("-UNCHECKED" if skip else ""))
    manifest(out)
    print("== T1 pieces: paste without %d parts not fitted, stack-up drawing, fab notes: %s" % (len(facts["dnp"]), out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
