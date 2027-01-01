"""The microphone (MK401, ST MP34DT06J, top port, on the front at rotation 270): its lands, port and courtyard as
placed, for the stiffeners (regions.py) and the checks. Its port faces the front through the gasket, the frame's bore
and the lens's hole (FPT-024); the flex under it is whole, and the FR-4 stiffener covers it on the back. The router
wires it (spec §4.1). Device frame (mm, x right, y up), from the part's origin. Python 3.9 or later, standard library
only."""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

ROTATION = 270          # the placement these offsets hold for (flex.toml [pcb.parts] MK401)
# the libs footprint ST_HCLGA-4_3x4mm_TopPort (DS12698 Rev 3 Figure 12) turned to rotation 270: pad 1 Vdd, 2 LR,
# 3 CLK, 4 DOUT; pad 5, the ground ring, is four bars round them
LANDS = {1: (-0.675, -0.425), 2: (0.675, -0.425), 3: (0.675, 0.425), 4: (-0.675, 0.425)}
PORT = (0.78, 0.0)      # the sound inlet, in the package's top (DS12698 Figure 11): at x 0 under the opening
COURTYARD = (-2.25, -2.25, 2.25, 1.75)   # x0, y0, x1, y1
