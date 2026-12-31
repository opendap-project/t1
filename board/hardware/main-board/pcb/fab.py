#!/usr/bin/env python3
"""The T1 main board's fab package: tools' `odw pcb fab` with the T1's arguments.

Usage:
    python3 hardware/main-board/pcb/fab.py [--out DIR] [--variant NAME] [--skip-checks]

Runs tools' `odw pcb fab` (`electronics/bin/odw-pcb fab`, the `/opendap:electronics-fab-package` tool) on
`t1-main-board.kicad_pro` with `--stackup ../stackup/stackup-v3.toml`, `--notes fab-notes.toml` and the
notes' title. The package (default `hardware/main-board/fab/t1-main-board-<git describe>/`; `fab/` is
never committed) holds ERC/DRC-checked Gerbers and drill, the paste layers without the parts not fitted in
the variant (the base population without --variant), pick-and-place, BOM, PDFs, STEP, IPC-2581, the
interactive BOM, `t1-main-board-stackup.svg` and `.pdf` and `t1-main-board-fab-notes.md`.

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
STACKUP = os.path.join(BOARD_DIR, "..", "stackup", "stackup-v3.toml")
NOTES = os.path.join(BOARD_DIR, "fab-notes.toml")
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


def command(argv, tools):
    """odw pcb fab's command line: the T1's project, stack-up, notes and title, then argv as given."""
    with open(NOTES, "rb") as fh:
        title = tomllib.load(fh)["title"]
    return [os.path.join(tools, "electronics", "bin", "odw-pcb"), "fab", PRO, "--stackup", os.path.abspath(STACKUP),
            "--notes", NOTES, "--title", title] + list(argv)


def main(argv):
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    return subprocess.run(command(argv, tools_dir()), env=kicadcli.env()).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
