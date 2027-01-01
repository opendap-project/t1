"""run.py's end verdict: unrouted or ejected nets fail the run, as conflicts do.

Run from this folder: python3 -m unittest discover tests
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import run  # noqa: E402

JOBS = [{"net": n} for n in ("A", "B", "C")]


class Verdict(unittest.TestCase):
    def test_an_ejected_net_is_unrouted_and_illegal(self):
        routes = {"A": {}, "C": {}}
        self.assertEqual(run.unrouted_nets(JOBS, routes), ["B"])
        self.assertEqual(run.illegal(JOBS, routes, {}), ["B"])

    def test_conflicts_and_unrouted_together(self):
        self.assertEqual(run.illegal(JOBS, {"A": {}, "C": {}}, {"C": 4}), ["B", "C"])

    def test_all_routed_without_conflict_is_legal(self):
        self.assertEqual(run.illegal(JOBS, {"A": {}, "B": {}, "C": {}}, {}), [])


if __name__ == "__main__":
    unittest.main()
