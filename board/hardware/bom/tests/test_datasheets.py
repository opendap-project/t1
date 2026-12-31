"""BOM v1 §Datasheets from lines.toml [[datasheet]] and the libs part record (opendap.part/v1).

Run from the board folder: python3 -m unittest discover -s hardware/bom/tests
The fixture tests need nothing; the tests on the board's own rows read libs at the pinned tag (consumes.py) and
are skipped without that checkout.
"""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))  # hardware/: consumes.py
import bom  # noqa: E402
import datasheets  # noqa: E402

FILES = {
    "acme/X1/datasheet": {"id": "acme/X1/datasheet", "mpn": "X1", "manufacturer": "Acme", "kind": "datasheet",
                          "url": "https://example.com/x1.pdf", "revision": "Rev B", "date": "2026-01",
                          "sha256": "a" * 64, "redistributable": False},
    "acme/X2/datasheet": {"id": "acme/X2/datasheet", "mpn": "X2", "manufacturer": "Acme", "kind": "datasheet",
                          "url": "", "redistributable": False},
}
ID_ROW = {"part": "X1 (alternate, line 4)", "id": "acme/X1/datasheet", "note": "copy from the maker"}
OWN_ROW = {"part": "Y1", "manufacturer": "Other", "url": "no public datasheet (NDA)", "revision": "UNVERIFIED",
           "date": "UNVERIFIED", "file": "not downloaded"}


def pinned_files():
    try:
        import consumes
        return datasheets.manifest(consumes.dir("libs"))
    except SystemExit as e:
        raise unittest.SkipTest(f"no libs checkout at the pinned tag: {e}")


class Fixture(unittest.TestCase):
    def test_id_row_takes_the_part_record(self):
        self.assertEqual(datasheets.cells(ID_ROW, FILES),
                         ("X1 (alternate, line 4)", "Acme", "<https://example.com/x1.pdf>", "Rev B", "2026-01",
                          "a" * 64, "`acme/X1/datasheet`", "copy from the maker"))

    def test_missing_values_read_as_unverified(self):
        self.assertEqual(datasheets.cells({"part": "X2", "id": "acme/X2/datasheet"}, FILES)[2:6],
                         ("no public file", "UNVERIFIED", "UNVERIFIED", "not downloaded"))

    def test_row_without_id_keeps_its_cells(self):
        self.assertEqual(datasheets.cells(OWN_ROW, FILES),
                         ("Y1", "Other", "no public datasheet (NDA)", "UNVERIFIED", "UNVERIFIED", "not downloaded",
                          "—", "—"))

    def test_table_shape(self):
        lines = datasheets.table([ID_ROW, OWN_ROW], FILES).splitlines()
        self.assertEqual(len(lines), 4)
        self.assertTrue(all(ln.count("|") == len(datasheets.HEAD) + 1 for ln in lines))

    def test_clean_rows_have_no_errors(self):
        self.assertEqual(datasheets.errors([ID_ROW, OWN_ROW], FILES), [])

    # negative controls
    def test_unknown_id(self):
        errs = datasheets.errors([dict(ID_ROW, id="acme/X9/datasheet")], FILES)
        self.assertTrue(any("not in the libs part record" in e for e in errs), errs)

    def test_id_row_restating_libs_values(self):
        errs = datasheets.errors([dict(ID_ROW, url="https://example.com/x1.pdf")], FILES)
        self.assertTrue(any("restates url" in e for e in errs), errs)

    def test_row_without_id_missing_a_cell(self):
        row = dict(OWN_ROW)
        del row["date"]
        self.assertTrue(datasheets.errors([row], FILES))

    def test_unknown_key(self):
        self.assertTrue(datasheets.errors([dict(ID_ROW, price="1")], FILES))

    def test_pipe_in_a_cell(self):
        self.assertTrue(datasheets.errors([dict(ID_ROW, note="a | b")], FILES))


class Board(unittest.TestCase):
    def test_rows_resolve_in_the_pinned_part_record(self):
        files = pinned_files()
        self.assertEqual(datasheets.errors(bom.load().get("datasheet", []), files), [])

    def test_spec_section_current(self):
        files = pinned_files()
        with open(bom.SPEC, encoding="utf-8") as fh:
            text = fh.read()
        self.assertEqual(bom.render_spec(bom.load(), text, files), text, "fix: " + bom.FIX)


if __name__ == "__main__":
    unittest.main()
