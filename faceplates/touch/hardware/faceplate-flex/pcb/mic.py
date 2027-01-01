"""The microphone (MK401, IM73D122, bottom port, on the back): its coverlay window and lands, and the tracks that
take its ground lands to the plane. Device frame (mm, x right, y up). Python 3.9 or later, standard library only."""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

WINDOW = (1.375, 1.875)  # the coverlay window from its origin: the lands + 0.10 mm opening + 0.05 mm (half x, half y)
# the lands from its origin, on the back (the libs footprint, flipped): PDM_DATA, MIC_VDD, PDM_CLK, GND, and the GND
# land south of the port
# The footprint's courtyard as placed on the back, from the origin (device frame: x0, y0, x1, y1); the stiffeners
# (regions.py) clear it on the back and cover it on the front, test_stiffeners.py checks it against the board.
COURTYARD = (-1.75, -2.25, 1.75, 2.75)
PORT = (0.0, -0.68)      # the bottom port's 0.8 mm NPTH from the origin (device frame)
LANDS = {1: (-0.85, 1.5), 2: (-0.85, 0.8), 3: (0.85, 1.5), 4: (0.85, 0.8), 5: (0.0, -1.49)}


def ground(mk):
    """MK401 is on L2 under one coverlay window over all its lands (the 0.5 mm web merges them): the plane stays out
    of the window (rule area FFX_MIC_WINDOW) and the two ground lands reach it by their own tracks, away from the
    signal lands (the port ring west, land 4 east)."""
    mx, my = mk[0], mk[1]
    (x5, y5), (x4, y4) = LANDS[5], LANDS[4]
    return [{"net": "GND", "layer": "B.Cu", "width_mm": 0.3,             # west, above the foot bus on the edge
             "points": [(mx + x5, my + y5), (mx - WINDOW[0] - 0.375, my + y5)]},
            {"net": "GND", "layer": "B.Cu", "width_mm": 0.3,
             "points": [(mx + x4, my + y4), (mx + WINDOW[0] + 0.375, my + y4)]}]
