"""escape_study/shapes.py: the joint of two touching lands (PCB-W-01 necks)."""

import importlib.util
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("shapes", os.path.join(HERE, "..", "escape_study", "shapes.py"))
shapes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shapes)


class TouchWidth(unittest.TestCase):
    def test_a_through_via_barely_touching_a_ball_leaves_a_neck(self):
        # a 0.46 mm via 0.354 mm from a 0.25 mm ball: the board's 0.057 mm neck
        self.assertLess(shapes.touch_width(0.23, 0.125, 0.354), 0.0762)

    def test_a_dog_bone_overlap_is_solid(self):
        self.assertGreater(shapes.touch_width(0.23, 0.125, 0.25), 0.0762)

    def test_one_inside_the_other(self):
        self.assertAlmostEqual(shapes.touch_width(0.23, 0.125, 0.05), 0.25)

    def test_tangent_circles_touch_at_a_point(self):
        self.assertAlmostEqual(shapes.touch_width(0.2, 0.1, 0.3), 0.0)


if __name__ == "__main__":
    unittest.main()
