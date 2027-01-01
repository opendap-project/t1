"""The sleeve-hold study: its loads, its verdicts and its record."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import study  # noqa: E402


class SleeveHold(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = study.load()
        cls.r = study.evaluate(cls.c)
        cls.by = {row["o"]["key"]: row for row in cls.r["rows"]}

    def test_the_shock_splits_over_the_anchors(self):
        self.assertAlmostEqual(sum(self.r["shock"]), self.r["total"], places=6)
        self.assertGreater(self.r["shock"][2], self.r["shock"][0])     # the bottom pair, farther from the top

    def test_the_joint_carries_the_thread_torque_less_the_face_friction(self):
        self.assertAlmostEqual(self.r["tj"], self.r["thread"] - self.r["bearing"], places=6)
        self.assertGreater(self.r["tj"], 0)

    def test_the_rings_outside_the_pocket_fail(self):
        self.assertFalse(self.by["outside-float"]["pass"])
        self.assertFalse(self.by["outside-datum"]["pass"])

    def test_a_bonded_full_ring_fails_in_torsion_only(self):
        per = self.by["full-bonded"]["per"]
        self.assertTrue(all(a["scale"]["prototype"][0] >= a["need_f"] for a in per))
        self.assertTrue(any(a["scale"]["prototype"][1] < a["need_t"] for a in per))

    def test_the_knurled_full_ring_is_chosen(self):
        self.assertEqual(self.r["chosen"]["o"]["key"], "full-knurl")
        self.assertTrue(all(a["sec_ok"] for a in self.r["chosen"]["per"]))

    def test_results_current(self):
        self.assertEqual(study.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
