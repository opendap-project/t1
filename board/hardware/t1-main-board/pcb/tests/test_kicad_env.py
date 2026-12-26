# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""Every KiCad process the board's scripts start runs with ODAP_LIBS_DIR set (kicadcli.env): without it the
library tables do not resolve, and a DRC reports missing libraries as warnings (about 200 on this board)."""

import ast
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HW)
import kicadcli  # noqa: E402
import libsdir  # noqa: E402

# the scripts that start kicad-cli or KiCad's Python, from board/hardware
SCRIPTS = ["t1-main-board/pcb/build.py", "t1-main-board/pcb/fab.py", "t1-main-board/generator/overlaps.py",
           "../studies/layout/bga-escape/escape_study/output.py"]


def runs_without_env(path):
    """Line numbers of subprocess.run / Popen / check_output calls with no env= keyword."""
    with open(os.path.join(HW, path), encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    bad = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and \
                isinstance(node.func.value, ast.Name) and node.func.value.id == "subprocess" and \
                node.func.attr in ("run", "Popen", "check_output", "check_call", "call"):
            if not any(k.arg == "env" for k in node.keywords):
                bad.append(node.lineno)
    return bad


class KicadEnv(unittest.TestCase):
    def setUp(self):
        self.saved = libsdir.libs_dir
        libsdir.libs_dir = lambda: "/pinned/libs"

    def tearDown(self):
        libsdir.libs_dir = self.saved

    def test_sets_the_pinned_checkout(self):
        self.assertEqual(kicadcli.env({"PATH": "/bin"})["ODAP_LIBS_DIR"], "/pinned/libs")
        self.assertEqual(kicadcli.env({"ODAP_LIBS_DIR": ""})["ODAP_LIBS_DIR"], "/pinned/libs")

    def test_keeps_the_callers_value(self):
        self.assertEqual(kicadcli.env({"ODAP_LIBS_DIR": "/mine"})["ODAP_LIBS_DIR"], "/mine")

    def test_leaves_the_environment_alone(self):
        base = {"PATH": "/bin"}
        kicadcli.env(base)
        self.assertEqual(base, {"PATH": "/bin"})

    def test_every_kicad_process_gets_it(self):
        for path in SCRIPTS:
            with self.subTest(script=path):
                self.assertEqual(runs_without_env(path), [], "subprocess call without env=kicadcli.env()")

    def test_git_ignores_a_hooks_repository(self):  # a pre-commit hook sets GIT_DIR for the committed repo
        saved = dict(os.environ)
        os.environ["GIT_DIR"] = "/nonexistent/.git"
        os.environ["GIT_INDEX_FILE"] = "/nonexistent/index"
        try:
            self.assertTrue(libsdir._git(HW, "rev-parse", "HEAD"))
        finally:
            os.environ.clear()
            os.environ.update(saved)

    def test_the_check_finds_a_bare_call(self):  # negative control
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".py", dir=HW, delete=False) as fh:
            fh.write("import subprocess\nsubprocess.run(['kicad-cli'])\nsubprocess.run(['x'], env={})\n")
        try:
            self.assertEqual(runs_without_env(os.path.basename(fh.name)), [2])
        finally:
            os.remove(fh.name)


if __name__ == "__main__":
    unittest.main()
