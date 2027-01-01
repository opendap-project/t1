"""The side-key strips' geometry, in plain Python: outline, parts, locks, stiffeners, the tail and its S-bend, for the
left and the right strip, from ../strips.toml (spec: board/docs/specs/side-key-flex.md).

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
    with open(path, "rb") as fh:
        return tomllib.load(fh)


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


SWITCH_COURTYARD = (2.75, 1.7)    # the libs EVQ-P7 land's courtyard half sizes (its x, its y toward the knob)


def steel_edge(d, side):
    """|x| of the steel's inner edge where the tail leaves the strip: the innermost courtyard or nut keep-out the
    steel must carry (FFX-36, spec §4) within the tail's width, else the strip's edge."""
    c, s, t = d["common"], d[side], tail(d, side)
    y0, y1 = s["tail_y"] - t["width"] / 2, s["tail_y"] + t["width"] / 2
    need = []
    for w in s["switches"]:
        if w["y"] - SWITCH_COURTYARD[0] < y1 and w["y"] + SWITCH_COURTYARD[0] > y0:
            need.append(c["switch_x"] - SWITCH_COURTYARD[1])
    k = c["nut_keepout"] / 2
    for ys, ry, rx in ((s["locks"], k, k), (s["locator"], c["locator_slot"][1] / 2, c["locator_slot"][0] / 2)):
        for y in ys:
            if y - ry < y1 and y + ry > y0:
                need.append(c["lock_x"] - rx)
    return round(min(need), 4) if need else t["edge"]


def budget(d, side):
    """The tail against FFX-28 (stiffener edges bend_margin from the bend): rows (item, value, limit, pass).
    Between the steel's inner edge and the PI stiffener's start the flat tail must hold the S-bend's developed length
    and a margin each side; `mouth` is the largest connector mouth |x| that gives it."""
    c, t = d["common"], tail(d, side)
    m = c["bend_margin"]
    se = steel_edge(d, side)
    have = (se - c["mouth_x"]) + c["insertion"] + (t["arc"] - t["run"]) - c["insertion"]   # PI covers the insertion
    need = t["arc"] + 2 * m
    mouth = se - (need - (t["arc"] - t["run"]))
    return [("the S-bend's run fits between the strip's edge and the mouth", t["slack"], 0.0, t["slack"] >= 0),
            ("flat tail between the steel's edge and the PI's start (developed)", round(have, 4), round(need, 4),
             have >= need - 1e-9),
            ("largest connector mouth |x| that holds it (K1)", round(mouth, 4), c["mouth_x"], mouth >= c["mouth_x"])]


LAND = {"x": 1.8, "y": 0.725, "w": 1.4, "h": 1.05}    # the libs EVQ-P7 lands (local: x along the body, y to the knob)
HOLE_TO_COPPER = 0.3                                  # pcbway-flex "Hole to copper" (PROVISIONAL), the fab set's


def lands(d, side):
    """The EVQ-P7 lands as device boxes (x0, y0, x1, y1): the land's x runs along device y once turned."""
    c, s = d["common"], d[side]
    out = []
    for w in s["switches"]:
        for lx in (-LAND["x"], LAND["x"]):
            for ly in (-LAND["y"], LAND["y"]):
                ax = c["switch_x"] - ly                     # local +y (the knob) toward the wall
                x0, x1 = sorted((s["sign"] * (ax - LAND["h"] / 2), s["sign"] * (ax + LAND["h"] / 2)))
                out.append((w["name"], (x0, w["y"] + lx - LAND["w"] / 2, x1, w["y"] + lx + LAND["w"] / 2)))
    return out


def lock_clearance(d, side):
    """Each lock hole and locating slot against the nearest switch land: rows (item, gap, limit, pass); a negative
    gap is an overlap."""
    c = d["common"]
    holes = [("lock hole at y %s" % p[1], p, c["lock_hole"] / 2, c["lock_hole"] / 2) for p in locks(d, side)]
    holes += [("locating slot at y %s" % p[1], p, c["locator_slot"][0] / 2, c["locator_slot"][1] / 2)
              for p in locators(d, side)]
    rows = []
    for item, (hx, hy), rx, ry in holes:
        best = None
        for name, (x0, y0, x1, y1) in lands(d, side):
            dx = max(x0 - (hx + rx), (hx - rx) - x1)
            dy = max(y0 - (hy + ry), (hy - ry) - y1)
            gap = max(dx, dy) if (dx < 0 or dy < 0) and not (dx > 0 and dy > 0) else (dx * dx + dy * dy) ** 0.5
            if best is None or gap < best[0]:
                best = (gap, name)
        rows.append(("%s to the %s switch's land" % (item, best[1]), round(best[0], 4), HOLE_TO_COPPER,
                     best[0] >= HOLE_TO_COPPER - 1e-9))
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


def locators(d, side):
    c, s = d["common"], d[side]
    return [(s["sign"] * c["lock_x"], y) for y in s["locator"]]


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
STUB_END = 3.0          # the hand-drawn stubs end here (footprint y), past the back row and the PI stiffener
STUB_W = 0.1            # FFX-05: a front finger's trace between two back fingers
PADS = {"1": (1.2, 0.475), "3": (0.6, 0.475), "5": (0.0, 0.475), "7": (-0.6, 0.475), "9": (-1.2, 0.475),
        "2": (0.9, 1.475), "4": (0.3, 1.475), "6": (-0.3, 1.475), "8": (-0.9, 1.475)}   # the libs tail's contacts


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
    r = c["lock_hole"] / 2
    for p in locks(d, side):
        edges.append({"kind": "circle", "centre": page(*p), "radius": r})
    sl, sw = c["locator_slot"]
    for p in locators(d, side):                                # a slot along x: two arcs and two lines
        hx, hw = sl / 2 - sw / 2, sw / 2
        x0, x1 = p[0] - hx, p[0] + hx
        edges += [_seg((x0, p[1] - hw), (x1, p[1] - hw)), _seg((x1, p[1] + hw), (x0, p[1] + hw)),
                  {"kind": "arc", "start": page(x1, p[1] - hw), "mid": page(x1 + hw, p[1]), "end": page(x1, p[1] + hw)},
                  {"kind": "arc", "start": page(x0, p[1] + hw), "mid": page(x0 - hw, p[1]), "end": page(x0, p[1] - hw)}]
    fps = [{"ref": w["ref"], "at": page(*w["at"]), "angle": w["angle"], "side": "F"} for w in switches(d, side)]
    fps.append({"ref": j["ref"], "at": page(*j["at"]), "angle": j["angle"], "side": "F"})
    tracks = []
    for pad, net in sorted(contacts.items()):
        if not net or net.startswith("unconnected-"):
            continue
        x, y = PADS[pad]
        tracks.append({"net": net, "layer": "F.Cu", "width_mm": STUB_W,
                       "points": [page(*local(j, x, y)), page(*local(j, x, STUB_END))]})
    x0, x1 = s["outline_x"]
    y0, y1 = s["outline_y"]
    full = [page(*q) for q in poly]
    zones = [{"layer": "B.Cu", "net": "GND", "poly": full, "priority": 0, "name": "L2_GND"}]
    ftail = [page(*local(j, x, y)) for x, y in ((-1.5, 0), (1.5, 0), (1.5, PI_LEN), (-1.5, PI_LEN))]
    bs, be, _ = bend_zone(d, side)
    hw = t["width"] / 2
    ty = s["tail_y"]
    bend = _rect(sign * bs, ty - hw - 0.5, sign * be, ty + hw + 0.5)
    areas = [{"name": "FFX_TAIL", "layers": "all", "keepout": [], "poly": ftail},
             {"name": "BEND_TAIL", "layers": "all", "keepout": [], "poly": bend}]
    for p in locks(d, side):                                   # OPEN: the nut's land (no part read, spec §6)
        k = c["nut_keepout"] / 2
        ring = [page(p[0] + k * math.cos(i * math.pi / 12), p[1] + k * math.sin(i * math.pi / 12)) for i in range(24)]
        areas.append({"name": "OPEN_NUT_LAND", "layers": "F.Cu", "keepout": ["tracks", "vias", "pads", "zonefills"],
                      "poly": ring})
    se = steel_edge(d, side)
    inner = x1 if sign < 0 else x0
    outer = x0 if sign < 0 else x1
    steel = [(outer, y0), (outer, y1), (inner, y1), (inner, ty + hw), (sign * se, ty + hw), (sign * se, ty - hw),
             (inner, ty - hw), (inner, y0)]
    stiff = [{"layer": "B.Stiffener.Steel", "poly": [page(*q) for q in steel]}]
    bl = [(page(sign * bs, ty - hw), page(sign * bs, ty + hw)), (page(sign * be, ty - hw), page(sign * be, ty + hw))]
    texts = []
    if meta:                          # CRAFT-20, on the back silk: the front is all switch lands (fab notes)
        texts.append({"text": "${TITLE} ${REVISION}", "at": page(sign * 27.9, (y0 + y1) / 2), "layer": "B.SilkS",
                      "size": 1.0, "thickness": 0.15, "angle": 90})
    if notes:
        texts.append({"text": notes, "at": page(sign * 45.0, y1), "layer": "User.Comments", "size": 1.0,
                      "justify": "left-top"})
    return {"title": meta or {"title": "", "rev": "", "date": ""}, "outline": edges, "footprints": fps,
            "route": {"tracks": tracks, "vias": [], "lengths": {}}, "zones": zones, "areas": areas,
            "stiffeners": stiff, "bend_lines": [[list(a), list(b)] for a, b in bl], "texts": texts, "seed": 23}
