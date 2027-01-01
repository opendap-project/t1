#!/usr/bin/env python3
"""The T1 main board's production panel: tools' `odw pcb panel` on `../panel.toml`, from the tools the board pins.

Usage:
    python3 hardware/main-board/pcb/panel.py [--check] [--build DIR]

Runs `electronics/bin/odw-pcb panel` of the tools checkout at board/component.toml's tag (hardware/consumes.py:
ODAP_TOOLS_DIR, the workspace's tools checkout at the tag, or its pinned worktree). Without arguments it rewrites
`t1-main-board-panel.results.md` and `.tabs.json`; `--check` fails when they are not current or a check fails (the
pre-commit hook). Exit status: odw pcb panel's.
"""

from __future__ import annotations

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = os.path.join(os.path.dirname(HERE), "panel.toml")
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import consumes  # noqa: E402  board/hardware: the pinned checkouts


def command(argv, tools):
    """odw pcb panel's command line: the T1's panel.toml, then argv as given."""
    return [os.path.join(tools, "electronics", "bin", "odw-pcb"), "panel", PANEL] + list(argv)


def main(argv):
    return subprocess.run(command(argv, consumes.dir("tools"))).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
