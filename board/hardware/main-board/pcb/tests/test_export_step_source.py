"""export.py's step_source: the board file the committed STEP was exported from."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import export  # noqa: E402


class StepSource(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = export.EXPORT
        export.EXPORT = self.tmp.name

    def tearDown(self):
        export.EXPORT = self.saved
        self.tmp.cleanup()

    def test_writing_the_step_takes_the_boards_sha(self):
        self.assertEqual(export.step_source(True), export.sha256(export.PCB))

    def test_facts_only_keeps_the_committed_steps_source(self):
        with open(os.path.join(self.tmp.name, export.FACTS), "w") as fh:
            json.dump({"step": {"board_sha256": "f" * 64}}, fh)
        self.assertEqual(export.step_source(False), "f" * 64)

    def test_no_committed_facts_is_unknown(self):
        self.assertIsNone(export.step_source(False))


if __name__ == "__main__":
    unittest.main()
