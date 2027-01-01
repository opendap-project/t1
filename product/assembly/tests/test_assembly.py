"""assembly.py: the device's parts and order from the exports; every part fitted once; outputs current."""

import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import assembly  # noqa: E402


class Device(unittest.TestCase):
    def setUp(self):
        self.data = assembly.load(assembly.DATA, assembly.SCHEMA)
        self.case = assembly.load(assembly.CASE, assembly.CASE_SCHEMA)
        self.parts, self.steps = assembly.device(self.data, self.case)

    def test_no_errors(self):
        self.assertEqual(assembly.errors(self.data, self.parts, self.steps), [])

    def test_the_anchor_screws_follow_the_faceplate_interface(self):
        iface = "interfaces/faceplate/interface.toml#mechanical.anchors"
        self.assertEqual(self.parts["anchor-screw"]["qty"], assembly.resolve("len:" + iface + ".at_mm"))
        step = next(s for s in self.steps if "anchor-screw" in s["parts"])
        lo, hi = assembly.resolve(iface + ".fastener.torque_n_m")
        self.assertEqual(step["torque"], "%g to %g N m" % (lo, hi))

    def test_the_screws_come_before_what_closes_the_back(self):
        at = {p: s["n"] for s in self.steps for p in s["parts"]}
        self.assertLess(at["main-board"], at["faceplate"])
        self.assertLess(at["faceplate"], at["anchor-screw"])
        self.assertLess(at["anchor-screw"], at["battery-pack"])
        self.assertLess(at["battery-pack"], at["back-cover"])
        self.assertLess(at["pocket-floor"], at["main-board"])

    def test_every_case_part_is_in_the_bom(self):
        for p in self.case["part"]:
            self.assertIn(p["id"], self.parts)

    def test_a_part_fitted_twice_is_reported(self):
        steps = copy.deepcopy(self.steps)
        steps[-1]["parts"].append("anchor-screw")
        self.assertTrue(any("fitted at 2" in e for e in assembly.errors(self.data, self.parts, steps)))

    def test_a_source_reference_is_refused(self):
        with self.assertRaises(assembly.RefError):
            assembly.resolve("case/speaker-box/box.toml#mount.screw")
        with self.assertRaises(assembly.RefError):
            assembly.resolve("interfaces/../case/speaker-box/box.toml#mount.screw")

    def test_outputs_current(self):
        for path, text in ((assembly.BOM, assembly.render_bom(self.parts, self.steps)),
                           (assembly.SEQUENCE, assembly.render_sequence(self.parts, self.steps))):
            with open(path, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), text, path)


if __name__ == "__main__":
    unittest.main()
