"""The block records, the catalog page rendered from them, and their agreement with the variants and the schematic.

Run from the board folder: python3 -m unittest discover -s blocks/tests
"""

import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import render  # noqa: E402


class Records(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recs = render.load()
        cls.states = render.variant_states()
        cls.sheets = render.sheet_blocks()

    def test_schema_and_ids(self):
        for r in self.recs:
            self.assertEqual(r["schema"], "opendap.block/v1", r["_file"])
            self.assertRegex(r["id"], r"^blk\.[a-z0-9][a-z0-9-]*$")

    def test_counts(self):
        """52 numbers, 49 in use and 3 removed, plus blk.shields (feature blocks §0, §2)."""
        numbered = [r for r in self.recs if r["note"]["number"]]
        self.assertEqual(sorted(r["note"]["number"] for r in numbered), list(range(1, 53)))
        self.assertEqual(sum(r.get("status") == "removed" for r in numbered), 3)
        self.assertEqual([r["id"] for r in self.recs if not r["note"]["number"]], ["blk.shields"])

    def test_consistent(self):
        self.assertEqual(render.errors(self.recs, self.states, self.sheets), [])

    def test_page_current(self):
        with open(render.OUT, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), render.render(self.recs), "fix: python3 blocks/render.py")

    def test_every_active_block_with_a_sheet_names_it(self):
        for r in self.recs:
            if r.get("status") != "removed" and r["id"] in self.sheets:
                self.assertEqual(r.get("sheet"), self.sheets[r["id"]], r["_file"])

    # negative controls: each break is reported
    def _broken(self, bid, fn):
        recs = copy.deepcopy(self.recs)
        fn(next(r for r in recs if r["id"] == bid))
        return render.errors(recs, self.states, self.sheets)

    def test_summary_cell_disagrees(self):
        def f(r):
            r["note"]["variants"]["production"] = "dnp"
        self.assertTrue(self._broken("blk.imu", f))

    def test_sheet_wrong(self):
        def f(r):
            r["sheet"] = "imu.kicad_sch"
        self.assertTrue(self._broken("blk.tpm", f))

    def test_file_name(self):
        def f(r):
            r["_file"] = "tpm2.toml"
        self.assertTrue(self._broken("blk.tpm", f))

    def test_variant_block_without_record(self):
        states = copy.deepcopy(self.states)
        states["full"]["blk.ghost"] = "fit"
        self.assertTrue(render.errors(self.recs, states, self.sheets))

    def test_removed_in_variant(self):
        states = copy.deepcopy(self.states)
        states["full"]["blk.hat-3v3"] = "fit"
        self.assertTrue(render.errors(self.recs, states, self.sheets))


if __name__ == "__main__":
    unittest.main()
