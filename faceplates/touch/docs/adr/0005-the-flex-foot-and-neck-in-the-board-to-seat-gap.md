# ADR 0005: The flex's foot and neck in the board-to-seat gap

- **Status:** Accepted
- **Date:** 2027-01-01
- **Basis:** T1-031 (the body's thickness, 25.0 mm maximum); [faceplate flex spec](../specs/faceplate-flex.md) §6 (FFX-26, FFX-36), §7 (FFX-30), §9 item 3; t1 [faceplate interface](../../../../product/docs/specs/faceplate-interface.md) §8 (the display-to-board gap, amended 2027-01-01); `case/frame/frame.toml` `[z]`; Focus LCDs E35GH-I-MW800-CB specification Rev 1.0, pp. 2–3; `hardware/faceplate-flex/pcb/zbudget.py`; study `hardware/studies/mic-duct`.
- **Amends:** [ADR 0004](0004-top-port-microphone-under-the-lens-port.md) decision items 2 and 3 (the foot at the seat, its FR-4 stiffener in the gap).

## Context

- The display module's back face rests on the sleeves' tops, the seat, at z 6.1 (board front 4.8; `case/frame/frame.toml` `[z]`). The module is 5.50 mm thick, ±0.3 mm general tolerance (E35GH specification p. 2). Seated on the sleeves, that tolerance moves its front, not its back.
- The module is pushed against the frame's datum walls at its left and top, so its bottom edge lies at y −39.97 nominal and −40.27 for the largest module. The frame's pocket starts at −40.37.
- With the foot at the seat (ADR 0004), the flex's L2 face was at 6.15 and its L1 face at 6.318. The neck (y −40.0 to −35.85) and the band along the foot's top edge therefore lay inside the display's footprint, above its back face. The foot's top 0.27 mm did the same under the largest module. The interference check had no display body, so it did not see the overlap.
- For the neck to pass under the display, its L1 must stay below 6.1. It would then have to rise again to the foot's level through an S-bend. At the flex's bend radius of 1.7 mm (FFX-30), a rise of 0.30 to 0.40 mm needs a run of 1.40 to 1.60 mm of bare flex. The foot's first row of parts starts 0.05 to 0.5 mm south of the display's edge (C304 at y −40.42, J301 and J302 at −40.75). J301 cannot move south: its body would leave the foot.
- Seating the display 0.4 mm higher would have kept the flex flat. But the body is at T1-031's 25.0 mm maximum, so those 0.4 mm would have come out of the battery's layer.

## Decision

1. **The foot and the neck lie in the board-to-seat gap, flat, with no S-bend.**
   - The foot is taped to a frame face 0.11 mm under the seat (z 5.99, ±0.1). Its L1 face is at 5.94 nominal and its L2 face at 5.772.
   - The neck continues at that level under the display. Its L1 face stays at least 0.05 mm under the display's back at the worst case (`pcb/zbudget.py`).
   - The arm rises to the seat outside the display's footprint, over an S-bend of 1.56 mm (R 1.7, a rise of 0.378), by y −36.0. North of that, the arm and the head stay at the seat, in the frame's channel, as before.
2. **The foot's stiffener is stainless steel 0.1 mm**, bonded to L2 over the whole foot (the fab's stainless stiffeners are 0.1 to 0.5 mm, P13). Its underside is at 5.6345 nominal and 5.422 at the worst case. The head keeps its FR-4 0.2 mm at the seat, notched back from the head's south edge over the board's two tall parts just south of it (R1004, 0.2 mm deep; C1001, 0.06 mm; `flex.toml` `head_stiffener_notches`).
3. **The board keeps every front-side part under the flex at 0.55 mm or lower** (package maximum; solder budgeted separately).
   - The area is the foot's and the neck's outline, south of the tail's end, with the arm to y −36.0, grown by 0.2 mm. The tail's own connector, J5301, is exempt.
   - `pcb/zbudget.py` checks every board part under that area by MPN, from the main board's export facts. It fails on a part over 0.55 mm, on a negative worst case and on an unlisted MPN.
   - At 0.55 mm the worst case leaves 0.022 mm. Chip resistors, whose terminations reach their top, stand 0.40 mm high at most and keep 0.172 mm to the steel.
4. **Interface §8 counts the foot and the neck as tail**: they enter the gap, under zbudget's stack (amended 2027-01-01).

Rejected:

- **An S-bend in the neck back up to the foot at the seat:** its 1.40 to 1.60 mm run does not fit between the display's edge and the foot's first row of parts.
- **The display seated 0.4 mm higher:** the body's thickness is at T1-031's maximum, so the height would come from the battery.
- **A thinner neck alone:** the neck has no stiffener already, and a thinner neck does not shorten the S-bend.

## Consequences

- The board moves four 0.80 to 0.90 mm parts out from under the flex, or replaces them with lower packages: U5501 (MAX98357A), U4601 (TVS2200), U5401 (TPS61160) and C5401 (0603, 4.7 µF). Until it does, `pcb/zbudget.py` fails on them.
- The frame's face over the foot comes down to z 5.99, into the gap by 0.11 mm, outside the display's footprint. The channel along the arm ramps between y −40.0 and −36.0.
- The microphone's top drops to z 6.965 nominal, and the gasket under the frame's bore grows to 1.465 mm. The straight path's first resonance moves from 16.6 to 15.7 kHz, or 14.3 to 17.4 kHz with the bore ±0.55 mm. The rise bound at 8 kHz goes from 2.9 to 3.3 dB (`hardware/studies/mic-duct`).
- The FH12 connectors sit over steel instead of FR-4. Hirose's FH12 catalog sets a stiffener thickness (0.188 mm minimum) only for the FPC it mates, not for the board the connector is soldered to. Whether the 0.1 mm steel, bonded over the foot and resting on the frame's face, carries the actuator's force without flexing is **UNVERIFIED**; the first assembly checks it.
- The foot's stainless stiffener is bonded with a non-conductive adhesive and left floating, behind the foot's L2 plane (design choice).
- The frame's interference set (`case/frame/cad/interfere.toml`) carries the display module's envelope (its largest outline, back at the seat) and the flex as placed (`export/t1-touch-faceplate-flex-placed.step`, from `pcb/placed.py`), so a flex body inside the display's volume fails. With the flex at the old level (back face 6.15) the display/flex pair fails with 14.97 mm³ in common; as placed, it is clean.
