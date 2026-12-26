"""Fixture tests of check.py (python3 -m unittest discover -s hardware/studies/bga-escape/tests)."""

import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import check  # noqa: E402

README = """1. **Every used signal ball escapes**: 4 used signal balls, 3 on L6 and 1 on L4 through stacked microvias.

| Rail | Plane | Design current | Balls | Through vias (PCB-P-09 needs) | Feed at the edge | IPC-2221 width |
|---|---|---|---|---|---|---|
| vdd_cpu | L2 + L1 | 3.0 A | 11 | 9 (6) | 15.28 mm | 6.91 mm |
| vdda_0v9 | L2 | 0.4 A | 10 | 7 (1) | 0.12 mm (track) | 0.43 mm |
| vcc0v6_ddr | L2 + L1 | 0.3 A | 5 | 5 (1) | track | 0.29 mm |
| other PMU and I/O rails | L2 | 0.1 A each | 1–2 | 1–2 (1) | 0.12–8.25 mm | 0.06 mm |
"""


def rail(layer, amps, balls, vias, need, feed, ipc):
    return {"layer": layer, "design_current_A": amps, "balls": balls, "through_vias": vias,
            "vias_needed_PCB_P_09": need, "feed_width_mm": feed, "ipc2221_inner_width_mm": ipc, "plane_pieces": 1}


RESULT = {"drc": {"errors": 0, "unconnected": 0}, "failed": [], "unrouted": [], "via_in_pad": [],
          "ground_islands_left": 0, "rails_split_by_decap_relocation": {}, "used_signal_balls": 4,
          "escaped": {"L6": 3, "L4": 1},
          "rails": {"vdd_cpu": rail("L2+L1", 3.0, 11, 9, 6, 15.28, 6.91),
                    "vdda_0v9": rail("L2", 0.4, 10, 7, 1, 0.12, 0.43),
                    "vcc0v6_ddr": rail("L2+L1", 0.3, 5, 5, 1, 0.0, 0.29)}}


class CheckTest(unittest.TestCase):
    def failures(self, res):
        counts, rows = check.claims(README)
        return check.closure(res) + check.compare(res, counts, rows)

    def test_matching_result_passes(self):
        counts, rows = check.claims(README)
        self.assertEqual(counts, {"used": 4, "L6": 3, "L4": 1})
        self.assertEqual(sorted(rows), ["vcc0v6_ddr", "vdd_cpu", "vdda_0v9"])  # not the "other" row
        self.assertEqual(self.failures(RESULT), [])

    def test_open_study_fails(self):
        res = copy.deepcopy(RESULT)
        res["drc"]["unconnected"] = 1
        res["rails"]["vdda_0v9"]["plane_pieces"] = 2
        res["rails_split_by_decap_relocation"] = {"vcc3v3_sys": 2}
        bad = self.failures(res)
        self.assertEqual(len(bad), 3, bad)

    def test_drifted_claims_fail(self):
        res = copy.deepcopy(RESULT)
        res["escaped"]["L4"] = 2
        res["rails"]["vdd_cpu"]["feed_width_mm"] = 15.0
        res["rails"]["vcc0v6_ddr"]["feed_width_mm"] = 0.5  # no longer a track
        bad = self.failures(res)
        self.assertEqual(len(bad), 3, bad)
        self.assertTrue(any("vdd_cpu feed" in b for b in bad))

    def test_missing_rail_fails(self):
        res = copy.deepcopy(RESULT)
        del res["rails"]["vdda_0v9"]
        self.assertTrue(any("not a rail" in b for b in self.failures(res)))

    def test_readme_parses(self):  # the real README keeps the form check.py reads
        with open(check.README, encoding="utf-8") as fh:
            counts, rows = check.claims(fh.read())
        self.assertEqual(counts["used"], counts["L6"] + counts["L4"])
        self.assertIn("vdd_cpu", rows)


if __name__ == "__main__":
    unittest.main()
