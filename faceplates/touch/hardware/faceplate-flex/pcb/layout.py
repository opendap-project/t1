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
import mic  # noqa: E402  the microphone's coverlay window and lands
import neckbus  # noqa: E402  the low-speed lines out of the tail's pocket
import interlock  # noqa: E402  the microphone interlock's own wiring
from outline import outline, outline_vertices  # noqa: E402,F401  the board's edge

DSI_W = 0.089            # FFX-12: drawn width on L1
DSI_GAP = 0.150          # FFX-12
VIA = "flex"             # route profile: 0.15 / 0.35 mm (pcbway-flex v2)
VIA_PAD = 0.35
L1_L2 = 0.089            # via barrel, L1 to L2: 65 um dielectric and one finished copper (stackup.toml), mm
GND_STEP = 0.08         # a tail ground via steps this far from a used neighbour finger
GND_VIA_Y = -34.6        # the ground fingers' vias: past the tail's back-copper keep-out (device y -34.15)
BUMP_FLAT = 0.2
EDGE_BAND = 0.2         # router keep-out strip along the outline (edge_keepouts)
SPREAD = 0.075           # a 45-degree step of at least 0.1 mm (CRAFT-47)
TAIL_AREA_END = -35.45   # the tail's FFX_CONNECTOR: the stubs and the supply fan-out (escape.py)
FH12_PINS = {"J301": lambda n: -4.75 + 0.5 * (n - 1), "J302": lambda n: -1.25 + 0.5 * (n - 1)}
STUB_W = {"FP_3V3": 0.5, "FP_1V8": 0.3, "FP_VCI": 0.3, "BL_LEDK": 0.3, "BL_LEDA": 0.3, "MIC_1V8": 0.2}
STIFF_T = {"B.Stiffener.FR4": 0.2, "F.Stiffener.PI": 0.1}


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


def dsi_pair(name, fp, fn, pin_p, pin_n, pad_y, yt, half, pair_extra=0.0, away=1):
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
    # coupled: over to J301's pin centre, then down to the twist
    c = [(xc0, yj), (xc0, yj - 0.2), (xc1, round(yj - 0.2 - abs(xc1 - xc0), 6)), (xc1, yt + half + 0.3)]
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

    def run(name, f, p, extra=0.0):
        return dsi_pair(name, finger(f[0], tip), finger(f[1], tip), pin(p[0]), pin(p[1]), pad_y, d["y_twist"],
                        d["twist_half"], extra, away[name])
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
STAIR_DX = 0.45         # the neck bus's east staircase via west of U301's centre: 0.325 mm clear of U301's ground via
SDA_BRANCH_DX = -1.9    # SDA's branch via west of J302's origin: between its shell's west tab and its stubs' vias
SCL_RISE_DX = 1.3       # SCL's rise to its lane west of that branch: clear of the lanes' steps around it
HOP_CORNER_Y = -39.7    # FP_3V3's westward run past the level shifter: FP_VCI passes under it (decoupling.py)
MIC_WINDOW, MIC_LANDS = mic.WINDOW, mic.LANDS


def areas(g, tip, j301, j302, mk=None, u2=None, branch=None):
    tx0, tx1 = g["tail_x"]
    jx, jy = j301[0], j301[1]
    kx, ky = j302[0], j302[1]
    xs = [jx - 4.75 + 0.5 * (n - 1) for n in (14, 18)]
    fx = [finger(17, tip)[0], finger(12, tip)[0]]       # the pairs' fingers, west and east
    yt0 = g["dsi"]["y_twist"] + 0.4
    yt1 = g["dsi"]["y_twist"] - 2 * g["dsi"]["twist_half"] - 0.4
    east0, east1 = min(xs[0], fx[0]) - 1.0, g["foot"][2]
    # FFX-15: no L2 track east of the pairs' west edge from the tail to J301's pins (but the twist), so I2C_SCL, the
    # only line east of the pairs at the tail, crosses under J301's pin row and not under the pairs (spec §4.1)
    l2_east = [{"name": "FFX_L2_EAST", "poly": rect(east0, tip[1] - 2.85, east1, yt0), "keepout": ["tracks"],
                "layers": "B.Cu"},
               {"name": "FFX_L2_EAST", "poly": rect(east0, yt1, east1, jy - 0.9), "keepout": ["tracks"],
                "layers": "B.Cu"}]
    return l2_east + [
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
        # FFX-15: nothing on L2 under the pairs from the stiffener's end to J301 but the plane (and the twist)
        {"name": "FFX_DSI_PLANE", "poly": rect(min(xs[0], fx[0]) - 1.0, GND_VIA_Y - 0.3, max(xs[1], fx[1]) + 1.0,
                                               g["dsi"]["y_twist"] + 0.45),
         "keepout": ["tracks", "vias"], "layers": "B.Cu"},
        {"name": "FFX_DSI_PLANE", "poly": rect(xs[0] - 1.0, g["dsi"]["y_twist"] - 2 * g["dsi"]["twist_half"] - 0.45,
                                               xs[1] + 1.0, jy - 0.9), "keepout": ["tracks", "vias"],
         "layers": "B.Cu"},
    ] + ([] if mk is None else [
        {"name": "FFX_MIC_WINDOW", "poly": rect(mk[0] - MIC_WINDOW[0], mk[1] - MIC_WINDOW[1],
                                                mk[0] + MIC_WINDOW[0], mk[1] + MIC_WINDOW[1]),
         "keepout": ["zonefills"], "layers": "B.Cu"}]) + ([] if branch is None else [
        # FFX_BRANCH: FP_3V3's 0.2 mm branch to R401 and R402 (decoupling.trunk; FFX-18)
        {"name": "FFX_BRANCH", "poly": rect(*b), "keepout": [], "layers": "F.Cu"} for b in branch])


def stiffeners(g, parts):
    """FFX-26, FFX-27: FR-4 behind the foot's and the head's parts; a PI window stiffener in front of the
    microphone, which is on the back, open over its port (FFX-27). The tail's PI stiffener is the footprint's."""
    fx0, fy0, fx1, fy1 = g["foot"]
    hx0, hy0, hx1, hy1 = g["head"]
    mx, my = parts["MK401"][0], parts["MK401"][1]
    win = (mx - 2.1, mx + 2.1)                           # no FR-4 behind the microphone (on the back) ...
    m = 0.3
    out = []
    for x0, x1 in ((fx0 + m, win[0]), (win[1], fx1 - m)):
        out.append({"layer": "B.Stiffener.FR4", "poly": rect(x0, fy0 + m, x1, fy1 - m)})
    out.append({"layer": "B.Stiffener.FR4", "poly": rect(hx0 + m, hy0 + m, hx1 - m, hy1 - m)})
    port = (mx, my - 0.68)          # ... PI in front of it, open over the bottom port: the footprint's 0.8 mm NPTH
    pi = (mx - 1.9, my - 2.0, mx + 1.9, my + 1.4)       # at local y -0.68, mirrored on the back
    for x0, x1 in ((pi[0], port[0] - 0.6), (port[0] + 0.6, pi[2])):
        out.append({"layer": "F.Stiffener.PI", "poly": rect(x0, pi[1], x1, pi[3])})
    return out


def edge_keepouts(g, band=EDGE_BAND):
    """Keep-out strips inside the outline for the router (odw route has no copper-to-outline rule): a strip `band`
    wide along each edge, and a square at each outer corner over its fillet; with the router's 0.15 mm clearance a
    line keeps the fab's 0.30 mm to the outline (pcbway-flex). Page frame."""
    vs = outline_vertices(g)
    out = []
    for a, b in zip(vs, vs[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy)
        nx, ny = dy / ln * band, -dx / ln * band          # clockwise outline: the inside is to the right
        out.append([page(*a), page(*b), page(b[0] + nx, b[1] + ny), page(a[0] + nx, a[1] + ny)])
    for i in range(1, len(vs) - 1):
        p, v, q = vs[i - 1], vs[i], vs[i + 1]
        if (v[0] - p[0]) * (q[1] - v[1]) - (v[1] - p[1]) * (q[0] - v[0]) < 0:
            r = g["outer_radius"] + band
            out.append(rect(v[0] - r, v[1] - r, v[0] + r, v[1] + r))
    return out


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
    # L2 there, SCL goes on to J301's east end (the router; FFX_L2_EAST keeps it off L2 until J301's pin row)
    for t in tracks:
        first = tuple(t["points"][0])
        if first == tuple(round(v, 6) for v in fingers[1]):
            x, y = fingers[1]
            v = (round(x + 0.3, 6), round(g_y_widen - 0.85, 6))
            t["points"] = [(x, y), (x, escape.TAIL_STUB_END), (x - 0.1, escape.TAIL_STUB_END - 0.1),
                           (x - 0.1, round(v[1] + 0.4, 6)), v]
            vias.append({"net": "GND", "via": VIA, "at": v})
        elif first == tuple(round(v, 6) for v in fingers[2]):
            x, y = fingers[2]
            t["points"] = [(x, y), (x, escape.TAIL_STUB_END), (x - 0.1, escape.TAIL_STUB_END - 0.1)]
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
    sp = supplies.plan(fan, {n: round(jx + FH12_PINS["J301"](j_nets[n]), 6) for n in supplies.NETS}, sy)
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
    dc = decoupling.plan(parts, {n: q[1][0] + q[1][1] for n, q in sp["l2"]}, (pin("J301", 7), via_y),
                         HOP_CORNER_Y)
    hand += [(n, "F.Cu", w, q) for n, w, q in dc["l1"]] + [(n, "B.Cu", w, q) for n, w, q in dc["l2"]]
    pin6 = (pin("J302", 6), round(ky - escape.FH12_PIN_Y, 6))
    hand += [(n, "F.Cu", w, q) for n, w, q in decoupling.j302(parts, pin6)]
    hand += [(n, "F.Cu", w, q) for n, w, q in decoupling.island(parts, data["pcb"]["neck"]["y_band"], pin6[1])]
    mk_land_y = parts["MK401"][1] + MIC_LANDS[1][1]
    hand += [(n, "F.Cu", w, q) for n, w, q in decoupling.trunk(parts, HOP_CORNER_Y, mk_land_y)]
    arm = (data["pcb"]["arm"][0], data["pcb"]["arm"][2])
    hand += [(n, "F.Cu", w, q) for n, w, q in decoupling.head_feed(parts, HOP_CORNER_Y, data["pcb"]["neck"]["y_band"],
                                                                  arm)]
    # the foot bus (footbus.py): the touch lines, the LCD reset (both sides), SDA and SCL on L2
    mx, my = parts["MK401"][:2]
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
                      data["pcb"]["neck"]["y_band"], round(kx + SDA_BRANCH_DX - SCL_RISE_DX, 6))
    hand += [(n, "F.Cu", footbus.W, q) for n, q in fb["l1"]] + [(n, "B.Cu", footbus.W, q) for n, q in fb["l2"]]
    # the neck bus (neckbus.py): the microphone's and the head's lines out of the pocket and west along the neck
    stubs = {n: (fingers[c][0], escape.TAIL_STUB_END) for c, n in tnets.items() if n in neckbus.NETS}
    stubs["MIC_1V8"] = min((tuple(t["points"][-1]) for t in tracks if t["net"] == "MIC_1V8"), key=lambda q: q[1])
    ledk = next(q for n, q in sp["vias"] if n == "BL_LEDK")
    trunk_x = round(parts["C304"][0] - decoupling.TRUNK_DX, 6)
    nb = neckbus.plan(stubs, ledk, HOP_CORNER_Y, trunk_x, round(ux - STAIR_DX, 6),
                      {n: (round(mx + MIC_LANDS[k][0], 6), round(my + MIC_LANDS[k][1], 6))
                       for n, k in (("PDM_DATA", 1), ("PDM_CLK", 3))}, parts["U402"][:2], parts["R402"][:2],
                      parts["C402"][:2])
    il = interlock.plan(parts)                                  # the interlock's own wiring (interlock.py)
    hand += [(n, "F.Cu", w, q) for n, w, q in nb["l1"] + il["l1"]]
    hand += [(n, "B.Cu", w, q) for n, w, q in nb["l2"] + il["l2"]]
    tracks += [{"net": n, "layer": lay, "width_mm": w, "points": q} for n, lay, w, q in hand]
    vias += [{"net": n, "via": VIA, "at": q} for n, q in s3["vias"] + dc["vias"] + fb["vias"] + nb["vias"] + il["vias"]]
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
        route["tracks"] += t + [dict(m, points=[page(*q) for q in m["points"]]) for m in mic.ground(parts["MK401"])]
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
    vs = outline_vertices(g)
    vs[0], vs[-1] = (vs[0][0], tip[1]), (vs[-1][0], tip[1])
    zone = {"name": "GND_L2", "net": "GND", "layer": "B.Cu", "priority": 0, "poly": [page(*v) for v in vs]}
    texts = [{"text": "PROVISIONAL outline: faceplate mechanics open (spec §9)", "layer": "User.Drawings",
              "at": page(g["foot"][0], g["foot"][1] - 2.0), "size": 1.0, "justify": "left-top"},
             {"text": notes, "layer": "User.Comments", "at": page(g["foot"][0], g["foot"][1] - 5.0), "size": 0.8,
              "justify": "left-top"}]
    st = stiffeners(g, parts)
    for s in st:
        xs = [q[0] for q in s["poly"]]
        ys = [q[1] for q in s["poly"]]
        texts.append({"text": "t=%s" % STIFF_T[s["layer"]], "layer": s["layer"],
                      "at": ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2), "size": 0.4})
    return {"title": meta or {}, "outline": outline(g), "footprints": fps, "route": route, "zones": [zone],
            "areas": areas(g, tip, parts["J301"], parts["J302"], parts["MK401"], parts["U402"],
                           decoupling.branch_area(parts, parts["MK401"][1] + MIC_LANDS[1][1])), "stiffeners": st,
            "texts": texts,
            "edge_keepouts": edge_keepouts(g),
            "seed": 11}
