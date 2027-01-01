#!/usr/bin/env python3
"""A side-key strip's fab package: tools' `odw pcb fab` with the strip's arguments.

Usage:
    python3 side-keys/hardware/side-key-flex/pcb/fab.py left|right [--out DIR] [--skip-checks] [--check] [--boards N]

Runs tools' `odw pcb fab` (`electronics/bin/odw-pcb fab`, the `/opendap:electronics-fab-package` tool) on
`<side>/side-key-<side>.kicad_pro` with `--stackup stackup.toml`, `--notes fab-notes.toml` and the strip's title
(fab-notes.toml [titles]). The craft configuration says `process = "flex"`, so the package also carries the flex
outputs: a Gerber per stiffener layer, the bend lines, the flex drawing and the flex fabrication table. The package
(default `<side>/fab/side-key-<side>-<git describe>/`; `fab/` is never committed) holds ERC/DRC-checked Gerbers and
drill, pick-and-place, BOM, PDFs, STEP, IPC-2581, the IPC-D-356 netlist, the stack-up drawing and the fab notes. With
`--boards N` (the order's assembled strips of that side) it adds `side-key-<side>-consignment.csv`: the lines of
`consign.toml` with the pieces to supply for N strips, from the assembly house file's published attrition in the pinned
libs.

tools, libs and KiCad as pcb/env.py finds them (the releases side-keys/component.toml pins). Exit status: odw pcb
fab's (0 package written, 1 a step failed, 2 usage error).
"""

from __future__ import annotations

import os
import subprocess
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import env  # noqa: E402

SIDES = ("left", "right")
CONSIGN = os.path.join(ROOT, "consign.toml")
HOUSE = os.path.join("kicad", "design-rules", "pcbway-assembly.toml")  # in the pinned libs


def command(side, argv, tools, libs):
    """odw pcb fab's command line: the strip's project, the stack-up, the notes and the strip's title, then argv. With
    --boards N it adds the consignment list (consign.toml, the assembly house file in the pinned libs)."""
    notes = os.path.join(ROOT, "fab-notes.toml")
    with open(notes, "rb") as fh:
        title = tomllib.load(fh)["titles"][side]
    consign = ["--consign", CONSIGN, "--house", os.path.join(libs, HOUSE)] if "--boards" in argv else []
    return [os.path.join(tools, "electronics", "bin", "odw-pcb"), "fab",
            os.path.join(ROOT, side, "side-key-%s.kicad_pro" % side), "--stackup", os.path.join(ROOT, "stackup.toml"),
            "--notes", notes, "--title", title] + consign + list(argv)


def main(argv):
    if "-h" in argv or "--help" in argv or not argv or argv[0] not in SIDES:
        print(__doc__)
        return 0 if ("-h" in argv or "--help" in argv) else 2
    e = env.kicad_env()
    return subprocess.run(command(argv[0], argv[1:], env.tools_dir(), e["ODAP_LIBS_DIR"]), env=e).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
