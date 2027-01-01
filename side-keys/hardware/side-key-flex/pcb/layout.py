"""The side-key strips' geometry, in plain Python: outline, parts, locks, stiffeners, the tail and its S-bend, for the
left and the right strip, from ../strips.toml (spec: side-keys/docs/specs/side-key-flex.md).

Frame: the T1 device frame (mm, x right, y up); page() gives KiCad's page frame, seen from +z: the strip's
board-facing side (switches, nuts) is F, its rib face (the steel) is B. The tail leaves the strip's inner edge
toward the board's centre, drawn flat (developed): the S-bend's arcs are longer than their run, so the flat tail is
longer than its plan view. Nothing here is drawn by hand; change strips.toml and run build.py.
"""

from __future__ import annotations

import math
import os
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "strips.toml")
SIDES = ("left", "right")


def load(path=DATA):
    """strips.toml with the strips' geometry merged in from the case's wall-band data (strips.toml `case`)."""
    with open(path, "rb") as fh:
        d = tomllib.load(fh)
    with open(os.path.normpath(os.path.join(os.path.dirname(path), d["case"])), "rb") as fh:
        case = tomllib.load(fh)
    st, land = case["strip"], case["land"]
    c = d["common"]
    c.update(switch_x=st["switch_x_mm"], lock_x=st["lock_x_mm"], lock_hole=land["lock_hole_mm"],
             nut_envelope=land["nut_mm"], nut_to_land=land["hole_to_copper_mm"], hole_web=land["edge_web_mm"],
             nut_to_edge=land["copper_to_edge_mm"], hole_to_copper=land["hole_to_copper_mm"],
             land_pad=land["pad_mm"], land_at=land["pad_at_mm"], courtyard=land["courtyard_mm"])
    for cs in st["side"]:
        side = "left" if cs["side"] < 0 else "right"
        s = d[side]
        if len(s["switches"]) != len(cs["switch_y_mm"]):
            raise SystemExit("strips.toml [%s] lists %d switches, the case data %d" % (
                side, len(s["switches"]), len(cs["switch_y_mm"])))
        s["sign"] = cs["side"]
        s["outline_x"] = sorted(cs["side"] * v for v in cs["x_mm"])
        s["outline_y"] = list(cs["y_mm"])
        s["locks"] = list(cs["slot_y_mm"])
        for w, y in zip(s["switches"], sorted(cs["switch_y_mm"])):
            w["y"] = y
    return d


def page(x, y):
    return (round(100.0 + x, 4), round(100.0 - y, 4))


def bend(c):
    """The S-bend: two arcs of radius R through angle t each. Returns (run, rise, developed length)."""
    r, t = c["bend_radius"], math.radians(c["bend_angle"])
    return 2 * r * math.sin(t), 2 * r * (1 - math.cos(t)), 2 * r * t


def tail(d, side):
    """The tail along x from the strip's inner edge (|x| = edge) to its tip, developed: its length, the bend's span
    (from the edge, developed) and the PI stiffener's start (from the edge), all in mm along the tail."""
    c, s = d["common"], d[side]
    edge = min(abs(v) for v in s["outline_x"])
    run, rise, arc = bend(c)
    flat_before = edge - c["mouth_x"] - run          # plan-view slack between the strip's edge and the mouth
    length = (edge - c["mouth_x"]) + c["insertion"] + (arc - run)
    return {"edge": edge, "length": round(length, 4), "run": round(run, 4), "rise": round(rise, 4),
            "arc": round(arc, 4), "bend": (0.0, round(arc, 4)), "slack": round(flat_before, 4),
            "pi_start": round(length - c["insertion"], 4), "width": 3.0}




def steel_edge(d, side):
    """|x| of the steel's inner edge where the tail leaves the strip: the innermost courtyard or nut keep-out the
    steel must carry (FFX-36, spec §4) within the tail's width, else the strip's edge."""
    c, s, t = d["common"], d[side], tail(d, side)
    y0, y1 = s["tail_y"] - t["width"] / 2, s["tail_y"] + t["width"] / 2
    need = []
    cx, cy = c["courtyard"][0] / 2, c["courtyard"][1] / 2      # the land's courtyard (its x along the strip's y)
    for w in s["switches"]:
        if w["y"] - cx < y1 and w["y"] + cx > y0:
            need.append(c["switch_x"] - cy)
    k = c["nut_envelope"] / 2
    for y in s["locks"]:
        if y - k < y1 and y + k > y0:
            need.append(c["lock_x"] - k)
    return round(min(need), 4) if need else t["edge"]


def budget(d, side):
    """The tail against FFX-28 (stiffener edges bend_margin from the bend): rows (item, value, limit, pass).
    Between the steel's inner edge and the PI stiffener's start the flat tail must hold the S-bend's developed length
    and a margin each side; `mouth` is the largest connector mouth |x| that gives it."""
    c, t = d["common"], tail(d, side)
    m = c["bend_margin"]
    se = steel_edge(d, side)
    worst = round(c["mouth_x"] + c.get("mouth_tol", 0.0), 4)      # the mouth farthest out leaves the least tail
    have = (se - worst) + (t["arc"] - t["run"])                    # developed, the PI covering the insertion
    need = t["arc"] + 2 * m
    mouth = se - (need - (t["arc"] - t["run"]))
    return [("the S-bend's run fits between the strip's edge and the mouth", t["slack"], 0.0, t["slack"] >= 0),
            ("flat tail between the steel's edge and the PI's start (developed, worst mouth)", round(have, 4),
             round(need, 4), have >= need - 1e-9),
            ("largest connector mouth |x| that holds it (K1)", round(mouth, 4), worst, mouth >= worst - 1e-9)]


def lands(d, side):
    """The EVQ-P7 lands as device boxes (x0, y0, x1, y1): the land's x runs along device y once turned."""
    c, s = d["common"], d[side]
    (px, py), (pw, ph) = c["land_at"], c["land_pad"]
    out = []
    for w in s["switches"]:
        for lx in (-px, px):
            for ly in (-py, py):
                ax = c["switch_x"] - ly                     # local +y (the knob) toward the wall
                x0, x1 = sorted((s["sign"] * (ax - ph / 2), s["sign"] * (ax + ph / 2)))
                out.append((w["name"], (x0, w["y"] + lx - pw / 2, x1, w["y"] + lx + pw / 2)))
    return out


def _gap(a, b):
    """Signed gap between two boxes (x0, y0, x1, y1): the distance apart, or minus the overlap."""
    dx = max(a[0] - b[2], b[0] - a[2])
    dy = max(a[1] - b[3], b[1] - a[3])
    if dx > 0 and dy > 0:
        return (dx * dx + dy * dy) ** 0.5
    return max(dx, dy)


def lock_clearance(d, side):
    """Each lock against the switch lands and the outline (spec §6): the hole (its box) and the nut's envelope to
    the nearest land, the hole's web and the envelope's gap to the outline. Rows (item, gap, limit, pass); a negative
    gap is an overlap."""
    c, s = d["common"], d[side]
    x0, x1 = s["outline_x"]
    y0, y1 = s["outline_y"]
    rows = []
    for hx, hy in locks(d, side):
        r, k = c["lock_hole"] / 2, c["nut_envelope"] / 2
        hole, nut = (hx - r, hy - r, hx + r, hy + r), (hx - k, hy - k, hx + k, hy + k)
        for what, box, limit in (("hole", hole, c["hole_to_copper"]), ("nut envelope", nut, c["nut_to_land"])):
            gap, name = min((_gap(box, b), n) for n, b in lands(d, side))
            rows.append(("lock at y %s: %s to the %s switch's land" % (hy, what, name), round(gap, 4), limit,
                         gap >= limit - 1e-9))
        for what, box, limit in (("hole web", hole, c["hole_web"]), ("nut envelope", nut, c["nut_to_edge"])):
            gap = min(box[0] - x0, x1 - box[2], box[1] - y0, y1 - box[3])
            rows.append(("lock at y %s: %s to the outline" % (hy, what), round(gap, 4), limit, gap >= limit - 1e-9))
    return rows


def switches(d, side):
    c, s = d["common"], d[side]
    sign = s["sign"]
    # The libs land's knob points to its +y (page, down); turned so it faces the wall: -x on the left, +x on the right
    angle = 270 if sign < 0 else 90
    return [{"ref": w["ref"], "key": w["key"], "net": w["net"], "name": w["name"], "fpid": c["switch_footprint"],
             "at": (sign * c["switch_x"], w["y"]), "angle": angle, "side": "F"} for w in s["switches"]]


def locks(d, side):
    c, s = d["common"], d[side]
    return [(s["sign"] * c["lock_x"], y) for y in s["locks"]]


def outline(d, side):
    """The strip's rectangle with the tail as one polygon (device frame, counter-clockwise)."""
    s, t = d[side], tail(d, side)
    x0, x1 = s["outline_x"]
    y0, y1 = s["outline_y"]
    ty, hw = s["tail_y"], t["width"] / 2
    if s["sign"] < 0:                       # tail toward +x from x1
        tip = x1 + t["length"]
        return [(x0, y0), (x1, y0), (x1, ty - hw), (tip, ty - hw), (tip, ty + hw), (x1, ty + hw), (x1, y1), (x0, y1)]
    tip = x0 - t["length"]
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, ty + hw), (tip, ty + hw), (tip, ty - hw), (x0, ty - hw)]


def tail_part(d, side):
    """The tail footprint: origin at the tip's centre, running toward its +y (page), turned to run toward the strip."""
    c, s, t = d["common"], d[side], tail(d, side)
    sign = s["sign"]
    tip = (-t["edge"] + t["length"]) if sign < 0 else (t["edge"] - t["length"])
    return {"ref": "J201", "fpid": c["tail_footprint"], "at": (round(tip, 4), s["tail_y"]),
            "angle": 270 if sign < 0 else 90, "side": "F"}


# ---- the plan kicad_write.py draws ------------------------------------------------------------------------------
TAIL_FP_LEN = 3.5       # the tail footprint's own outline, from its tip (libs fpctail: length)
PI_LEN = 2.85           # its PI stiffener, from the tip (FFX-25)
STUB_END = 2.75         # the hand-drawn stubs and bars end here (footprint y): past the back row, inside FFX_TAIL
                        # (the PI stiffener's 2.85, the bar's half width 0.05 inside it), as the faceplate flex's
EDGE_IN = 0.1           # an outermost line steps in by this at 45 degrees past STUB_END: 0.35 to the outline, the fab's
                        # copper to outline (0.3) and a margin the router needs, outside FFX_TAIL (FFX-04's 0.15 ends);
                        # 0.1 from its neighbour's trace (the fab's track to track, 0.0762)
STUB_W = 0.1            # FFX-05: a front finger's trace between two back fingers
PADS = {"1": (1.2, 0.475), "3": (0.6, 0.475), "5": (0.0, 0.475), "7": (-0.6, 0.475), "9": (-1.2, 0.475),
        "2": (0.9, 1.475), "4": (0.3, 1.475), "6": (-0.3, 1.475), "8": (-0.9, 1.475)}   # the libs tail's contacts


def bars(contacts):
    """(net, x_from, x_to) in tail-footprint x: each run of two or more stubs of one net that are neighbours in x
    (contacts with no conductor between them do not break a run), joined at the stubs' ends."""
    line = [(PADS[p][0], n) for p, n in contacts.items() if n and not n.startswith("unconnected-")]
    out, run = [], []
    for x, n in sorted(line, reverse=True) + [(None, None)]:
        if run and n != run[-1][1]:
            if len(run) > 1:
                out.append((run[0][1], run[0][0], run[-1][0]))
            run = []
        if n is not None:
            run.append((x, n))
    return out


def local(fp, x, y):
    """A footprint-local point (page frame, footprint at fp["at"] turned fp["angle"]) in the device frame."""
    a = math.radians(fp["angle"])
    c, s = math.cos(a), math.sin(a)
    fx, fy = page(*fp["at"])
    return round(fx + x * c + y * s - 100.0, 4), round(100.0 - (fy - x * s + y * c), 4)


def bend_zone(d, side):
    """The S-bend along the tail (device frame): it starts bend_margin past the steel's edge (FFX-28); returns the
    band's |x| from and to and the gap it leaves to the PI stiffener (negative: the bend runs into it)."""
    c, t = d["common"], tail(d, side)
    x_start = t["edge"] - max(0.0, c["bend_margin"] - (steel_edge(d, side) - t["edge"]))
    x_end = x_start - t["arc"]
    pi_edge = t["edge"] - t["pi_start"]
    return round(x_start, 4), round(x_end, 4), round(x_end - pi_edge, 4)


def _seg(a, b):
    return {"kind": "segment", "start": page(*a), "end": page(*b)}


def _rect(x0, y0, x1, y1):
    return [page(x0, y0), page(x1, y0), page(x1, y1), page(x0, y1)]


LANE_GAP = 0.25         # a switch line's lane centre to the signal lands' inner edge: half the trace and 0.2, the fab's SMD pad
                        # to track (0.15) and a margin
LANE_PITCH = 0.25       # lane to lane: a 0.1 trace and the router profile's 0.15 clearance
TURN_IN = 0.1           # a line turns this far past the strip's inner edge: 0.35 from the tail's corner at 45 degrees
TURN_STEP = 0.2         # each further line in one direction turns this much later, so the 45-degree runs keep apart


def lines(d, side, ends):
    """The switch lines from the tail's stub ends to the signal lands (device frame), drawn here: the router's edge
    band leaves no room for them along the 3.0 mm tail. ends: {net: (x, y)} each line's stub end. A line runs along
    the tail at its y, turns 45 degrees into its lane beside the signal lands past the strip's inner edge, and runs
    along y to its switch's nearer signal land. Lines going the same way take lanes in order: the one nearest the
    tail's edge in that direction turns first and takes the lane farthest from the lands. {net: [(x, y), ...]}."""
    c, s = d["common"], d[side]
    sign = s["sign"]
    edge = min(abs(v) for v in s["outline_x"])                    # the strip's inner edge, where the tail joins
    px = c["switch_x"] - c["land_at"][1]                          # the signal lands' centre |x| (pad "1", inner)
    inner = px - c["land_pad"][1] / 2                             # their inner edge
    goal = {}
    for w in s["switches"]:
        if w["net"] in ends:
            ys = ends[w["net"]][1]
            goal[w["net"]] = min((w["y"] - c["land_at"][0], w["y"] + c["land_at"][0]), key=lambda y: abs(y - ys))
    out = {}
    for up in (True, False):
        group = sorted((n for n in goal if (goal[n] > ends[n][1]) == up), key=lambda n: ends[n][1], reverse=up)
        for rank, n in enumerate(group):
            xs, ys = ends[n]
            yt = goal[n]
            lane = inner - LANE_GAP - LANE_PITCH * (len(group) - 1 - rank)
            turn = edge + TURN_IN + TURN_STEP * rank
            run = min(lane - turn, abs(yt - ys))
            dy = run if up else -run
            pts = [(abs(xs), ys), (turn, ys), (turn + run, ys + dy)]
            if abs(pts[-1][1] - yt) > 1e-9:
                pts += [(lane, ys + dy), (lane, yt)] if run < lane - turn - 1e-9 else [(lane, yt)]
            pts.append((px, yt))
            clean = [pts[0]] + [q for a, q in zip(pts, pts[1:]) if abs(q[0] - a[0]) > 1e-9 or abs(q[1] - a[1]) > 1e-9]
            out[n] = [(sign * x, y) for x, y in clean]
    return out


# The strip nut (case/strip-nut: a tapped plate, t1 case ADR 0009 item 6) on its land at every lock. The land is
# an unplated hole at the lock hole with front copper over the nut's envelope up to the hole's edge (drilled through
# the flex and the steel after bonding), the mask as the copper. The paste keeps NUT_PASTE_BACK back from the hole so
# no solder wicks into the thread (the assembly check: an M1.6 screw runs in by hand), NUT_PASTE_IN inside the land,
# in four apertures split by NUT_VENT gaps on the axes so the flux vents. All three are design choices.
NUT_LIB = "Side_Key_Flex"
NUT_FP = "StripNut_Land"
NUT_MODEL = "${KIPRJMOD}/../../../../case/export/t1-strip-nut.step"   # its frame: thread axis, soldered face
NUT_PASTE_BACK = 0.2
NUT_PASTE_IN = 0.05
NUT_VENT = 0.3
NUT_COURT = 0.04        # the courtyard past the land: the end switch's courtyard is 0.05 beyond it (spec §6)
ARC_STEPS = 8


def nut_paste(d):
    """The four paste apertures, footprint frame (mm): each a land's quadrant from the vent gaps, outside the circle
    NUT_PASTE_BACK past the hole, NUT_PASTE_IN inside the land's edge."""
    c = d["common"]
    k = c["nut_envelope"] / 2 - NUT_PASTE_IN
    r = c["lock_hole"] / 2 + NUT_PASTE_BACK
    g = NUT_VENT / 2
    a0, a1 = math.asin(g / r), math.pi / 2 - math.asin(g / r)
    ro = r + 1e-4                                         # the 0.1 um grid never rounds a point inside the circle
    arc = [(ro * math.cos(a0 + (a1 - a0) * i / ARC_STEPS), ro * math.sin(a0 + (a1 - a0) * i / ARC_STEPS))
           for i in range(ARC_STEPS + 1)]
    quad = arc[::-1] + [(g, k), (k, k), (k, g)]          # from the arc's top end round the outer corner
    out = []
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        out.append([(r4(sx * x), r4(sy * y)) for x, y in quad])
    return out


def nut_refs(d, side):
    """The nuts' references, numbered in the switches' sheet block (SW69xx -> H6901, H6902), as the schematic's."""
    block = d[side]["switches"][0]["ref"][2:4]
    return ["H%s%02d" % (block, i) for i in range(1, len(locks(d, side)) + 1)]


def r4(v):
    return round(v + 0.0, 4)


def nut_footprint(d):
    """The nut's land as a footprint (KiCad 10 text): the unplated hole with its front copper, the paste apertures,
    a courtyard NUT_COURT past the land, the fab outline of the plate and its model."""
    c = d["common"]
    e, h = c["nut_envelope"], c["lock_hole"]
    k, kc = e / 2, r4(e / 2 + NUT_COURT)
    lines = ['(footprint "%s"' % NUT_FP, '\t(version 20241229)', '\t(generator "opendap_t1_side_key_flex")',
             '\t(layer "F.Cu")',
             '\t(descr "Strip nut land: case/strip-nut tapped plate %g mm square, M1.6, on an unplated %g mm hole '
             'with front copper to its edge")' % (e, h), '\t(attr smd)',
             '\t(property "Reference" "REF**" (at 0 -2.2 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) '
             '(thickness 0.15))))',
             '\t(property "Value" "%s" (at 0 2.2 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.15))))'
             % NUT_FP,
             '\t(fp_rect (start %s %s) (end %s %s) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))'
             % (-kc, -kc, kc, kc),
             '\t(fp_rect (start %s %s) (end %s %s) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"))'
             % (-k, -k, k, k),
             '\t(pad "" np_thru_hole rect (at 0 0) (size %s %s) (drill %s) (layers "F.Cu" "F.Mask"))' % (e, e, h)]
    for poly in nut_paste(d):
        ax = r4(sum(p[0] for p in poly[-3:]) / 3)
        ay = r4(sum(p[1] for p in poly[-3:]) / 3)
        pts = " ".join("(xy %s %s)" % (r4(x - ax), r4(y - ay)) for x, y in poly)
        lines.append('\t(pad "" smd custom (at %s %s) (size 0.05 0.05) (layers "F.Paste") (options (clearance '
                     'outline) (anchor rect)) (primitives (gr_poly (pts %s) (width 0) (fill yes))))' % (ax, ay, pts))
    lines.append('\t(model "%s" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))' % NUT_MODEL)
    lines.append(")")
    return "\n".join(lines) + "\n"


def plan(d, side, meta, notes, contacts):
    """The board kicad_write.py writes: outline and lock holes, parts, the tail's stubs, the L2 plane, rule areas,
    bend lines and stiffeners (page frame). `contacts` maps the tail's pads to their nets (the schematic's)."""
    c, s, t = d["common"], d[side], tail(d, side)
    sign = s["sign"]
    j = tail_part(d, side)
    poly = outline(d, side)
    root = t["length"] - TAIL_FP_LEN                           # where the footprint's own outline takes over
    tip_x = j["at"][0]
    cut = tip_x + sign * TAIL_FP_LEN                           # |x| where the board's outline meets the footprint's
    edges = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if abs(a[0] - b[0]) < 1e-9 and abs(a[0] - tip_x) < 1e-9:
            continue                                           # the tip: the footprint's
        if abs(a[1] - b[1]) < 1e-9 and (abs(a[0] - tip_x) < 1e-9 or abs(b[0] - tip_x) < 1e-9):
            a, b = [(cut, p[1]) if abs(p[0] - tip_x) < 1e-9 else p for p in (a, b)]
        edges.append(_seg(a, b))
    assert root >= 0
    fps = [{"ref": w["ref"], "at": page(*w["at"]), "angle": w["angle"], "side": "F"} for w in switches(d, side)]
    fps.append({"ref": j["ref"], "at": page(*j["at"]), "angle": j["angle"], "side": "F"})
    for ref, p in zip(nut_refs(d, side), locks(d, side)):     # the strip nuts: the lock hole is their land's NPTH
        fps.append({"ref": ref, "at": page(*p), "angle": 0, "side": "F"})
    tracks, ends = [], {}
    for pad, net in sorted(contacts.items()):
        if not net or net.startswith("unconnected-"):
            continue
        x, y = PADS[pad]
        pts = [(x, y), (x, STUB_END)]
        if abs(x) >= max(abs(v[0]) for v in PADS.values()) - 1e-9 and not any(b[0] == net for b in bars(contacts)):
            xi = x - math.copysign(EDGE_IN, x)
            pts.append((xi, STUB_END + EDGE_IN))
        tracks.append({"net": net, "layer": "F.Cu", "width_mm": STUB_W, "points": [page(*local(j, *q)) for q in pts]})
        ends[net.lstrip("/")] = (net, local(j, *pts[-1]))
    for n, pts in lines(d, side, {k: v[1] for k, v in ends.items()}).items():
        tracks.append({"net": ends[n][0], "layer": "F.Cu", "width_mm": STUB_W, "points": [page(*q) for q in pts]})
    for net, x0_, x1_ in bars(contacts):                          # a net's stubs with no other line between: one bar
        tracks.append({"net": net, "layer": "F.Cu", "width_mm": STUB_W,
                       "points": [page(*local(j, x0_, STUB_END)), page(*local(j, x1_, STUB_END))]})
    x0, x1 = s["outline_x"]
    y0, y1 = s["outline_y"]
    full = [page(*q) for q in poly]
    zones = [{"layer": "B.Cu", "net": "GND", "poly": full, "priority": 0, "name": "L2_GND"}]
    ftail = [page(*local(j, x, y)) for x, y in ((-1.5, 0), (1.5, 0), (1.5, PI_LEN), (-1.5, PI_LEN))]
    bs, be, _ = bend_zone(d, side)
    hw = t["width"] / 2
    ty = s["tail_y"]
    mid = (bs + be) / 2                                        # the S-bend's two arcs, each its own bend (CRAFT-204):
    arcs = [(bs, mid), (mid, be)]                              # static, installed once (S)
    areas = [{"name": "FFX_TAIL", "layers": "all", "keepout": [], "poly": ftail}]
    for i, (a0, a1) in enumerate(arcs, 1):
        areas.append({"name": "BEND%d_R%g_A%g_S" % (i, c["bend_radius"], c["bend_angle"]), "layers": "all",
                      "keepout": [], "poly": _rect(sign * a0, ty - hw - 0.5, sign * a1, ty + hw + 0.5)})
    se = steel_edge(d, side)
    inner = x1 if sign < 0 else x0
    outer = x0 if sign < 0 else x1
    steel = [(outer, y0), (outer, y1), (inner, y1), (inner, ty + hw), (sign * se, ty + hw), (sign * se, ty - hw),
             (inner, ty - hw), (inner, y0)]
    stiff = [{"layer": "B.Stiffener.Steel", "poly": [page(*q) for q in steel]}]
    bl = [(page(sign * (a0 + a1) / 2, ty - hw), page(sign * (a0 + a1) / 2, ty + hw)) for a0, a1 in arcs]   # each arc's axis
    texts = []
    if meta:                          # CRAFT-20, on the back silk: the front is all switch lands (fab notes)
        ly = sum(s["locks"]) / len(s["locks"])              # between the two lock holes: name and revision on two
        texts.append({"text": "${TITLE}\n${REVISION}", "at": page(sign * 27.9, ly), "layer": "B.SilkS",  # lines
                      "size": 1.0, "thickness": 0.15, "angle": 90})
    if notes:
        texts.append({"text": notes, "at": page(sign * 45.0, y1), "layer": "User.Comments", "size": 1.0,
                      "justify": "left-top"})
    return {"title": meta or {"title": "", "rev": "", "date": ""}, "outline": edges, "footprints": fps,
            "route": {"tracks": tracks, "vias": [], "lengths": {}}, "zones": zones, "areas": areas,
            "stiffeners": stiff, "bend_lines": [[list(a), list(b)] for a, b in bl], "texts": texts, "seed": 23}
