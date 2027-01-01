#!/usr/bin/env python3
"""The T1 main board's fab package: tools' `odw pcb fab` with the T1's arguments.

Usage:
    python3 hardware/main-board/pcb/fab.py [--out DIR] [--variant NAME] [--skip-checks] [--boards N]

Runs tools' `odw pcb fab` (`electronics/bin/odw-pcb fab`, the `/opendap:electronics-fab-package` tool) on
`t1-main-board.kicad_pro` with `--stackup ../stackup/stackup-v4.toml`, `--notes fab-notes.toml`, the notes'
title and `--panel panel.toml` (the production panel, tools' odw pcb panel, drawn with KiKit). The package
(default `hardware/main-board/fab/t1-main-board-<git describe>/`; `fab/` is never committed) holds ERC/DRC-
checked Gerbers and drill, the paste layers without the parts not fitted in the variant (the base population
without --variant), pick-and-place, BOM, PDFs, STEP, IPC-2581, the interactive BOM, `t1-main-board-
stackup.svg` and `.pdf`, `t1-main-board-fab-notes.md` and `panel/` (the panel board, its Gerbers and drill
files). With `--boards N` (the order's assembled boards) it adds `t1-main-board-consignment.csv`: the lines of
`consign.toml` with the pieces to supply for N boards, from the assembly house file's published attrition in
the pinned libs.

Finds tools as `public/tools` in the workspace, or $ODAP_TOOLS_DIR; KICAD_CLI and KICAD_PYTHON override the
KiCad 10 paths. Exit status: odw pcb fab's (0 package written, 1 a step failed, 2 usage error).
"""

from __future__ import annotations

import os
import subprocess
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD_DIR = os.path.dirname(HERE)
PRO = os.path.join(BOARD_DIR, "t1-main-board.kicad_pro")
STACKUP = os.path.join(BOARD_DIR, "..", "stackup", "stackup-v4.toml")
NOTES = os.path.join(BOARD_DIR, "fab-notes.toml")
CONSIGN = os.path.join(BOARD_DIR, "consign.toml")
HOUSE = os.path.join("kicad", "design-rules", "pcbway-assembly.toml")  # in the pinned libs
PANEL = os.path.join(BOARD_DIR, "panel.toml")
sys.path.insert(0, os.path.join(BOARD_DIR, ".."))
import kicadcli  # noqa: E402  board/hardware: KiCad's environment (ODAP_LIBS_DIR at the pinned libs)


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


def command(argv, tools, libs):
    """odw pcb fab's command line: the T1's project, stack-up, notes and title, then argv as given. With --boards N
    it adds the consignment list (consign.toml, the assembly house file in the pinned libs)."""
    with open(NOTES, "rb") as fh:
        title = tomllib.load(fh)["title"]
    consign = ["--consign", CONSIGN, "--house", os.path.join(libs, HOUSE)] if "--boards" in argv else []
    return [os.path.join(tools, "electronics", "bin", "odw-pcb"), "fab", PRO, "--stackup", os.path.abspath(STACKUP),
            "--notes", NOTES, "--title", title, "--panel", PANEL] + consign + list(argv)


def main(argv):
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    env = kicadcli.env()
    return subprocess.run(command(argv, tools_dir(), env["ODAP_LIBS_DIR"]), env=env).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
