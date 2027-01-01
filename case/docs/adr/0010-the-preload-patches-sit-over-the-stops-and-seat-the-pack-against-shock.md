# ADR 0010: The preload patches sit over the stops and seat the pack against shock

- **Status:** Accepted (2027-01-01).
- **Amends:** [case ADR 0006](0006-the-back-cover-preloads-the-pack-and-closes-the-cover-detect-contact.md) item 1 (the preload patch's place and its force).
- **Date:** 2027-01-01
- **Basis:** the [floor retention study](../../studies/floor-retention/README.md) (the stops, the pack between them, the seating push, the patches over the stops); [case ADR 0008](0008-the-pocket-floor-rests-on-ledges-in-front-and-the-pack-bottoms-on-rigid-stops.md) (the four rigid stops); [board ADR 0020](../../../board/docs/adr/0020-battery-connected-through-contacts.md) (the contacts' 1.6 to 2.8 mm working range; contact interfaces fail by loss of contact pressure after drops); ETSI EN 300 019-2-7 V3.1.1 (2024-09) Table 6, class 7M3; BRD-049 (margin below every rating).

## Context

- ADR 0006 item 1 put one foam patch over the pack's terminal end, with a force above six times the contacts' force. ADR 0008 then made the pack bottom on four rigid stubs of the core: two at the bottom corners, two on the right wall at y −10.0 and 35.625.
- **The ratio does not seat the pack.** What keeps the pack on its contacts under a shock is its own inertia against the foam, not a multiple of the contacts' force. The least net push is the pack's mass times the design acceleration, with margin.
- **No T1 or board requirement sets a shock level.** ETSI EN 300 019-2-7 class 7M3 (portable) sets 1 000 m/s², 6 ms half sine, criterion A: the equipment functions during the test. Setting the T1's own shock or drop requirement is the maintainers' decision, and it is open.
- **A patch away from the stops bends the pack.** From the terminal-end patch, the net push spans 50.3 mm between the bottom-corner stubs. For a 40 to 100 g pack (its mass is not stated), the net push is 60 to 150 N. To stay off the sheet, the pack would need the stiffness of a 50 mm wide aluminium plate 2.05 to 2.78 mm thick: not a realistic pack.
- **No third stop fits.** A stub at the pocket's terminal edge finds no clear x: the contacts J702 and J703, F701, Q701, J4701, J3401, J4001, C4603 and C804 block it.

## Decision

1. **Design shock: ETSI EN 300 019-2-7 class 7M3, 1 000 m/s², as a working assumption** until the maintainers set a T1 requirement. The net push is at least 1.5 times the pack's mass times that acceleration.
2. **One preload patch over each of the four stops,** in place of the single patch over the terminal end. Each patch covers the stub's part over the pocket, grown 6 mm each way and kept inside the pocket. The net push then goes straight through the pack into the stubs and bends nothing.
   - Foam as ADR 0006: 1.0 mm free, 0.5 mm compressed. The pack's thickness stays at most **11.8 mm**.
   - The patches' total is the net push plus the contacts' force: 69 to 159 N for 40 to 100 g. It stays within the hooks' 273 N.
3. **The pack carries only the contacts' force.** Between the bottom-corner stubs, the six contacts' force must not move the pack's face beyond the contacts' 0.10 mm of headroom to their 2.8 mm working height.
   - At the placeholder 1.5 N per contact (9 N in all; KYOCERA AVX 201-01-252 not obtained), that is 1.9 × 10⁵ N mm²: a 50 mm wide aluminium plate 0.86 mm thick.
4. **Pack specification items** that this decision creates:
   - the pack's mass;
   - its stiffness across the bottom-corner stubs (item 3), recomputed with the contacts' stated force;
   - its face's bearing at the stubs: 8.0 mm² in all, 8.6 to 19.9 MPa for 40 to 100 g.
5. **Foam specification item:** 0.23 to 0.53 MPa at 0.5 mm of compression over the 6 mm patches, for 40 to 100 g. No foam product has been read (**UNVERIFIED**).
   - A smaller patch needs more pressure: 0.42 to 0.98 MPa at 4 mm, and 1.02 to 2.35 MPa at 2 mm.
   - A larger patch moves load away from the stubs and bends the pack again.

## Rejected alternatives

- **Keep the patch over the terminal end.** It needs the stiff pack described above.
- **A board change that frees room for a third stop at the terminal end.** It would move parts among the nine that block the stub, on a board placed to 95 % density.
- **A lower shock class (7M2, 300 m/s²).** This lowers the net push to 18 to 45 N. Setting the shock level is the maintainers' decision: it stays open, and the design follows 7M3 until they decide.

## Consequences

- **Back cover:** four patches at the stops, replacing ADR 0006's single patch. The cover-detect post (ADR 0006 item 2) is unchanged.
- **Stops (ADR 0008):** unchanged. They now carry the full net push, and their bearing on the pack is a pack specification item.
- **UNVERIFIED:**
  - the pack's mass, stiffness and face bearing;
  - a foam that gives the pressure of item 5;
  - the contacts' force (201-01-252);
  - **the dynamic case:** the pack bending under its own mass during the shock, between the patches. The static check does not cover it. The prototype's shock test measures contact continuity during 7M3 pulses.
- If the maintainers set a T1 shock or drop requirement, this ADR's numbers are recomputed from it with the floor retention study.
