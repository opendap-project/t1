"""The strips' stack-up is the touch faceplate flex's, unchanged (side-keys/docs/specs/side-key-flex.md §3)."""

import os
import tomllib
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
FACEPLATE = os.path.normpath(os.path.join(ROOT, "..", "..", "..", "faceplates", "touch", "hardware", "faceplate-flex",
                                          "stackup.toml"))


def load(path):
    with open(path, "rb") as fh:
        return tomllib.load(fh)


class Stackup(unittest.TestCase):
    def test_same_as_the_faceplate_flex(self):
        self.assertEqual(load(os.path.join(ROOT, "stackup.toml")), load(FACEPLATE))


if __name__ == "__main__":
    unittest.main()
