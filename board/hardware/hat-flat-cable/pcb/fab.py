#!/usr/bin/env python3
"""The T1 HAT flat cable's fab package: tools' `odw pcb fab` with the cable's arguments.

Usage:
    python3 board/hardware/hat-flat-cable/pcb/fab.py [--project DIR] [--out DIR] [--skip-checks] [--check]

Runs tools' `odw pcb fab` (`electronics/bin/odw-pcb fab`, the `/opendap:electronics-fab-package` tool) on
`hat-flat-cable.kicad_pro` with `--stackup stackup.toml`, `--notes fab-notes.toml` and the notes' title. The
craft configuration says `process = "flex"`, so the package also carries the flex outputs (pcb/flexfab.py): a
Gerber per stiffener and bend-line layer, the flex drawing and the flex fabrication table. The package (default
`hardware/hat-flat-cable/fab/hat-flat-cable-<git describe>/`; `fab/` is never committed) holds ERC/DRC-checked
Gerbers and drill, pick-and-place, BOM, PDFs, STEP, IPC-2581, the stack-up drawing and
`hat-flat-cable-fab-notes.md`, whose Test section is the method of product ADR 0008.

Finds tools as `public/tools` in the workspace, or $ODAP_TOOLS_DIR; KICAD_CLI and KICAD_PYTHON override the
KiCad 10 paths. --project builds a coupon's package instead (hardware/hat-flat-cable-c3: its KiCad project and
notes, the cable's stack-up; hardware/hat-flat-cable-fixture: its own rigid stack-up; hardware/hat-flat-cable-2xthru:
the fixture's, named in its thru.toml). Exit status: odw pcb fab's (0 package written, 1 a step failed, 2 usage error).
"""

from __future__ import annotations

import os
import subprocess
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
CABLE = PROJECT                         # the stack-up is the cable's for a coupon that has none of its own
sys.path.insert(0, os.path.join(PROJECT, ".."))
import kicadcli  # noqa: E402  board/hardware: KiCad's environment (ODAP_LIBS_DIR at the pinned libs)


def tools_dir():
    env = os.environ.get("ODAP_TOOLS_DIR")
    if env:
        return env
    d = PROJECT
    while d != os.path.dirname(d):
        if os.path.exists(os.path.join(d, "repos.tsv")) and os.path.isdir(os.path.join(d, "public", "tools")):
            return os.path.join(d, "public", "tools")
        d = os.path.dirname(d)
    raise SystemExit("fab.py: tools not found: set ODAP_TOOLS_DIR")


STACKUP_REFS = ("thru.toml",)           # a project data file whose `stackup` names the stack-up it is built on


def stackup_of(project):
    """The project's stackup.toml; else the one its data file names (the 2x-thru: the fixture's); else the cable's."""
    own = os.path.join(project, "stackup.toml")
    if os.path.exists(own):
        return own
    for ref in STACKUP_REFS:
        path = os.path.join(project, ref)
        if os.path.exists(path):
            with open(path, "rb") as fh:
                named = tomllib.load(fh).get("stackup")
            if named:
                return os.path.normpath(os.path.join(project, named))
    return os.path.join(CABLE, "stackup.toml")


def command(argv, tools, project=PROJECT):
    """odw pcb fab's command line: the project's KiCad project (the cable's, or a coupon's with --project), its
    stack-up (the project's stackup.toml, else the cable's), the project's notes and their title, then argv as given."""
    notes = os.path.join(project, "fab-notes.toml")
    with open(notes, "rb") as fh:
        title = tomllib.load(fh)["title"]
    pro = os.path.join(project, os.path.basename(os.path.normpath(project)) + ".kicad_pro")
    return [os.path.join(tools, "electronics", "bin", "odw-pcb"), "fab", pro, "--stackup",
            stackup_of(project), "--notes", notes, "--title", title] + list(argv)


def main(argv):
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    project = PROJECT
    if "--project" in argv:
        i = argv.index("--project")
        project, argv = os.path.abspath(argv[i + 1]), argv[:i] + argv[i + 2:]
    return subprocess.run(command(argv, tools_dir(), project), env=kicadcli.env()).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
