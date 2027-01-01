"""The FH12-20S's decoupling and the level shifter's corner, hand-drawn (spec §4.1). The display's caps sit in one
column west of the FH12-20S (C302 and C303 on FP_VCI, C306 on FP_1V8), the only room off the display and out of the
connector's courtyard. FP_VCI leaves its lane through a via just below FP_3V3's westward run and comes west under it
over the bundle to the column.
FP_1V8 leaves pin 7's via on L2 under the pin row to a via east of the level shifter (U301, rotation 270), which feeds
U301's pad 6, its cap (C301, south of it) and C306. FP_3V3 reaches U301's pad 1 from the crossing and goes on under its
body to pad 5 (DIR); its run goes on west past U301 to its cap (C304), on to the microphone interlock (U402) with a branch
to the privacy LED's and PRIV_IND's resistors (R401, R402), and along the band over the foot to the arm. FP_3V3 from the
FH12-6S's contact 6 to its cap (C305), and the drop from the band to it, are drawn here too. Ground pads drop to the
plane beside them.
Device frame (mm, x right, y up). Python 3.9 or later, standard library only.
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

VIA_Y_OFF = 0.6         # the supplies' stub vias above the FH12-20S's origin: 0.1 mm over the stubs' ends, so FP_1V8,
                        # the column's lines and SCL fit under them above the pin 9 and pin 10 vias (footbus.LANE)
LEDA_UP = 0.1           # BL_LEDA's via 0.1 mm higher still: 0.2 mm over FP_1V8's run (FFX-24)
W_SUPPLY = 0.3          # FFX-19
W_3V3 = 0.5             # FFX-18
W_GND = 0.2
CAP_PAD = 0.48          # an 0402's pad centre from its origin
LANE_1V8 = 0.425        # FP_1V8's run under the pin row below the stub vias: 0.175 + 0.1 + 0.15
VIA_1V8_X = 1.25        # its via east of U301's centre: 0.25 mm clear of pad 6, 0.315 mm of the column's pads
VCI_CHANNEL = 0.55      # FP_VCI's westward run below FP_3V3's: 0.25 + 0.1 + 0.15 (0.15 mm above the west shell)
VCI_X = 0.65            # its run down the column's east side, east of the pads' centres: 0.19 mm clear of them
GND_VIA_DY = 0.7        # a ground via below a ground pad: 0.48 - 0.28 + 0.175 + 0.1, rounded up
GND_WEST = 0.7          # C302's ground via west of its pad: off the pad, 0.275 mm clear of FP_3V3 into U301's pad 1
LOW_VIA = (0.65, 0.28)  # C303 and C306's shared ground via: east and south of C306's ground pad, under the foot bus


def plan(parts, lanes, pin7, corner):
    """parts: {ref: (x, y, rot, side)}; lanes: {net: u} the 45-degree lanes' u = x + y (supplies.plan); pin7: (x, y)
    of pin 7's stub via; corner: the y of FP_3V3's westward run (supplies.plan_3v3). Returns {"l1": [(net, w, points)], "l2": [(net, w, points)], "vias": [(net, (x, y))]}."""
    l1, l2, vias = [], [], []
    ux, uy = parts["U301"][:2]
    col = {r: parts[r][:2] for r in ("C302", "C303", "C306")}
    # FP_1V8: pin 7's via, south-west and west under the pin row, to a via east of U301's pad 6; on L1 into pad 6,
    # down past it to C301 (rotation 180: FP_1V8 east) and on to C306 (rotation 90: FP_1V8 south)
    yl = pin7[1] - LANE_1V8
    v = (ux + VIA_1V8_X, yl)
    l2.append(("FP_1V8", W_SUPPLY, [pin7, (pin7[0], yl + 0.3), (pin7[0] - 0.3, yl), v]))
    vias.append(("FP_1V8", v))
    p6 = (ux + 0.65, uy - 1.1)
    l1.append(("FP_1V8", W_SUPPLY, [v, (v[0] - (v[1] - p6[1]), p6[1]), p6]))
    c1 = parts["C301"][:2]
    c6 = (col["C306"][0], col["C306"][1] - CAP_PAD)
    l1.append(("FP_1V8", W_SUPPLY, [v, (v[0], c6[1]), c6]))
    l1.append(("FP_1V8", W_SUPPLY, [(v[0], c1[1]), (c1[0] + CAP_PAD, c1[1])]))
    q = (c1[0] - CAP_PAD - 0.5, c1[1] - 0.5)
    l1.append(("GND", W_GND, [(c1[0] - CAP_PAD, c1[1]), q]))
    vias.append(("GND", q))
    # FP_3V3: pad 1 to pad 5 under the body, between the rows; its run on west to C304 (rotation 270: FP_3V3 north)
    p1, p5 = (ux + 0.65, uy + 1.1), (ux, uy - 1.1)
    l1.append(("FP_3V3", W_3V3, [p1, (p1[0], uy), (p5[0], uy), p5]))
    c4 = parts["C304"][:2]
    l1.append(("FP_3V3", W_3V3, [(p1[0] + 0.5, corner), (c4[0], corner), (c4[0], c4[1] + CAP_PAD)]))
    q = (c4[0], c4[1] - CAP_PAD - GND_VIA_DY)
    l1.append(("GND", W_GND, [(c4[0], c4[1] - CAP_PAD), q]))
    vias.append(("GND", q))
    # U301's ground (pad 2, north row) to a via north of it, under FP_3V3's run
    q = (ux, uy + 1.1 + GND_VIA_DY)
    l1.append(("GND", W_GND, [(ux, uy + 1.1), q]))
    vias.append(("GND", q))
    # FP_VCI: its lane via south-east of FP_3V3's diagonal, south-west over the bundle, west under FP_3V3's run, down
    # the column's east side to C302 (rotation 90: FP_VCI south) and C303 (rotation 270: FP_VCI north)
    y = corner - VCI_CHANNEL
    q = (lanes["FP_VCI"] - y, y)
    vias.append(("FP_VCI", q))
    x = col["C302"][0] + VCI_X
    a, b = (col["C302"][0], col["C302"][1] - CAP_PAD), (col["C303"][0], col["C303"][1] + CAP_PAD)
    l1.append(("FP_VCI", W_SUPPLY, [q, (x, y), (x, b[1]), b]))
    l1.append(("FP_VCI", W_SUPPLY, [(x, a[1]), a]))
    # grounds: C302's (north) west to a via; C303's (south) and C306's (north) together, to a via south-east of them
    g2 = (col["C302"][0], col["C302"][1] + CAP_PAD)
    q = (g2[0] - GND_WEST, g2[1])
    l1.append(("GND", W_GND, [g2, q]))
    vias.append(("GND", q))
    g3, g6 = (col["C303"][0], col["C303"][1] - CAP_PAD), (col["C306"][0], col["C306"][1] + CAP_PAD)
    q = (g6[0] + LOW_VIA[0], g6[1] - LOW_VIA[1])
    l1.append(("GND", W_GND, [g3, g6, (g6[0] + LOW_VIA[1], q[1]), q]))
    vias.append(("GND", q))

    def rnd(pts):
        return [(round(x, 6), round(y, 6)) for x, y in pts]
    return {"l1": [(n, w, rnd(p)) for n, w, p in l1], "l2": [(n, w, rnd(p)) for n, w, p in l2],
            "vias": [(n, rnd([q])[0]) for n, q in vias]}


NECK = 0.5              # FP_3V3 necks down to the stub width this far east of J302's pin 6: its 0.5 mm run then stays
                        # 0.15 mm off pin 5 (SMD pad to track)


def j302(parts, pin6):
    """FP_3V3 from J302's pin 6 (pin6: its pad centre) to its cap (C305, rotation 0: FP_3V3 west), hand-drawn: the
    router has no neck-down at the fine-pitch pad. Returns [(net, w, points)] on L1."""
    c5 = parts["C305"][:2]
    a = (c5[0] - CAP_PAD, c5[1])
    q = (pin6[0] + NECK, pin6[1])
    y = pin6[1]
    out = [("FP_3V3", W_SUPPLY, [pin6, q]),
           ("FP_3V3", W_3V3, [q, (a[0] - abs(a[1] - y), y), a])]
    return [(n, w, [(round(x, 6), round(yy, 6)) for x, yy in pts]) for n, w, pts in out]


TRUNK_DX = 1.8          # FP_3V3's trunk turns south this far west of C304: west of the interlock's input capacitor
                        # (C402), which sits between the trunk and C304 beside MIC_1V8's via
TRUNK_DY = 0.625        # its westward run below the microphone's PDM vias: 0.175 + 0.15 + 0.25 + 0.05
NECK_U402 = 0.45        # the 0.5 mm run stops this far below U402's B2 and necks to 0.2 mm: 0.2 mm clear of B1


BAND_EDGE = 0.55        # FP_3V3's run along the band: 0.3 mm from the outline + half its width


HEAD_CORNER = 1.03      # FP_3V3's 45-degree turn from the arm into the head: its edge keeps 0.3 mm from the fillet


def head_feed(parts, corner, band_y, arm):
    """FP_3V3 from its trunk's corner west along the band over the foot (band_y: the band's top edge) to the arm (arm:
    (x0, x1)), up the arm's centre line and east along the head into the light sensor's cap (C401, rotation 90: FP_3V3
    south), so the head's lines route round it. Returns [(net, w, points)] on L1."""
    x0, y = parts["C304"][0] - TRUNK_DX, band_y - BAND_EDGE
    ax = (arm[0] + arm[1]) / 2
    c1 = (parts["C401"][0], parts["C401"][1] - CAP_PAD)
    pts = [(x0, corner), (x0 - (corner - y), y), (ax + 0.3, y), (ax, y + 0.3), (ax, c1[1] - HEAD_CORNER),
           (ax + HEAD_CORNER, c1[1]), c1]
    return [("FP_3V3", W_3V3, [(round(a, 6), round(b, 6)) for a, b in pts])]


W_BRANCH = 0.2          # FP_3V3's branch to the privacy LED's resistor (about 2 mA), inside rule area FFX_BRANCH:
                        # above the 0.17 mm FP_3V3 needs at its 0.4 A fault ceiling (spec §5)
BRANCH_STEP = 0.1       # the branch leaves the trunk's corner this far south-west
BRANCH_CORNER = 0.17    # its corner into the channel between R401 and C404
R_PAD = (0.51, 0.32)    # a 0402 resistor's pad centre from its centre, and the pad's half width
C_PAD_W = 0.31          # a 0402 capacitor's pad half width


def trunk(parts, corner, land_y):
    """FP_3V3's trunk to the microphone interlock (U402, TPS22916C, ON at B2), hand-drawn: from its run at C304, west
    and south past the interlock's input capacitor (C402) and west under the microphone, into B2 from below; from its
    corner a 0.2 mm branch (FFX_BRANCH) down the channel between the privacy LED's resistor (R401, rotation 90, FP_3V3
    south) and C404 into R401's pad 1, and on south-west into PRIV_IND's resistor (R402, rotation 180: FP_3V3 east).
    corner: the run's y; land_y: the microphone's PDM lands' y. Returns
    [(net, w, points)] on L1."""
    c4, u2 = parts["C304"][:2], parts["U402"][:2]
    x0, y = c4[0] - TRUNK_DX, land_y - TRUNK_DY
    b2 = (u2[0] + 0.2, u2[1] - 0.2)
    rx, ry = parts["R401"][:2]
    r1 = (rx, ry - R_PAD[0])
    r2 = (parts["R402"][0] + R_PAD[0], parts["R402"][1])
    xb = (rx + R_PAD[1] + parts["C404"][0] - C_PAD_W) / 2               # the channel's centre line
    yb = y - BRANCH_STEP
    out = [("FP_3V3", W_3V3, [(c4[0], corner), (x0, corner), (x0, y), (b2[0], y), (b2[0], b2[1] - NECK_U402)]),
           ("FP_3V3", 0.2, [(b2[0], b2[1] - NECK_U402), b2]),
           ("FP_3V3", W_BRANCH, [(b2[0], y), (b2[0] - BRANCH_STEP, yb), (xb + BRANCH_CORNER, yb),
                                 (xb, yb - BRANCH_CORNER), (xb, r1[1]), r1]),
           ("FP_3V3", W_BRANCH, [r1, (r1[0] - (r1[1] - r2[1]), r2[1]), r2])]
    return [(n, w, [(round(x, 6), round(yy, 6)) for x, yy in pts]) for n, w, pts in out]


def branch_area(parts, land_y):
    """Rule area FFX_BRANCH (device frame [(x0, y0, x1, y1)]): round FP_3V3's branch to R401 and R402, the one place
    outside a connector area where FP_3V3 is narrower than FFX-18's 0.5 mm."""
    u2, (rx, ry), (qx, qy) = parts["U402"][:2], parts["R401"][:2], parts["R402"][:2]
    xb = (rx + R_PAD[1] + parts["C404"][0] - C_PAD_W) / 2
    y = land_y - TRUNK_DY
    return [(round(xb - 0.15, 6), round(y - 0.05, 6), round(u2[0] + 0.1, 6), round(ry - R_PAD[0] - 0.15, 6)),
            (round(qx + 0.25, 6), round(ry - R_PAD[0] + 0.15, 6), round(xb - 0.15, 6), round(qy - 0.2, 6))]


ISLAND_DX = 4.45        # FP_3V3's drop to J302's island east of J302's centre: 0.15 mm clear of its east shell tab


def island(parts, band_y, pin6_y):
    """FP_3V3 from its run along the band (head_feed) straight south, east of J302's shell, to J302's own run at pin
    6's y (j302), so J302, C305, R402 hang on the band. Returns [(net, w, points)] on L1."""
    x, y0 = parts["J302"][0] + ISLAND_DX, band_y - BAND_EDGE
    return [("FP_3V3", W_3V3, [(round(x, 6), round(y0, 6)), (round(x, 6), round(pin6_y, 6))])]
