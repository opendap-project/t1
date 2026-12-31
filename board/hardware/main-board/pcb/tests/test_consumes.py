# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""board/hardware/consumes.py on a fixture workspace: a board that pins tools v1, a tools checkout tagged v1 with a
core/kicad/sexpr.py, and its pinned worktree. ODAP_TOOLS_DIR wins; a checkout at the tag is used; a checkout past
the tag is read through <workspace>/.state/pins/tools@v1, never as it is; a pinned worktree that is a link is
refused; core_kicad loads the pinned module without touching sys.path. Never the live tools checkout."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HW)
for _k in [k for k in os.environ if k.startswith("GIT_")]:   # tests never inherit a hook's GIT_* (HL-64)
    del os.environ[_k]
import consumes  # noqa: E402

READER = 'def parse(text):\n    return ["fixture", text]\n'


def git(cwd, *args):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_EDITOR": "true"}
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd, check=True,
                   capture_output=True, env=env, stdin=subprocess.DEVNULL, timeout=60)


class Fixture(unittest.TestCase):
    def setUp(self):
        self.ws = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.ws)
        with open(os.path.join(self.ws, "repos.tsv"), "w") as fh:
            fh.write("path\trepository\npublic/tools\topendap-project/tools\n")
        self.tools = os.path.join(self.ws, "public", "tools")
        os.makedirs(os.path.join(self.tools, "core", "kicad"))
        with open(os.path.join(self.tools, "core", "kicad", "sexpr.py"), "w") as fh:
            fh.write(READER)
        git(self.tools, "init", "-q")
        git(self.tools, "add", ".")
        git(self.tools, "commit", "-q", "-m", "one")
        git(self.tools, "tag", "v1")
        self.board = os.path.join(self.ws, "public", "t1", "board")
        os.makedirs(self.board)
        with open(os.path.join(self.board, "component.toml"), "w") as fh:
            fh.write('[consumes]\nlibs = "v0"\ntools = "v1"\n')
        self.saved = (consumes.BOARD, dict(os.environ))
        consumes.BOARD = self.board
        os.environ.pop("ODAP_TOOLS_DIR", None)
        os.environ["ODAP_WORKSPACE_DIR"] = self.ws
        self.addCleanup(self.restore)

    def restore(self):
        consumes.BOARD = self.saved[0]
        os.environ.clear()
        os.environ.update(self.saved[1])

    def move_past_the_tag(self):
        with open(os.path.join(self.tools, "later.txt"), "w") as fh:
            fh.write("x")
        git(self.tools, "add", "later.txt")
        git(self.tools, "commit", "-q", "-m", "two")

    def pin_worktree(self):
        os.makedirs(os.path.join(self.ws, ".state", "pins"))
        wt = os.path.join(self.ws, ".state", "pins", "tools@v1")
        git(self.tools, "worktree", "add", "-q", "--detach", wt, "v1")
        return wt


class Dir(Fixture):
    def test_pin_is_read_from_component_toml(self):
        self.assertEqual((consumes.pin("tools"), consumes.pin("libs")), ("v1", "v0"))
        with self.assertRaises(SystemExit):
            consumes.pin("parts")

    def test_variable_wins(self):
        os.environ["ODAP_TOOLS_DIR"] = "/somewhere/else"
        self.assertEqual(consumes.dir("tools"), "/somewhere/else")

    def test_checkout_at_the_tag(self):
        self.assertEqual(consumes.dir("tools"), self.tools)

    def test_checkout_past_the_tag_needs_the_pinned_worktree(self):
        self.move_past_the_tag()
        with self.assertRaises(SystemExit) as e:
            consumes.dir("tools")
        self.assertIn("consumes.py repo-dir tools", str(e.exception.code))
        wt = self.pin_worktree()
        self.assertEqual(consumes.dir("tools"), wt)

    def test_pinned_worktree_that_is_a_link_is_refused(self):
        self.move_past_the_tag()
        real = os.path.join(self.ws, "elsewhere")
        git(self.tools, "worktree", "add", "-q", "--detach", real, "v1")
        os.makedirs(os.path.join(self.ws, ".state", "pins"))
        os.symlink(real, os.path.join(self.ws, ".state", "pins", "tools@v1"))
        with self.assertRaises(SystemExit):
            consumes.dir("tools")


class CoreKicad(Fixture):
    def test_loads_the_pinned_module_under_a_private_name(self):
        before = list(sys.path)
        mod = consumes.core_kicad("sexpr")
        self.assertEqual(mod.parse("x"), ["fixture", "x"])
        self.assertEqual(mod.__name__, "_t1_tools_core_kicad_sexpr")
        self.assertEqual(sys.path, before)
        self.assertNotIn("sexpr", [m for m in sys.modules if sys.modules[m] is mod])

    def test_a_module_that_is_a_link_is_refused(self):
        path = os.path.join(self.tools, "core", "kicad", "sexpr.py")
        os.rename(path, path + ".real")
        os.symlink("sexpr.py.real", path)
        with self.assertRaises(SystemExit):
            consumes.core_kicad("sexpr")


if __name__ == "__main__":
    unittest.main()
