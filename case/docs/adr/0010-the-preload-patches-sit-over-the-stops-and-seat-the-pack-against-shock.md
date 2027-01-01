# ADR 0010: The preload patches sit over the stops and seat the pack against shock

- **Status:** Accepted (2027-01-01).
- **Amends:** [case ADR 0006](0006-the-back-cover-preloads-the-pack-and-closes-the-cover-detect-contact.md) item 1 (the preload patch's place and its force).
- **Date:** 2027-01-01
- **Basis:** the [floor retention study](../../studies/floor-retention/README.md) (the stops, the pack between them, the seating push, the patches over the stops); [case ADR 0008](0008-the-pocket-floor-rests-on-ledges-in-front-and-the-pack-bottoms-on-rigid-stops.md) (the four rigid stops); [board ADR 0020](../../../board/docs/adr/0020-battery-connected-through-contacts.md) (the contacts' 1.6 to 2.8 mm working range; contact interfaces fail by loss of contact pressure after drops); T1-093 (the T1 functions during shock to ETSI EN 300 019-2-7 V3.1.1 (2024-09) Table 6, class 7M3); BRD-049 (margin below every rating).

## Context

- ADR 0006 item 1 put one foam patch over the pack's terminal end, with a force above six times the contacts' force. ADR 0008 then made the pack bottom on four rigid stubs of the core: two at the bottom corners, two on the right wall at y −10.0 and 35.625.
- **The ratio does not seat the pack.** What keeps the pack on its contacts under a shock is its own inertia against the foam, not a multiple of the contacts' force. The least net push is the pack's mass times the design acceleration, with margin.
- **The shock level is T1-093:** ETSI EN 300 019-2-7 class 7M3 (portable), 1 000 m/s², 6 ms half sine, criterion A: the equipment functions during the test, so the pack never lifts off its contacts.
- **A patch away from the stops bends the pack.** From the terminal-end patch, the net push spans 49.9 mm between the bottom-corner stubs. For a 40 to 100 g pack (its mass is not stated), the net push is 60 to 150 N. To stay off the sheet, the pack would need the stiffness of a 50 mm wide aluminium plate 2.04 to 2.76 mm thick: not a realistic pack.
- **No third stop fits.** A stub at the pocket's terminal edge finds no clear x: the contacts J702 and J703, F701, Q701, J4701, J3401, J4001, C4603 and C804 block it.

## Decision

1. **Design shock: T1-093, 1 000 m/s² (ETSI EN 300 019-2-7 class 7M3).** The net push is at least 1.5 times the pack's mass times that acceleration.
2. **One preload patch over each of the four stops,** in place of the single patch over the terminal end. Each patch covers the stub's part over the pocket, grown 6 mm each way and kept inside the pocket. The net push then goes straight through the pack into the stubs and bends nothing.
   - Foam as ADR 0006: one layer, 1.0 mm free, 0.5 mm compressed at the thickest pack. The pack's thickness stays at most **11.8 mm**. Over a 0.2 mm pack tolerance (UNVERIFIED) the foam works at 30 to 50 % compression.
   - **Alternate:** if no foam grade gives item 5's pressure, a formed stainless leaf spring under each patch, 17.2 to 39.8 N at the thinnest pack, with a rate of at most 142 N/mm so the thickest pack stays within the hooks' 68.2 N share per stop.
   - Two stacked foam layers are rejected: they would work at 65 to 75 % compression, beyond a PU foam's typical 50 % (UNVERIFIED).
   - The patches' total is the net push plus the contacts' force: 69 to 159 N for 40 to 100 g. It stays within the hooks' 273 N.
3. **The pack carries only the contacts' force.** Between the bottom-corner stubs, the six contacts' force must not move the pack's face beyond the contacts' 0.10 mm of headroom to their 2.8 mm working height.
   - At the placeholder 1.5 N per contact (9 N in all; KYOCERA AVX 201-01-252 not obtained), that is 1.8 × 10⁵ N mm²: a 50 mm wide aluminium plate 0.86 mm thick.
4. **Pack specification items** that this decision creates:
   - the pack's mass;
   - its stiffness across the bottom-corner stubs (item 3), recomputed with the contacts' stated force;
   - its face's bearing at the stubs: 37.1 mm² in all, 1.86 to 4.29 MPa for 40 to 100 g (item 6). No pack-face limit is cited; the pack maker states it.
5. **Foam specification item:** 0.18 to 0.42 MPa at its least compression (30 %, the thinnest pack) over the 6 mm patches, for 40 to 100 g. No foam product has been read (**UNVERIFIED**).
   - A smaller patch needs more pressure: 0.30 to 0.70 MPa at 4 mm, and 0.61 to 1.41 MPa at 2 mm.
6. **The stubs grow to spread the bearing.** Each stub widens along y over its clear run, up to 6 mm, and reaches inward over the pack, up to 4 mm past the pocket's edge, while no back part comes within its clearance and outside the side-key strips' bands (ADR 0009). The 2 × 1 mm stub faces of ADR 0008 would have carried 8.6 to 19.9 MPa. The case wall-band check passes with the grown stubs.
   - A larger patch moves load away from the stubs and bends the pack again.

## Rejected alternatives

- **Keep the patch over the terminal end.** It needs the stiff pack described above.
- **A board change that frees room for a third stop at the terminal end.** It would move parts among the nine that block the stub, on a board placed to 95 % density.
- **A lower shock class (7M2, 300 m/s²).** It would lower the net push to 18 to 45 N, but T1-093 sets 7M3.

## Consequences

- **Back cover:** four patches at the stops, replacing ADR 0006's single patch. The cover-detect post (ADR 0006 item 2) is unchanged.
- **Stops (ADR 0008):** grown (item 6), each in a larger notch of the pocket floor's sheet. They carry the full net push, and their bearing on the pack is a pack specification item.
- **UNVERIFIED:**
  - the pack's mass, stiffness and face bearing;
  - a foam that gives the pressure of item 5, or the leaf spring;
  - the pack's thickness tolerance;
  - the contacts' force (201-01-252);
  - **the dynamic case:** the pack bending under its own mass during the shock, between the patches. The static check does not cover it. The prototype's shock test measures contact continuity during 7M3 pulses.
- If T1-093 changes, this ADR's numbers are recomputed from it with the floor retention study.
