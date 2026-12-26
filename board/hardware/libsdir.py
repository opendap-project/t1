# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""The libs checkout the board's own scripts read: the release board/component.toml pins (D-LIBS-PIN).

The generator, the placement tool, the rule test boards and the studies import this module. It runs under
KiCad's Python (3.9), which has no tomllib and cannot import odw, so it repeats odw.workspace's rule:

1. ODAP_LIBS_DIR, when set: the caller's checkout, used as it is (tools' electronics wrappers set it to the pinned
   checkout; by hand: ODAP_LIBS_DIR="$(python3 <tools>/electronics/pcb/consumes.py libs-dir board)").
2. Else the libs row of the nearest repos.tsv (at or above ODAP_WORKSPACE_DIR when set) that this user owns,
   with neither it nor its folder a symlink, whose folder resolves inside the workspace: that checkout when it is
   at the pinned tag, else the pinned worktree tools' odw.workspace keeps of it (<workspace>/.state/pins/libs@<tag>),
   when it exists, is this user's and is at the tag.

Anything else stops with the command that fixes it.
"""

import os
import re
import stat
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.dirname(HERE)
FIX = 'ODAP_LIBS_DIR="$(python3 <tools>/electronics/pcb/consumes.py libs-dir %s)"' % BOARD


def pin():
    """The libs tag board/component.toml pins under [consumes]."""
    with open(os.path.join(BOARD, "component.toml"), encoding="utf-8") as fh:
        m = re.search(r'(?ms)^\[consumes\][^\[]*?^libs\s*=\s*"([A-Za-z0-9][A-Za-z0-9._+-]*)"', fh.read())
    if not m:
        sys.exit("libsdir: board/component.toml pins no libs tag ([consumes] libs)")
    return m.group(1)


def _owned(path):
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return not stat.S_ISLNK(st.st_mode) and st.st_uid == os.getuid()


def _workspace_libs():
    """(workspace, libs checkout) from the nearest repos.tsv this user owns; (None, None) without one."""
    d = os.path.realpath(os.environ.get("ODAP_WORKSPACE_DIR") or BOARD)  # the override odw.workspace honours
    while True:
        tsv = os.path.join(d, "repos.tsv")
        if os.path.isfile(tsv):
            if not (_owned(d) and _owned(tsv)):
                return None, None
            with open(tsv, encoding="utf-8") as fh:
                for line in fh:
                    f = line.rstrip("\n").split("\t")
                    if len(f) >= 2 and f[1] == "opendap-project/libs":
                        full = os.path.realpath(os.path.join(d, f[0]))
                        return d, (full if os.path.isdir(full) and full.startswith(d + os.sep) else None)
            return d, None
        up = os.path.dirname(d)
        if up == d:
            return None, None
        d = up


def _git(repo, *args):
    # a git hook (pre-commit) runs with GIT_DIR, GIT_INDEX_FILE and the like set for the repository being
    # committed; they would point `git -C <libs>` at that repository instead
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, env=env)
    return r.stdout.strip() if r.returncode == 0 else ""


def _at(repo, tag):
    want = _git(repo, "rev-parse", "--verify", "-q", "--end-of-options", "refs/tags/%s^{commit}" % tag)
    return bool(want) and _git(repo, "rev-parse", "HEAD") == want


def libs_dir():
    """The libs checkout (its root folder, which holds kicad/)."""
    env = os.environ.get("ODAP_LIBS_DIR")
    if env:
        return env
    tag = pin()
    ws, libs = _workspace_libs()
    if not libs:
        sys.exit("libsdir: no libs checkout in this workspace; set %s" % FIX)
    if _at(libs, tag):
        return libs
    worktree = os.path.join(ws, ".state", "pins", "libs@" + tag)
    if all(_owned(p) for p in (os.path.join(ws, ".state"), os.path.join(ws, ".state", "pins"), worktree)) \
            and _at(worktree, tag):
        return worktree
    sys.exit("libsdir: %s is not at the pinned libs %s; set %s" % (libs, tag, FIX))


def kicad_dir():
    """libs' kicad/ folder."""
    return os.path.join(libs_dir(), "kicad")
