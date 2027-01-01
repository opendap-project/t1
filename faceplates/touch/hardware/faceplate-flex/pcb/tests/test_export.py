"""export.py: the touch faceplate's export record and component.yaml."""

import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import export as X  # noqa: E402


class Export(unittest.TestCase):
    def test_small_passives_are_left_out_and_parts_without_a_model_too(self):
        parts = [("U301", True), ("R401", True), ("C306", True), ("J201", False), ("MK401", True)]
        self.assertEqual(X.kept(parts), ["U301", "MK401"])

    def test_the_record_names_the_board_and_keeps_the_parts_that_show(self):
        rec = json.loads(X.record())
        b = rec["boards"]["flex"]
        self.assertEqual(b["step"], "t1-touch-faceplate-flex.step")
        self.assertEqual(b["board"], "hardware/faceplate-flex/faceplate-flex.kicad_pcb")
        self.assertEqual(len(b["board_sha256"]), 64)
        self.assertIn("J301", b["parts"])
        self.assertFalse([p for p in b["parts"] if p[0] in "RC" and p[1].isdigit()])

    def test_component_yaml_lists_the_step_and_the_record(self):
        y = X.component_yaml("v9.9.9")
        self.assertIn('name: faceplates/touch\nversion: v9.9.9\ninterfaces:\n  - name: faceplate\n    version: "%s"\n'
                      % X.interface_revision(), y)
        for f in ("t1-touch-faceplate-flex.step", "t1-touch-faceplate.step.json"):
            self.assertIn("  - path: %s\n    domain: electronics\n" % f, y)

    def test_the_committed_export_is_current(self):
        self.assertEqual(X.check(X.committed_version()), 0)


if __name__ == "__main__":
    unittest.main()
