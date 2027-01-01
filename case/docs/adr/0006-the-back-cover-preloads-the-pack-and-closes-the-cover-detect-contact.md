# ADR 0006: The back cover preloads the pack and closes the cover-detect contact

- **Status:** Accepted (2026-12-31).
- **Amends:** [case ADR 0005](0005-the-back-cover-snaps-into-recesses-in-the-core-walls.md) (the back cover: the right-wall hook moves from y −20.0 to −24.0).
- **Amended by:** [case ADR 0008](0008-the-pocket-floor-rests-on-ledges-in-front-and-the-pack-bottoms-on-rigid-stops.md) (2027-01-01): the patch pushes the pack onto four rigid stops of the core, not onto the pocket floor; [case ADR 0010](0010-the-preload-patches-sit-over-the-stops-and-seat-the-pack-against-shock.md) (2027-01-01): one patch over each stop instead of item 1's single patch, sized to seat the pack against shock rather than by a ratio to the contacts.
- **Date:** 2026-12-31
- **Basis:** [board ADR 0020](../../../board/docs/adr/0020-battery-connected-through-contacts.md) item 2: the back cover's foam preloads the pack onto the six contacts, and the case, never the contacts, retains the pack. ADR 0020 item 7 and BOM line 143: the cover detect, an input that changes state when the back cover is lifted, whose actuator and travel are case inputs. The board export: TP5801 (COVER) at (27.65, −14.0) and TP5802 (COVER_GND) at (27.65, −17.5), 2.0 mm square pads on the board's back. CB-04 (the pocket, x ±25.65, y −28.55 to 38.55). The board floorplan: the contact row at y −23.5, x −2.0 to 19.0.

## Context

ADR 0005 left out two of ADR 0020's case inputs: the pack's preload and the cover-detect actuator.

The contacts' force is in KYOCERA AVX specification 201-01-252, which has not been obtained. A preload spread over the whole plate would bow the 1.5 mm PC plate between its hooks. The contacts push only at the pack's terminal end.

## Decision

1. **Preload patch.** A foam patch on the plate's inner face over the pack's terminal end, x −5.0 to 22.0 and y −28.0 to −19.0: the contact row plus 3 mm at each end. It is 1.0 mm free and 0.5 mm compressed, and it sits close to the bottom-wall and right-wall hooks. Its force is set above six times the contact force, with margin, once 201-01-252 gives that force.
   - The pack's thickness is therefore at most the battery layer less the compressed foam: 12.3 − 0.5 = **11.8 mm**. This is an input to the pack specification.
2. **Cover-detect actuator.** A post on the plate's inner face beside the pack: x 26.35 to 28.95, y −18.75 to −12.75. It passes through a hole in the pocket floor with 0.3 mm of clearance.
   - The post is tipped with a conductive elastomer pill, 2.2 × 5.6 × 1.0 mm, of the kind keypads use. With the cover on, the pill bridges TP5801 and TP5802, compressed by 0.4 mm.
   - Lifting the cover by the pill's compression opens the input, long before the pack can be reached.
3. **The right-wall hook moves to y −24.0,** with its seat ledge on the −y side, so that its swept volume stays clear of the post.

## Consequences

- **Checks** (`case/back-cover/cad/checks.md`):
  - The pill's compression is 0.20 to 0.60 mm at both scales, inside a 0.15 to 0.65 mm window (UNVERIFIED until the pill's data).
  - The pill covers both pads.
  - The nearest thing to the post in plane is the pack, at 0.70 mm.
  - The nine hooks hold 273 N, so the patch's force stays below about 1100 kPa over its 243 mm².
  - The core cuts the floor hole.
- **Design for manufacturing:**

  | Item | Low scale (prototype, small batches) | High scale (production) |
  |---|---|---|
  | Preload patch | Die-cut foam with adhesive backing, placed by hand | Same, from a reel by fixture |
  | Post | Machined or printed with the plate | Moulded with the plate (in the pull direction) |
  | Pill | A keypad carbon pill bonded on the post's tip | Same, or the pill moulded as part of the plate's TPE seal in a two-shot mould |

- **UNVERIFIED:** the contacts' force and so the patch's force; the foam's compression set over time; the pill's compression range and contact resistance. The prototype measures the cover detect's switching height and the pack's contact resistance with the cover on (evaluation v5-12, CB-01).
