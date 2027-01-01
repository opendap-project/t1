"""The LPDDR4X's own vias, placed before its signals are routed (pure Python).

Every ground ball takes a copper-filled microvia in its land to the L5 ground plane (L6-L5, filled and capped,
PCB-G-10). A supply ball in a quadrant's outer column takes a through via on the diagonal between four balls (a dog-bone,
0.15 mm on L6), outward in x (out of the array on the outside, into the 2.4 mm band between the quadrants on the
inside) and outward in y (away from the row gap between the halves); a supply ball in an inner column takes its
through via in its land, filled and capped, so the channels between the columns stay free. The signal balls'
columns stay free for the signal route, which takes each signal ball by a microvia in its land (L6-L4) or on L6.
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later

DX, DY = 0.4, 0.325          # half the ball pitch (0.8 x 0.65 mm): the diagonal site between four balls
DOGBONE_W = 0.15             # supply dog-bone width (bga-escape config W_PWR)
SUPPLIES = ("vcc_ddr", "vcc0v6_ddr", "vcc1v8_ddr")


def plan(balls):
    """(tracks, vias) for the ground and supply balls. balls: [x, y, r, net, number]."""
    xs = sorted({round(b[0], 3) for b in balls})
    gaps = [i for i in range(len(xs) - 1) if xs[i + 1] - xs[i] > 1.0]
    split = gaps[0] + 1 if gaps else len(xs)
    edges = {xs[0]: -1, xs[split - 1]: 1, xs[split]: -1, xs[-1]: 1} if gaps else {xs[0]: -1, xs[-1]: 1}
    ys = sorted({round(b[1], 3) for b in balls})
    mid = (ys[0] + ys[-1]) / 2
    tracks, vias, used = [], [], set()
    for x, y, r, net, num in sorted(balls, key=lambda b: (b[1], b[0])):
        if net == "GND":
            vias.append({"net": net, "via": "l6-l5", "at": [round(x, 4), round(y, 4)]})
            continue
        if net not in SUPPLIES:
            continue
        sx = edges.get(round(x, 3))
        sy = -1 if y < mid else 1
        if not sx:              # an inner column: the via in the land, filled and capped (PCB-G-10)
            vias.append({"net": net, "via": "through", "at": [round(x, 4), round(y, 4)]})
            continue
        options = [(sx, sy), (sx, -sy), (sx, 0)]
        for ox, oy in options:
            site = (round(x + ox * DX, 4), round(y + oy * DY, 4))
            if site not in used:
                break
        else:
            raise ValueError("no via site for ball %s" % num)
        used.add(site)
        vias.append({"net": net, "via": "through", "at": list(site)})
        tracks.append({"net": net, "layer": "B.Cu", "width_mm": DOGBONE_W, "points": [[x, y], list(site)]})
    return tracks, vias
