"""The head bus: the six low-speed lines to the head (status LED, ambient light sensor, I2C) drawn on L2, from the
neck along the foot under its parts, up the arm and into the head (spec §4.1). Device frame (mm, x right, y up);
layout.py turns it into route data. Python 3.9 or later, standard library only.

The foot's band between its parts and the display's bottom edge is too thin for six lines on L1, and the arm is
2.3 mm wide: on L2 the lines run at the fab's floor plus margin (0.1 mm lines, 0.1 mm gaps; pcbway-flex 3 mil),
0.35 mm from the outline (0.3 mm), with 45-degree corners (CRAFT-41) and the GND plane beside them; L1 in the
arm is left to the 3V3 supply.
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

import math

W = 0.09                # line width: 3 mil minimum (FFX rules) with margin, as the DSI pairs' 0.089 mm
PITCH = 0.19            # centre to centre: a 0.1 mm gap; six lines fit the 1.7 mm arm between the H3 standoff and the
                        # wall with 0.3 mm to each edge and room for the bend round H1
CORNER = 0.3            # 45-degree chamfer leg at each bend
EDGE = 0.35             # outline to line centre: 0.3 mm to the copper edge (pcbway-flex) + half a line
VIA_PITCH = 0.45        # 0.35 mm pads, 0.1 mm apart
VIA_CLEAR = 0.55        # the status LED's vias, one above the next: 0.35 mm pads 0.2 mm apart
VIA_OVER = 0.4          # a via's centre above a passing line's: 0.175 + 0.15 (the router's clearance) + 0.05, rounded
# north to south in the foot, east to west in the arm, south to north in the head; the order the lines leave the tail
# in (west to east), so the router feeds them without crossing
NETS = ("LED_B", "LED_R", "LED_G", "I2C_SDA", "ALS_INT_N", "I2C_SCL")
# where each line ends in the head, from its part (device frame offsets from the part's origin): beside the pad it
# serves, its lands' order south to north being the bus's. The light sensor's SCL is on its west side, SDA and
# INT on its east (VEML6030 at rotation 0); the status LED's anodes face west (rotation 180).
ENDS = {"I2C_SCL": ("U401", -1.585, 0.35), "I2C_SDA": ("U401", 1.8, 0.0), "ALS_INT_N": ("U401", 1.8, 0.65),
        "LED_B": ("D401", -1.7, -0.85), "LED_R": ("D401", -1.7, -0.25), "LED_G": ("D401", -1.7, 0.35)}
JOG_RUN = 0.6           # straight run between a line's step and its via


# SDA's branch to the FH12-6S: a via on its lane, SDA dipping to it and the two lanes south of it stepping away
# (net: (depth, half the step's flat)); the via keeps 0.35 mm to the lanes beside it, and the two steps keep their
# 45-degree legs 0.2 mm apart, centre to centre
BRANCH = {"I2C_SDA": (0.15, 0.15), "ALS_INT_N": (0.3, 0.6), "I2C_SCL": (0.3, 0.7)}
BRANCH_RUN = 0.95       # the branch's L1 run east above the FH12-6S's stub vias: 0.325 mm clear of their pads


def plan(g, parts, scl_via, east_via_x=-10.0, east_via_y=-38.6, sda=None, bus_top=None, starts=None):
    """Lines and vias of the bus (device frame): {"tracks": [(net, points)], "vias": [(net, (x, y))],
    "l1": [(net, points)]}. scl_via: (x, y) of the FH12-6S's I2C_SCL stub via, where SCL's lane starts; sda:
    {"x": the branch's x, "stub": (x, y) the FH12-6S's SDA stub via}: SDA's lane then starts at the branch, which takes
    it to that via on L1 (SDA reaches the foot by the foot bus); bus_top: the outline's edge over the bus (the foot's
    top edge, or the band over it); starts: {net: (x, y)} where a line's lane begins on L2, drawn there by another
    plan (neckbus.py), in place of its via in the row."""
    foot_top = g["foot"][3] if bus_top is None else bus_top
    arm_x0 = g["arm"][0]
    head_y0 = g["head"][1]
    n = len(NETS)
    y_foot = [round(foot_top - EDGE - 0.05 - PITCH * i, 6) for i in range(n)]
    x_arm = [round(arm_x0 + EDGE + PITCH * (n - 1 - i), 6) for i in range(n)]
    y_head = [round(head_y0 + EDGE + 0.2 + PITCH * i, 6) for i in range(n)]
    bends = bend(g, x_arm, y_head) if g.get("bend_centre") else None
    tracks, vias = [], []
    for i, net in enumerate(NETS):
        if sda and net == "I2C_SDA":                        # starts at its branch via
            d, h = BRANCH[net]
            xb, y = sda["x"], y_foot[i]
            pts = [(xb, y - d), (xb - h, y - d), (xb - h - d, y)]
        else:
            pts = east_end(i, y_foot, vias, net, east_via_x, east_via_y, scl_via, starts or {})
        if sda and net in BRANCH and net != "I2C_SDA":
            d, h = BRANCH[net]
            xb, y = sda["x"], y_foot[i]
            pts += [(xb + h + d, y), (xb + h, y - d), (xb - h, y - d), (xb - h - d, y)]
        c = CORNER
        pts += [(x_arm[i] + c, y_foot[i]), (x_arm[i], y_foot[i] + c)]
        pts += bends[i] if bends else [(x_arm[i], y_head[i] - c), (x_arm[i] + c, y_head[i])]
        pts += head_end(i, y_head, vias, net, parts)
        tracks.append((net, [(round(x, 6), round(y, 6)) for x, y in pts]))
    l1 = []
    if sda:
        # the branch via, and on L1 south between the FH12-6S's shell and its stubs' vias, east over them and down
        # to its SDA stub via (the foot bus's)
        v = (sda["x"], round(y_foot[NETS.index("I2C_SDA")] - BRANCH["I2C_SDA"][0], 6))
        vias.append(("I2C_SDA", v))
        sx, sy = sda["stub"]
        y = round(sy + BRANCH_RUN, 6)
        l1.append(("I2C_SDA", [v, (v[0], y), (round(sx - 0.25, 6), y), (sx, round(y - 0.25, 6)), (sx, sy)]))
    return {"tracks": tracks, "vias": vias, "l1": l1}


ARC_STEPS = 8           # the bend round H1 as 8 straight pieces: 11.25-degree bends (CRAFT-41: 135 degrees at least)
DROP_RUN = 0.6          # east of the head's step, the bus drops at 45 degrees to its lanes under the head's parts
LEAD = 0.5              # straight lead before and after the bend, where the lines join their arm and head runs


def bend(g, x_arm, y_head):
    """Each line's way from the arm into the head round the H1 standoff (g["bend_centre"]): up the arm, round H1 on an
    arc (straight pieces) concentric with the outline's inside corner, east above H1, then down at 45 degrees to its
    lane in the head (y_head) east of the head's step. The innermost line is drawn and the others are its mitred
    offsets, so the lines keep their pitch all the way round. [[points]] per line, from the arm's straight run on."""
    from layout import offset                          # layout imports this module
    cx, cy = g["bend_centre"]
    rho = cx - x_arm[0]
    drop = round(cy + rho - y_head[0], 6)
    x0 = g["head_step_x"] + DROP_RUN
    turn = [math.pi / 2 * k / ARC_STEPS for k in range(ARC_STEPS + 1)]
    arc = [(cx - rho * math.cos(a), cy + rho * math.sin(a)) for a in turn]
    path = [(x_arm[0], cy - LEAD)] + arc + [(x0, cy + rho), (x0 + drop, y_head[0]), (x0 + drop + LEAD, y_head[0])]
    out = []
    for i in range(len(x_arm)):
        pts = offset(path, PITCH * i) if i else path
        out.append([(round(x, 6), round(y, 6)) for x, y in pts[:-1]])
    return out


def east_end(i, y_foot, vias, net, vx, vy, scl_via, starts):
    """The foot end, from east to west. The first five rise to a row of vias north of the foot's parts, where the
    router brings them from the tail on L1; I2C_SCL starts at the FH12-6S's SCL stub via, where the foot bus's SCL
    (footbus.py), which reaches the foot from the FH12-20S's south side, joins its lane."""
    y = y_foot[i]
    if net in starts:
        x0, y0 = starts[net]
        return [(x0, y0), (x0, y + CORNER), (x0 - CORNER, y)]
    if net == "I2C_SCL":
        v = (round(scl_via[0], 6), round(scl_via[1], 6))
        vias.append((net, v))
        return [v, (v[0], y - CORNER), (v[0] - CORNER, y)]
    x = round(vx + 0.55 * i, 6)
    v = (x, vy)
    vias.append((net, v))
    return [v, (x, y + CORNER), (x - CORNER, y)]


def head_end(i, y_head, vias, net, parts):
    """The head end, from west to east: the line runs on L2 under the parts to its via beside its pad (ENDS),
    stepping north at 45 degrees where it must; lines that end at the same part step in turn, the northernmost
    first, so a step never closes on the line beside it. The router joins via and pad on L1."""
    ref, dx, dy = ENDS[net]
    px, py = parts[ref][:2]
    end = (round(px + dx, 6), round(py + dy, 6))
    rise = round(end[1] - y_head[i], 6)
    group = sorted((n for n in NETS if ENDS[n][0] == ref and ENDS[n][1] == dx), key=NETS.index, reverse=True)
    before = sum(max(0.0, parts[ref][1] + ENDS[n][2] - y_head[NETS.index(n)]) + JOG_RUN
                 for n in group[group.index(net) + 1:])
    start = round(end[0] - JOG_RUN - max(rise, 0.0) - before, 6)
    pts = []
    if rise > 1e-6:
        pts += [(start, y_head[i]), (round(start + rise, 6), end[1])]
    elif rise < -1e-6:
        raise ValueError("%s: its via is south of its line" % net)
    pts.append(end)
    vias.append((net, end))
    return pts
