"""The T1 HAT flat cable's board as data: outline, headers, vias, tracks, planes and pour, rule areas, stiffeners
and the bend, all computed from ../cable.toml, the T1 HAT mount's contact map and the DF40C-50DP land pattern.

Python 3.11 or later, standard library only; kicad_write.py turns the result into the KiCad board. Every length is
in millimetres, in the cable's frame: x across the body from the VBUS edge (0) to the pair edge (width), y along
the cable from the J1 end (0) to the J2 end (length). Sources are cited where a value is used; the spec is
board/docs/specs/hat-flat-cable.md.
"""

from __future__ import annotations

import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "generator"))
import nets as cable_nets  # noqa: E402

# KiCad copper layers of the 4-layer flex (netclasses file): L1 = F.Cu, L2 = In1.Cu, L3 = In2.Cu, L4 = B.Cu
L1, L2, L3, L4 = "F.Cu", "In1.Cu", "In2.Cu", "B.Cu"
PAD_ROW_Y = 1.355           # DF40C-50DP land rows at +-1.355 mm (libs footprint, catalog p. 10)
PAD_LEN = 0.66              # land length along y (libs footprint)
COURTYARD = (-6.51, -2.19, 6.26, 2.19)   # libs footprint F.CrtYd
SMD_TO_TRACK = 0.15         # pcbway-flex v2: SMD pad to track (provisional)
CLEAR = 0.10                # the clearance this layout keeps between copper of different nets where it has room
EDGE_CLEAR = 0.30           # pcbway-flex v2: copper to outline (provisional)
LANE_PITCH_SS = 0.50        # side-by-side vias of a pair (HFC-07): via 0.35 + 0.15 gap
GRID = 0.05                 # placement grid of footprints and stitching vias (CRAFT-30, CRAFT-51)
STIFF_EDGE = 0.2            # stiffener edge inside the outline where the outline is nearer than HFC-19's 1.0 mm
SILK = 1.0                  # legend text height, line 0.15 mm (pcbway-flex v2 legend minimums, provisional)
CHAR_W = 0.9                # a legend character's advance per mm of height (KiCad's stroke font, generous)
LEGEND_MARGIN = 0.5         # the legend's ends clear of a fan-out or a bend zone


def r4(v):
    return round(v + 0.0, 4)


def snap(v, up=False):
    """v on the placement grid, down (or up)."""
    n = v / GRID
    return r4((math.ceil(n - 1e-9) if up else math.floor(n + 1e-9)) * GRID)


def contact_x(n):
    """A contact's x in the footprint (libs land pattern): odd contacts on row A, even on row B, 0.4 mm pitch."""
    return r4(-4.8 + 0.2 * (n - 1 - (1 - n % 2)))


def contact_row(n):
    """-1 for row A (odd, y = -1.355), +1 for row B (even, y = +1.355)."""
    return -1 if n % 2 else 1


class Plan:
    def __init__(self, data, contacts):
        self.data, self.contacts = data, contacts
        b, p, v = data["body"], data["pairs"], data["vias"]
        self.w = r4(2 * b["fence_band_mm"] + b["power_band_mm"] + b["pair_band_mm"])      # §5: 22.7 mm
        self.length = b["length_mm"]
        self.via_d, self.via_drill = v["diameter_mm"], v["drill_mm"]
        self.fence_x = (snap(EDGE_CLEAR + self.via_d / 2, up=True), snap(self.w - EDGE_CLEAR - self.via_d / 2))
        # §5 bands: the pour stops a via's clearance short of the edge fence; the pair band starts at its edge
        self.pair_band = (r4(b["fence_band_mm"] + b["power_band_mm"]), r4(self.w - b["fence_band_mm"]))
        self.pour_x = (r4(self.fence_x[0] + self.via_d / 2 + CLEAR + 0.0), self.pair_band[0])
        self.lanes = self._lanes(p)
        cc = data["cc"]
        self.cc_w = cc["width_mm"]
        self.items = {"tracks": [], "vias": [], "zones": [], "areas": [], "shapes": [], "texts": []}
        self.ends = []

    # ---- body -------------------------------------------------------------------------------------------------

    def _lanes(self, p):
        """{net: x} of each pair member in the body, from the pair band's power side (§5 pair band detail)."""
        x = self.pair_band[0] + p["margin_mm"]
        out = {}
        names = {"SSTX": ("SSTX_P", "SSTX_N"), "SSRX": ("SSRX_P", "SSRX_N"), "D": ("D_P", "D_N")}
        for pair in p["order"]:
            pos, neg = names[pair]
            out[pos] = r4(x + p["width_mm"] / 2)
            out[neg] = r4(x + p["width_mm"] * 1.5 + p["gap_mm"])
            x += 2 * p["width_mm"] + p["gap_mm"] + p["between_mm"]
        if x - p["between_mm"] > self.pair_band[1] - p["margin_mm"] + 1e-6:
            raise SystemExit("layout: the pairs do not fit the pair band (§5)")
        return out

    def fold_zones(self):
        """[(y0, y1, name)] of each bend zone: the fold's arc, pi * r * angle / 180, centred on its position."""
        out = []
        for i, f in enumerate(self.data["fold"], 1):
            half = r4(math.pi * f["radius_mm"] * f["angle_deg"] / 360)
            out.append((r4(f["at_mm"] - half), r4(f["at_mm"] + half),
                        "BEND%d_R%g_A%g_S" % (i, f["radius_mm"], f["angle_deg"])))
        return out

    # ---- items ------------------------------------------------------------------------------------------------

    def track(self, pts, width, layer, net):
        pts = [(r4(x), r4(y)) for x, y in pts]
        for a, b in zip(pts, pts[1:]):
            if a != b:
                self.items["tracks"].append({"start": a, "end": b, "width": width, "layer": layer, "net": net})

    def via(self, x, y, net):
        self.items["vias"].append({"at": (r4(x), r4(y)), "net": net, "drill": self.via_drill,
                                   "diameter": self.via_d})

    def zone(self, layer, net, poly, priority=0, name=""):
        self.items["zones"].append({"layer": layer, "net": net, "poly": [(r4(x), r4(y)) for x, y in poly],
                                    "priority": priority, "name": name})

    def area(self, name, poly, keepout=()):
        self.items["areas"].append({"name": name, "poly": [(r4(x), r4(y)) for x, y in poly],
                                    "keepout": list(keepout)})

    def rect_shape(self, layer, x0, y0, x1, y1, width=0.1):
        self.items["shapes"].append({"layer": layer, "kind": "rect", "start": (r4(x0), r4(y0)),
                                     "end": (r4(x1), r4(y1)), "width": width})

    def line_shape(self, layer, a, b, width=0.1):
        self.items["shapes"].append({"layer": layer, "kind": "line", "start": (r4(a[0]), r4(a[1])),
                                     "end": (r4(b[0]), r4(b[1])), "width": width})

    def text(self, layer, s, x, y, size=1.0, angle=0, justify="center"):
        self.items["texts"].append({"layer": layer, "text": s, "at": (r4(x), r4(y)), "size": size,
                                    "angle": angle, "justify": justify})


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def plan(data=None, contacts=None, meta=None, notes=""):
    """The whole board as a dict (see kicad_write.py for its keys). meta: the title block (title, rev, date);
    notes: the fabrication notes' text, drawn beside the outline on User.Comments."""
    data = data or cable_nets.load()
    contacts = contacts or cable_nets.contact_nets(data)
    pl = Plan(data, contacts)
    lands = cable_nets.board_mating(data)          # {land: receptacle contact} (§3, the HAT mount [mating])
    if any(lands[n] not in (n - 1, n + 1) for n in lands):
        raise SystemExit("hat-mount [mating]: only the row-swapped mating is drawn (pcb/ends.py)")
    pl.mirror = -1
    import ends  # noqa: PLC0415  (the per-end fan-out, ends.py beside this file)
    st = data["stiffener"]
    e = snap(st["margin_mm"] + (COURTYARD[3] - COURTYARD[1]) / 2 + 0.5, up=True)   # header centre from the end
    x_hdr = connector_x(pl)
    specs = [(data["connector"]["references"][0], r4(e), 1), (data["connector"]["references"][1],
                                                              r4(pl.length - e), -1)]
    for ref, yc, d in specs:
        pl.ends.append(ends.fan_out(pl, ref, x_hdr, yc, d))
    body(pl)
    meta = meta or {"title": "OpenDAP T1 HAT flat cable", "rev": "A", "date": "2026-12-31"}
    markings(pl, meta, notes)
    return {
        "width": pl.w, "length": pl.length, "corner_radius": data["body"]["corner_radius_mm"],
        "footprint": data["connector"]["footprint"], "face": data["connector"]["face"], "title": meta,
        "footprints": [{"ref": en["ref"], "at": (x_hdr, en["yc"]), "angle": 0,
                        "pads": {str(lands[c]): n for c, n in contacts.items()}} for en in pl.ends],
        **pl.items,
    }


def connector_x(pl):
    """The headers' centre across the body: the pair contacts (35-46) over the pair band, the courtyard inside the
    outline with the copper-to-outline clearance (pcbway-flex v2)."""
    return snap(pl.w - EDGE_CLEAR - COURTYARD[2] - 0.15)


def body(pl):
    """The body between the two fan-outs: pair lanes and CC on L2, the VBUS pour on L3, the ground planes on L1
    and L4, the edge and pair-band via fences outside the bend zones (§5, §8)."""
    y0, y1 = pl.ends[0]["body_from"], pl.ends[1]["body_from"]
    for net, x in pl.lanes.items():
        pl.track([(x, y0), (x, y1)], pl.data["pairs"]["width_mm"], L2, net)
    cc_x = pl.ends[0]["cc_x"]
    pl.track([(cc_x, pl.ends[0]["cc_from"]), (cc_x, pl.ends[1]["cc_from"])], pl.cc_w, L2, "CC")
    # planes over the whole outline; the VBUS pour over the power band, joined to each end's pour
    full = rect(0, 0, pl.w, pl.length)
    pl.zone(L1, "GND", full, 0, "GND L1")
    pl.zone(L4, "GND", full, 0, "GND L4")
    poly = pl.ends[0]["pour"] + list(reversed(pl.ends[1]["pour"]))
    pl.zone(L3, "VBUS", poly, 1, "VBUS L3")
    # via fences: both edges and the pair band's power side, at the configured pitch, not in a bend zone +- 1 mm
    bends = pl.fold_zones()
    margin = 1.0                                   # CRAFT-205 bend margin, HFC-26
    pitch = pl.data["vias"]["fence_pitch_mm"]
    fence_pair_x = snap(pl.pair_band[0] + (pl.data["pairs"]["margin_mm"] - pl.data["pairs"]["width_mm"]) / 2 + GRID / 2)
    for x in (pl.fence_x[0], fence_pair_x, pl.fence_x[1]):
        start, k = snap(y0 + pitch / 2, up=True), 0
        while (y := r4(start + k * pitch)) <= y1 - pitch / 2 + 1e-6:
            if not any(b0 - margin - pl.via_d / 2 <= y <= b1 + margin + pl.via_d / 2 for b0, b1, _ in bends):
                pl.via(x, y, "GND")
            k += 1
    for b0, b1, name in bends:
        pl.area(name, rect(0, b0, pl.w, b1))
        pl.line_shape("User.17", (0.5, (b0 + b1) / 2), (pl.w - 0.5, (b0 + b1) / 2))


def markings(pl, meta, notes):
    """The legend (CRAFT-20 to CRAFT-22) on the body's longest stretch clear of the fan-outs and the bend zones, one
    column per line across the body; a line longer than the stretch wraps at a space or a slash. The fabrication
    notes and the outline's dimensions go beside the outline."""
    y0, y1 = legend_stretch(pl)
    room = y1 - y0 - 2 * LEGEND_MARGIN
    lines = [meta["title"], "Rev %s  %s" % (meta["rev"], meta["date"]),
             "\u00a9 %s The OpenDAP Project" % meta["date"][:4], "CERN-OHL-S-2.0", "github.com/opendap-project/t1"]
    cols = [c for s in lines for c in wrap_legend(s, int(room / (CHAR_W * SILK)))]
    if 4.0 + (len(cols) - 1) * 1.8 * SILK > pl.pair_band[0] - 1.0:
        raise SystemExit("layout: the legend does not fit the body")
    for i, s in enumerate(cols):
        pl.text("F.SilkS", s, 4.0 + i * 1.8 * SILK, r4((y0 + y1) / 2), SILK, 90)
    if notes:
        pl.text("User.Comments", notes, pl.w + 3.0, 0.0, 0.8, 0, "left-top")
    pl.items.setdefault("dims", []).extend([
        {"start": (0, pl.length), "end": (pl.w, pl.length), "height": 3.0},
        {"start": (0, 0), "end": (0, pl.length), "height": 3.0}])


def legend_stretch(pl):
    """(y0, y1): the longest stretch of the body between the two fan-outs that no bend zone covers."""
    a, b = sorted((pl.ends[0]["body_from"], pl.ends[1]["body_from"]))
    cuts = sorted((z0, z1) for z0, z1, _ in pl.fold_zones())
    spans, y = [], a
    for z0, z1 in cuts:
        spans.append((y, min(z0, b)))
        y = max(y, z1)
    spans.append((y, b))
    return max(spans, key=lambda s: round(s[1] - s[0], 1))        # the board end's on a tie


def wrap_legend(s, n):
    """s in lines of at most n characters, broken after a space or a slash."""
    out = []
    while len(s) > n:
        cut = max(s.rfind(" ", 0, n + 1), s.rfind("/", 0, n) + 1 if "/" in s[:n] else -1)
        if cut <= 0:
            raise SystemExit(f"layout: legend line {s!r} cannot wrap at {n} characters")
        out.append(s[:cut].rstrip())
        s = s[cut:].lstrip()
    return out + [s]


def summary(board):
    """Counts and the checks this module can make without KiCad (the tests use it)."""
    nets = {}
    for t in board["tracks"]:
        nets.setdefault(t["net"], 0)
        nets[t["net"]] += 1
    return {"tracks": len(board["tracks"]), "vias": len(board["vias"]), "zones": len(board["zones"]),
            "areas": [a["name"] for a in board["areas"]], "nets_with_tracks": sorted(nets)}


if __name__ == "__main__":
    import json
    json.dump(plan(), sys.stdout, indent=1)
