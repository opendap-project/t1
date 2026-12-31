"""pcb/fab.py: each project's package takes its own stack-up, or the cable's when it has none (coupon C3)."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import fab  # noqa: E402

HW = os.path.normpath(os.path.join(HERE, "..", "..", ".."))


class Stackup(unittest.TestCase):
    def test_coupon_c3_takes_the_cables(self):
        self.assertEqual(os.path.normpath(fab.stackup_of(os.path.join(HW, "hat-flat-cable-c3"))),
                         os.path.join(HW, "hat-flat-cable", "stackup.toml"))

    def test_the_fixture_takes_its_own(self):
        self.assertEqual(os.path.normpath(fab.stackup_of(os.path.join(HW, "hat-flat-cable-fixture"))),
                         os.path.join(HW, "hat-flat-cable-fixture", "stackup.toml"))

    def test_the_2xthru_takes_the_fixtures(self):
        self.assertEqual(fab.stackup_of(os.path.join(HW, "hat-flat-cable-2xthru")),
                         os.path.join(HW, "hat-flat-cable-fixture", "stackup.toml"))


if __name__ == "__main__":
    unittest.main()
