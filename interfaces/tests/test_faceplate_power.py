"""The faceplate interface's supply rails and backlight caps (interfaces/faceplate/power.toml), the §2.2 table rendered
from them and the caps checked against the spec's text.

Run from the t1 root: python3 -m unittest discover -s interfaces/tests (jsonschema for the schema checks).
"""

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "interfaces"))
sys.path.insert(0, str(ROOT / "interfaces" / "tests"))
import faceplate_power  # noqa: E402
import interfaces  # noqa: E402
from test_faceplate import Tree  # noqa: E402

POWER = "interfaces/faceplate/power.toml"
SPEC = "product/docs/specs/faceplate-interface.md"


class Committed(unittest.TestCase):
    def test_data_and_spec_agree(self):
        model = faceplate_power.load(ROOT)
        text = (ROOT / SPEC).read_text(encoding="utf-8")
        self.assertEqual(faceplate_power.errors(model, interfaces.load(ROOT)["contacts"], text), [])

    def test_the_caps_tools_read(self):  # faceplate interface §2.2, §2.3, §6
        bl = faceplate_power.load(ROOT)["backlight"]
        self.assertEqual((bl["current_max_ma"], bl["string_vf_max_v"], bl["leda_max_v"]), (60, 22, 30))

    def test_the_rails(self):
        rails = {r["rail"]: r for r in faceplate_power.load(ROOT)["rail"]}
        self.assertEqual(list(rails), ["FP_3V3", "FP_1V8", "MIC_1V8", "FP_VCI", "BL_LEDA", "BL_LEDK"])
        self.assertEqual((rails["FP_3V3"]["contacts"], rails["FP_3V3"]["budget_ma"], rails["FP_3V3"]["ceiling_a"]),
                         ([42, 43], 200, 0.4))


class Checks(unittest.TestCase):
    def assertFails(self, t, needle):
        self.assertEqual(t.run("check"), 1)
        self.assertIn(needle, "\n".join(interfaces.LAST_ERRORS))

    def test_contacts_must_match_the_contact_map(self):
        with Tree() as t:
            t.edit(POWER, "contacts = [42, 43]", "contacts = [42]")
            self.assertFails(t, "FP_3V3: contacts [42] are not the contact map's [42, 43]")

    def test_budget_must_match_its_text(self):
        with Tree() as t:
            t.edit(POWER, "budget_ma = 200", "budget_ma = 250")
            self.assertFails(t, "FP_3V3: '250 mA' is not in its budget")

    def test_backlight_cap_must_match_the_spec(self):
        with Tree() as t:
            t.edit(POWER, "string_vf_max_v = 22", "string_vf_max_v = 24")
            self.assertFails(t, "'**24 V**' is not in")

    def test_schema_refuses_an_unknown_key(self):
        with Tree() as t:
            t.edit(POWER, "[backlight]\n", "[backlight]\ncolour = 1\n")
            self.assertFails(t, "Additional properties are not allowed")


class Rendering(unittest.TestCase):
    def test_a_changed_rail_makes_the_table_stale_until_rendered(self):
        with Tree() as t:
            t.edit(POWER, 'capacitance = "≤ 10 µF"', 'capacitance = "≤ 22 µF"')
            self.assertEqual(t.run("check"), 1)
            self.assertEqual(t.run("render"), 0)
            self.assertIn("| ≤ 22 µF |", (t.dir / SPEC).read_text(encoding="utf-8"))
            self.assertEqual(t.run("check"), 0)


if __name__ == "__main__":
    unittest.main()
