"""Golden test of the schematic generator: a rerun reproduces every committed output byte for byte.

    python3 -m unittest discover -s hardware/t1-main-board/generator/tests

The generator writes in place, so the test runs it on a copy of board/ (without studies/ and outputs/, which it
does not read) and of the repository's interfaces/ (the faceplate contact map), with ODAP_LIBS_DIR at the libs checkout the board pins, then compares the copy with the
committed tree: every file of hardware/ the same, none added or removed. One assertion per differing file
names it, so a changed sheet is reported by name (per-block goldens). About 3 s.
"""

import filecmp
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
HW = os.path.join(BOARD, "hardware")
INTERFACES = os.path.join(os.path.dirname(BOARD), "interfaces")
sys.path.insert(0, HW)
import libsdir  # noqa: E402  the pinned libs checkout (D-LIBS-PIN)

SKIP = shutil.ignore_patterns("studies", "outputs", "__pycache__", "*.pyc", ".DS_Store", "*.kicad_prl",
                              "*-backups", "fp-info-cache", "*.lck")


def tree(root):
    """Relative paths of the files under root, without what SKIP leaves out."""
    out = set()
    for d, dirs, files in os.walk(root):
        ignored = SKIP(d, dirs + files)
        dirs[:] = [x for x in dirs if x not in ignored]
        out.update(os.path.relpath(os.path.join(d, f), root) for f in files if f not in ignored)
    return out


def changed(a, b):
    """(differing, only in a, only in b) between two trees."""
    ta, tb = tree(a), tree(b)
    same = ta & tb
    diff = sorted(p for p in same if not filecmp.cmp(os.path.join(a, p), os.path.join(b, p), shallow=False))
    return diff, sorted(ta - tb), sorted(tb - ta)


class GoldenTest(unittest.TestCase):
    def test_rerun_reproduces_the_committed_outputs(self):
        libs = libsdir.libs_dir()
        with tempfile.TemporaryDirectory() as tmp:
            copy = os.path.join(tmp, "board")
            shutil.copytree(BOARD, copy, ignore=SKIP)
            shutil.copytree(INTERFACES, os.path.join(tmp, "interfaces"), ignore=SKIP)
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            env["ODAP_LIBS_DIR"] = libs
            run = subprocess.run([sys.executable, os.path.join(copy, "hardware", "t1-main-board", "generator",
                                                               "generate.py")],
                                 capture_output=True, text=True, env=env, cwd=tmp)
            self.assertEqual(run.returncode, 0, run.stdout[-2000:] + run.stderr[-2000:])
            diff, gone, added = changed(HW, os.path.join(copy, "hardware"))
        for p in diff:
            with self.subTest(file=p):
                self.fail("hardware/%s: the generator's output differs from the committed file" % p)
        self.assertEqual(gone, [], "committed files the rerun removed")
        self.assertEqual(added, [], "files the rerun added that are not committed")

    def test_the_comparison_sees_a_change(self):  # negative control of changed()
        with tempfile.TemporaryDirectory() as tmp:
            a, b = os.path.join(tmp, "a"), os.path.join(tmp, "b")
            for d in (a, b):
                os.makedirs(os.path.join(d, "x"))
                with open(os.path.join(d, "x", "s.kicad_sch"), "w") as fh:
                    fh.write("(kicad_sch)\n")
            with open(os.path.join(b, "x", "s.kicad_sch"), "a") as fh:
                fh.write(" ")
            with open(os.path.join(b, "new.txt"), "w") as fh:
                fh.write("")
            self.assertEqual(changed(a, b), (["x/s.kicad_sch"], [], ["new.txt"]))


if __name__ == "__main__":
    unittest.main()
