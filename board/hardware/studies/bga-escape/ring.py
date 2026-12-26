#!/usr/bin/env python3
"""Escape class of every RK3566 ball the T1 uses outside the LPDDR4X interface (pinout v1 §6).

Run with any Python 3.11 or later, from any directory:

    python3 hardware/studies/bga-escape/ring.py            # counts, then one line per ring ball
    python3 hardware/studies/bga-escape/ring.py --check    # exit 1 unless pinout v1 §6 states these counts

Inputs (read only): the RK3566 footprint from libs kicad/ (the release board/component.toml pins, through
hardware/libsdir.py), for the pad positions; hardware/pinout/pinout-v1.csv through the generator's
pinout.load(), for the balls the schematic connects. A ball counts when it carries a net (not NC, not
RSVD_*, not a spare left without a pad), is not a supply or ground ball and is not in the DDR PHY domain.

Classes, from the pad positions alone: `core` (the 0.65 mm field, ball names starting with 1); `outer`
(on the ring's outermost line, escapes on the SoC side); `inner-gap` (inner ring line with no outer pad
in front of it toward the nearest edge, so it escapes between two outer pads); `inner-behind` (an outer
pad in front of it: a laser microvia in the ring-to-core channel).
"""

from __future__ import annotations

import csv
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
FP = os.path.join("footprints", "rockchip.pretty",
                  "Rockchip_FCCSP-565L_15.5x14.4mm_P0.4mm_P0.65mm_Ball0.25mm_Pad0.25mm_NSMD.kicad_mod")
PINOUT_DOC = os.path.join(BOARD, "docs", "specs", "pinout-v1.md")
CLASSES = ("core", "outer", "inner-gap", "inner-behind")
PAD = re.compile(r'\(pad "([^"]+)" smd circle \(at (-?[\d.]+) (-?[\d.]+)')


def pads(text):
    """Ball name -> (x, y) from a footprint's text."""
    return {m.group(1): (float(m.group(2)), float(m.group(3))) for m in PAD.finditer(text)}


def classify(positions, tol=0.05):
    """Ball name -> escape class, from pad positions (ring balls are the names not starting with 1)."""
    ring = {k: v for k, v in positions.items() if not k.startswith("1")}
    x0, x1 = min(x for x, _ in ring.values()), max(x for x, _ in ring.values())
    y0, y1 = min(y for _, y in ring.values()), max(y for _, y in ring.values())
    taken = {(round(x / tol), round(y / tol)) for x, y in ring.values()}
    out = {}
    for name, (x, y) in positions.items():
        if name.startswith("1"):
            out[name] = "core"
        elif min(abs(x - x0), abs(x - x1), abs(y - y0), abs(y - y1)) < 1e-3:
            out[name] = "outer"
        else:
            edge = min(((x - x0), (x0, y)), ((x1 - x), (x1, y)), ((y - y0), (x, y0)), ((y1 - y), (x, y1)))[1]
            out[name] = "inner-behind" if (round(edge[0] / tol), round(edge[1] / tol)) in taken else "inner-gap"
    return out


def used_signal_balls(balls, rows):
    """The balls that count (see the module text), from pinout.load() and the CSV rows by ball."""
    return sorted(b for b, d in balls.items() if d["net"] and rows[b]["function"] not in ("ground", "power")
                  and rows[b]["domain"] != "DDR PHY")


def stated_counts(text):
    """The counts pinout v1 §6 states, as {class: n} plus 'total'."""
    sec = text[text.index("## 6. The 0.4 mm ring"):text.index("## 7.")]
    m = re.search(r"Of the (\d+) signal balls .*?, (\d+) are core balls .*?, (\d+) sit on the outer ring .*?, "
                  r"(\d+) are inner-ring balls behind a gap .*?, and (\d+) are inner-ring balls behind an outer ball",
                  sec, re.S)
    total, core, outer, gap, behind = map(int, m.groups())
    return {"total": total, "core": core, "outer": outer, "inner-gap": gap, "inner-behind": behind}


def main(argv):
    sys.path[:0] = [os.path.join(BOARD, "hardware"), os.path.join(BOARD, "hardware", "t1-main-board", "generator")]
    import libsdir
    import pinout
    with open(os.path.join(libsdir.kicad_dir(), FP), encoding="utf-8") as fh:
        classes = classify(pads(fh.read()))
    with open(pinout.CSV, newline="", encoding="utf-8") as fh:
        rows = {r["ball"]: r for r in csv.DictReader(fh)}
    balls = pinout.load()
    used = used_signal_balls(balls, rows)
    counts = Counter(classes[b] for b in used)
    counts["total"] = len(used)
    if "--check" in argv:
        with open(PINOUT_DOC, encoding="utf-8") as fh:
            stated = stated_counts(fh.read())
        wrong = {k: (stated[k], counts[k]) for k in stated if stated[k] != counts[k]}
        print("pinout v1 §6 agrees" if not wrong else f"pinout v1 §6 states / counted: {wrong}")
        return 1 if wrong else 0
    print(" ".join(f"{k} {counts[k]}" for k in ("total",) + CLASSES))
    for b in used:
        if classes[b] != "core":
            print(f"{b}\t{classes[b]}\t{balls[b]['net']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
