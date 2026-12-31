# ADR 0036: Two datum holes locate the board in its case

- **Status:** Accepted (2026-12-31).
- **Date:** 2026-12-31
- **Basis:** [ADR 0035](0035-the-speaker-in-its-own-box-under-the-jacks.md) item 3 (the in-plane budget at the speaker's spring pads); the [t1 case and main board interface](../../../product/docs/specs/case-board-interface.md) CB-03 and CB-09; PCB-M-08 (the mounting holes); PCB-M-03 (the outline tolerance); the case core's datum search over the board facts (`case/core/cad/datums.py`).
- **Amends:** [ADR 0035](0035-the-speaker-in-its-own-box-under-the-jacks.md) item 3 (the board located by its screws in the in-plane stack-up)

## Context

- The speaker box's contacts land on two 1.2 × 1.2 mm pads, TP5501 and TP5502 (ADR 0035). A 0.4 mm contact tip stays on a pad while the in-plane error is at most 0.40 mm: the pad's 0.6 mm half-width, less 0.1 mm for the box in the core and 0.1 mm for the contact in the box.
- Until now the board was located in plane by its screws in the two bottom bosses. Each screw floats in two clearances: 2.2 mm board holes and the bores, on M2 screws. The case core's worst case at TP5501 and TP5502 is 0.58 mm, which does not fit the 0.40 mm budget.
- Two 1.0 mm dowel pins in a round hole and a slot on one line give 0.29 mm worst case at the same pads, as computed by the case core.
- The case's pillars that carry the dowels are 2.4 mm across. With 0.2 mm clearance, no back-side part may stand within 1.4 mm of a hole's centre.
- Every courtyard, on either side, stays at least 0.5 mm from the hole's edge. Each hole edge stays at least 1.0 mm from the board edge, over the pocket floor (y −28.3 to −20) and off the floor reliefs.

## Decision

1. **The board carries two datum holes**, NPTH, ±0.05 mm, on one horizontal line at y −24.55 mm (device frame):
   - DH1, round, 1.10 mm, at (−25.80, −24.55);
   - DH2, a slot of 1.10 × 1.80 mm with its long axis along x, at (27.60, −24.55).

   The round hole fixes the board in x and y. The slot, along the line between the two holes, fixes its rotation and takes the spread between the holes.
2. **The slot sits at x 27.60, not at the case search's 27.95.** At 27.95 its right end is 0.70 mm from the board edge, below the 1.0 mm the search held. At 27.60 it is 1.05 mm.
3. **The placement keeps a ring clear around each hole**: 1.4 mm from the centre on the back, for the case's pillar, and 1.05 mm on the front, the hole's edge plus 0.5 mm. For the slot, each ring is centred on one end of its axis. The placement tool reserves the rings (`pcb/geometry.py` `DATUMS`), and its checks report a courtyard inside one (CB-09).
4. **H1 to H4 stay 2.2 mm NPTH** for the M2 screws, which now clamp the board and no longer locate it. The datum holes take the references DH1 and DH2, so the board's mounting-hole rules (PCB-H-01 to H-06, which match `H*`) keep to the screw holes: no screw head or washer bears on a datum hole.
5. **The fab notes ask for the holes' position tolerance.** The board assumes ±0.075 mm to the copper pattern (**UNVERIFIED**, fab notes Q15). The slot is routed, not drilled as overlapping holes.

## Consequences

- The case core reruns its worst case at TP5501 and TP5502 with DH2 at x 27.60; the 0.29 mm stands until then.
- No part moved for the rings: the incremental placement kept every part where it stood.
- Manufacturing, at prototype and small-batch scale and at production scale:

  | Item | Low scale (prototype, small batches) | High scale (production) |
  |---|---|---|
  | Fabrication | Two NPTH holes, one of them a routed slot: standard rigid-board operations, no new option | Same; the slot's routing is part of the outline programme |
  | Assembly | The board drops onto two dowels in the case: no hand fitting, and the screws only clamp | Same, by fixture |
  | Test | The flying probe and the bare-board test are unchanged; the holes are fixturing references a test fixture can use too | A bed-of-nails fixture can locate on the same holes |
  | Yield risk | The hole-to-copper tolerance (Q15) decides the speaker contact's margin | Same; checked at incoming inspection on first articles |
