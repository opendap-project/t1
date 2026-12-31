"""The HAT flat cable 2x-thru board, planned from ../thru.toml and the fixture board's legs (plain Python).

Two edge-mount SMA jacks, J201 on the left edge and J202 on the right, the fixture's SMA transition at each (its land, its
stitching vias, its pour keep-out), joined by one straight 50 ohm microstrip on L1 whose length is twice a fixture
leg's: every leg is one length (the fixture's layout.legs), so the 2x-thru is two of them back to back (IEEE 370).
The legs leave the receptacle through necks of 0.15 mm, 1.1 mm to 5.6 mm long; the line carries one neck at its
centre, twice their mean, so de-embedding leaves each leg's neck minus the mean in coupon C2's result. The board's
width is rounded to the placement grid, which shortens the line by under 0.05 mm (check_length).
"""

from __future__ import annotations

import importlib.util
import math
import os
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "thru.toml")
FIXTURE_PCB = os.path.join(HERE, "..", "..", "hat-flat-cable-fixture", "pcb")

_spec = importlib.util.spec_from_file_location("hfc_fixture_layout", os.path.join(FIXTURE_PCB, "layout.py"))
fx = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fx)
r4 = fx.r4
LINE = "THRU"


def load(path=DATA):
    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    data["fixture_data"] = fx.load()
    return data


def leg_facts(data):
    """(leg length, mean neck length) of the fixture's legs, in mm."""
    fd = data["fixture_data"]
    lengths, necks = [], []
    for line, pts in fx.legs(fd).items():
        lengths.append(fx.polyline_length(pts))
        necks.append(sum(math.hypot(t["end"][0] - t["start"][0], t["end"][1] - t["start"][1])
                         for t in fx.tracks_of(line, pts, fd) if t["width"] < fd["legs"]["width_mm"]))
    if max(lengths) - min(lengths) > 0.01:
        raise SystemExit("2x-thru: the fixture's legs are not one length")
    return sum(lengths) / len(lengths), sum(necks) / len(necks)


def geometry(data):
    """(board width, line y, line start x, line end x, neck length)."""
    leg, neck = leg_facts(data)
    g = data["board"]["grid_mm"]
    w = round((2 * leg + 2 * fx.SMA_LAND_IN) / g) * g
    return r4(w), r4(data["board"]["height_mm"] / 2), fx.SMA_LAND_IN, r4(w - fx.SMA_LAND_IN), r4(2 * neck)


def check_length(data):
    """The drawn line's length minus two legs (mm): the grid rounding, under half the grid."""
    leg, _ = leg_facts(data)
    w, _, x0, x1, _ = geometry(data)
    return r4((x1 - x0) - 2 * leg)


def markings(data, w, h, meta, notes):
    lines = [meta["title"], "Rev %s  %s" % (meta["rev"], meta["date"]),
             "\u00a9 %s The OpenDAP Project" % meta["date"][:4], "CERN-OHL-S-2.0", "github.com/opendap-project/t1"]
    ys = [2.4, 3.9, 5.4, 14.6, 16.1]                        # three lines above the line's keep-out, two below
    texts = [{"layer": "F.SilkS", "text": s, "at": (r4(w / 2), y), "size": 0.8} for s, y in zip(lines, ys)]
    if notes:
        texts.append({"layer": "User.Comments", "text": notes, "at": (w + 10.0, 0.0), "size": 0.8,
                      "justify": "left-top"})
    return texts, [{"start": (0, h), "end": (w, h), "height": 4.0}, {"start": (0, 0), "end": (0, h), "height": 4.0}]


def plan(data=None, meta=None, notes=None):
    data = data or load()
    fd = data["fixture_data"]
    meta = meta or {"title": "OpenDAP T1 HAT cable 2x-thru", "rev": "A", "date": "2026-12-31"}
    H = data["board"]["height_mm"]
    W, y, x0, x1, neck = geometry(data)
    sma = fd["sma"]
    fps = [{"ref": "J201", "fpid": sma["footprint"], "at": (-fx.SMA_EDGE, y), "angle": 90, "value": "SMA-J-P-H-ST-EM1",
            "pads": {"1": LINE, "2": "GND"}, "ref_at": (6.3, r4(y + 2.0))},
           {"ref": "J202", "fpid": sma["footprint"], "at": (r4(W + fx.SMA_EDGE), y), "angle": -90,
            "value": "SMA-J-P-H-ST-EM1", "pads": {"1": LINE, "2": "GND"}, "ref_at": (r4(W - 6.3), r4(y + 2.0))}]
    ix, iy = data["mounting"]["inset_mm"]
    for j, (hx, hy) in enumerate(((ix, iy), (W - ix, iy), (ix, H - iy), (W - ix, H - iy)), 1):
        dx = 5.0 if hx < W / 2 else -5.0
        fps.append({"ref": "H30%d" % j, "fpid": fx.board_fpid(data["mounting"]["footprint"]), "at": (r4(hx), r4(hy)),
                    "angle": 0, "value": "MountingHole", "pads": {}, "exclude_from_bom": True,
                    "ref_at": (r4(hx + dx), r4(hy))})
    L = fd["legs"]
    n0, n1 = r4(W / 2 - neck / 2), r4(W / 2 + neck / 2)
    tracks = [{"start": (x0, y), "end": (n0, y), "width": L["width_mm"], "layer": "F.Cu", "net": LINE},
              {"start": (n0, y), "end": (n1, y), "width": L["neck_width_mm"], "layer": "F.Cu", "net": LINE},
              {"start": (n1, y), "end": (x1, y), "width": L["width_mm"], "layer": "F.Cu", "net": LINE}]
    hw = L["width_mm"] / 2 + L["keep_mm"]
    areas = [{"name": "LEG_THRU", "layers": ["F.Cu"], "keepout": ["zonefills"],
              "poly": fx.rect(x0, r4(y - hw), x1, r4(y + hw))},
             {"name": "FIX_ESCAPE", "layers": ["F.Cu"], "keepout": [],                       # the neck's width rule
              "poly": fx.rect(r4(n0 - 0.5), r4(y - 1.0), r4(n1 + 0.5), r4(y + 1.0))}]
    for x in (0.0, r4(W - 5.0)):
        areas.append({"name": "SMA_EDGE", "layers": ["F.Cu", "B.Cu"], "keepout": [],
                      "poly": fx.rect(x, r4(y - 3.6), r4(x + 5.0), r4(y + 3.6))})
    vias = []
    for d in (1.0, 3.0, 5.0):                               # the fixture's stitching beside each jack
        for x in (d, r4(W - d)):
            for dy in (-4.2, 4.2):
                vias.append({"at": (r4(x), r4(y + dy)), "drill": 0.3, "diameter": 0.6, "net": "GND"})
    m = 0.5
    zones = [{"layer": ly, "net": "GND", "priority": 0, "name": "GND_" + ly.replace(".", "_"),
              "poly": fx.rect(m, m, r4(W - m), r4(H - m))} for ly in ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")]
    texts, dims = markings(data, W, H, meta, notes)
    return {"width": W, "height": H, "corner_radius": data["board"]["corner_radius_mm"], "footprints": fps,
            "tracks": tracks, "vias": vias, "zones": zones, "areas": areas, "texts": texts, "dims": dims}


if __name__ == "__main__":
    import json
    import sys
    json.dump(plan(), sys.stdout, indent=1)
