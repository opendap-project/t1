#!/usr/bin/env python3
"""Necked length of each LPDDR4X net: the track length drawn at the escape floor (BGA_ESCAPE), per region.

    neck.py EXTRACT.json ROUTE.json [--json OUT.json]

ROUTE.json is run.py's output (or its .it.json snapshot). A track narrower than PCB-I-05's widths is necked; its
length is split by region: the RK3566's area, the strip under its frame's top land, and the LPDDR4X's area with
the corridor (run.escape_rects). Prints one row per net and the worst of each channel; the impedance at the
escape floor comes from odw stackup.
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run  # noqa: E402

NECK_W = 0.09      # below every PCB-I-05 width (0.089 is the L4 pair; the escape floor draws 0.08)
REGIONS = ("soc", "dram", "strip")


def region_of(x, y, esc):
    for name, r in zip(REGIONS, esc):
        if r[0] <= x <= r[2] and r[1] <= y <= r[3]:
            return name
    return None


def necked(tracks, esc, step=0.01):
    """net -> {region: mm} for the tracks narrower than NECK_W."""
    out = {}
    for t in tracks:
        if t["width_mm"] >= NECK_W:
            continue
        acc = out.setdefault(t["net"], {r: 0.0 for r in REGIONS})
        for (xa, ya), (xb, yb) in zip(t["points"], t["points"][1:]):
            L = math.hypot(xb - xa, yb - ya)
            n = max(1, int(L / step))
            for k in range(n):
                rg = region_of(xa + (k + 0.5) / n * (xb - xa), ya + (k + 0.5) / n * (yb - ya), esc)
                if rg:
                    acc[rg] += L / n
    return out


def main(argv):
    d = json.load(open(argv[0]))
    r = json.load(open(argv[1]))
    rows = necked(r["tracks"], run.escape_rects(d))
    for n in sorted(rows):
        v = rows[n]
        print("%-28s total %5.2f  soc %5.2f  strip %5.2f  dram %5.2f mm" % (n.split("/")[-1], sum(v.values()),
                                                                          v["soc"], v["strip"], v["dram"]))
    for ch in "AB":
        tot = [sum(v.values()) for n, v in rows.items() if run.channel_of(n) == ch]
        if tot:
            print("channel %s: %d nets, necked %.2f to %.2f mm" % (ch, len(tot), min(tot), max(tot)))
    if "--json" in argv:
        json.dump(rows, open(argv[argv.index("--json") + 1], "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
