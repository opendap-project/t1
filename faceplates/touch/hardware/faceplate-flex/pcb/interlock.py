"""The microphone interlock's own wiring (U402, TPS22916C, with Q401 and R401), hand-drawn: MIC_VDD from the
interlock's VOUT (A1) to a via and on L2 to Q401's gate, the privacy LED's anode line, and the grounds of the
interlock and Q401 (spec §4.1). MIC_VDD from that L2 run to the microphone's decoupling (C403, C404) and its Vdd
land, east of the level shifter, is the router's. Device frame (mm, x right, y up). Python 3.9 or later, standard
library only.

MIC_VDD leaves A1 west to a via and runs on L2 south and south-west to a via under Q401's gate. The privacy LED's
anode line runs from D402 south between Q401 and the interlock into R401's pad 2 (rotation 90, north).
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

W = 0.2                 # MIC_VDD's class width
W_SIG = 0.1             # the LED's anode line
W_GND = 0.1
BUMP = 0.2              # the interlock's bumps from its centre (0.4 mm pitch)
VIA_VDD_DX = 0.85       # MIC_VDD's via west of the interlock's centre, on A1's row: on C403's via's x
VIA_GND = (1.3, 0.2)    # the interlock's ground via west of B1, on its row: west of MIC_VDD's run on L2, so the
                        # plane round it joins the plane south of Q401
Q_VIA = (0.65, 0.94)    # Q401's via east and south of its centre, under its gate pad
QS_VIA = (0.65, 0.96)   # Q401's ground via east and north of its centre, above its source pad
D_A = (0.3, 0.15)       # the anode line leaves D402's anode pad this far east and south of the pad's centre, runs
                        # south, and turns south-east past Q401's source pad (0.17 mm clear) ...
D_END = 0.12            # ... to reach R401's pad 2's x this far north of the pad's centre


def plan(parts):
    """{"l1": [(net, w, points)], "l2": [(net, w, points)], "vias": [(net, (x, y))]}."""
    ux, uy = parts["U402"][:2]
    qx, qy = parts["Q401"][:2]
    dx, dy = parts["D402"][:2]
    rx, ry = parts["R401"][:2]
    a1, b1 = (ux - BUMP, uy + BUMP), (ux - BUMP, uy - BUMP)
    va, vg = (ux - VIA_VDD_DX, a1[1]), (ux - VIA_GND[0], uy - VIA_GND[1])
    vq, pq = (qx + Q_VIA[0], qy - Q_VIA[1]), (qx + Q_VIA[0], qy - 0.5)
    vs, ps = (qx + QS_VIA[0], qy + QS_VIA[1]), (qx + QS_VIA[0], qy + 0.5)
    da = (dx + 0.8 + D_A[0], dy - D_A[1])                   # D402 at rotation 0: its anode pad 0.8 mm east
    r2 = (rx, ry + 0.51)                                    # R401 at rotation 90: pad 2 north
    yd = r2[1] + D_END + (r2[0] - da[0])
    l1 = [("MIC_VDD", W, [a1, va]), ("MIC_VDD", W, [vq, pq]),
          ("GND", W_GND, [b1, vg]), ("GND", W_GND, [ps, vs]),
          ("Net-(D402-A)", W_SIG, [da, (da[0], yd), (r2[0], yd - (r2[0] - da[0])), r2])]
    yb = vq[1] + (va[0] - vq[0])                            # 45 degrees south-west into Q401's gate via
    l2 = [("MIC_VDD", W, [va, (va[0], yb), vq])]

    def rnd(pts):
        return [(round(x, 6), round(y, 6)) for x, y in pts]
    return {"l1": [(n, w, rnd(p)) for n, w, p in l1], "l2": [(n, w, rnd(p)) for n, w, p in l2],
            "vias": [(n, rnd([q])[0]) for n, q in (("MIC_VDD", va), ("MIC_VDD", vq), ("GND", vg), ("GND", vs))]}
