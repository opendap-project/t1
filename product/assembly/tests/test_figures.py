"""The instructions' figures: every model a STEP file in an export/, every figure naming known models, each scene
built from what its record says, and each step page placing its figure."""
import copy
import os
import sys
import tomllib
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import figures  # noqa: E402
import instructions  # noqa: E402


def doc():
    with open(figures.DATA, "rb") as fh:
        return tomllib.load(fh)


class Figures(unittest.TestCase):
    def test_a_figure_per_page_that_names_one(self):
        d = doc()
        plan = figures.plan(d)
        self.assertEqual(sorted(plan), ["step-%02d" % n for n, p in enumerate(d["page"], 1) if "figure" in p])
        for f in plan.values():
            self.assertTrue(f["added"])
            self.assertEqual(set(f["models"]), set(f["added"]) | set(f["context"]))

    def test_a_model_outside_an_export_or_missing_fails(self):
        for bad in ("case/core/t1-case-core.step", "case/export/none.step", "case/export/t1-case-parts.toml",
                    "export/t1-case-core.step"):
            d = doc()
            d["model"]["core"] = {"file": bad}
            with self.assertRaises(figures.FigureError, msg=bad):
                figures.plan(d)

    def test_a_figure_naming_no_model_or_side_fails(self):
        for change in ({"added": ["back-cover-screw"]}, {"added": []}, {"side": "left"}):
            d = copy.deepcopy(doc())
            page = next(p for p in d["page"] if "figure" in p)
            page["figure"] = dict(page["figure"], **change)
            with self.assertRaises(figures.FigureError, msg=str(change)):
                figures.plan(d)

    def test_a_changed_step_makes_the_record_stale(self):
        d = doc()
        plan = figures.plan(d)
        d["page"][0]["figure"]["explode_mm"] = 99.0
        self.assertNotEqual(figures.plan(d)["step-01"], plan["step-01"])

    def test_scenes_current(self):
        self.assertEqual(figures.main(["--check"]), 0)

    def test_each_figure_is_on_its_page(self):
        pages = instructions.build()
        for name in figures.plan(doc()):
            self.assertIn("data:image/png;base64,", pages["page-%s.svg" % name[5:]])
        self.assertIn("the faceplate&apos;s lens and sleeves, and its display but as its envelope", pages["page-07.svg"].replace("'", "&apos;"))

    def test_a_model_of_several_files_with_an_offset(self):
        d = doc()
        plan = figures.plan(d)
        strips = plan["step-05"]["models"]["side-key-strips"]
        self.assertEqual(len(strips["sha256"]), 2)
        self.assertEqual(strips["offset_mm"], [0.0, 0.0, 2.042])
        d["model"]["side-key-strips"]["offset_mm"] = [0.0, 0.0, 2.0]
        self.assertNotEqual(figures.plan(d)["step-05"], plan["step-05"])
        d["model"]["side-key-strips"]["offset_mm"] = [0.0, 2.0]
        with self.assertRaises(figures.FigureError):
            figures.plan(d)


if __name__ == "__main__":
    unittest.main()
