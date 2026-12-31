"""Every wall opening carries its design-for-manufacturing and ingress row; the datum bores are in the plan."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import build  # noqa: E402
import plan  # noqa: E402


class Openings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core, env, cls.facts = plan.inputs()
        cls.plan = plan.plan(cls.core, env, cls.facts)

    def test_every_opening_has_a_dfm_and_ingress_row(self):
        refs = {r for k in self.core["openings"]["dfm"] for r in k["refs"]}
        parts = {f["part"] for f in self.plan["features"] if f["id"].startswith("opening-")}
        self.assertLessEqual(parts, refs)
        lines = build.openings_dfm(self.core, self.plan)
        self.assertEqual(sum(ln.startswith("| ") and not ln.startswith("| Opening") for ln in lines), len(parts) + 1)

    def test_datum_bores(self):
        bm = self.core["board_mount"]
        bores = {f["hole"]: f["r"] * 2 for f in self.plan["features"] if f["id"].endswith("-hole")}
        for h, d in bores.items():
            want = bm["datum_bore_mm"] if h in bm["datum_holes"] else bm["bore_mm"]
            self.assertAlmostEqual(d, want, places=3)


if __name__ == "__main__":
    unittest.main()


class StepGuard(unittest.TestCase):
    def test_a_step_older_than_the_board_is_refused(self):
        facts = {"step": {"board_sha256": "a" * 64}, "source": {"sha256": "b" * 64}}
        self.assertIn("Not run", build.step_stale(facts))
        facts["step"].pop("board_sha256")
        self.assertIn("unknown", build.step_stale(facts))

    def test_a_current_step_runs(self):
        self.assertIsNone(build.step_stale({"step": {"board_sha256": "c" * 64}, "source": {"sha256": "c" * 64}}))
