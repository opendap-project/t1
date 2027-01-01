#!/usr/bin/env python3
"""Thermal microvias inside an exposed pad, written into the route data (route/route.json).

    ep_microvias.py [--check]

A footprint's holes go through the board, so the copper-filled laser microvias an exposed pad takes to its ground
plane are board vias, kept with the route. Each pad below names its part, its net, the profile's via padstack and
the pattern, from the study that sized it; the pattern sits on the part's position (the land draws its exposed pad
at the footprint origin, and each pattern is symmetric under the land's rotations and the back side's mirror).
A rerun gives the same data; --check exits 1 when the route data lacks a via of a pattern. Run route_stamp.py after
writing, so the route's placement scope covers the part.
"""

from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, ".."))
ROUTE = os.path.join(PROJECT, "route", "route.json")
RESULT = os.path.join(HERE, "placement-result.json")
OX, OY = 100.0, 100.0       # KiCad position of the device-frame origin (geometry.py; KiCad y = 100 - device y)


def channel_points(pitch, n):
    """The points between paste apertures of an n x n grid at `pitch` (apertures centred on the pad): x on each
    paste-free channel and y halfway between the channel crossings, and the same turned."""
    chans = [(i - (n - 2) / 2) * pitch for i in range(n - 1)]          # channels between the apertures
    mids = [(i - (n - 1) / 2) * pitch for i in range(n)]               # the aperture rows' centres
    pts = [(x, y) for x in chans for y in mids] + [(x, y) for y in chans for x in mids]
    return sorted({(round(x, 4), round(y, 4)) for x, y in pts})


# The RK809's 5.49 mm exposed pad (U1101, back): 24 microvias L8-L7 (0.125 mm drill, 0.275 mm land, ADR 0032) on
# GND in the paste-free channels of the land's 4 x 4 apertures at 1.45 mm pitch (studies/thermal/rk809-ep, README
# "Pattern for the board": 0.87 C/W from the pad to the ground next to the back, computed on stackup v3's L6-L5;
# stackup v4's L8-L7 is the same laser level through the same 120 um of 2116 to a 25 um plane).
PADS = [
    {"ref": "U1101", "net": "GND", "via": "l8-l7", "points": channel_points(1.45, 4),
     "source": "studies/thermal/rk809-ep"},
]


def vias(pad, positions):
    x, y = positions[pad["ref"]][:2]
    cx, cy = OX + x, OY - y
    return [{"net": pad["net"], "via": pad["via"], "at": [round(cx + dx, 4), round(cy + dy, 4)]}
            for dx, dy in pad["points"]]


def _key(v):
    return (v["net"], v["via"], round(v["at"][0], 4), round(v["at"][1], 4))


def apply(route, positions, pads=PADS):
    """route with every pattern's vias present (added once); returns (route, number added)."""
    have = {_key(v) for v in route["vias"]}
    added = [v for p in pads for v in vias(p, positions) if _key(v) not in have]
    route["vias"] = route["vias"] + added
    return route, len(added)


def main(argv):
    with open(RESULT) as fh:
        positions = json.load(fh)["positions"]
    with open(ROUTE) as fh:
        route = json.load(fh)
    route, n = apply(route, positions)
    if "--check" in argv:
        if n:
            print("ep_microvias: route/route.json lacks %d exposed-pad microvias: run pcb/ep_microvias.py" % n,
                  file=sys.stderr)
            return 1
        return 0
    if n:
        with open(ROUTE, "w") as fh:
            json.dump(route, fh, indent=1)
            fh.write("\n")
    print("ep_microvias: %d added (%s)" % (n, ", ".join("%s %d" % (p["ref"], len(p["points"])) for p in PADS)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
