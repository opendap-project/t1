"""Plane geometry the router needs without KiCad (pure Python, tested in tests/test_shapes.py)."""

import math


def touch_width(r1, r2, d):
    """Width of the joint where two overlapping circles meet: the chord through their two crossing points
    (the smaller diameter when one holds the other)."""
    if d <= abs(r1 - r2):
        return 2 * min(r1, r2)
    a = (d * d + r1 * r1 - r2 * r2) / (2 * d)
    return 2 * math.sqrt(max(0.0, r1 * r1 - a * a))
