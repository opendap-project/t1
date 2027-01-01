"""parts.py: every recorded fact matches the case's data, each part is fitted once, the export is current."""

import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import parts  # noqa: E402


class Resolve(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        with open(os.path.join(self.d, "a.toml"), "w") as fh:
            fh.write('x = { y = [1, 2, 3], s = "v" }\nrows = [{ k = "first" }, { k = "second" }]\n')
        with open(os.path.join(self.d, "b.md"), "w") as fh:
            fh.write("about 50 N for all 9 hooks\n")

    def test_value_len_index_and_regex(self):
        self.assertEqual(parts.resolve("a.toml#x.s", self.d), "v")
        self.assertEqual(parts.resolve("len:a.toml#x.y", self.d), 3)
        self.assertEqual(parts.resolve("a.toml#rows.1.k", self.d), "second")
        self.assertEqual(parts.resolve(r"re:b.md#(\d+) N", self.d), "50")

    def test_a_missing_key_or_file_is_an_error(self):
        for ref in ("a.toml#x.z", "c.toml#x", "a.toml", r"re:b.md#(\d+) kg"):
            with self.assertRaises(parts.RefError):
                parts.resolve(ref, self.d)

    def test_a_changed_value_is_reported(self):
        e = [{"id": "p", "facts": [{"value": "w", "from": "a.toml#x.s"}]}]
        self.assertEqual(len(parts.fact_errors(e, self.d)), 1)


class CaseData(unittest.TestCase):
    def setUp(self):
        self.data = parts.load()

    def test_every_fact_matches(self):
        self.assertEqual(parts.fact_errors(self.data["part"] + self.data["operation"]), [])

    def test_shape(self):
        self.assertEqual(parts.shape_errors(self.data), [])

    def test_an_unfitted_part_is_reported(self):
        self.data["operation"][0]["parts"] = self.data["operation"][0]["parts"][1:]
        self.assertTrue(any("fitted by 0" in e for e in parts.shape_errors(self.data)))

    def test_export_current(self):
        with open(parts.EXPORT, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), parts.render(self.data))


if __name__ == "__main__":
    unittest.main()
