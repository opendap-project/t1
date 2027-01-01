"""The FH12-20S's supplies on L2 (spec §4.1): BL_LEDA, BL_LEDK, FP_VCI and FP_1V8 leave the tail's west end, while
the FH12-20S sits south-east and every other line of the tail goes west. They drop to L2 just past the tail's fan-out
and run south-east as one bundle under the west-going lines, to vias at the FH12-20S's stubs. The backlight pair
swaps on the way: BL_LEDK takes the bundle's south-west lane, so the bundle arrives in the connector's order (pins
2, 4, 6, 7). Device frame (mm, x right, y up). Python 3.9 or later, standard library only.
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

import math

VIA_PAD = 0.35          # route profile via "flex"
W = 0.3                 # FFX-19, FFX-21, FFX-22: the four are 0.3 mm lines
NETS = ("BL_LEDK", "BL_LEDA", "FP_VCI", "FP_1V8")   # south-west to north-east in the bundle; the connector's order
PINS = {"BL_LEDK": 2, "BL_LEDA": 4, "FP_VCI": 6, "FP_1V8": 7}
# the gap each lane keeps to the next: 0.2 mm beside BL_LEDA (FFX-24), else the router's 0.15 mm
GAP = {("BL_LEDK", "BL_LEDA"): 0.2, ("BL_LEDA", "FP_VCI"): 0.2, ("FP_VCI", "FP_1V8"): 0.15}


RUN_CORNER = 0.3        # the east run's 45-degree leg into each stub's vertical


def plan(fan, stub_x, stub_y, run_top=None):
    """fan: {net: (x, y)} the fan-out's ends on L1 (escape.tail); stub_x: {net: x} the FH12-20S stubs' x, ending at
    stub_y ({net: y}, or one y for all). Returns {"l1": [(net, points)], "l2": [(net, points)],
    "vias": [(net, (x, y))]}. run_top: when the FH12-20S sits east of the tail (spec §4.1), the bundle turns east
    from its 45-degree run, FP_1V8's lane at run_top and each lane one pitch further south, and drops into each stub
    at 45 degrees."""
    k_x, k_y = fan["BL_LEDK"]
    a_x, a_y = fan["BL_LEDA"]
    # the drops, staggered so each via keeps its gap to its neighbours' lines (BL_LEDA 0.2 mm, FFX-24)
    drop = {
        "BL_LEDA": (round(a_x - 0.125, 6), round(a_y - 0.175, 6)),
        "FP_VCI": (fan["FP_VCI"][0], round(fan["FP_VCI"][1] - 0.975, 6)),
        "FP_1V8": (fan["FP_1V8"][0], round(fan["FP_1V8"][1] - 1.175, 6)),    # below FP_3V3's L2 crossing
    }
    # BL_LEDK runs on L1 south and south-west past BL_LEDA's drop, and drops south-west of it
    k_turn = round(k_y - 0.575, 6)
    k_via = (round(a_x - 0.6, 6), round(k_turn - 1.1, 6))
    k_diag = (round(k_x - (k_turn - k_via[1] - 0.075), 6), round(k_via[1] + 0.075, 6))
    drop["BL_LEDK"] = k_via
    l1 = [("BL_LEDK", [(k_x, k_y), (k_x, k_turn), k_diag, k_via]),
          ("BL_LEDA", [(a_x, a_y), drop["BL_LEDA"]]),
          ("FP_VCI", [fan["FP_VCI"], drop["FP_VCI"]]),
          ("FP_1V8", [fan["FP_1V8"], drop["FP_1V8"]])]
    # the bundle: each lane a 45-degree run on its own u = x + y, between a vertical drop and a vertical end
    if not isinstance(stub_y, dict):
        stub_y = {n: stub_y for n in NETS}
    lanes, u = {}, None
    run_y = {}
    if run_top is not None:
        y = run_top
        for i in range(len(NETS) - 1, -1, -1):
            run_y[NETS[i]] = round(y, 6)
            if i:
                y -= W + GAP[(NETS[i - 1], NETS[i])]
    for i, net in enumerate(NETS):
        sx, sy = drop[net]
        ex = stub_x[net]
        hi, lo = sx + sy, ex + stub_y[net]       # the 45-degree run must start below the drop, end above the stub
        if run_top is not None:
            lo = -1e9                            # the run east takes it the rest of the way
        if u is None:
            u = max(lo, hi - 0.1)
        else:
            prev, gap = NETS[i - 1], GAP[(NETS[i - 1], net)]
            u = max(lo, u + (W + gap) * math.sqrt(2) + 0.01)                 # clear of the previous lane
            if run_top is None:                                              # and of its via
                u = max(u, stub_x[prev] + stub_y[prev] + (W / 2 + gap + VIA_PAD / 2) * math.sqrt(2) + 0.01)
            elif sx - drop[prev][0] < W / 2 + gap + VIA_PAD / 2:              # and of its drop's via beside it
                u = max(u, drop[prev][0] + drop[prev][1] + (W / 2 + gap + VIA_PAD / 2) * math.sqrt(2) + 0.01)
        if not lo - 1e-9 <= u <= hi + 1e-9:
            raise ValueError("%s: no 45-degree lane between its drop and its stub (u %.3f, %.3f..%.3f)"
                             % (net, u, lo, hi))
        u = round(u, 4)
        if run_top is None:
            lanes[net] = [(sx, sy), (sx, round(u - sx, 6)), (ex, round(u - ex, 6)), (ex, stub_y[net])]
        else:
            ry, c = run_y[net], RUN_CORNER
            if u - ry > ex - c + 1e-9 or u - sx < ry:
                raise ValueError("%s: its 45-degree run does not reach y %.3f west of its stub" % (net, ry))
            lanes[net] = [(sx, sy), (sx, round(u - sx, 6)), (round(u - ry, 6), ry), (round(ex - c, 6), ry),
                          (ex, round(ry - c, 6)), (ex, stub_y[net])]
    l2 = [(net, dedupe(lanes[net])) for net in NETS]
    vias = [(net, drop[net]) for net in NETS] + [(net, (stub_x[net], stub_y[net])) for net in NETS]
    return {"l1": l1, "l2": l2, "vias": vias}


W_3V3 = 0.5             # FFX-18
HOP_Y = 0.475           # FP_3V3's L2 run below its fan-out's end: clear of the tail's ground vias (y -34.6)


STEP_3V3 = 0.3          # FP_3V3's step west off its via before it turns south: 0.375 mm clear of the LCD reset's via


def plan_3v3(fan_end, east_x, pad, corner):
    """FP_3V3 from the tail to the level shifter (U301, its pad 5). It leaves the tail west of the low-speed lines,
    which go west, and must end south-east of them: it crosses under them on L2 just past the fan-out, to a via east
    of the last of them (east_x), then runs south on L1, a short 45-degree step clear of the LCD reset's via first,
    across the supplies' bundle (on L2) and west, north of the FH12-20S's caps, to the pad: straight down rather than
    diagonally, so the lines from the tail to the head's vias and to the microphone cross the bundle west of it with
    room to spare. fan_end: (x, y) of its fan-out on L1; pad: (x, y) of U301's pad 1; corner: the y of the westward
    run. Returns {"l1", "l2", "vias"} as plan()."""
    x0, y0 = fan_end
    v0 = (x0, round(y0 - 0.175, 6))
    y = round(y0 - HOP_Y, 6)
    v1 = (east_x, y)
    l2 = [v0, (round(x0 + (v0[1] - y), 6), y), v1]
    px, py = pad
    xs = round(east_x - STEP_3V3, 6)
    l1 = [v1, (xs, round(y - STEP_3V3, 6)), (xs, corner), (round(px + 0.5, 6), corner), (px, round(corner - 0.5, 6)),
          (px, py)]
    return {"l1": [("FP_3V3", l1)], "l2": [("FP_3V3", l2)], "vias": [("FP_3V3", v0), ("FP_3V3", v1)]}


def dedupe(pts):
    out = [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - out[-1][0]) > 1e-6 or abs(p[1] - out[-1][1]) > 1e-6:
            out.append(p)
    return out
