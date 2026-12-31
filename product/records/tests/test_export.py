"""The product's export (component export contract): the records and their schemas as one unit, generated from
product/records and checked current by records.py (RFC 0024 §4).

Run from the t1 root: python3 -m unittest discover -s product/records/tests
"""

import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "product" / "records"))
import export  # noqa: E402
import records  # noqa: E402
from test_records import FILES  # noqa: E402

EXPORT = "product/export"


class Committed(unittest.TestCase):
    def test_every_record_and_schema_is_exported_as_committed(self):
        want = export.files(ROOT)
        for name in records.NAMES:
            self.assertIn(f"records/{name}.toml", want)
            self.assertIn(f"records/schemas/{name}.schema.json", want)
        for rel, data in want.items():
            self.assertEqual((ROOT / EXPORT / rel).read_bytes(), data, rel)

    def test_the_description_lists_them_in_the_records_domain(self):
        text = (ROOT / EXPORT / "component.yaml").read_text(encoding="utf-8")
        self.assertIn("name: product\n", text)
        self.assertRegex(text, r"(?m)^version: v\d+\.\d+\.\d+$")
        rels = [r for r in export.files(ROOT) if r != "component.yaml"]
        for rel in rels:
            self.assertIn(f"  - path: {rel}\n    domain: records\n", text)
        self.assertEqual(text.count("  - path: "), len(rels))

    def test_the_record_copy_is_the_record(self):
        self.assertEqual((ROOT / EXPORT / "records/controls-and-status-led.toml").read_bytes(),
                         (ROOT / "product/records/controls-and-status-led.toml").read_bytes())


class Tree:
    def __enter__(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        for f in FILES:
            (self.dir / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / f, self.dir / f)
        return self

    def __exit__(self, *exc):
        shutil.rmtree(self.dir)


class Stale(unittest.TestCase):
    def test_current(self):
        with Tree() as t:
            self.assertEqual(records.run("check", t.dir), 0)

    def test_a_changed_record_makes_the_export_stale_until_rendered(self):
        with Tree() as t:
            p = t.dir / "product/records/controls-and-status-led.toml"
            p.write_text(p.read_text(encoding="utf-8").replace("# §2.2 rules: battery", "# §2.2: battery"),
                         encoding="utf-8")
            self.assertEqual(records.run("check", t.dir), 1)
            self.assertEqual(records.run("render", t.dir), 0)
            self.assertEqual(records.run("check", t.dir), 0)
            self.assertEqual((t.dir / EXPORT / "records/controls-and-status-led.toml").read_bytes(), p.read_bytes())

    def test_a_missing_or_extra_file_is_stale(self):
        with Tree() as t:
            (t.dir / EXPORT / "records/envelope.toml").unlink()
            self.assertEqual(records.run("check", t.dir), 1)
        with Tree() as t:
            (t.dir / EXPORT / "records/notes.toml").write_text("x = 1\n", encoding="utf-8")
            self.assertEqual(records.run("check", t.dir), 1)
            records.run("render", t.dir)
            self.assertFalse((t.dir / EXPORT / "records/notes.toml").exists())

    def test_render_keeps_the_release_version(self):
        with Tree() as t:
            y = t.dir / EXPORT / "component.yaml"
            y.write_text(export.re_version.sub("version: v9.8.7", y.read_text(encoding="utf-8")), encoding="utf-8")
            self.assertEqual(records.run("check", t.dir), 0)
            records.run("render", t.dir)
            self.assertIn("version: v9.8.7\n", y.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
