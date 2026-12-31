"""The HAT flat cable's coupon fixture board as data (board/docs/specs/hat-flat-cable.md §14, C2 and C3): outline,
the DF40C-50DS receptacle, six SMA jacks, the 50 ohm legs from the receptacle's pair lands to the jacks (one length),
the VBUS and GND pours, the four-wire pads, the CC pad and the mounting holes, all computed from ../fixture.toml and
the T1 HAT mount's contact map. Plain Python: build.py hands the plan to kicad_write.py under KiCad's Python.

Frame: the board's top-left corner at the origin, x right, y down, in millimetres (top view)."""

from __future__ import annotations

import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(PROJECT, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "interfaces"))
import hat_mount  # noqa: E402

PAIR_LINES = ("SSTX+", "SSTX−", "SSRX+", "SSRX−", "D+", "D−")
UNWIRED = ("spare", "metal fitting")
ROW_Y = 1.54                # DF40C-50DS land centres (libs footprint): odd contacts at -1.54 (row A), even at +1.54
LAND_HALF = 0.35            # half the 0.70 mm land length
CLEARANCE = 0.2             # copper to copper on L1 between nets (the fab rule set's 0.1 mm, doubled)
SMA_PULL = 0.105            # on the 0.05 mm placement grid (CRAFT-30); the jack's lands stop this far inside the routed edge (the print draws them to the edge)
SMA_EDGE = 2.855 - SMA_PULL  # the SMA footprint's anchor (body centroid) beyond the board edge (libs data)
SMA_LAND_IN = 3.4 + SMA_PULL  # a leg ends 0.3 mm inside the centre land, whose inner end is 3.7 mm from its edge


LOCAL_LIB = "T1_HAT_Cable_Fixture"   # ../../lib/footprints/: the stock lands with their silk normalised
STOCK_DIR = os.environ.get("KICAD10_FOOTPRINT_DIR",
                           "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")


def stock_text(fpid):
    lib, name = fpid.split(":", 1)
    with open(os.path.join(STOCK_DIR, lib + ".pretty", name + ".kicad_mod"), encoding="utf-8") as fh:
        return fh.read()


def _silklands():
    sys.path.insert(0, os.path.join(HERE, "..", "..", "main-board", "pcb"))
    import silklands                      # the main board's silk normaliser (CRAFT-05, CRAFT-07, decision 19)
    return silklands


def board_fpid(fpid):
    """The land the board uses: a stock land whose silk is under 0.15 mm comes from the project library
    LOCAL_LIB under its stock name, its silk normalised (main-board pcb/silklands.py); any other as it is."""
    lib = fpid.split(":", 1)[0]
    if not os.path.isdir(os.path.join(STOCK_DIR, lib + ".pretty")) or not _silklands().needs(stock_text(fpid)):
        return fpid
    return LOCAL_LIB + ":" + fpid.split(":", 1)[1]


def local_lands(data):
    """{name: land text} of every stock land the board takes from LOCAL_LIB."""
    pw, out = data["power"], {}
    for fpid in (pw["pad_footprint"], pw["sense_footprint"], pw["cc_footprint"], data["mounting"]["footprint"]):
        if board_fpid(fpid) != fpid:
            out[fpid.split(":", 1)[1]] = _silklands().normalise(stock_text(fpid))
    return out


def load(path=None):
    with open(path or os.path.join(PROJECT, "fixture.toml"), "rb") as f:
        return tomllib.load(f)


def r4(v):
    return round(v + 0.0, 4)


def contact_x(n):
    """A contact's x from the receptacle's centre: odd contacts on row A, even on row B, 0.4 mm pitch."""
    return r4(-4.8 + 0.4 * ((n - 1) // 2))


def contact_nets(data, root=hat_mount.ROOT):
    """{contact: net} of the receptacle, from the HAT mount's contact map; spares and metal fittings carry none."""
    model = hat_mount.load(root)
    errors = hat_mount.data_errors(model)
    if errors:
        raise SystemExit("hat-mount interface data: " + "; ".join(errors))
    out = {}
    for c in model["contacts"]:
        if c["line"] in UNWIRED:
            continue
        if c["line"] not in data["nets"]:
            raise SystemExit("fixture.toml [nets] names no net for the HAT mount line %r" % c["line"])
        out[c["contact"]] = data["nets"][c["line"]]
    return out


CONTACT = {}                # {pair line: contact}, filled from the HAT mount's map
for _c in hat_mount.load(hat_mount.ROOT)["contacts"]:
    if _c["line"] in PAIR_LINES:
        CONTACT[_c["line"]] = _c["contact"]


def land_end(data, n):
    """The outer end of contact n's land: where its leg (or its pour) leaves the receptacle."""
    cx, cy = data["receptacle"]["at"]
    row = -1 if n % 2 else 1
    return (r4(cx + contact_x(n)), r4(cy + row * (ROW_Y + LAND_HALF)))


def sma_y(data, i):
    return r4(data["sma"]["first_y_mm"] + i * data["sma"]["pitch_mm"])


def sma_land(data, i):
    """Where jack i's leg ends: on its centre land, 0.3 mm inside the land's inner end."""
    return (r4(data["board"]["width_mm"] - SMA_LAND_IN), sma_y(data, i))


def check_order(data):
    """Each row's legs, leftmost land first, go to the farthest jacks first: north of the receptacle the jacks run
    top to bottom, south of it bottom to top. Any other order crosses two legs."""
    order = data["sma"]["order"]
    a = sorted([l for l in order if CONTACT[l] % 2], key=lambda l: CONTACT[l])
    b = sorted([l for l in order if not CONTACT[l] % 2], key=lambda l: CONTACT[l])
    want = a + list(reversed(b))
    if order != want or sorted(order) != sorted(PAIR_LINES):
        raise SystemExit("fixture.toml [sma] order: %s, the crossing-free order is %s" % (order, want))
    return a, b


def route(data, line, k, count):
    """The leg of `line`, the k-th of `count` legs on its row (by land x), as points: the neck out of the land row to
    its turn and on past the last pair land, the run to its lane, the lane to its jack's axis, then the run to the
    jack."""
    cx, cy = data["receptacle"]["at"]
    L = data["legs"]
    n = CONTACT[line]
    s = -1 if n % 2 else 1                                       # north (row A) or south (row B)
    i = data["sma"]["order"].index(line)
    p0 = land_end(data, n)
    level = r4(cy + s * (L["exit_mm"] + (count - 1 - k) * L["level_pitch_mm"]))
    lane = r4(cx + L["lane_x_mm"] + k * L["lane_pitch_mm"])
    wide = wide_x(data)                                          # past the last pair land: full width
    return [p0, (p0[0], level), (wide, level), (lane, level), (lane, sma_y(data, i)), sma_land(data, i)]


def polyline_length(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


CHAMFER = 0.4               # every corner cut at 45 degrees (CRAFT-42), by this much or a third of the shorter side


def chamfer(pts, size=CHAMFER):
    """The polyline with each corner cut at 45 degrees: a right-angle corner becomes two 135 degree corners."""
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        la, lc = math.hypot(b[0] - a[0], b[1] - a[1]), math.hypot(c[0] - b[0], c[1] - b[1])
        k = min(size, la / 3, lc / 3)
        out.append((r4(b[0] - (b[0] - a[0]) * k / la), r4(b[1] - (b[1] - a[1]) * k / la)))
        out.append((r4(b[0] + (c[0] - b[0]) * k / lc), r4(b[1] + (c[1] - b[1]) * k / lc)))
    return out + [pts[-1]]


def bumps(pts, n, h, data):
    """The leg with n bumps of height h on its last run (toward +y), from meander_from_mm on."""
    p = data["legs"]["meander_pitch_mm"]
    (_, y), x = pts[-2], data["legs"]["meander_from_mm"]
    out = pts[:-1]
    for _ in range(n):
        out += [(r4(x), y), (r4(x), r4(y + h)), (r4(x + p / 2), r4(y + h)), (r4(x + p / 2), y)]
        x += p
    return out + [pts[-1]]


def shaped(pts, data, n=0, h=0.0):
    """The leg as drawn: its bumps, then every corner chamfered (the neck's corners less, between the lands)."""
    full = chamfer(bumps(pts, n, h, data) if n else pts)
    return full


def meander(pts, target, data):
    """The leg brought to `target` millimetres: n bumps (amplitude at most the configured one) on its last run, their
    height found by bisection on the chamfered length."""
    L = data["legs"]
    have = polyline_length(shaped(pts, data))
    if target - have < 1e-4:
        return shaped(pts, data)
    n = math.ceil((target - have) / (2 * L["meander_amplitude_mm"])) + 1
    if L["meander_from_mm"] + n * L["meander_pitch_mm"] > pts[-1][0] - 2.0:
        raise SystemExit("layout: %.2f mm of meander does not fit the run (pcb/layout.py)" % (target - have))
    lo, hi = 0.0, 2 * L["meander_amplitude_mm"]
    for _ in range(60):
        mid = (lo + hi) / 2
        if polyline_length(shaped(pts, data, n, mid)) < target:
            lo = mid
        else:
            hi = mid
    return shaped(pts, data, n, round((lo + hi) / 2, 4))


def legs(data):
    """{pair line: points}, every leg the length of the longest (chamfered)."""
    a, b = check_order(data)
    raw = {}
    for row in (a, b):
        for k, line in enumerate(row):
            raw[line] = route(data, line, k, len(row))
    target = max(polyline_length(shaped(p, data)) for p in raw.values())
    return {line: meander(p, target, data) for line, p in raw.items()}


def tracks_of(line, pts, data):
    """The leg's tracks: neck width until it is past the last pair land (WIDE_X), full width after."""
    L, net = data["legs"], data["nets"][line]
    wide = wide_x(data)
    out, necked = [], True
    for s, e in zip(pts, pts[1:]):
        if necked and s[0] >= wide - 1e-6:
            necked = False
        out.append({"start": s, "end": e, "width": L["neck_width_mm"] if necked else L["width_mm"],
                    "layer": "F.Cu", "net": net})
    return out


def wide_x(data):
    cx = data["receptacle"]["at"][0]
    return r4(cx + max(contact_x(CONTACT[l]) for l in PAIR_LINES) + 0.6)


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


SENSE_WEST = -6.5           # the sense tracks' westward run turns south (or north) here, from the receptacle centre
SENSE_CUT = -5.6            # west of this the sense path is kept bare: past the receptacle's end fitting (x -4.8)
SENSE_PAD_R = 1.0            # TestPoint_Pad_D2.0mm
REF_UP = {"TestPoint:TestPoint_THTPad_D3.0mm_Drill1.5mm": 2.6, "TestPoint:TestPoint_Pad_D2.0mm": 2.2,
          "TestPoint:TestPoint_Pad_D1.5mm": 2.0}    # a test pad's reference above it, clear of its silk ring
LEGEND = (24.5, 4.5, 0.8, 1.5)   # centre x, first line y, text size, line pitch: north of the receptacle, clear of copper


def markings(data, meta, notes):
    """The legend (CRAFT-20 to CRAFT-22) north of the receptacle, the fabrication notes beside the outline (CRAFT-60)
    and the outline's dimensions (CRAFT-62)."""
    x, y, size, pitch = LEGEND
    W, H = data["board"]["width_mm"], data["board"]["height_mm"]
    lines = [meta["title"], "Rev %s  %s" % (meta["rev"], meta["date"]),
             "\u00a9 %s The OpenDAP Project" % meta["date"][:4], "CERN-OHL-S-2.0", "github.com/opendap-project/t1"]
    texts = [{"layer": "F.SilkS", "text": s, "at": (x, r4(y + i * pitch)), "size": size} for i, s in enumerate(lines)]
    if notes:
        texts.append({"layer": "User.Comments", "text": notes, "at": (W + 10.0, 0.0), "size": 0.8,
                      "justify": "left-top"})
    dims = [{"start": (0, H), "end": (W, H), "height": 4.0}, {"start": (0, 0), "end": (0, H), "height": 4.0}]
    return texts, dims


def plan(data=None, meta=None, notes=None):
    data = data or load()
    meta = meta or {"title": "OpenDAP T1 HAT cable fixture", "rev": "A", "date": "2026-12-31"}
    W, H = data["board"]["width_mm"], data["board"]["height_mm"]
    cx, cy = data["receptacle"]["at"]
    nets = contact_nets(data)
    fps = [{"ref": data["receptacle"]["reference"], "fpid": data["receptacle"]["footprint"], "at": (cx, cy),
            "angle": 0, "value": "DF40C-50DS-0.4V(51)", "pads": {str(c): n for c, n in nets.items()}}]
    for i, line in enumerate(data["sma"]["order"]):
        fps.append({"ref": "J%d" % (202 + i), "fpid": data["sma"]["footprint"], "at": (r4(W + SMA_EDGE), sma_y(data, i)),
                    "angle": -90, "value": "SMA-J-P-H-ST-EM1", "pads": {"1": data["nets"][line], "2": "GND"},
                    "ref_at": (r4(W - 6.3), r4(sma_y(data, i) + 2.0))})
    pw = data["power"]
    for ref, key, net, fpid in (("TP301", "vbus_force", "VBUS", pw["pad_footprint"]),
                                ("TP302", "vbus_sense", "VBUS", pw["sense_footprint"]),
                                ("TP303", "gnd_sense", "GND", pw["sense_footprint"]),
                                ("TP304", "gnd_force", "GND", pw["pad_footprint"]),
                                ("TP305", "cc_pad", "CC", pw["cc_footprint"])):
        x, y = pw[key]
        fps.append({"ref": ref, "fpid": board_fpid(fpid), "at": (x, y), "angle": 0, "value": key, "pads": {"1": net},
                    "exclude_from_bom": True, "ref_at": (x, r4(y - REF_UP[fpid]))})
    for j, at in enumerate(data["mounting"]["holes"], 1):
        dx = 5.0 if at[0] < data["board"]["width_mm"] / 2 else -5.0       # beside it, toward the inside
        fps.append({"ref": "H%d" % (300 + j), "fpid": board_fpid(data["mounting"]["footprint"]), "at": tuple(at), "angle": 0,
                    "value": "MountingHole", "pads": {}, "exclude_from_bom": True, "ref_at": (r4(at[0] + dx), at[1])})
    tracks = []
    routes = legs(data)
    for line in data["sma"]["order"]:
        tracks += tracks_of(line, routes[line], data)
    # sense taps: from the receptacle's end land of each rail to its sense pad; CC to its pad
    w = 0.25
    sense = []
    for n, key, net in ((3, "vbus_sense", "VBUS"), (4, "gnd_sense", "GND")):
        p0, (sx, sy) = land_end(data, n), pw[key]
        yv = r4(p0[1] + (0.6 if p0[1] > cy else -0.6))              # out of the land row, then west past its end
        xw = r4(cx + SENSE_WEST)
        pts = chamfer([p0, (p0[0], yv), (xw, yv), (xw, sy), (sx, sy)], 0.5)
        for s, e in zip(pts, pts[1:]):
            tracks.append({"start": s, "end": e, "width": w, "layer": "F.Cu", "net": net})
        sense.append((net, pts, (sx, sy)))
    p0, (tx, ty) = land_end(data, CONTACT_CC), pw["cc_pad"]
    pts = chamfer([p0, (p0[0], ty), (tx, ty)], 0.5)
    for s, e in zip(pts, pts[1:]):
        tracks.append({"start": s, "end": e, "width": w, "layer": "F.Cu", "net": "CC"})
    keep = data["legs"]["keep_mm"]
    areas = []
    for line in data["sma"]["order"]:
        pts = routes[line]
        wide = wide_x(data)
        segs = [(s, e) for s, e in zip(pts, pts[1:]) if min(s[0], e[0]) >= wide - 1e-6]
        for j, (s, e) in enumerate(segs):                           # beyond the neck: no pour beside the leg
            hw = data["legs"]["width_mm"] / 2 + keep
            areas.append({"name": "LEG_%s_%d" % (data["nets"][line], j), "layers": ["F.Cu"], "keepout": ["zonefills"],
                          "poly": rect(r4(min(s[0], e[0]) - hw), r4(min(s[1], e[1]) - hw),
                                       r4(max(s[0], e[0]) + hw), r4(max(s[1], e[1]) + hw))})
    k = pw["sense_keep_mm"]
    cut = r4(cx + SENSE_CUT)
    for net, pts, (sx, sy) in sense:            # the sense path west of the receptacle: no pour touches it
        segs = [((min(a[0], cut), a[1]), (min(b[0], cut), b[1])) for a, b in zip(pts, pts[1:])
                if min(a[0], b[0]) < cut]
        for j, (s, e) in enumerate(segs):
            hw = w / 2 + k
            areas.append({"name": "SENSE_%s_%d" % (net, j), "layers": ["F.Cu"], "keepout": ["zonefills"],
                          "poly": rect(r4(min(s[0], e[0]) - hw), r4(min(s[1], e[1]) - hw),
                                       r4(max(s[0], e[0]) + hw), r4(max(s[1], e[1]) + hw))})
        r = SENSE_PAD_R + k
        areas.append({"name": "SENSE_%s_PAD" % net, "layers": ["F.Cu"], "keepout": ["zonefills"],
                      "poly": rect(r4(sx - r), r4(sy - r), r4(sx + r), r4(sy + r))})
    L = data["legs"]
    reach = L["exit_mm"] + 3 * L["level_pitch_mm"] + 0.5
    areas.append({"name": "FIX_ESCAPE", "layers": ["F.Cu"], "keepout": [],
                  "poly": rect(r4(cx - 6.6), r4(cy - reach), r4(cx + 4.9), r4(cy + reach))})
    for i in range(len(data["sma"]["order"])):
        y = sma_y(data, i)
        areas.append({"name": "SMA_EDGE", "layers": ["F.Cu", "B.Cu"], "keepout": [],
                      "poly": rect(r4(W - 5.0), r4(y - 3.6), W, r4(y + 3.6))})
    m = 0.5
    zones = [{"layer": "F.Cu", "net": "GND", "priority": 0, "name": "GND_L1", "poly": rect(m, m, W - m, H - m)},
             {"layer": "F.Cu", "net": "VBUS", "priority": 1, "name": "VBUS_L1",
              "poly": rect(m, m, r4(cx + 1.8), r4(cy - ROW_Y + 0.1))},
             {"layer": "In1.Cu", "net": "GND", "priority": 0, "name": "GND_L2", "poly": rect(m, m, W - m, H - m)},
             {"layer": "In2.Cu", "net": "GND", "priority": 0, "name": "GND_L3", "poly": rect(m, m, W - m, H - m)},
             {"layer": "B.Cu", "net": "GND", "priority": 0, "name": "GND_L4", "poly": rect(m, m, W - m, H - m)}]
    texts, dims = markings(data, meta, notes)
    return {"width": W, "height": H, "corner_radius": data["board"]["corner_radius_mm"], "footprints": fps,
            "tracks": tracks, "vias": stitching(data, routes), "zones": zones, "areas": areas, "texts": texts,
            "dims": dims}


CONTACT_CC = next(c["contact"] for c in hat_mount.load(hat_mount.ROOT)["contacts"] if c["line"] == "CC")


def stitching(data, routes):
    """GND vias: a fence beside each jack's ground lands and along the board edge, tying L1 to L2-L4."""
    W, H = data["board"]["width_mm"], data["board"]["height_mm"]
    out = []
    for i in range(len(data["sma"]["order"])):
        y = sma_y(data, i)
        for dy in (-4.2, 4.2):
            for x in (W - 1.0, W - 3.0, W - 5.0):
                out.append({"at": (r4(x), r4(y + dy)), "drill": 0.3, "diameter": 0.6, "net": "GND"})
    return out
