# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""The libs checkout the board's own scripts read: the release board/component.toml pins (D-LIBS-PIN).

A thin wrapper over consumes.py, which resolves any consumed repository the same way (ODAP_LIBS_DIR when set,
else the workspace's libs checkout at the tag, else its pinned worktree); kept for the scripts that ask for libs.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import consumes  # noqa: E402

HERE = consumes.HERE
BOARD = consumes.BOARD
FIX = consumes.fix("libs")


def pin():
    """The libs tag board/component.toml pins under [consumes]."""
    return consumes.pin("libs")


def libs_dir():
    """The libs checkout (its root folder, which holds kicad/)."""
    return consumes.dir("libs")


def kicad_dir():
    """libs' kicad/ folder."""
    return os.path.join(libs_dir(), "kicad")
