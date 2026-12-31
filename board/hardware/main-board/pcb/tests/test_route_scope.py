"""route_scope.py: the placement a stored route depends on, part by part."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import route_scope as rs  # noqa: E402


def part(ref, x, y, net="N1", size=0.5, layer=31, rot=0.0):
    h = size / 2
    return {"ref": ref, "at": [x, y], "rot": rot, "layer": layer, "box": [x - h, y - h, x + h, y + h],
            "pads": [{"number": "1", "net": net, "box": [x - h, y - h, x + h, y + h]}]}


ROUTE = {"tracks": [{"net": "N1", "layer": "B.Cu", "width_mm": 0.1, "points": [[0.0, 0.0], [5.0, 0.0]]}],
         "vias": [{"net": "N1", "via": "through", "at": [5.0, 0.0]}],
         "zones": [{"net": "P", "layer": "In1.Cu", "name": "S1_P",
                    "polygon_mm": [[[10.0, 10.0], [12.0, 10.0], [12.0, 12.0], [10.0, 12.0]]]}]}


class Scope(unittest.TestCase):
    def test_parts_near_the_route_are_in_scope(self):
        parts = [part("A", 2.0, 0.3), part("B", 5.0, 0.9), part("C", 11.0, 11.0), part("FAR", 30.0, 30.0)]
        self.assertEqual(rs.scope(parts, ROUTE)["parts"].keys(), {"A", "B", "C"})

    def test_a_far_part_on_a_routed_net_is_out_of_scope(self):
        # proximity decides: a pad joins a route only where the route reaches it
        parts = [part("FAR", 30.0, 30.0, net="N1")]
        self.assertEqual(rs.scope(parts, ROUTE)["parts"], {})

    def test_margin_is_the_reach(self):
        self.assertEqual(rs.scope([part("E", 2.0, 0.85)], ROUTE)["parts"].keys(), {"E"})   # edge 0.55 mm away
        self.assertEqual(rs.scope([part("E", 2.0, 1.40)], ROUTE)["parts"], {})              # edge 1.10 mm away


class Check(unittest.TestCase):
    def setUp(self):
        self.parts = [part("A", 2.0, 0.3), part("FAR", 30.0, 30.0)]
        self.stored = rs.scope(self.parts, ROUTE)

    def test_unchanged_holds(self):
        self.assertEqual(rs.check(self.stored, self.parts, ROUTE), [])

    def test_a_change_away_from_the_route_holds(self):
        moved = [self.parts[0], part("FAR", 31.0, 30.0), part("NEW", 40.0, 40.0)]
        self.assertEqual(rs.check(self.stored, moved, ROUTE), [])

    def test_a_moved_part_under_the_route_fails(self):
        self.assertEqual(rs.check(self.stored, [part("A", 2.1, 0.3)] + self.parts[1:], ROUTE), ["A changed"])

    def test_a_land_change_under_the_route_fails(self):
        a = part("A", 2.0, 0.3)
        a["pads"][0]["box"] = [1.8, 0.1, 2.2, 0.5]
        self.assertEqual(rs.check(self.stored, [a] + self.parts[1:], ROUTE), ["A changed"])

    def test_a_net_change_under_the_route_fails(self):
        self.assertEqual(rs.check(self.stored, [part("A", 2.0, 0.3, net="N2")] + self.parts[1:], ROUTE),
                         ["A changed"])

    def test_a_new_part_under_the_route_fails(self):
        self.assertEqual(rs.check(self.stored, self.parts + [part("NEW", 4.0, 0.2)], ROUTE), ["NEW added"])

    def test_a_removed_part_under_the_route_fails(self):
        self.assertEqual(rs.check(self.stored, self.parts[1:], ROUTE), ["A removed"])


if __name__ == "__main__":
    unittest.main()
