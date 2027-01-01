"""The foot bus: the low-speed lines that reach the foot's parts from the FH12-20S's side, drawn on L2 (spec §4.1).
The touch controller's reset and interrupt and the LCD reset leave L1 just past the tail's stubs, north-east of the
supplies' bundle and its decoupling, run east under the pairs' run south of it (run_top) and go down a column
between the FH12-20S's pins 7 and 9; I2C_SCL runs east on L1 north of the pairs' run, comes down past the pin row's
east end and drops there (FFX-15); I2C_SDA comes down west of the pairs on L1
and drops west of the pin row, above the bus. Under the pin row they run west as one bus with
the LCD reset's 1.8 V side (pin 9 to the level shifter, U301): the LCD reset rises to U301's pad 3, its 1.8 V side to
pad 4, and SDA, the touch lines and SCL go on along the foot's bottom edge to the
FH12-6S. SCL rises west of the touch lines' vias to the head bus's SCL lane, which taps the FH12-6S's pin 4.
(The microphone's PDM pair comes down the neck: neckbus.py.) Device frame (mm, x right,
y up); layout.py turns it into route data. Python 3.9 or later, standard library only.

Same floor as the head bus: 0.1 mm lines, 0.1 mm gaps, 0.35 mm from the outline (0.3 mm), 45-degree corners
(CRAFT-41).
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

W = 0.1                 # line width
PITCH = 0.2             # centre to centre: a 0.1 mm gap
CORNER = 0.3            # 45-degree chamfer leg at each bend
SCL_CORNER = 0.75       # SCL's rise from the strip: a longer chamfer, so the turn starts east of the foot's rounded
                        # corner (cavity_corner_radius) and keeps 0.3 mm from its arc
EDGE = 0.35             # outline to line centre: 0.3 mm to the copper edge (pcbway-flex) + half a line
# west to east in the column, north to south under the FH12-20S: each turns west without crossing the next
NETS = ("LCD_RST_N", "TP_INT", "TP_RST_N")
TOUCH = ("TP_INT", "TP_RST_N")
FOOT = ("LCD_RST_1V8", "I2C_SCL")                   # the bus's other lines, joining under the pin row
COLUMN = 0.5            # the column's first line east of pin 7: on pin 8's x (no net), 0.325 mm clear of pin 7's via
# under the pin row, below the supplies' stub vias (the FH12-20S's pins 2, 4, 6, 7): FP_1V8 leaves pin 7's via on L2
# first (decoupling.py), 0.3 mm wide; then the column's lines, the LCD reset's 1.8 V side (its via 0.1 mm off pin 9's
# pad, 0.1 mm under TP_RST_N) and SCL (0.1 mm under that via and the pin 10 ground via beside it)
LANE = {"I2C_SDA": 0.0, "LCD_RST_N": 0.75, "TP_INT": 0.95, "TP_RST_N": 1.15, "LCD_RST_1V8": 1.5, "I2C_SCL": 1.85}
# the bottom edge, south to north: SCL, which goes furthest west, outermost; then the touch lines, the FH12-6S's
# east-most pin's line innermost, so each turns north to its pin without crossing the others
STRIP = ("I2C_SCL", "TP_RST_N", "TP_INT", "I2C_SDA")
JOG_X = {"I2C_SCL": 1.35, "TP_RST_N": 1.65, "TP_INT": 1.95, "I2C_SDA": 2.25}  # west of U301's centre: each one's
                                                                             # step to the edge
SDA_VIA_X = 0.6         # SDA's via west of the FH12-20S's pin 1 (no net): 1.1 mm from pin 2's stub via
SDA_JOG_Y = 2.45        # SDA's step east onto its via's x this far above the stub vias: north of the FH12-20S's
                        # west shell tab (its top 1.9 above them), 0.35 mm clear of the tab's corner
LCD_VIA = 0.7           # the LCD reset's via west of U301's pad 3: 0.175 + 0.15 (pad to via) + its pad's half, rounded


def tail_drops(stubs):
    """L1 from the stubs' ends to each line's via (the last point). The reset drops first, straight below its stub,
    and runs east over the interrupt; the interrupt bends east and the LCD reset west, both dropping just past
    FP_3V3's L2 run, clear of its via."""
    xl, y0 = stubs["LCD_RST_N"]
    xr = stubs["TP_RST_N"][0]
    xi = stubs["TP_INT"][0]
    j, yv = 0.2, y0 - 2.1
    return {
        "TP_RST_N": [(xr, y0), (xr, y0 - 0.85)],
        "TP_INT": [(xi, y0), (xi, y0 - j), (xi + 0.3, y0 - j - 0.3), (xi + 0.3, yv)],
        "LCD_RST_N": [(xl, y0), (xl, y0 - j), (xl - 0.2, y0 - j - 0.2), (xl - 0.2, yv)],
    }


# J301 east of the tail (spec §4.1): the column's lines run east south of the DSI pairs' L2 plane (FFX-15) and north of
# the supplies' bundle before they turn down the column. Each leaves its via at 45 degrees to its own x (this far east
# of the LCD reset's finger, west of the plane), goes down, and runs east this far below the run's top.
RUN_X = {"LCD_RST_N": 1.1, "TP_INT": 1.3, "TP_RST_N": 1.5}
RUN_DY = {"LCD_RST_N": 0.4, "TP_INT": 0.2, "TP_RST_N": 0.0}


def plan(g, parts, stubs, j301, j302, scl_start, sda_start, bus_top, x_rise, run_top=None):
    """Lines and vias (device frame): {"l1": [(net, points)], "l2": [(net, points)], "vias": [(net, (x, y))]}.
    stubs: {net: (x, y)} the tail stubs' ends; j301: {"x": {pin: x}, "pad_y": its pads' centre y, "via_y": the
    supplies' stub vias' y}; j302: {"x": {net: x}, "stub_y": where its stubs end}; scl_start, sda_start: (x, y)
    where SCL's and SDA's tail stubs end; bus_top: the head bus's top edge (headbus.plan); x_rise: where SCL rises to its lane."""
    foot_y0 = g["foot"][1]
    ux, uy = parts["U301"][0], parts["U301"][1]
    pad3, pad4 = (ux - 0.65, uy + 1.1), (ux - 0.65, uy - 1.1)  # U301 at rotation 270: LCD_RST_N, LCD_RST_1V8
    c, vy0 = CORNER, j301["via_y"]
    lane = {n: round(vy0 - d, 6) for n, d in LANE.items()}
    strip = {n: round(foot_y0 + EDGE + PITCH * i, 6) for i, n in enumerate(STRIP)}
    jog = {n: round(ux - d, 6) for n, d in JOG_X.items()}
    drops = tail_drops(stubs)
    l1, l2, vias = [], [], []

    def to_strip(net, pts, x_end):
        """On from the lane: down at 45 degrees west of U301 to the bottom edge, west to x_end."""
        x0, y = jog[net], lane[net]
        return pts + [(x0, y), (x0 - (y - strip[net]), strip[net]), (x_end, strip[net])]

    for k, net in enumerate(NETS):
        a = drops[net]
        l1.append((net, a))
        vx, vy = a[-1]
        vias.append((net, (vx, vy)))
        x = j301["x"][7] + COLUMN + PITCH * k
        if run_top is None:
            pts = [(vx, vy), (x, vy - (x - vx)), (x, lane[net] + c), (x - c, lane[net])]
        else:
            xv, ry = stubs["LCD_RST_N"][0] + RUN_X[net], run_top - RUN_DY[net]
            if vy - (xv - vx) < ry + c:
                raise ValueError("%s: its via is too far south for the run east" % net)
            pts = [(vx, vy), (xv, vy - (xv - vx)), (xv, ry + c), (xv + c, ry), (x - c, ry), (x, ry - c),
                   (x, lane[net] + c), (x - c, lane[net])]
        if net == "LCD_RST_N":                              # to a via west of U301's pad 3, on L1 up into the pad
            v = (pad3[0] - LCD_VIA, lane[net] + c)
            pts += [(v[0] + c, lane[net]), v]
            vias.append((net, v))
            l1.append((net, [v, (v[0], pad3[1]), pad3]))
        else:                                               # along the bottom edge to the FH12-6S, up to its stub
            sx = j302["x"][net]
            pts = to_strip(net, pts, sx + c) + [(sx, strip[net] + c), (sx, j302["stub_y"])]
            vias.append((net, (sx, j302["stub_y"])))
        l2.append((net, pts))
    # the LCD reset's 1.8 V side: pin 9 to a via just north of its pad, west under the bus to U301's pad 4
    p9 = (j301["x"][9], lane["LCD_RST_1V8"])
    v4 = (pad4[0], lane["LCD_RST_1V8"])
    vias += [("LCD_RST_1V8", p9), ("LCD_RST_1V8", v4)]
    l1 += [("LCD_RST_1V8", [(p9[0], j301["pad_y"]), p9]), ("LCD_RST_1V8", [v4, pad4])]
    l2.append(("LCD_RST_1V8", [p9, v4]))
    # SCL: down east of the pairs on L1, under the pin row's east end on L2, along the bottom edge and up west of the
    # touch lines' vias to the head bus's SCL lane
    sx, sy = scl_start
    v = (sx + 0.7, lane["I2C_SCL"] + 0.2)
    l1.append(("I2C_SCL", [(sx, sy), (sx, v[1] + 0.7), v]))
    vias.append(("I2C_SCL", v))
    head_y = bus_top - EDGE - 0.05 - PITCH * 5              # the head bus's SCL lane (headbus.py, its sixth)
    l2.append(("I2C_SCL", to_strip("I2C_SCL", [v, (v[0] - 0.2, lane["I2C_SCL"])], x_rise + SCL_CORNER)
               + [(x_rise, strip["I2C_SCL"] + SCL_CORNER), (x_rise, head_y)]))
    # SDA: down beside the pairs on L1, south-west over the supplies' bundle to a via west of the pin row, west above
    # the bus on L2, to the bottom edge outermost (its step parallel to TP_INT's, a pitch apart) and to the FH12-6S's
    # pin 3, whose stub via also takes the head bus's SDA branch (headbus.py)
    sx, sy = sda_start
    v = (j301["x"][1] - SDA_VIA_X, lane["I2C_SDA"])
    if sx > v[0]:                                       # J301 west of the tail: south-west to the via
        l1.append(("I2C_SDA", [(sx, sy), (sx, v[1] + (sx - v[0])), v]))
    else:                                               # east of it: over to the via's x above J301's west shell tab
        yj = j301["via_y"] + SDA_JOG_Y
        l1.append(("I2C_SDA", [(sx, sy), (sx, yj + (v[0] - sx)), (v[0], yj), v]))
    k = lane["TP_INT"] - jog["TP_INT"] + PITCH * 2 ** 0.5
    x3 = j302["x"]["I2C_SDA"]
    l2.append(("I2C_SDA", [v, (jog["I2C_SDA"], v[1]), (jog["I2C_SDA"], jog["I2C_SDA"] + k),
                           (strip["I2C_SDA"] - k, strip["I2C_SDA"]), (x3 + c, strip["I2C_SDA"]),
                           (x3, strip["I2C_SDA"] + c), (x3, j302["stub_y"])]))
    vias += [("I2C_SDA", v), ("I2C_SDA", (x3, j302["stub_y"]))]

    def rnd(pts):
        return [(round(x, 6), round(y, 6)) for x, y in pts]
    return {"l1": [(n, rnd(p)) for n, p in l1], "l2": [(n, rnd(p)) for n, p in l2],
            "vias": [(n, rnd([q])[0]) for n, q in vias]}
