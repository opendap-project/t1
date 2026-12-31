"""The KiCad project's Board Setup minimums, set to the fab rules' floor.

KiCad checks the Board Setup minimums on every item, whatever the custom rules say. Each minimum is the lowest value
the fab rules (the first source of the composed ../main-board/t1-main-board.kicad_dru, pcbway-hdi) give that
constraint in any of their rules, so KiCad's global check equals the fab floor: never below it, and never above a
value a craft or product rule allows. A minimum the fab rules do not set stays 0 (no global check): a craft or
product rule that sets a constraint only for some items (silk to pads, say) is no floor for every item.

The schematic generator writes them into ../main-board/t1-main-board.kicad_pro (generator/board.py,
board_setup_rules), which owns that file.

Usage: python3 board_setup.py --check    compare the project's minimums with the fab floor
"""

from __future__ import annotations

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.normpath(os.path.join(HERE, "..", "main-board", "t1-main-board"))
UNIT = {"mm": 1.0, "mil": 0.0254}
MICRO = "Via_Type == 'Micro'"
# Board Setup minimum -> (constraint, which vias: "micro", "other" or None for every item)
SETUP = {
    "min_clearance": ("clearance", None),
    "min_connection": ("connection_width", None),
    "min_copper_edge_clearance": ("edge_clearance", None),
    "min_hole_clearance": ("hole_clearance", None),
    "min_hole_to_hole": ("hole_to_hole", None),
    "min_microvia_diameter": ("via_diameter", "micro"),
    "min_microvia_drill": ("hole_size", "micro"),
    "min_silk_clearance": ("silk_clearance", None),
    "min_text_height": ("text_height", None),
    "min_text_thickness": ("text_thickness", None),
    "min_through_hole_diameter": ("hole_size", "other"),
    "min_track_width": ("track_width", None),
    "min_via_annular_width": ("annular_width", None),
    "min_via_diameter": ("via_diameter", "other"),
}


def floors(dru_text):
    """{(constraint, vias): lowest min} over every rule of a .kicad_dru text."""
    out = {}
    for body in re.findall(r'\(rule "[^"]+"(.*?)\n\)', dru_text, re.S):
        cond = re.search(r'\(condition "(.*?)"\)\s*\n', body, re.S)
        micro = bool(cond and MICRO in cond.group(1))
        for name, value, unit in re.findall(r"\(constraint (\w+) \(min ([\d.]+)(mm|mil)\)", body):
            v = round(float(value) * UNIT[unit], 4)
            for key in ((name, None), (name, "micro" if micro else "other")):
                out[key] = min(out.get(key, v), v)
    return out


def fab_rules(dru_text):
    """The first source of a composed .kicad_dru: its fab rules (`odw dru` writes a "# Source:" line before each)."""
    parts = re.split(r"^# Source: .*$", dru_text, flags=re.M)
    return parts[1] if len(parts) > 1 else dru_text


def minimums(dru_text):
    f = floors(fab_rules(dru_text))
    return {k: f.get(c, 0.0) for k, c in SETUP.items()}


def main(argv):
    with open(PROJECT + ".kicad_dru", encoding="utf-8") as fh:
        want = minimums(fh.read())
    with open(PROJECT + ".kicad_pro", encoding="utf-8") as fh:
        pro = json.load(fh)
    rules = pro["board"]["design_settings"].setdefault("rules", {})
    stale = {k: (rules.get(k), v) for k, v in want.items() if rules.get(k) != v}
    for k, (have, v) in sorted(stale.items()):
        print(f"board_setup: {k} is {have}, the fab rules' floor is {v}", file=sys.stderr)
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
