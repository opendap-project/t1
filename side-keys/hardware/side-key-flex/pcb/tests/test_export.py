"""export.py: the strips' export record and component.yaml."""

import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import export as X  # noqa: E402


class Export(unittest.TestCase):
    def test_small_passives_are_left_out_and_parts_without_a_model_too(self):
        parts = [("SW6901", True), ("R1", True), ("C12", True), ("H6901", True), ("J201", False), ("CR1", True)]
        self.assertEqual(X.kept(parts), ["SW6901", "H6901", "CR1"])

    def test_the_record_names_every_strip_s_board_and_its_parts(self):
        rec = json.loads(X.record())
        self.assertEqual(sorted(rec["strips"]), ["left", "right"])
        for side, s in rec["strips"].items():
            self.assertEqual(s["step"], "t1-side-key-%s.step" % side)
            self.assertEqual(len(s["board_sha256"]), 64)
            self.assertIn("H6901", s["parts"])
            self.assertTrue(any(p.startswith("SW") for p in s["parts"]))
            self.assertEqual(list(s["models_in_repo"]), ["case/export/t1-strip-nut.step"])

    def test_component_yaml_lists_the_steps_and_the_record(self):
        y = X.component_yaml("v9.9.9")
        self.assertIn("name: side-keys\nversion: v9.9.9\ninterfaces: []\n", y)
        for f in ("t1-side-key-left.step", "t1-side-key-right.step", "t1-side-keys.step.json"):
            self.assertIn("  - path: %s\n    domain: electronics\n" % f, y)

    def test_the_committed_export_is_current(self):
        self.assertEqual(X.check(X.committed_version()), 0)


if __name__ == "__main__":
    unittest.main()
