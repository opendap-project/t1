"""The product records (RFC 0024), their schemas and the spec tables and reference rendered from them.

Run from the t1 root: python3 -m unittest discover -s product/records/tests
"""

import pathlib
import shutil
import sys
import tempfile
import tomllib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "product" / "records"))
import records  # noqa: E402

FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"
FILES = ("product/records/experience-budgets.toml", "product/records/controls-and-status-led.toml",
         "product/records/schemas/experience-budgets.schema.json",
         "product/records/schemas/controls-and-status-led.schema.json",
         "product/records/envelope.toml", "product/records/schemas/envelope.schema.json",
         "product/docs/specs/experience-budgets.md", "product/docs/specs/controls-and-status-led.md",
         "product/docs/specs/case-board-interface.md", "product/docs/reference/records.md",
         # The export, generated from the records (export.py)
         "product/export/component.yaml",
         *(f"product/export/records/{n}.toml" for n in records.NAMES),
         *(f"product/export/records/schemas/{n}.schema.json" for n in records.NAMES))
CHECKS = {"experience-budgets": records.budget_errors, "controls-and-status-led": records.controls_errors,
          "envelope": records.envelope_errors}


def schema_for(path):
    name = next(n for n in records.NAMES if path.name.startswith(n.split("-and-")[0]))
    return name, records.schemas()[name]


class Tree:
    """A copy of the files the tool reads, to break one at a time."""

    def __enter__(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        for f in FILES:
            (self.dir / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / f, self.dir / f)
        return self

    def edit(self, f, old, new):
        p = self.dir / f
        text = p.read_text(encoding="utf-8")
        assert old in text, old
        p.write_text(text.replace(old, new, 1), encoding="utf-8")

    def read(self, f):
        return (self.dir / f).read_text(encoding="utf-8")

    def run(self, mode="check"):
        return records.run(mode, self.dir)

    def __exit__(self, *exc):
        shutil.rmtree(self.dir)


class CommittedRecords(unittest.TestCase):
    def test_records_are_valid_and_consistent(self):
        self.assertEqual(records.data_errors(), [])

    def test_generated_is_current(self):
        self.assertEqual(records.run("check"), 0)

    def test_every_value_kept_from_the_spec(self):
        recs = records.load()
        self.assertEqual(len(recs["experience-budgets"]["metric"]), 37)
        c = recs["controls-and-status-led"]
        self.assertEqual([len(c[k]) for k in ("press", "combination", "pattern", "state")], [4, 13, 5, 13])
        self.assertIn("**UNVERIFIED**", next(p for p in c["press"] if p["id"] == "forced-power-off")["reference"])

    def test_the_values_blackbird_reads(self):
        c = records.load()["controls-and-status-led"]
        press = {p["id"]: p.get("threshold_ms") for p in c["press"]}
        self.assertEqual((press["long"], press["hold"], c["double_press_ms"]), (500, 2000, 300))
        self.assertEqual((c["battery_low_percent"], c["battery_critical_percent"], c["protected_priority"]), (15, 5, 5))
        pat = {p["id"]: (p.get("period_ms"), p.get("on_ms")) for p in c["pattern"]}
        self.assertEqual(pat, {"solid": (None, None), "breathing": (2000, None), "slow-blink": (1000, 500),
                               "fast-blink": (250, 125), "single-pulse": (None, 100)})

    def test_the_envelope_tools_read(self):  # T1-031, ADR 0006; board ADR 0025 item 2
        e = records.load()["envelope"]
        self.assertEqual((e["body"]["width_mm"], e["body"]["height_mm"], e["body"]["thickness_mm"]), (62.5, 95.0, 25.0))
        self.assertEqual(e["case"]["wall_mm"], 1.2)
        self.assertEqual([(x["id"], x["thickness_mm"]) for x in e["layer"]],
                         [("lens-oca", 0.9), ("display", 5.5), ("display-gap", 1.3), ("board", 1.2),
                          ("back-components", 1.5), ("pocket-floor", 0.4), ("battery", 12.3), ("back-cover", 1.5),
                          ("hat-features", 0.4)])


class Fixtures(unittest.TestCase):
    def test_good_fixtures_pass(self):
        for path in sorted((FIXTURES / "good").glob("*.toml")):
            name, schema = schema_for(path)
            doc = tomllib.loads(path.read_text(encoding="utf-8"))
            with self.subTest(path.name):
                self.assertEqual(records.schema_errors(doc, schema, path.name), [])
                self.assertEqual(CHECKS[name](doc, path.name), [])

    def test_bad_fixtures_fail_with_their_error(self):
        bad = sorted((FIXTURES / "bad").glob("*.toml"))
        self.assertGreaterEqual(len(bad), 10)
        for path in bad:
            text = path.read_text(encoding="utf-8")
            expect = next(line.split(": ", 1)[1] for line in text.splitlines() if line.startswith("# expect: "))
            _, schema = schema_for(path)
            errs = records.schema_errors(tomllib.loads(text), schema, path.name)
            with self.subTest(path.name):
                self.assertTrue(any(expect in e for e in errs), errs)


class Consistency(unittest.TestCase):
    def budgets(self):
        return records.load()["experience-budgets"]

    def controls(self):
        return records.load()["controls-and-status-led"]

    def assertError(self, errs, needle):
        self.assertTrue(any(needle in e for e in errs), errs)

    def test_measure_must_match_text(self):
        b = self.budgets()
        b["metric"][0]["measure"]["hard"] = 30
        self.assertError(records.budget_errors(b), "measure hard is '> 30 s'")

    def test_course_must_match_text(self):
        b = self.budgets()
        m = next(m for m in b["metric"] if m.get("course") == "LOS")
        m["course"] = "W1"
        self.assertError(records.budget_errors(b), "course W1 is not the one")
        del m["course"]
        self.assertError(records.budget_errors(b), "names a course and the entry has none")

    def test_duplicate_metric_id(self):
        b = self.budgets()
        b["metric"][1]["id"] = b["metric"][0]["id"]
        self.assertError(records.budget_errors(b), "appears twice")

    def test_metric_in_undeclared_section(self):
        b = self.budgets()
        b["metric"][0]["section"] = "display"
        self.assertError(records.budget_errors(b), "section display is not declared")

    def test_press_threshold_must_match_text(self):
        c = self.controls()
        next(p for p in c["press"] if p["id"] == "hold")["threshold_ms"] = 3000
        self.assertError(records.controls_errors(c), "'3 s' is not in its text")

    def test_double_press_window_must_match_text(self):
        c = self.controls()
        c["double_press_ms"] = 400
        self.assertError(records.controls_errors(c), "'within 400 ms'")

    def test_pattern_timing_must_match_text(self):
        c = self.controls()
        next(p for p in c["pattern"] if p["id"] == "fast-blink")["period_ms"] = 200
        self.assertError(records.controls_errors(c), "'5 Hz, 62.5 % duty'")

    def test_pulse_interval_must_match_text(self):
        c = self.controls()
        next(s for s in c["state"] if s["id"] == "activity")["every_ms"] = 5000
        self.assertError(records.controls_errors(c), "'every 5 s'")

    def test_priorities_in_order(self):
        c = self.controls()
        c["state"][0]["priority"] = 2
        self.assertError(records.controls_errors(c), "priorities are not 1..12")

    def test_battery_threshold_must_match_state(self):
        c = self.controls()
        c["battery_low_percent"] = 20
        self.assertError(records.controls_errors(c), "'(20 % or less'")

    def test_layers_add_up_to_the_body(self):
        e = records.load()["envelope"]
        e["layer"][6]["thickness_mm"] = 12.0
        self.assertError(records.envelope_errors(e), "the layers add up to 24.7 mm, the body is 25 mm thick")

    def test_duplicate_layer_id(self):
        e = records.load()["envelope"]
        e["layer"][1]["id"] = e["layer"][0]["id"]
        self.assertError(records.envelope_errors(e), "appears twice")

    def test_body_must_match_text(self):
        e = records.load()["envelope"]
        e["body"]["width_mm"] = 60.0
        self.assertError(records.envelope_errors(e), "'60.0 × 95.0 × 25.0 mm' is not in its text")

    def test_unknown_pattern_id(self):
        c = self.controls()
        c["state"][0]["pattern_id"] = "strobe"
        self.assertError(records.controls_errors(c), "pattern_id strobe is not a pattern")


class Rendering(unittest.TestCase):
    def test_a_changed_value_makes_the_spec_stale_until_rendered(self):
        with Tree() as t:
            t.edit("product/records/experience-budgets.toml", 'basis = "Proposal; time to first track is a moment of truth"',
                   'basis = "Proposal; the first track"')
            self.assertEqual(t.run("check"), 1)
            self.assertEqual(t.run("render"), 0)
            self.assertIn("| > 25 s | Proposal; the first track |", t.read("product/docs/specs/experience-budgets.md"))
            self.assertEqual(t.run("check"), 0)

    def test_a_hand_edited_table_is_stale(self):
        with Tree() as t:
            t.edit("product/docs/specs/controls-and-status-led.md", "| Slow blink | 1 Hz, 50 % duty |",
                   "| Slow blink | 2 Hz, 50 % duty |")
            self.assertEqual(t.run("check"), 1)
            self.assertEqual(t.run("render"), 0)
            self.assertIn("| Slow blink | 1 Hz, 50 % duty |", t.read("product/docs/specs/controls-and-status-led.md"))

    def test_prose_outside_the_markers_is_kept(self):
        with Tree() as t:
            t.edit("product/docs/specs/experience-budgets.md", "## Endurance", "## Endurance\n\nA note.")
            self.assertEqual(t.run("check"), 0)

    def test_a_missing_block_fails(self):
        with Tree() as t:
            spec = "product/docs/specs/controls-and-status-led.md"
            t.edit(spec, "<!-- BEGIN GENERATED product/records/records.py product/records/controls-and-status-led.toml:pattern -->",
                   "<!-- removed -->")
            self.assertEqual(t.run("check"), 1)

    def test_an_invalid_record_fails_before_rendering(self):
        with Tree() as t:
            t.edit("product/records/controls-and-status-led.toml", "protected_priority = 5", "protected_priority = 0")
            before = t.read("product/docs/specs/controls-and-status-led.md")
            self.assertEqual(t.run("render"), 1)
            self.assertEqual(t.read("product/docs/specs/controls-and-status-led.md"), before)

    def test_the_stack_table_is_rendered(self):
        with Tree() as t:
            t.edit("product/records/envelope.toml", 'layer = "Back cover"', 'layer = "Back lid"')
            self.assertEqual(t.run("check"), 1)
            self.assertEqual(t.run("render"), 0)
            self.assertIn("| Back lid | 1.5 |", t.read("product/docs/specs/case-board-interface.md"))
            self.assertEqual(t.run("check"), 0)

    def test_the_reference_is_current_and_covers_every_key(self):
        with Tree() as t:
            t.edit("product/docs/reference/records.md", "# Product records", "# Records")
            self.assertEqual(t.run("check"), 1)
        ref = (ROOT / "product/docs/reference/records.md").read_text(encoding="utf-8")
        for schema in records.schemas().values():
            for key in schema["properties"]:
                self.assertIn(f"`{key}`", ref)


if __name__ == "__main__":
    unittest.main()
