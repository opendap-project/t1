"""pcb/facts.py: the speaker module's board facts for tools' panel plan (the outline, its corner radius and every
part's courtyard box, in the board-facts frame: origin at the board centre, +y towards the top edge), as the
committed speaker-module.facts.json holds them."""

import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import facts  # noqa: E402
import layout  # noqa: E402


class Facts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = facts.document(facts.BOARD)
        cls.data = layout.load()

    def test_the_outline_is_the_module_s_centred(self):
        x0, y0, x1, y1 = self.data["board"]["outline_mm"]
        w, h = x1 - x0, y1 - y0
        for got, want in zip(self.doc["board"]["outline"], [-w / 2, -h / 2, w / 2, h / 2]):
            self.assertAlmostEqual(got, want, places=4)
        self.assertEqual(self.doc["board"]["corner_radius_mm"], self.data["board"]["corner_radius_mm"])

    def test_every_part_has_its_courtyard_box(self):
        parts = {p["ref"]: p for p in self.doc["parts"]}
        self.assertEqual(set(parts), {"J301", "J302", "TP201", "TP202", "H301", "H302", "H303"})
        x0, y0, x1, y1 = self.doc["board"]["outline"]
        for ref, p in parts.items():
            b = p["box"]
            self.assertTrue(b[0] < b[2] and b[1] < b[3], ref)
            self.assertTrue(x0 - 0.5 <= b[0] and b[2] <= x1 + 0.5 and y0 - 0.5 <= b[1] and b[3] <= y1 + 0.5, ref)

    def test_a_pin_s_box_is_its_courtyard_circle(self):
        p = {q["ref"]: q for q in self.doc["parts"]}["J301"]
        self.assertAlmostEqual(p["box"][2] - p["box"][0], 2.5)
        self.assertAlmostEqual(p["box"][3] - p["box"][1], 2.5)

    def test_the_spring_lands_are_on_the_back(self):
        sides = {q["ref"]: q["side"] for q in self.doc["parts"]}
        self.assertEqual((sides["TP201"], sides["TP202"], sides["J301"]), ("back", "back", "front"))

    def test_the_committed_facts_are_current(self):
        with open(facts.OUT, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), facts.dumps(self.doc))


class Panel(unittest.TestCase):
    def test_the_panel_plan_is_current_and_passes(self):
        # tools' panel plan on ../panel.toml with these facts (no KiKit: the build runs in the fab package)
        import consumes
        script = os.path.join(consumes.dir("tools"), "electronics", "pcb", "panel", "panel.py")
        r = subprocess.run([sys.executable, script, os.path.join(facts.PROJECT, "panel.toml"), "--check"],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
