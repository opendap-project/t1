"""The touch faceplate flex's board as a plan, in plain Python: outline, parts, the DSI pairs, plane, rule areas and
stiffeners (spec docs/specs/faceplate-flex.md; data ../flex.toml [pcb]). build.py gives it the schematic's
references and nets and writes it with KiCad's Python; the other lines are route data (../route/, odw route).

Frames: flex.toml holds the T1 device frame (mm, x right, y up, origin at the device centre). The plan is in KiCad's
page frame, the board's: page = (100 + x, 100 - y), so the tail lands on the main board's J5301 as placed there.
Python 3.9 or later, standard library only.
"""

from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PROJECT, "generator"))
import mating  # noqa: E402  the tail's fingers and the board's J5301
import nets as tailnets  # noqa: E402  each tail contact's net

sys.path.insert(0, HERE)
import escape  # noqa: E402
import headbus  # noqa: E402  the head's low-speed lines on L2
import supplies  # noqa: E402  the FH12-20S's supplies on L2
import decoupling  # noqa: E402  the display's decoupling and the level shifter's corner
import footbus  # noqa: E402  the foot's long low-speed lines on L2
import neckbus  # noqa: E402  the low-speed lines out of the tail's pocket
import interlock  # noqa: E402  the microphone interlock's own wiring
from outline import outline, outline_vertices  # noqa: E402  the board's edge
from regions import edge_keepouts, stiffeners  # noqa: E402  stiffeners and the router's keep-outs along the edge

DSI_W = 0.089            # FFX-12: drawn width on L1
DSI_GAP = 0.150          # FFX-12
VIA = "flex"             # route profile: 0.15 / 0.35 mm (pcbway-flex v2)
VIA_PAD = 0.35
L1_L2 = 0.089            # via barrel, L1 to L2: 65 um dielectric and one finished copper (stackup.toml), mm
GND_STEP = 0.08         # a tail ground via steps this far from a used neighbour finger
GND_VIA_Y = -34.6        # the ground fingers' vias: past the tail's back-copper keep-out (device y -34.15)
BUMP_FLAT = 0.2
RUN_CORNER = 0.3         # the DSI pairs' run east: the 45-degree leg of each corner, on the pair's centre line
SPREAD = 0.075           # a 45-degree step of at least 0.1 mm (CRAFT-47)
TAIL_AREA_END = -35.45   # the tail's FFX_CONNECTOR: the stubs and the supply fan-out (escape.py)
FH12_PINS = {"J301": lambda n: -4.75 + 0.5 * (n - 1), "J302": lambda n: -1.25 + 0.5 * (n - 1)}
STUB_W = {"FP_3V3": 0.5, "FP_1V8": 0.3, "FP_VCI": 0.3, "BL_LEDK": 0.3, "BL_LEDA": 0.3, "MIC_1V8": 0.2}
STIFF_T = {"B.Stiffener.FR4": 0.2, "B.Stiffener.Steel": 0.1}


def page(x, y):
    return (round(100.0 + x, 6), round(100.0 - y, 6))


# ---- outline -----------------------------------------------------------------------------------------------------

# ---- DSI ---------------------------------------------------------------------------------------------------------

def finger(n, tip):
    """A tail finger's centre, device frame."""
    x, y = mating.tail_fingers()[n]
    return (round(tip[0] + x, 6), round(tip[1] - y, 6))


def path_len(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def jog(x0, x1, y):
    """A 45-degree jog from x0 to x1 starting at y, going down: the point it ends at."""
    return (x1, round(y - abs(x1 - x0), 6))


def offset(center, d):
    """The polyline `center` offset by d to the left of its direction, mitred at each corner (a coupled pair keeps
    its spacing through every 45-degree turn)."""
    out = []
    for i, p in enumerate(center):
        dirs = []
        if i > 0:
            dirs.append((p[0] - center[i - 1][0], p[1] - center[i - 1][1]))
        if i < len(center) - 1:
            dirs.append((center[i + 1][0] - p[0], center[i + 1][1] - p[1]))
        ns = []
        for dx, dy in dirs:
            ln = math.hypot(dx, dy)
            ns.append((-dy / ln, dx / ln))
        nx, ny = (sum(n[0] for n in ns), sum(n[1] for n in ns))
        ln = math.hypot(nx, ny)
        nx, ny = nx / ln, ny / ln
        k = d / (nx * ns[0][0] + ny * ns[0][1])          # mitre: the offset along the bisector
        out.append((round(p[0] + nx * k, 6), round(p[1] + ny * k, 6)))
    return out


def dedupe(pts):
    out = [pts[0]]
    for q in pts[1:]:
        if math.hypot(q[0] - out[-1][0], q[1] - out[-1][1]) > 1e-6:
            out.append(q)
    return out


def dsi_pair(name, fp, fn, pin_p, pin_n, pad_y, yt, half, pair_extra=0.0, away=1, y_run=None):
    """One pair from its tail fingers (P, N) to J301's pins, with the polarity twist at yt (spec §4.1): before it
    P runs east of N, as the tail gives them; after it P runs west, as J301 takes them. The coupled runs are a
    centre line offset by half the pitch each side. Returns tracks, vias and the two lengths (the L2 hop counted
    with its two via barrels)."""
    s = (DSI_W + DSI_GAP) / 2
    # out of the fingers: P steps away from N past the back row, for the ground via between them (dsi())
    y0 = GND_VIA_Y - 0.35
    P = [fp, (fp[0], -33.5), (fp[0] + SPREAD, -33.5 - SPREAD), (fp[0] + SPREAD, y0)]
    N = [fn, (fn[0], y0)]
    xp, xn = fp[0] + SPREAD, fn[0]
    xc0 = round((xp + xn) / 2, 6)
    xc1 = round((pin_p + pin_n) / 2, 6)
    # converge at 45 degrees onto the coupled centre line
    yj = y0 - max(xp - (xc0 + s), (xc0 - s) - xn)
    P += [(xp - (xp - xc0 - s), y0 - (xp - xc0 - s))]
    N += [(xn + (xc0 - s - xn), y0 - (xc0 - s - xn))]
    P.append((xc0 + s, yj))
    N.append((xc0 - s, yj))
    # coupled: over to J301's pin centre, then down to the twist. A short way over is one 45-degree jog; a long one
    # (J301 east of the tail, spec §4.1) a run east at y_run between two 45-degree corners of RUN_CORNER each
    if y_run is None:
        c = [(xc0, yj), (xc0, yj - 0.2), (xc1, round(yj - 0.2 - abs(xc1 - xc0), 6)), (xc1, yt + half + 0.3)]
    else:
        a = RUN_CORNER
        if y_run + a > yj - 0.2 + 1e-9:
            raise ValueError("%s: its run east at y %.3f starts above the fingers' convergence" % (name, y_run))
        c = [(xc0, yj), (xc0, yj - 0.2), (xc0, round(y_run + a, 6)), (round(xc0 + a, 6), y_run),
             (round(xc1 - a, 6), y_run), (xc1, round(y_run - a, 6)), (xc1, yt + half + 0.3)]
        c = dedupe(c)
    P += offset(c, s)[1:]
    N += offset(c, -s)[1:]
    # apart to the twist's vias, at 45 degrees
    P.append((xc1 + half, yt + half + 0.3 - (half - s)))
    N.append((xc1 - half, yt + half + 0.3 - (half - s)))
    if P[-1][1] < yt:
        raise ValueError("%s: no room before the twist" % name)
    P.append((xc1 + half, yt))
    N.append((xc1 - half, yt))
    # the twist: P crosses west on L1, N east under it on L2 between two vias, both at 45 degrees
    v1 = (xc1 - half, yt)
    v2 = (xc1 + half, round(yt - 2 * half, 6))
    yb = round(yt - 2 * half - 0.1, 6)
    P += [(xc1 - half, round(yt - 2 * half, 6)), (xc1 - half, yb), (xc1 - s, round(yb - (half - s), 6))]
    n_l2 = [v1, v2]
    Nb = [v2, (xc1 + half, yb), (xc1 + s, round(yb - (half - s), 6))]
    # coupled to the connector: P west, N east; the pins' pitch above the pads
    y3 = round(yb - (half - s), 6)
    yc = pad_y + 0.9
    c = [(xc1, y3), (xc1, yc)]
    if pair_extra:                  # FFX-14 between the pairs: a coupled bump away from the other pair (away = +1: +x)
        h = round(pair_extra / (2 * (math.sqrt(2) - 1)), 4)
        dx, ya = away * h, y3 - 0.6
        c = [(xc1, y3), (xc1, ya), (xc1 + dx, ya - h), (xc1 + dx, ya - h - BUMP_FLAT), (xc1, ya - 2 * h - BUMP_FLAT),
             (xc1, yc)]
    P += offset(c, -s)[1:]
    Nb += offset(c, s)[1:]
    P += [jog(xc1 - s, pin_p, yc), (pin_p, pad_y)]
    Nb += [jog(xc1 + s, pin_n, yc), (pin_n, pad_y)]
    P, N, Nb = dedupe(P), dedupe(N), dedupe(Nb)
    lp = path_len(P)
    ln = path_len(N) + path_len(n_l2) + path_len(Nb) + 2 * L1_L2
    if abs(lp - ln) > 0.02:                             # FFX-14 within the pair: a bump on the shorter, outward
        if lp < ln:
            P = bump(P, ln - lp, y3 + 0.01, sign=-1)
        else:
            Nb = bump(Nb, lp - ln, y3 + 0.01, sign=1)
        lp = path_len(P)
        ln = path_len(N) + path_len(n_l2) + path_len(Nb) + 2 * L1_L2
    tracks = [{"net": name + "_P", "layer": "F.Cu", "width_mm": DSI_W, "points": [page(*q) for q in P]},
              {"net": name + "_N", "layer": "F.Cu", "width_mm": DSI_W, "points": [page(*q) for q in N]},
              {"net": name + "_N", "layer": "B.Cu", "width_mm": DSI_W, "points": [page(*q) for q in n_l2]},
              {"net": name + "_N", "layer": "F.Cu", "width_mm": DSI_W, "points": [page(*q) for q in Nb]}]
    vias = [{"net": name + "_N", "via": VIA, "at": list(page(*v1))}, {"net": name + "_N", "via": VIA,
                                                                      "at": list(page(*v2))}]
    return tracks, vias, round(lp, 4), round(ln, 4)


def bump(pts, extra, y_after, h=None, sign=-1):
    """Add `extra` mm to the longest vertical run of pts below y_after with a trapezoid bump of depth h toward
    sign * x, 45-degree flanks and a flat top (corners of 135 degrees, CRAFT-41; it adds 2h(sqrt2 - 1)), centred on
    the run."""
    h = h if h is not None else round(extra / (2 * (math.sqrt(2) - 1)), 4)
    best = None
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        if abs(a[0] - b[0]) < 1e-9 and a[1] <= y_after + 1e-9 and a[1] - b[1] > 2 * h + BUMP_FLAT + 0.4:
            if best is None or a[1] - b[1] > best[1]:
                best = (i, a[1] - b[1])
    if best is None:
        raise ValueError("no straight run for a %.3f mm bump" % extra)
    i = best[0]
    a, b = pts[i], pts[i + 1]
    y = round((a[1] + b[1]) / 2 + h + BUMP_FLAT / 2, 6)
    x = round(a[0] + sign * h, 6)
    return pts[:i + 1] + [(a[0], y), (x, round(y - h, 6)), (x, round(y - h - BUMP_FLAT, 6)),
                          (a[0], round(y - 2 * h - BUMP_FLAT, 6))] + pts[i + 1:]


def dsi(g, tip, j301):
    """Both pairs (FFX-12 to FFX-15). Tail fingers and J301 pins from the netlist's pin numbers."""
    jx, jy = j301[0], j301[1]
    pad_y = round(jy - 1.85, 6)                          # FH12 pads at local y +1.85 (rotation 0): device below
    pin = lambda n: round(jx - 4.75 + 0.5 * (n - 1), 6)  # noqa: E731  FH12-20S pin n (libs land pattern)
    d = g["dsi"]
    out = {"tracks": [], "vias": [], "lengths": {}}
    pairs = (("/DSI_CLK", (15, 17), (14, 15)), ("/DSI_D0", (12, 14), (17, 18)))
    away = {"/DSI_CLK": -1, "/DSI_D0": 1}               # the clock pair is the western one

    # the run east: lane 0 (the eastern pair) outermost, on the north; the clock one pitch south (FFX-13)
    y_run = {"/DSI_D0": d.get("y_run"), "/DSI_CLK": None if d.get("y_run") is None else
             round(d["y_run"] - d["run_pitch"], 6)}

    def run(name, f, p, extra=0.0):
        return dsi_pair(name, finger(f[0], tip), finger(f[1], tip), pin(p[0]), pin(p[1]), pad_y, d["y_twist"],
                        d["twist_half"], extra, away[name], y_run[name])
    first = {name: run(name, f, p) for name, f, p in pairs}
    longest = max(r[2] for r in first.values())
    for name, f, p in pairs:                            # FFX-14: clock to lane 0 within 0.3 mm (0.1 aimed)
        r = first[name]
        if longest - r[2] > 0.1:
            r = run(name, f, p, longest - r[2])
        out["tracks"] += r[0]
        out["vias"] += r[1]
        out["lengths"][name] = (r[2], r[3])
    # the grounds between each pair's fingers (16, 13) reach the plane just past the tail's keep-out (FFX-11)
    for n in (16, 13):                  # the via sits 0.32 mm from both members: hole to copper 0.2 mm
        f = finger(n, tip)
        v = (round(f[0] + SPREAD / 2, 6), GND_VIA_Y)
        out["tracks"].append({"net": "GND", "layer": "F.Cu", "width_mm": 0.1,
                              "points": [page(*f), page(f[0], GND_VIA_Y + SPREAD / 2), page(*v)]})
        out["vias"].append({"net": "GND", "via": VIA, "at": list(page(*v))})
    return out


# ---- areas, stiffeners, the plan ---------------------------------------------------------------------------------

def rect(x0, y0, x1, y1):
    return [page(x0, y0), page(x1, y0), page(x1, y1), page(x0, y1)]


HEAD_VIA_X = -12.4      # the head bus's west-most via, in the neck's west end: L2 east of the row stays free for the
                        # lines from the tail down to the microphone (MIC_1V8, PRIV_IND, the PDM pair)
MARK_DX = 2.3           # the silk marking east of the head's west edge, 0.5 mm off its rounded corner (CRAFT-08),
MARK_DY = -0.1          # and 0.1 mm below the head's centre line, 0.15 mm under the head bus's via (CRAFT-07)
STAIR_DX = 0.45         # the neck bus's east staircase via west of U301's centre: 0.325 mm clear of U301's ground via
SCL_DOWN_DX = 0.15       # SCL's way down past J301's pin row: this far east of pin 20 (footbus.py's via 0.7 on)
SCL_RUN_DY = 0.4        # SCL's run east under the neck's top edge: 0.3 mm to the copper edge and half a line, rounded
SDA_BRANCH_DX = -1.9    # SDA's branch via west of J302's origin: between its shell's west tab and its stubs' vias
SCL_RISE_DX = 1.3       # SCL's rise to its lane west of that branch: clear of the lanes' steps around it
HOP_CORNER_Y = -39.7    # FP_3V3's westward run past the level shifter: FP_VCI passes under it (decoupling.py)
TRUNK_Y = -42.3         # FP_3V3's trunk west to the interlock (decoupling.trunk): south of C402's ground pad


# J301 east of the tail: the low-speed lines' run east on L2 (footbus.RUN_DY), its top this far below the clock pair's
# run: half the pair, 0.45 mm (FFX-13 kept on L2 too, so the pair's plane stays whole) and half a line, rounded up; the
# supplies' bundle (supplies.py) starts FP_1V8's lane SUPPLY_RUN_DY below that top: the run's three lines, a 0.15 mm
# gap and half a 0.3 mm line
LOW_RUN_DY = 0.7
SUPPLY_RUN_DY = 0.75


def low_run_top(d):
    """The top of the low-speed lines' run east (device y), or None when the pairs need no run (J301 under the tail)."""
    if d.get("y_run") is None:
        return None
    return round(d["y_run"] - d["run_pitch"] - LOW_RUN_DY, 6)


PLANE_MARGIN = 1.0      # FFX-15: the plane kept whole this far each side of the pairs, in x
PAIR_HALF = 0.164       # half a pair: 0.15 gap and one 89 um line each side (FFX-12), rounded up
RUN_MARGIN = 0.45       # ... and, along their run east, this far north and south of it (FFX-13's spacing)


def areas(g, tip, j301, j302, u2=None, branch=None):
    tx0, tx1 = g["tail_x"]
    jx, jy = j301[0], j301[1]
    kx, ky = j302[0], j302[1]
    xs = [jx - 4.75 + 0.5 * (n - 1) for n in (14, 18)]
    fx = [finger(17, tip)[0], finger(12, tip)[0]]       # the pairs' fingers, west and east
    d = g["dsi"]
    # FFX-15: nothing on L2 under the pairs from the stiffener's end to J301 but the plane (and the twist): a margin
    # round them. Under the tail they go straight; with J301 east of the tail (spec §4.1) they run east under the
    # neck first, so the rule area follows them: down from the tail, east along the run, down to J301
    if d.get("y_run") is None:
        plane = [rect(min(xs[0], fx[0]) - PLANE_MARGIN, GND_VIA_Y - 0.3, max(xs[1], fx[1]) + PLANE_MARGIN,
                      d["y_twist"] + 0.45)]
    else:
        top = d["y_run"] + PAIR_HALF + RUN_MARGIN
        bottom = d["y_run"] - d["run_pitch"] - PAIR_HALF - RUN_MARGIN
        plane = [rect(fx[0] - PLANE_MARGIN, GND_VIA_Y - 0.3, fx[1] + PLANE_MARGIN, bottom),
                 rect(fx[0] - PLANE_MARGIN, top, xs[1] + PLANE_MARGIN, bottom),
                 rect(xs[0] - PLANE_MARGIN, top, xs[1] + PLANE_MARGIN, d["y_twist"] + 0.45)]
    plane.append(rect(xs[0] - PLANE_MARGIN, d["y_twist"] - 2 * d["twist_half"] - 0.45, xs[1] + PLANE_MARGIN,
                      jy - 0.9))
    return [
        # FFX_TAIL: the mating area, copper to outline 0.15 mm (FFX-04); FFX_CONNECTOR: the tail, each FH12 and its
        # escape, where lines reach pads at the connector's pitch (product rules)
        {"name": "FFX_TAIL", "poly": rect(tx0, tip[1], tx1, tip[1] - 2.85), "keepout": [], "layers": "all"},
        {"name": "FFX_CONNECTOR", "poly": rect(tx0, tip[1], tx1, TAIL_AREA_END), "keepout": [], "layers": "all"},
        {"name": "FFX_CONNECTOR", "poly": rect(jx - 8.1, jy + 1.6, jx + 8.1, jy - 3.1), "keepout": [],
         "layers": "all"},
        {"name": "FFX_CONNECTOR", "poly": rect(kx - 4.6, ky + 1.6, kx + 4.6, ky - 3.1), "keepout": [],
         "layers": "all"},
        # and the interlock's chip-scale land, where FP_3V3 narrows to B2 (decoupling.trunk)
        {"name": "FFX_CONNECTOR", "poly": rect(u2[0] - 0.05, u2[1] - 0.05, u2[0] + 0.45, u2[1] - 0.75), "keepout": [],
         "layers": "all"},
        # FFX_DSI_TWIST: the pairs' polarity twist, the only place DSI copper is on L2 (spec §4.1)
        {"name": "FFX_DSI_TWIST", "poly": rect(xs[0] - 0.9, g["dsi"]["y_twist"] + 0.4, xs[1] + 0.9,
                                               g["dsi"]["y_twist"] - 2 * g["dsi"]["twist_half"] - 0.4),
         "keepout": [], "layers": "all"},
    ] + [{"name": "FFX_DSI_PLANE", "poly": q, "keepout": ["tracks", "vias"], "layers": "B.Cu"} for q in plane] + (
        [] if branch is None else [
        # FFX_BRANCH: FP_3V3's 0.2 mm branch to R401 and R402 (decoupling.trunk; FFX-18)
        {"name": "FFX_BRANCH", "poly": rect(*b), "keepout": [], "layers": "F.Cu"} for b in branch])


def geometry(data, tip):
    p = data["pcb"]
    g = dict(p)
    g["tail_x"] = (round(tip[0] - 7.8, 6), round(tip[0] + 7.8, 6))
    g["tail_end_y"] = round(tip[1] - 3.5, 6)
    return g


def escapes(data, tip, pins):
    """The connector escapes (escape.py) and the hand-drawn buses from them, in route-data form, page frame, and where
    the neck bus hands the head's lines to the head bus (device frame). pins: {ref: {pad: short net}}."""
    fingers = {n: finger(n, tip) for n in range(1, 52)}
    tnets = tailnets.tail_nets(data)
    g_y_widen = data["pcb"]["neck"]["y_widen"]
    tracks, _ = escape.tail(fingers, tnets, skip=set(range(12, 18)))
    vias = []
    # every ground finger but the DSI pairs' (dsi()) and the outermost (contact 1: 0.3 mm from the tail's edge, the
    # router takes it where the neck widens) drops to L2 just past the tail's stiffener, beside its own stub's end;
    # the via steps 0.08 mm away from a used neighbour (0.38 mm centre to a 0.1 mm track: 0.175 + 0.15 + 0.05)
    for t in tracks:
        n = next((c for c, f in fingers.items()
                  if t["net"] == "GND" and tuple(t["points"][0]) == tuple(round(v, 6) for v in f)), None)
        if n is None or n == 1:
            continue
        x, y = fingers[n]
        east, west = tnets.get(n - 1), tnets.get(n + 1)      # contact numbers fall eastward
        dx = 0.0 if not (east or west) else (GND_STEP if west else -GND_STEP)
        v = (round(x + dx, 6), GND_VIA_Y)
        t["points"] = [(x, y), (x, round(GND_VIA_Y + abs(dx), 6)), v] if dx else [(x, y), v]
        vias.append({"net": "GND", "via": VIA, "at": v})
    # contact 1 (ground, 0.3 mm from the tail's edge) and contact 2 (I2C_SCL) step west past the stiffener so both keep
    # 0.3 mm to the outline (pcbway-flex) and 0.15 mm apart; contact 1 runs down to where the neck widens and drops to
    # L2 there, SCL runs east under the neck's top edge to J301's east end (footbus.py takes it under the pin row)
    for t in tracks:
        first = tuple(t["points"][0])
        if first == tuple(round(v, 6) for v in fingers[1]):
            x, y = fingers[1]
            v = (round(x - 0.05, 6), round(g_y_widen + 0.2, 6))    # in the neck's inside corner, north of SCL's turn
            t["points"] = [(x, y), (x, escape.TAIL_STUB_END), (x - 0.1, escape.TAIL_STUB_END - 0.1),
                           (x - 0.1, round(v[1] + 0.05, 6)), v]
            vias.append({"net": "GND", "via": VIA, "at": v})
        elif first == tuple(round(v, 6) for v in fingers[2]):
            x, y = fingers[2]
            t["points"] = [(x, y), (x, escape.TAIL_STUB_END), (x - 0.1, escape.TAIL_STUB_END - 0.1)]
            # J301 east of the tail: SCL runs east under the neck's top edge, north of the DSI pairs' run (FFX-13),
            # to its way down beside J301's pin 20 (footbus.py)
            jx = data["pcb"]["parts"]["J301"][0]
            xd = round(jx + FH12_PINS["J301"](20) + SCL_DOWN_DX, 6)
            if xd > x + 1.0:
                yr = round(g_y_widen - SCL_RUN_DY, 6)
                t["points"] += [(x - 0.1, round(yr + 0.25, 6)), (round(x + 0.15, 6), yr), (round(xd - 0.3, 6), yr),
                                (xd, round(yr - 0.3, 6))]
    for ref, south in (("J301", {13, 16, 19, 20}), ("J302", set())):
        x, y = data["pcb"]["parts"][ref][:2]
        nets = {int(k): v for k, v in pins[ref].items() if not v.startswith(("DSI_", "unconnected"))}
        widths = {v: STUB_W.get(v, 0.1) for v in nets.values()}
        t, v = escape.fh12((x, y), {n: FH12_PINS[ref](n) for n in nets}, nets, widths, south, VIA)
        tracks += t
        vias += v
    # the FH12-20S's four supplies go to L2 past the fan-out and run to its stubs under the west-going lines
    fan = {t["net"]: tuple(t["points"][-1]) for t in tracks
           if t["net"] in supplies.NETS and t["width_mm"] == supplies.W and t["points"][-1][1] > -36.0}
    parts = data["pcb"]["parts"]
    (jx, jy), (kx, ky), (ux, uy) = parts["J301"][:2], parts["J302"][:2], parts["U301"][:2]
    j_nets, k_nets = ({v: int(k) for k, v in pins[r].items()} for r in ("J301", "J302"))
    via_y = round(jy + decoupling.VIA_Y_OFF, 6)
    sy = {n: round(via_y + (decoupling.LEDA_UP if n == "BL_LEDA" else 0.0), 6) for n in supplies.NETS}
    for t in tracks:                                            # the stubs end at their vias
        if t["net"] in sy and t["points"][-1][1] < -40.0:
            t["points"][-1] = (t["points"][-1][0], sy[t["net"]])
    run_top = low_run_top(data["pcb"]["dsi"])
    sp = supplies.plan(fan, {n: round(jx + FH12_PINS["J301"](j_nets[n]), 6) for n in supplies.NETS}, sy,
                       None if run_top is None else round(run_top - SUPPLY_RUN_DY, 6))
    hand = [(n, "F.Cu", supplies.W, q) for n, q in sp["l1"]] + [(n, "B.Cu", supplies.W, q) for n, q in sp["l2"]]
    vias += [{"net": n, "via": VIA, "at": q} for n, q in sp["vias"]]
    # FP_3V3: under the low-speed lines on L2, then on L1 across the bundle to the level shifter's pad 1 (rotation 270)
    t3 = next(t for t in tracks if t["net"] == "FP_3V3" and t["width_mm"] == supplies.W_3V3)
    lcd_x = fingers[next(c for c, n in tnets.items() if n == "LCD_RST_N")][0]
    s3 = supplies.plan_3v3(tuple(t3["points"][-1]), round(lcd_x - 0.7, 6), (ux + 0.65, round(uy + 1.1, 6)),
                           HOP_CORNER_Y)
    hand += [(n, "F.Cu", supplies.W_3V3, q) for n, q in s3["l1"]]
    hand += [(n, "B.Cu", supplies.W_3V3, q) for n, q in s3["l2"]]
    # the display's decoupling and the level shifter's corner (decoupling.py)
    pin = lambda r, n: round((jx if r == "J301" else kx) + FH12_PINS[r](n), 6)   # noqa: E731
    dc = decoupling.plan(parts, HOP_CORNER_Y)
    hand += [(n, "F.Cu", w, q) for n, w, q in dc["l1"]] + [(n, "B.Cu", w, q) for n, w, q in dc["l2"]]
    pin6 = (pin("J302", 6), round(ky - escape.FH12_PIN_Y, 6))
    hand += [(n, "F.Cu", w, q) for n, w, q in decoupling.j302(parts, pin6)]
    band_top = data["pcb"]["neck"]["y_band"]
    hand += [(n, "F.Cu", w, q) for n, w, q in decoupling.island(parts, band_top, pin6[1])]
    hg, hg_vias = decoupling.head_ground(parts, band_top, data["pcb"])    # the head's ground return on L1
    hand += [(n, "F.Cu", w, q) for n, w, q in hg]
    hand += [(n, "F.Cu", w, q) for n, w, q in decoupling.trunk(parts, HOP_CORNER_Y, TRUNK_Y)]
    hand += [(n, "F.Cu", w, q) for n, w, q in decoupling.head_feed(parts, HOP_CORNER_Y, band_top, data["pcb"])]
    # the foot bus (footbus.py): the touch lines, the LCD reset (both sides), SDA and SCL on L2
    scl = next(tuple(t["points"][-1]) for t in tracks if t["net"] == "I2C_SCL")
    tracks = [t for t in tracks if t["net"] != "LCD_RST_1V8"]       # pin 9's stub: the foot bus draws its own
    fb = footbus.plan(geometry(data, tip), parts,
                      {n: (fingers[c][0], escape.TAIL_STUB_END) for c, n in tnets.items() if n in footbus.NETS},
                      {"x": {n: pin("J301", n) for n in (1, 7, 9)}, "pad_y": round(jy - escape.FH12_PIN_Y, 6),
                       "via_y": via_y},
                      {"x": {n: pin("J302", k_nets[n]) for n in footbus.TOUCH + ("I2C_SDA",)},
                       "stub_y": round(ky + escape.FH12_STUB_END, 6)},
                      scl,
                      next((fingers[c][0], escape.TAIL_STUB_END) for c, n in tnets.items() if n == "I2C_SDA"),
                      data["pcb"]["neck"]["y_band"], round(kx + SDA_BRANCH_DX - SCL_RISE_DX, 6), run_top)
    hand += [(n, "F.Cu", footbus.W, q) for n, q in fb["l1"]] + [(n, "B.Cu", footbus.W, q) for n, q in fb["l2"]]
    # the neck bus (neckbus.py): the microphone's and the head's lines out of the pocket and west along the neck
    stubs = {n: (fingers[c][0], escape.TAIL_STUB_END) for c, n in tnets.items() if n in neckbus.NETS}
    stubs["MIC_1V8"] = min((tuple(t["points"][-1]) for t in tracks if t["net"] == "MIC_1V8"), key=lambda q: q[1])
    ledk = next(q for n, q in sp["vias"] if n == "BL_LEDK")
    trunk_x = round(parts["C304"][0] - decoupling.TRUNK_DX, 6)
    nb = neckbus.plan(stubs, ledk, HOP_CORNER_Y, trunk_x, round(ux - STAIR_DX, 6), parts["U402"][:2],
                      parts["R402"][:2], parts["C402"][:2])
    il = interlock.plan(parts)                                  # the interlock's own wiring (interlock.py)
    hand += [(n, "F.Cu", w, q) for n, w, q in nb["l1"] + il["l1"]]
    hand += [(n, "B.Cu", w, q) for n, w, q in nb["l2"] + il["l2"]]
    tracks += [{"net": n, "layer": lay, "width_mm": w, "points": q} for n, lay, w, q in hand]
    vias += [{"net": n, "via": VIA, "at": q} for n, q in s3["vias"] + dc["vias"] + fb["vias"] + nb["vias"] + il["vias"]
                                                           + hg_vias]
    for t in tracks:
        t["points"] = [page(*q) for q in t["points"]]
    for v in vias:
        v["at"] = list(page(*v["at"]))
    return tracks, vias, nb["starts"]


def plan(data, j5301, meta=None, notes="", pins=None):
    """The board: KiCad page frame throughout. j5301: the main board's connector origin, page frame; pins: the FH12s'
    pad nets, short names ({ref: {pad: net}}), from the schematic."""
    jx, jy = j5301[0] - 100.0, 100.0 - j5301[1]
    tip = (round(jx, 6), round(jy - data["pcb"]["tail_tip_from_connector"], 6))
    g = geometry(data, tip)
    parts = data["pcb"]["parts"]
    fps = [{"ref": "J201", "at": page(*tip), "angle": 0, "side": "F"}]
    for ref, (x, y, rot, side) in sorted(parts.items()):
        fps.append({"ref": ref, "at": page(x, y), "angle": rot, "side": side})
    route = dsi(g, tip, parts["J301"])
    if pins:
        t, v, starts = escapes(data, tip, pins)
        route["tracks"] += t
        route["vias"] += v
        kx, ky = parts["J302"][:2]
        sda = {"x": round(kx + SDA_BRANCH_DX, 6), "stub": (round(kx + FH12_PINS["J302"](3), 6),
                                                          round(ky + escape.FH12_STUB_END, 6))}
        hb = headbus.plan(g, parts, (round(kx + FH12_PINS["J302"](4), 6), round(ky + escape.FH12_STUB_END, 6)),
                          east_via_x=HEAD_VIA_X, sda=sda, bus_top=data["pcb"]["neck"]["y_band"],
                          starts=starts)  # spec §4.1
        route["tracks"] += [{"net": n, "layer": "F.Cu", "width_mm": headbus.W, "points": [page(*q) for q in pts]}
                            for n, pts in hb["l1"]]
        route["tracks"] += [{"net": n, "layer": "B.Cu", "width_mm": headbus.W, "points": [page(*q) for q in pts]}
                            for n, pts in hb["tracks"]]
        route["vias"] += [{"net": n, "via": VIA, "at": list(page(*q))} for n, q in hb["vias"]]
    # the plane takes the tail too, up to its tip: the tail footprint's back-copper keep-out stops it at the
    # stiffener's end, so the ground fingers' vias just past it land in the plane
    vs = [v[:2] for v in outline_vertices(g)]
    vs[0], vs[-1] = (vs[0][0], tip[1]), (vs[-1][0], tip[1])
    zone = {"name": "GND_L2", "net": "GND", "layer": "B.Cu", "priority": 0, "poly": [page(*v) for v in vs]}
    texts = [{"text": "PROVISIONAL outline: faceplate mechanics open (spec §9)", "layer": "User.Drawings",
              "at": page(g["foot"][0], g["foot"][1] - 2.0), "size": 1.0, "justify": "left-top"},
             {"text": notes, "layer": "User.Comments", "at": page(g["foot"][0], g["foot"][1] - 5.0), "size": 0.8,
              "justify": "left-top"}]
    if meta:                    # CRAFT-20: the board's name and revision on the front silk, in the head west of the
        hx0, hy0, _, hy1 = g["head"]  # sensor, clear of the rounded corner by MARK_DX; 0.8 x 0.15 mm (CRAFT text set)
        texts.append({"text": "%s rev %s" % (meta["title"], meta["rev"]), "layer": "F.SilkS",
                      "at": page(hx0 + MARK_DX, (hy0 + hy1) / 2 + MARK_DY), "size": 0.8, "thickness": 0.15, "justify": "left"})
    st = stiffeners(g, parts)
    for s in st:
        xs = [q[0] for q in s["poly"]]
        ys = [q[1] for q in s["poly"]]
        texts.append({"text": "t=%s" % STIFF_T[s["layer"]], "layer": s["layer"],
                      "at": ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2), "size": 0.4})
    return {"title": meta or {}, "outline": outline(g), "footprints": fps, "route": route, "zones": [zone],
            "areas": areas(g, tip, parts["J301"], parts["J302"], parts["U402"],
                           decoupling.branch_area(parts, TRUNK_Y)
                           + decoupling.feed_areas(parts, data["pcb"]["neck"]["y_band"], data["pcb"])),
            "stiffeners": st,
            "texts": texts,
            "edge_keepouts": edge_keepouts(g),
            "seed": 11}
