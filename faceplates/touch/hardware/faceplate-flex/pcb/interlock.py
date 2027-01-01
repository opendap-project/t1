"""The microphone interlock's own wiring (U402, TPS22916C, with Q401, R401, C403 and C404), hand-drawn: MIC_VDD from
the interlock's VOUT (A1) to the microphone's VDD land and its three loads, the privacy LED's anode line, and the
grounds of the interlock, Q401, C403 and C404 (spec §4.1). The foot's L2 west of the microphone is closed in by the
head bus, the foot bus and the microphone's window, so a 0.2 mm L1 jumper under the microphone ties its plane to the
plane east of the window. The cluster sits between the neck bus's runs, FP_3V3's
trunk and the foot bus, too tight for the router's one clearance. Device frame (mm, x right, y up). Python 3.9 or
later, standard library only.

MIC_VDD leaves A1 west to a via and runs on L2: south past R401, then east to a via beside C404 (rotation 270, MIC_VDD
north), which takes it up into C404, and on into the microphone's VDD land; from the corner a branch runs south-west to
a via under Q401's gate and one runs south to a via over C403's MIC_VDD pad. The privacy LED's anode line runs from
D402 south between Q401 and the interlock into R401's pad 2 (rotation 90, north).
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

import mic

W = 0.2                 # MIC_VDD's class width
W_SIG = 0.1             # the LED's anode line
W_GND = 0.1
BUMP = 0.2              # the interlock's bumps from its centre (0.4 mm pitch)
PAD = 0.48              # a 0402's pad from its centre
VIA_VDD_DX = 0.85       # MIC_VDD's via west of the interlock's centre, on A1's row: on C403's via's x
VIA_GND = (1.3, 0.2)    # the interlock's ground via west of B1, on its row: west of MIC_VDD's run on L2, so the
                        # plane round it joins the plane south of Q401
VIA_C4_DX = 0.6         # C404's via east of its MIC_VDD pad: 0.115 mm off the pad
Q_VIA = (0.65, 0.94)    # Q401's via east and south of its centre, under its gate pad
QS_VIA = (0.65, 0.96)   # Q401's ground via east and north of its centre, above its source pad
C3_VIA = (0.48, 0.6)    # C403's via west and north of its centre, over its MIC_VDD pad
C34_GND_DX = 0.5        # C403's and C404's ground via east of C404's ground pad, between the two pads
D_A = (0.3, 0.15)       # the anode line leaves D402's anode pad this far east and south of the pad's centre, runs
                        # south, and turns south-east past Q401's source pad (0.17 mm clear) ...
D_END = 0.12            # ... to reach R401's pad 2's x this far north of the pad's centre
MIC_GND = (2.4, 0.825)  # the plane jumper's east via east and south of the microphone's centre: in the plane east of
                        # its window, 0.58 mm clear of SDA's diagonal on L2


def plan(parts):
    """{"l1": [(net, w, points)], "l2": [(net, w, points)], "vias": [(net, (x, y))]}."""
    ux, uy = parts["U402"][:2]
    mx, my = parts["MK401"][:2]
    qx, qy = parts["Q401"][:2]
    c3x, c3y = parts["C403"][:2]
    c4x, c4y = parts["C404"][:2]
    dx, dy = parts["D402"][:2]
    rx, ry = parts["R401"][:2]
    a1, b1 = (ux - BUMP, uy + BUMP), (ux - BUMP, uy - BUMP)
    va, vg = (ux - VIA_VDD_DX, a1[1]), (ux - VIA_GND[0], uy - VIA_GND[1])
    land = (mx + mic.LANDS[2][0], my + mic.LANDS[2][1])
    p4 = (c4x, c4y + PAD)                                   # C404's MIC_VDD pad
    vc = (p4[0] + VIA_C4_DX, p4[1])
    yb = vc[1]                                              # the L2 run east to C404's via
    vq, pq = (qx + Q_VIA[0], qy - Q_VIA[1]), (qx + Q_VIA[0], qy - 0.5)
    vs, ps = (qx + QS_VIA[0], qy + QS_VIA[1]), (qx + QS_VIA[0], qy + 0.5)
    vk, pk = (c3x - C3_VIA[0], c3y + C3_VIA[1]), (c3x - PAD, c3y)
    g4, g3 = (c4x, c4y - PAD), (c3x + PAD, c3y)             # C404's and C403's ground pads
    vt = (g4[0] + C34_GND_DX, (g4[1] + g3[1]) / 2)
    ve = (mx + MIC_GND[0], my - MIC_GND[1])                 # the plane jumper's east end
    da = (dx + 0.8 + D_A[0], dy - D_A[1])                   # D402 at rotation 0: its anode pad 0.8 mm east
    r2 = (rx, ry + 0.51)                                    # R401 at rotation 90: pad 2 north
    yd = r2[1] + D_END + (r2[0] - da[0])
    l1 = [("MIC_VDD", W, [a1, va]),
          ("MIC_VDD", W, [vc, p4]), ("MIC_VDD", W, [vq, pq]), ("MIC_VDD", W, [vk, pk]),
          ("GND", W_GND, [b1, vg]), ("GND", W_GND, [ps, vs]), ("GND", W_GND, [g4, (g4[0], vt[1])]),
          ("GND", W_GND, [g3, (g3[0], vt[1])]), ("GND", W_GND, [(min(g3[0], g4[0]), vt[1]), vt]),
          ("GND", W, [vt, (ve[0] - (ve[1] - vt[1]), vt[1]), ve]),
          ("Net-(D402-A)", W_SIG, [da, (da[0], yd), (r2[0], yd - (r2[0] - da[0])), r2])]
    x2 = land[0] - (land[1] - yb)                           # the run's 45-degree rise into the land
    l2 = [("MIC_VDD", W, [va, (va[0], yb), vc, (x2, yb), land]),
          ("MIC_VDD", W, [(va[0], yb), (va[0] - (yb - vq[1]), vq[1]), vq]),       # 45 degrees south-west
          ("MIC_VDD", W, [(va[0], yb), vk])]

    def rnd(pts):
        return [(round(x, 6), round(y, 6)) for x, y in pts]
    return {"l1": [(n, w, rnd(p)) for n, w, p in l1], "l2": [(n, w, rnd(p)) for n, w, p in l2],
            "vias": [(n, rnd([q])[0]) for n, q in (("MIC_VDD", va), ("MIC_VDD", vc), ("MIC_VDD", vq),
                                                    ("MIC_VDD", vk), ("GND", vg), ("GND", vs), ("GND", vt),
                                                    ("GND", ve))]}
