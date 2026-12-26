"""Fixture tests of check.py (python3 -m unittest discover -s hardware/studies/floorplan/tests)."""

import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import check  # noqa: E402


def zone(need, back, band, band_use, back_use, front, front_use):
    return {"board_need_mm2": need, "back_area_mm2": back, "back_band_mm2": band, "band_use_pct": band_use,
            "back_use_pct": back_use, "front_area_mm2": front, "front_use_pct": front_use}


RESULT = {"total_need_mm2": 7726.4, "board_both_sides_mm2": 9965.0, "total_use_pct": 77.6, "zones": {
    "CORE": zone(3630.3, 2447.4, 329.3, 206.4, 100.0, 2447.4, 48.3),
    "AUDIO": zone(1359.2, 769.7, 395.0, 115.6, 100.0, 736.7, 80.0),
    "POWER": zone(1596.7, 792.2, 319.8, 139.0, 108.2, 662.3, 111.7),
    "IO": zone(549.5, 436.9, 279.8, 68.1, 100.0, 542.2, 20.8),
    "RADIO": zone(387.2, 436.3, 216.3, 0.0, 88.8, 436.3, 0.0),
    "FACEPLATE": zone(203.3, 0.0, 0.0, 0.0, 0.0, 190.0, 107.0)}}

SPEC = """### 2.1 Area budget per zone and side

| Zone | Need (mm²) | Back area | Band area | Band use | Back use | Front area | Front use |
|---|---|---|---|---|---|---|---|
| CORE | 3,630 | 2,447 | 329 | **206 %** | 100 % | 2,447 | 48 % |
| AUDIO | 1,359 | 770 | 395 | **116 %** | 100 % | 737 | 80 % |
| POWER | 1,597 | 792 | 320 | **139 %** | **108 %** | 662 | **112 %** |
| IO | 550 | 437 | 280 | 68 % | 100 % | 542 | 21 % |
| RADIO | 387 | 436 | 216 | 0 % | 89 % | 436 | 0 % |
| FACEPLATE | 203 | — | — | — | — | 190 | **107 %** |
| **Board** | **7,726** | | | | | | **78 % of 9,965 mm² (both sides)** |

## 3. Next
"""


class CheckTest(unittest.TestCase):
    def test_matching_run_passes(self):
        self.assertEqual(check.compare(RESULT, SPEC), [])

    def test_drift_fails(self):
        res = copy.deepcopy(RESULT)
        res["zones"]["AUDIO"]["board_need_mm2"] = 1349.0
        res["zones"]["POWER"]["front_use_pct"] = 99.0   # also loses its bold: over 100 % no more
        res["total_use_pct"] = 77.3
        bad = check.compare(res, SPEC)
        self.assertEqual(len(bad), 3, bad)

    def test_table_round_trip(self):  # --table writes the rows compare() reads back
        zones, board = check.rows(RESULT)
        self.assertEqual(check.table(SPEC), (zones, board))

    def test_missing_zone_row_is_an_error(self):
        with self.assertRaises(ValueError):
            check.compare(RESULT, SPEC.replace("| RADIO |", "| RF |"))

    def test_spec_parses(self):  # the real spec keeps the form check.py reads
        with open(check.SPEC, encoding="utf-8") as fh:
            zones, board = check.table(fh.read())
        self.assertEqual(set(zones), set(check.ZONES))


if __name__ == "__main__":
    unittest.main()
