"""The strip nut: its size and thickness follow the strips' data, its drawing checks the thread's position against
the flex's lock hole, and its outputs are current."""
import copy
import importlib.util
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.dirname(HERE)


def load(name):
    spec = importlib.util.spec_from_file_location("strip_nut_" + name, os.path.join(CAD, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Nut(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.drawing, cls.build = load("plan"), load("drawing"), load("build")

    def test_size_and_thickness_come_from_the_strips(self):
        n, size, thick = self.plan.inputs()
        self.assertEqual((size, thick), (2.6, 1.0))
        p = self.plan.plan(n, size, thick)
        self.assertEqual(p["features"][0]["box"], [-1.3, -1.3, 1.3, 1.3])
        self.assertLess(2 * p["features"][1]["r"], 1.6)     # the tap drill under the screw's diameter

    def test_the_thread_position_follows_the_flex_hole(self):
        r = self.drawing.evaluate()
        self.assertEqual(r["problems"], [])
        spec = copy.deepcopy(r["spec"])
        row = next(c for c in spec["critical"] if c["name"] == "Thread")
        row["tol"][0]["plus"] = row["tol"][0]["minus"] = row["tol"][0]["plus"] / 2   # no longer the hole's half
        self.assertTrue(any("thread position" in x for x in self.drawing.evaluate(spec)["problems"]))

    def test_outputs_current(self):
        self.assertEqual(self.drawing.main(["--check"]), 0)
        self.assertEqual(self.build.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
