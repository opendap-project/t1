# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""The checkouts of the releases the board consumes, at the tags board/component.toml pins (D-LIBS-PIN).

The board's own scripts (generator plugin, placement tool, rule test boards, studies) import this module for
libs and tools. It runs under KiCad's Python (3.9), which has no tomllib and cannot import odw, so it repeats
odw.workspace's rule for a consumed repository NAME (`[consumes] NAME = "TAG"`):

1. ODAP_<NAME>_DIR, when set: the caller's checkout, used as it is (tools' electronics wrappers set
   ODAP_LIBS_DIR, and odw sch ODAP_TOOLS_DIR, to the pinned checkout; by hand:
   ODAP_TOOLS_DIR="$(python3 <tools>/electronics/pcb/consumes.py repo-dir tools board)").
2. Else the NAME row of the nearest repos.tsv (at or above ODAP_WORKSPACE_DIR when set) that this user owns,
   with neither it nor its folder a symlink, whose folder resolves inside the workspace: that checkout when it is
   at the pinned tag, else the pinned worktree tools' odw.workspace keeps of it (<workspace>/.state/pins/NAME@<tag>),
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


def var(name):
    """The environment variable that names NAME's checkout: ODAP_<NAME>_DIR."""
    return "ODAP_%s_DIR" % name.upper().replace("-", "_")


def fix(name):
    """The command that sets NAME's checkout (tools' consumes.py makes the pinned worktree on first use)."""
    if name == "libs":
        return 'ODAP_LIBS_DIR="$(python3 <tools>/electronics/pcb/consumes.py libs-dir %s)"' % BOARD
    return '%s="$(python3 <tools>/electronics/pcb/consumes.py repo-dir %s %s)"' % (var(name), name, BOARD)


def pin(name):
    """The tag board/component.toml pins for NAME under [consumes]."""
    with open(os.path.join(BOARD, "component.toml"), encoding="utf-8") as fh:
        m = re.search(r'(?ms)^\[consumes\][^\[]*?^%s\s*=\s*"([A-Za-z0-9][A-Za-z0-9._+-]*)"' % re.escape(name),
                      fh.read())
    if not m:
        sys.exit("consumes: board/component.toml pins no %s tag ([consumes] %s)" % (name, name))
    return m.group(1)


def _owned(path):
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return not stat.S_ISLNK(st.st_mode) and st.st_uid == os.getuid()


def _workspace_checkout(name):
    """(workspace, NAME's checkout) from the nearest repos.tsv this user owns; (None, None) without one."""
    d = os.path.realpath(os.environ.get("ODAP_WORKSPACE_DIR") or BOARD)  # the override odw.workspace honours
    while True:
        tsv = os.path.join(d, "repos.tsv")
        if os.path.isfile(tsv):
            if not (_owned(d) and _owned(tsv)):
                return None, None
            with open(tsv, encoding="utf-8") as fh:
                for line in fh:
                    f = line.rstrip("\n").split("\t")
                    if len(f) >= 2 and f[1] == "opendap-project/" + name:
                        full = os.path.realpath(os.path.join(d, f[0]))
                        return d, (full if os.path.isdir(full) and full.startswith(d + os.sep) else None)
            return d, None
        up = os.path.dirname(d)
        if up == d:
            return None, None
        d = up


def _git(repo, *args):
    # a git hook (pre-commit) runs with GIT_DIR, GIT_INDEX_FILE and the like set for the repository being
    # committed; they would point `git -C <checkout>` at that repository instead
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, env=env)
    return r.stdout.strip() if r.returncode == 0 else ""


def _at(repo, tag):
    want = _git(repo, "rev-parse", "--verify", "-q", "--end-of-options", "refs/tags/%s^{commit}" % tag)
    return bool(want) and _git(repo, "rev-parse", "HEAD") == want


def dir(name):  # noqa: A001  the module's one question: consumes.dir("libs"), consumes.dir("tools")
    """NAME's checkout (its root folder) at the tag the board pins."""
    env = os.environ.get(var(name))
    if env:
        return env
    tag = pin(name)
    ws, checkout = _workspace_checkout(name)
    if not checkout:
        sys.exit("consumes: no %s checkout in this workspace; set %s" % (name, fix(name)))
    if _at(checkout, tag):
        return checkout
    worktree = os.path.join(ws, ".state", "pins", "%s@%s" % (name, tag))
    if all(_owned(p) for p in (os.path.join(ws, ".state"), os.path.join(ws, ".state", "pins"), worktree)) \
            and _at(worktree, tag):
        return worktree
    sys.exit("consumes: %s is not at the pinned %s %s; set %s" % (checkout, name, tag, fix(name)))


def core_kicad(module):
    """A module of tools' core/kicad (sexpr, sexpr_write, kicadcli, sheettree) from the pinned tools checkout,
    loaded from its file under a private name: the board's own modules of the same name are never shadowed."""
    import importlib.util
    path = os.path.join(dir("tools"), "core", "kicad", module + ".py")
    if not _owned(path):
        sys.exit("consumes: %s is missing, a link or not this user's; set %s" % (path, fix("tools")))
    spec = importlib.util.spec_from_file_location("_t1_tools_core_kicad_" + module, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
