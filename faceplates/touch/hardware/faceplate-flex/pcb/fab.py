#!/usr/bin/env python3
"""The touch faceplate flex's fab package: tools' `odw pcb fab` with the flex's arguments.

Usage:
    python3 faceplates/touch/hardware/faceplate-flex/pcb/fab.py [--out DIR] [--skip-checks] [--check] [--boards N]

Runs tools' `odw pcb fab` (`electronics/bin/odw-pcb fab`, the `/opendap:electronics-fab-package` tool) on
`faceplate-flex.kicad_pro` with `--stackup stackup.toml`, `--notes fab-notes.toml` and the notes' title. The craft
configuration says `process = "flex"`, so the package also carries the flex outputs: a Gerber per stiffener layer, the
flex drawing and the flex fabrication table. The package (default `hardware/faceplate-flex/fab/faceplate-flex-<git
describe>/`; `fab/` is never committed) holds ERC/DRC-checked Gerbers and drill, pick-and-place, BOM, PDFs, STEP,
IPC-2581, the stack-up drawing and `faceplate-flex-fab-notes.md`. With `--boards N` (the order's assembled flexes) it
adds `faceplate-flex-consignment.csv`: the lines of `consign.toml` with the pieces to supply for N flexes, from the
assembly house file's published attrition in the pinned libs.

tools, libs and KiCad as pcb/env.py finds them (the releases faceplates/touch/component.toml pins). Exit status:
odw pcb fab's (0 package written, 1 a step failed, 2 usage error).
"""

from __future__ import annotations

import os
import subprocess
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import env  # noqa: E402


CONSIGN = os.path.join(PROJECT, "consign.toml")
HOUSE = os.path.join("kicad", "design-rules", "pcbway-assembly.toml")  # in the pinned libs


def command(argv, tools, libs):
    """odw pcb fab's command line: the flex's project, stack-up, notes and title, then argv as given. With --boards N
    it adds the consignment list (consign.toml, the assembly house file in the pinned libs)."""
    notes = os.path.join(PROJECT, "fab-notes.toml")
    with open(notes, "rb") as fh:
        title = tomllib.load(fh)["title"]
    consign = ["--consign", CONSIGN, "--house", os.path.join(libs, HOUSE)] if "--boards" in argv else []
    return [os.path.join(tools, "electronics", "bin", "odw-pcb"), "fab", os.path.join(PROJECT, "faceplate-flex.kicad_pro"),
            "--stackup", os.path.join(PROJECT, "stackup.toml"), "--notes", notes, "--title", title] + consign + list(argv)


def main(argv):
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    e = env.kicad_env()
    return subprocess.run(command(argv, env.tools_dir(), e["ODAP_LIBS_DIR"]), env=e).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
