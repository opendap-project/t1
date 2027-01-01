"""The prototype's assembly instructions: a page per step and a cover, every step's page entry present, the
UNVERIFIED mark where the data says so, no page overflowing, the pages current."""
import os
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import assembly  # noqa: E402
import instructions  # noqa: E402


class Instructions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = instructions.build()
        data = assembly.load(assembly.DATA, assembly.SCHEMA)
        cls.parts, cls.steps = assembly.device(data, assembly.load(assembly.CASE, assembly.CASE_SCHEMA))

    def test_a_cover_and_a_page_per_step(self):
        self.assertEqual(sorted(self.pages), ["page-%02d.svg" % n for n in range(len(self.steps) + 1)])
        for name, svg in self.pages.items():
            root = ET.fromstring(svg.encode("utf-8"))
            self.assertEqual(root.get("viewBox"), "0 0 210 297", name)

    def test_each_page_names_its_parts_and_check(self):
        for s in self.steps:
            svg = self.pages["page-%02d.svg" % s["n"]]
            for p in s["parts"]:
                self.assertIn(instructions.escape(self.parts[p]["name"].split()[0]), svg)
            self.assertIn(instructions.escape(s["check"].split()[0]), svg)

    def test_the_unverified_mark_follows_the_data(self):
        for s in self.steps:
            svg = self.pages["page-%02d.svg" % s["n"]]
            flagged = any(self.parts[p]["status"] in ("UNVERIFIED", "open") for p in s["parts"]) or \
                instructions.unverified(s["tool"], s.get("torque", ""), s.get("force", ""), s["check"])
            flagged = flagged or any(instructions.unverified(self.parts[p]["spec"]) for p in s["parts"]
                                     if self.parts[p]["kind"] == "material")
            self.assertEqual('font-weight="bold" fill="#1E2226" text-anchor="middle">UNVERIFIED<' in svg, flagged,
                             s["title"])

    def test_a_long_page_fails(self):
        pg = instructions.Page()
        pg.para(instructions.M, "word " * 4000, 180)
        with self.assertRaises(instructions.PageError):
            pg.svg()

    def test_wrap_keeps_every_word(self):
        s = "the strip pushed along the press axis until the bottomed switch pushes back with the set force"
        lines = instructions.wrap(s, 40, 3.4)
        self.assertGreater(len(lines), 1)
        self.assertEqual(" ".join(lines), s)

    def test_pages_current(self):
        self.assertEqual(instructions.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
