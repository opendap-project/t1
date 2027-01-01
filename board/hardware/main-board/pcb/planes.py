"""The board's planes (routing stage S0), in the device frame (pure Python).

Stackup v4 §3 and §4.2: L5 (In4.Cu) and L7 (In6.Cu) are the full-layer grounds; L2 (In1.Cu) is ground in every
zone but the core,
where it is the core and system rails' plane; L3 (In2.Cu) is ground in every zone but the power zone, where it
carries the battery path and VSYS. Corridors keep L2, L3, L5 and L7 ground (PCB-S-18). Each plane is a list of
operations on rectangles, applied in order: add, then subtract, then add again.
"""

from __future__ import annotations

import geometry as g
import zones

OUTLINE = (-g.HX, -g.HY, g.HX, g.HY)
GND_PRIORITY = 0


def ground_plane(name, layer, without_zone):
    ops = [("add", OUTLINE)]
    if without_zone:
        ops += [("sub", r) for r in zones.zone_layer_rects()[without_zone][layer]]
        ops += [("add", r) for _, r in sorted(zones.corridors().items())]
    return {"name": name, "net": "GND", "layer": layer, "ops": ops, "priority": GND_PRIORITY}


def planes():
    """Every plane of stage S0."""
    return [
        ground_plane("GND_L5", "In4.Cu", None),
        ground_plane("GND_L7", "In6.Cu", None),
        ground_plane("GND_L2", "In1.Cu", "CORE"),
        ground_plane("GND_L3", "In2.Cu", "POWER"),
    ]
