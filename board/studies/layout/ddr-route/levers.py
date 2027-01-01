#!/usr/bin/env python3
"""The lever matrix of the LPDDR4X route: flow.py's lambda for each placement, rule and stack-up option, on the
board as extracted (extract.py). Results: results/levers.md.

    levers.py EXTRACT.json [--only NAME,...] [--list]

Six-layer cases (stackup v3: L6 outer, L4 stripline) and the eight-layer cases of stackup v4 (L8 outer, L6 and L4
striplines at 3 x W, PCB-S-24): the v4 board's outer layer is L8 and its microvia-reached stripline L6, the v3
board's L6 and L4, so the extract's layer 0 and 1 map onto them, and L4 joins as a third layer (flow.EXTRA)
reached from L6 by the buried L3-L6 via, with L6's obstacle map (conservative: a buried via blocks all four
core layers). Each case takes 10-30 min on one core; every case runs with q 0.15.
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later

import copy
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flow  # noqa: E402
import router as R  # noqa: E402

Q = 0.15
V3_L4 = (0.1025, 0.089)            # stackup v3 L4: SE50 and D100 widths (mm)
V4_L6, V4_L4 = 0.0795, 0.0905      # stackup v4 SE50 widths (mm); pairs are counted as two SE tracks
DEAD = re.compile(r"^unconnected-|/SPARE_")
BASE = dict(R.RULES)


def rules(l4_k=3.0, inner=None, extra=()):
    """Set the routing rules: v3's L4 at l4_k x W, or an inner stripline (width) at 3 x W, plus extra layers."""
    R.RULES.clear()
    R.RULES.update(BASE)
    if inner is None:
        se, pair = V3_L4
        R.RULES[(1, "O", "se")] = (se, l4_k * se)
        R.RULES[(1, "O", "pair")] = (pair, l4_k * se)
    else:
        R.RULES[(1, "O", "se")] = (inner, 3 * inner)
        R.RULES[(1, "O", "pair")] = (inner, 3 * inner)
    flow.EXTRA[:] = [(1, (w, 3 * w)) for w in extra]


def dead_removed(d):
    v = copy.deepcopy(d)
    v["obstacles"] = [o for o in v["obstacles"]
                      if not (o["what"] in ("track", "via") and DEAD.search(o["net"]))]
    return v


# name: (stack, extract transform, rules kwargs, rot, dx, plan)
CASES = {
    "v3 as placed": ("v3", None, {}, 0, 0.0, "layers"),
    "v3 U2101 turned 180, planar plan": ("v3", None, {}, 180, 0.0, "split"),
    "v3 dead escape copper removed": ("v3", dead_removed, {}, 0, 0.0, "layers"),
    "v3 L4 at 2 x W": ("v3", None, {"l4_k": 2.0}, 0, 0.0, "layers"),
    "v3 U2101 +4 mm (all right of the corridor)": ("v3", None, {}, 0, 4.0, "layers"),
    "v3 U2101 +6 mm (all right of the corridor)": ("v3", None, {}, 0, 6.0, "layers"),
    "v3 U2101 +2 mm, L4 at 2 x W": ("v3", None, {"l4_k": 2.0}, 0, 2.0, "layers"),
    "v3 U2101 +4.5 mm (frame bound), L4 at 2.7 x W": ("v3", "real4.5", {"l4_k": 2.7}, 0, 0.0, "layers"),
    "v3 U2101 +4.5 mm (frame bound), L4 at 3 x W": ("v3", "real4.5", {}, 0, 0.0, "layers"),
    "v4 as placed": ("v4", None, {"inner": V4_L6, "extra": (V4_L4,)}, 0, 0.0, "layers"),
}


def run_case(d, name):
    _stack, tf, kw, rot, dx, plan = CASES[name]
    v = d if tf is None else dead_removed(d) if tf is dead_removed else flow.real_move(d, 4.5)
    rules(**kw)
    try:
        r = flow.evaluate(v, rot, dx, Q, plan)
    finally:
        rules()
        flow.EXTRA[:] = []
    hot = r["bottleneck"]
    box = ""
    if hot:
        xs, ys = [h[1] for h in hot], [h[2] for h in hot]
        box = "x %.1f-%.1f y %.1f-%.1f" % (min(xs), max(xs), min(ys), max(ys))
    return r["lambda"], r["margin_pct"], box


def main(argv):
    if "--list" in argv:
        print("\n".join(CASES))
        return 0
    with open(argv[0]) as fh:
        d = json.load(fh)
    names = list(CASES)
    if "--only" in argv:
        names = [n for n in argv[argv.index("--only") + 1].split(",") if n]
    print("| Case | lambda | Margin | Bottleneck (KiCad mm) |")
    print("|---|---|---|---|")
    for n in names:
        lam, m, box = run_case(d, n)
        print("| %s | %.3f | %+.1f %% | %s |" % (n, lam, m, box), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
