"""env.py: the tools checkout is used only at the tag faceplates/touch/component.toml pins."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
for _k in [k for k in os.environ if k.startswith("GIT_")]:   # tests never inherit a hook's GIT_* (HL-64)
    del os.environ[_k]
import env  # noqa: E402


def git(cwd, *args):
    e = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_EDITOR": "true"}
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd, check=True,
                   capture_output=True, env=e, stdin=subprocess.DEVNULL, timeout=60)


class AtTag(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)
        git(self.d, "init", "-q")
        git(self.d, "commit", "-q", "--allow-empty", "-m", "a")
        git(self.d, "tag", "v1")

    def test_head_at_the_tag(self):
        self.assertTrue(env.at_tag(self.d, "v1"))

    def test_head_past_the_tag(self):
        git(self.d, "commit", "-q", "--allow-empty", "-m", "b")
        self.assertFalse(env.at_tag(self.d, "v1"))

    def test_a_hooks_git_dir_is_ignored(self):  # pre-commit runs with GIT_DIR set to the committed repository
        os.environ["GIT_DIR"] = "/nonexistent/.git"
        try:
            self.assertTrue(env.at_tag(self.d, "v1"))
        finally:
            del os.environ["GIT_DIR"]

    def test_missing_tag(self):
        self.assertFalse(env.at_tag(self.d, "v9"))

    def test_not_a_checkout(self):
        self.assertFalse(env.at_tag(os.path.join(self.d, "nothing"), "v1"))


if __name__ == "__main__":
    unittest.main()
