<!--
SPDX-FileCopyrightText: 2027 The OpenDAP Project
SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Frame

The touch faceplate's frame ([ADR 0003](../../docs/adr/0003-the-frame-is-glass-filled-polycarbonate.md)): the PC-GF10 part that carries the display module and the lens, sits in the case core's cavity, and holds the four threaded sleeves the back screws clamp into. It is **PROVISIONAL**, with the faceplate interface's mechanical section and the faceplate flex's flat geometry.

- **Outline.** 59.22 × 91.72 mm, concentric with the cavity's corners. This leaves a nominal 0.44 mm gap to the walls, from the case's `faceplate-location` tool (option f). It runs from the seat (z 6.1, the display module's back face) to the core's front (z 12.5).
- **Location.** Six compliant lands meet the core's six pads below the lens (faceplate interface, `alignment`).
  - Each land is a bump at the fit's line, on a cantilever 6.0 mm to the pad's centre and 0.5 thick, with a 0.2 slot behind it.
  - Slits above the beam and at its free end, and a relief under it, free it from the rest of the frame.
- **Display.** The pocket takes the largest E35GH module with 0.05 to spare each side. The module's general tolerance is ±0.3 (product specification Rev 1.0, p. 2).
- **Lens.** A pocket with a 0.8 rim, its ledge at the display's front face (z 11.6). The lens lies on the display through its OCA, and on the ledge through an edge adhesive of the same thickness.
- **Sleeves.** Below the seat, a ring round each sleeve holds it, only outside the display's pocket. The ring stops 0.2 above the board's front face, so only the sleeve bears on the board.
- **Flex.** The frame's underside has a channel over the faceplate flex's foot, arm, head and their inside corners, as deep as the anchor stack's layers beside the flex (0.268). It also has pockets over the foot's and the head's parts.

## Files

- `frame.toml`: the data. Whatever the interface, the device's stack, the display's data or the flex's geometry gives is read from there; the rest are design choices, each with its reason.
- `cad/plan.py`: the features, in the CASE-012 frame.
- `cad/build.py`: builds the STEP, `faceplates/touch/export/t1-touch-faceplate-frame.step`, with the case core's FreeCAD writer. It writes `cad/checks.md` (the plan's checks) and `cad/props.json` (the export's mass and centre of gravity). `--check` compares `cad/checks.md` with the data without FreeCAD, and fails on a failed check.
- `drawing.toml` and `cad/drawing.py`: the fab drawing, drawn with the case's sheet engine (`case/cad/sheet.py`). They write `drawing.md` and the sheet, `faceplates/touch/export/t1-touch-faceplate-frame-drawing.svg`; `odw render update faceplates/touch` prints the sheet to PDF. `--check` also fails when the lands' tolerances no longer hold:
  - the narrowest slot must take the fit's worst interference;
  - the widest slot behind the thickest beam must keep the bottomed strain under the faceplate-location tool's limit.
- `cad/tests/`: run `python3 -m unittest discover -s faceplates/touch/case/frame/cad/tests`.

## Checks

The STEP is checked against its neighbours with `odw mech interfere` (one OCC thread). The results are in the table below, and none of the pairs fails.

| Pair | Clearance asked | Result |
|---|---|---|
| Frame and the case core (its pads, walls and bosses) | 0.02 | 0 fail, 0 tight |
| Frame and the faceplate flex with its parts, at the seat (z 6.1) | 0 | 0 fail |
| Frame and the main board with its parts | 0.1 | 0 fail, 0 tight |

Outside the display's pocket, the rings hold 20 to 37 % of each sleeve's circumference (`cad/checks.md`). At H1 and H3, the flex's channel lies over the ring. That ring meets the rest of the frame only beside the channel, in the 0.42 mm between the channel and the display's pocket.

**Manufacturing.** The prototype is machined from PC-GF stock, and the sleeves are bonded into their bores. In production the frame is moulded with the sleeves insert-moulded, and the lands and their slots are held in the tool.

**UNVERIFIED.**

- The PC-GF10 grade is not chosen, and the density behind the mass is a typical value.
- The lens's thickness, the OCA's and the edge adhesive's are not known; only their sum, 0.9, is given.
- The sleeves' hold in their rings, above all at H1 and H3, is for the first prototype to measure.
- The picture's place in the pocket is not set: the display floats up to 0.35 in its pocket. What locates it (the pocket's walls, the lens, a fixture at lamination) is open.
