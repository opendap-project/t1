"""The neck bus: the eight low-speed lines that leave the tail between the supplies and the foot bus (the microphone's
MIC_1V8, PRIV_IND and PDM pair; the head's LED_B, LED_G, LED_R and ALS_INT_N), drawn on L1 out of the pocket the
supplies' drop vias and FP_3V3's crossing close around them, and west along the neck in one band between those vias
and FP_3V3's run (spec §4.1). With one clearance for everything the router fits five of them there; at the fab's floor
plus margin (0.1 mm gaps) the eight fit.

In the pocket the lines close up to a 0.1 mm gap, go south and turn west with concentric 45-degree corners, the
westernmost line northernmost. The microphone's four lines, on top, step south in turn to a staircase of vias and
cross under the head's lines and FP_3V3's run on L2: MIC_1V8, past a via up into its input capacitor
(C402, east of FP_3V3's trunk), to a via west of the trunk and on L1 into the interlock's VIN (U402 A2); PRIV_IND west
over the interlock and the privacy LED, south west of them to a via beside its resistor (R402) and on L1 into the
resistor's pad 2; the PDM pair straight into the microphone's lands, PDM_DATA north of the window. The head's lines run on under the staircase to a second staircase west of FP_3V3's
trunk, where they start the head bus (headbus.py) on L2; the bus's order (LED_B, LED_R, LED_G, ALS_INT_N, the status
LED's pads') swaps LED_R and LED_G, so LED_R's via is east of LED_G's and its line on L2 passes north of LED_G's via
to start west of it. Device frame (mm, x right, y up). Python 3.9 or later, standard library
only.
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

W = 0.1                 # line width
W_MIC = 0.2             # MIC_1V8's class width
GAP = 0.1               # between lines and from other hand-drawn copper
VIA_R = 0.175           # via pad radius
MIC = ("MIC_1V8", "PRIV_IND", "PDM_DATA", "PDM_CLK")
HEAD = ("LED_B", "LED_G", "LED_R", "ALS_INT_N")
NETS = MIC + HEAD       # west to east at the tail
JOG_Y = 0.85            # the lines close up below the tail's ground vias: 0.175 + 0.1 + 0.05 below them, and more
PRIV_STEP = 0.15        # PRIV_IND steps east first, to pass between the two ground vias beside its stub
CORNER = 0.3            # the westernmost line's 45-degree corner leg
VIA_DROP = 0.15         # each microphone line steps south to its via: 0.175 + 0.1 + 0.05 from the line north of it
VIA_DX = 0.5            # the staircase's pitch, east to west
HEAD_TOP = 0.1          # the head's first line under the staircase's lowest via: the gap
# the L2 runs under FP_3V3's run (its y minus these): MIC_1V8's via 0.325 mm clear of it, PDM_DATA 0.125 mm north of
# the microphone's window
LANES = {"MIC_1V8": 0.9, "PRIV_IND": 1.225, "PDM_DATA": 1.425}
MIC_VIA_DX = 0.6        # MIC_1V8's L1 via west of FP_3V3's trunk: 0.25 + 0.175 + 0.175 clear
PRIV_VIA = (1.1, 0.46)  # PRIV_IND's via west and north of R402's centre (rotation 180: PRIV_IND west), west of the
                        # privacy LED and its switch: 0.175 mm clear of the pad, 0.125 mm of FP_3V3's drop
CAP_PAD = 0.48          # a 0402's pad centre from its centre
CAP_GND_VIA = 1.1       # C402's ground via south of its centre: 0.165 mm clear of its ground pad
HEAD_VIA_DX = 1.2       # the head's east via (ALS_INT_N) west of FP_3V3's trunk: clear of MIC_1V8's via and run
HEAD_DROP = 0.15        # the head's vias under the southernmost row: 0.175 mm clear of FP_3V3's run west of the trunk
OVER = 0.35             # LED_R's line on L2 above LED_G's via: 0.175 + 0.1 + 0.05, rounded up
# the head's second staircase, east to west: each line's via, and LED_R's start west of LED_G's via
HEAD_ORDER = ("ALS_INT_N", "LED_R", "LED_G", "LED_R start", "LED_B")


def width(net):
    return W_MIC if net == "MIC_1V8" else W


def pitch(a, b):
    return (width(a) + width(b)) / 2 + GAP


def rows(stubs, ledk_via):
    """Each line's closed-up x and its row's y: {net: x}, {net: y}."""
    x, y = stubs["MIC_1V8"][0], ledk_via[1] - VIA_R - GAP - W_MIC / 2
    xs, ys = {}, {}
    for i, net in enumerate(NETS):
        if i:
            x += pitch(NETS[i - 1], net)
            y -= pitch(NETS[i - 1], net)
        xs[net], ys[net] = x, y
    drop = ys["LED_B"] - (ys["PDM_CLK"] - VIA_DROP - VIA_R - HEAD_TOP - W / 2)
    for net in HEAD:                                    # the head's rows go under the staircase
        ys[net] -= drop
    return xs, ys


def plan(stubs, ledk_via, band_y, trunk_x, xv0, pdm_lands, u402, r402, c402):
    """Lines and vias (device frame): {"l1": [(net, w, points)], "l2": [(net, w, points)], "vias": [(net, (x, y))]}.
    stubs: {net: (x, y)} where each line's tail stub ends (MIC_1V8: its fan-out's end); ledk_via: (x, y) of the
    supplies' westernmost drop via, which the top line passes under; band_y: FP_3V3's run west along the neck;
    trunk_x: FP_3V3's trunk down to the interlock; xv0: the staircase's east via; pdm_lands: {net: (x, y)} the
    microphone's PDM lands; u402, r402, c402: the parts' (x, y) (R402 and C402 at rotation 180 and 270). Also "starts": {net: (x, y)} where each head line's L2 lane
    begins (headbus.plan)."""
    l1, l2, vias = [], [], []
    xs, ys = rows(stubs, ledk_via)
    yh = ys["ALS_INT_N"] - HEAD_DROP
    hx = {n: trunk_x - HEAD_VIA_DX - VIA_DX * i for i, n in enumerate(HEAD_ORDER)}
    ya = min(y for n, (_, y) in stubs.items() if n != "MIC_1V8") - JOG_Y
    b = None
    for i, net in enumerate(NETS):
        sx, sy = stubs[net]
        pts = [(sx, sy)]
        if net == "PRIV_IND":
            sx += PRIV_STEP
            pts.append((sx, sy - PRIV_STEP))
        if net != "MIC_1V8":
            pts += [(sx, ya), (xs[net], ya - (sx - xs[net]))]
        # concentric corners: each one's 45-degree leg lies on y = x + b, a pitch from the one west of it
        b = ys[net] + CORNER - xs[net] if b is None else b - pitch(NETS[i - 1], net) * 2 ** 0.5
        pts += [(xs[net], xs[net] + b), (ys[net] - b, ys[net])]
        if net in MIC:                                  # the staircase: the southernmost line's via furthest east
            v = (xv0 - VIA_DX * (len(MIC) - 1 - MIC.index(net)), ys[net] - VIA_DROP)
            pts += [(v[0] + VIA_DROP, ys[net]), v]
            vias.append((net, v))
        else:                                           # the second staircase
            v = (hx[net], yh)
            pts += [(v[0] + ys[net] - yh, ys[net]), v]
            vias.append((net, v))
        l1.append((net, width(net), pts))
    sv = dict(vias)

    def down(net, y):                                   # from its staircase via south to y, then west
        v = sv[net]
        return [v, (v[0], y + CORNER), (v[0] - CORNER, y)]
    vm = (trunk_x - MIC_VIA_DX, band_y - LANES["MIC_1V8"])
    l2.append(("MIC_1V8", W_MIC, down("MIC_1V8", vm[1]) + [vm]))
    vn = (c402[0], vm[1])                               # up into C402 (MIC_1V8 north) on the way
    vz = (c402[0], c402[1] - CAP_GND_VIA)
    l1.append(("MIC_1V8", W_MIC, [vn, (c402[0], c402[1] + CAP_PAD)]))
    l1.append(("GND", W, [(c402[0], c402[1] - CAP_PAD), vz]))
    a2 = (u402[0] + 0.2, u402[1] + 0.2)                 # VIN, from the north-east
    l1.append(("MIC_1V8", W_MIC, [vm, (a2[0] + vm[1] - a2[1], vm[1]), a2]))
    yp = band_y - LANES["PRIV_IND"]
    p2 = (r402[0] - 0.51, r402[1])                      # pad 2, west
    vp = (r402[0] - PRIV_VIA[0], r402[1] + PRIV_VIA[1])
    l2.append(("PRIV_IND", W, down("PRIV_IND", yp) + [(vp[0] + CORNER, yp), (vp[0], yp - CORNER), vp]))
    l1.append(("PRIV_IND", W, [vp, (vp[0] + vp[1] - p2[1], p2[1]), p2]))
    yd = band_y - LANES["PDM_DATA"]
    q = pdm_lands["PDM_DATA"]
    l2.append(("PDM_DATA", W, down("PDM_DATA", yd) + [(q[0] + CORNER, yd), (q[0], yd - CORNER), q]))
    q = pdm_lands["PDM_CLK"]
    l2.append(("PDM_CLK", W, down("PDM_CLK", q[1]) + [q]))
    vias += [("MIC_1V8", vm), ("MIC_1V8", vn), ("GND", vz), ("PRIV_IND", vp)]
    # LED_R north over LED_G's via, to start west of it
    v, s = (hx["LED_R"], yh), (hx["LED_R start"], yh)
    d = OVER
    l2.append(("LED_R", W, [v, (v[0] - d, yh + d), (s[0] + d, yh + d), s]))
    starts = {n: (hx[n], yh) for n in HEAD}
    starts["LED_R"] = s

    def rnd(pts):
        return [(round(px, 6), round(py, 6)) for px, py in pts]
    return {"l1": [(n, w, rnd(p)) for n, w, p in l1], "l2": [(n, w, rnd(p)) for n, w, p in l2],
            "vias": [(n, rnd([q])[0]) for n, q in vias], "starts": {n: rnd([q])[0] for n, q in starts.items()}}
