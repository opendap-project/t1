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
- **Display.** The module is located, not left to float. Three fingers, two on the pocket's right wall and one on its bottom wall, push it into the top-left corner (datums D and E). Those are the two edges the data sheet dimensions its active area from: 2.75 from the side, and 2.20 from the edge opposite the FPC (product specification Rev 1.0, p. 3).
  - The module's ±0.3 size tolerance (p. 2) then moves only its far edges, never its picture.
  - The datum walls stand at the nominal module's edges. The far walls clear the largest module by 0.1. Each finger presses the smallest module 0.1.
  - The fingers are built like the lands: a 12.0 × 0.5 cantilever with a 0.85 slot, above the lands' band and 0.6 under the lens's ledge. Their band starts at z 8.63, over the foot's pocket and its relief, where J301 reaches under the bottom finger. Over the module's range they push with 0.01 to 0.10 N, at 0.44 % strain when bottomed.
  - They bias the module into its corner; the lens's OCA and the edge adhesive hold it. At assembly the module is pressed into the corner before it meets the OCA.
- **Lens.** A pocket with a 0.8 rim, its ledge at the display's front face (z 11.6). The lens lies on the display through its OCA, and on the ledge through an edge adhesive of the same thickness.
- **Microphone's port.** The opening FPT-024 places centred below the display is a hole through the lens's opaque border, with an acoustic mesh under it in the edge adhesive's layer (`frame.toml [lens.port]`, checked in `cad/checks.md`). The frame's 1.2 bore runs from the foot pocket's ceiling (z 8.43), where the microphone's gasket meets it, to the ledge; the faceplate flex's duct model gives its first resonance at 16.6 kHz.

  | Lens's port | Value |
  |---|---|
  | Position | x 0.0, y −42.4, ±0.1 |
  | Diameter | 1.2 ± 0.05 |
  | Border print kept off the hole's edge | 0.2 each side (**UNVERIFIED**) |
  | Acoustic mesh | a 2.4 disc under the hole, in the edge adhesive's layer (**UNVERIFIED**) |

  The glass rules scale with the thickness, taken at its bound, the whole 0.9 layer: diameter at least the thickness (1.28 ×), and rim to the glass's edge at least twice it at the worst position (2.04 ×). At y −43.2 the edge rule fails (1.28 ×). The rules come from fabricators' guides for thicker glass ([Tecnoglass](https://www.tecnoglass.com/products/monolithic-glass/holes-and-notches/), [Vectra Glass](https://www.vectraglass.com/fabrication/), [Machining Glass](https://machiningglass.com/resources/design-guide-for-holes-slots-and-edges-in-custom-glass-parts/) for the position tolerance); their millimetre floors do not apply to cover glass under 1 mm, so they are **UNVERIFIED** for chemically strengthened cover glass until the glass maker confirms them.
- **Sleeves.** Below the seat, a ring holds each sleeve all round, under the display's corner too: the display goes in from the front onto the seat, so nothing stops the ring there. The ring has a 0.6 wall (r 2.5) and stops 0.2 above the board's front face, so only the sleeve bears on the board. The sleeve is knurled; it is heat-set into the prototype's bore (the knurl's root) and moulded in at production. The `sleeve-hold` study ([results](../../hardware/studies/sleeve-hold/results.md)) checks the joint against 7M3's pull-out and the screw's strip torque.
- **Flex.** The frame's underside has a channel over the faceplate flex's arm, head and their inside corners, as deep as the anchor stack's layers beside the flex (0.268). The foot lies in the gap under the seat (faceplate flex option C): south of the display's pocket the frame comes down in a 0.11 shelf to the face the foot is taped to (z 5.99, ±0.1), over the foot's x range; the foot's pockets open from that face. The arm's channel lets the flex rise from the foot to the seat between y −40.0 and −36.0. It also has pockets over the foot's and the head's parts; the foot's reaches east over J301 (flex option c) and stops north of land 6's slot, which is not cut.

## Files

- `frame.toml`: the data. Whatever the interface, the device's stack, the display's data or the flex's geometry gives is read from there; the rest are design choices, each with its reason.
- `cad/plan.py`: the features, in the CASE-012 frame.
- `cad/build.py`: builds the STEP, `faceplates/touch/export/t1-touch-faceplate-frame.step`, with the case core's FreeCAD writer. It writes `cad/checks.md` (the plan's checks) and `cad/props.json` (the export's mass and centre of gravity). `--check` compares `cad/checks.md` with the data without FreeCAD, and fails on a failed check.
- `drawing.toml` and `cad/drawing.py`: the fab drawing, drawn with the case's sheet engine (`case/cad/sheet.py`). They write `drawing.md` and the sheet, `faceplates/touch/export/t1-touch-faceplate-frame-drawing.svg`; `odw render update faceplates/touch` prints the sheet to PDF. `--check` also fails when the lands' tolerances no longer hold:
  - the narrowest slot must take the fit's worst interference;
  - the widest slot behind the thickest beam must keep the bottomed strain under the faceplate-location tool's limit.
- `cad/tests/`: run `python3 -m unittest discover -s faceplates/touch/case/frame/cad/tests`.

## Checks

The STEP is checked against its neighbours with `odw mech interfere cad/interfere.toml` (one OCC thread), together with the display module's envelope (`export/t1-touch-faceplate-display-envelope.step`: its largest outline, the E35GH's size plus ±0.3, pushed into the datum corner, from the seat through its 5.5 layer), so no check runs without the display's body. The envelope against the frame is checked on the plan instead (`cad/tests`): inside it the frame has material only in the fingers' bumps, which the largest module deflects by design. The results are in the table below.

| Pair | Clearance asked | Result |
|---|---|---|
| Frame and the case core (its pads, walls and bosses) | 0.02 | 0 fail, 0 tight |
| Frame and the faceplate flex with its parts, as exported (flat, its back face at z 6.15) | 0.1 | 1 fail, 1.5 mm³: the export still draws the foot at the seat; the frame's shelf is for the foot in the gap (option C), which the flex's next export places there |
| Frame and the main board with its parts (the board's STEP lifted 3.833, its back on the core's bosses) | 0.1 | 1 fail: C2912's model stands 1.25 over the board (z 6.11), above the seat, under the frame's left band and the flex's arm; the board's facts give it 1.0 |
| Display envelope and the faceplate flex | 0 | 1 fail: the flex's neck band (y −40.0 to −39.4), drawn flat at z 6.15, inside the display's footprint above the seat; its fold under the display is open (faceplate flex, input F5) |
| Display envelope and the main board | 0.1 | 10 fail, 1 tight: the 22 µF capacitors C2903, C2907, C2911, C2913 to C2917, C2920 and C2922 (and C2912, tight) under the display: their models stand 1.25 over the board (z 6.11), above the seat; the board's facts give them 1.0 |
| Display envelope and the case core | 0 | 0 fail |

**Picture.** The faceplate-location tool carries the module's place in the pocket. Pushed against its datum walls, only their ±0.05 counts: with the location, the frame moves the picture ±0.115 RSS. Left to float, the module's own outline would make that ±0.27. Adding the active area's place in the module (±0.3, **UNVERIFIED**) gives ±0.32 RSS.

At H1 and H3 the flex's channel lies over the ring, which meets the rest of the frame only beside it. That section is 0.86 mm² at H1 and carries the pull-out at the yield over 1.5 (`sleeve-hold`).

**Manufacturing.** The prototype is machined from PC-GF stock, and the knurled sleeves are heat-set into their rings. In production the frame is moulded with the sleeves insert-moulded, and the lands and their slots are held in the tool.

**UNVERIFIED.**

- The PC-GF10 grade is not chosen, and the density behind the mass is a typical value.
- The lens's thickness, the OCA's and the edge adhesive's are not known; only their sum, 0.9, is given.
- The lens's port follows glass rules scaled from thicker glass; the glass maker confirms the hole, the mesh and the border print.
- The knurl's depth and the heat-set into a 0.6 mm ring's wall are for a first trial to confirm; the joint's strengths are typical values.
- Whether the fingers' 0.02 N on the smallest module is enough to seat it in its corner without help is for the first assembly to show; the assembly presses it there.
