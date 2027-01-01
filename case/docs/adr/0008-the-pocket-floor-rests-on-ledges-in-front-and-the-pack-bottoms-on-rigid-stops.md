# ADR 0008: The pocket floor rests on ledges in front, and the pack bottoms on rigid stops

- **Status:** Accepted (2027-01-01).
- **Amends:** [case ADR 0007](0007-the-pocket-floor-is-an-aluminium-sheet.md) items 2 and 3 (the ledges behind the sheet, the bond); [case ADR 0006](0006-the-back-cover-preloads-the-pack-and-closes-the-cover-detect-contact.md) item 1 (what the preload patch pushes the pack onto).
- **Amended by:** [case ADR 0009](0009-the-side-buttons-are-side-key-flex-strips-set-at-assembly.md) (2027-01-01): the ledges are cut against the side-key strips and the caps' flanges instead of a 1.0 mm margin at each button opening.
- **Date:** 2027-01-01
- **Basis:** the [floor retention study](../../studies/floor-retention/README.md) (ledges, bearing, stiffness and stops, computed from the case core's plan and the board export); [board ADR 0020](../../../board/docs/adr/0020-battery-connected-through-contacts.md) items 2 and 5 (the contacts' 1.6 to 2.8 mm working range, the pads' 0.2 and 0.4 mm recesses); ADR 0006 item 1 (the patch: x −5.0 to 22.0, y −28.0 to −19.0, 1.0 mm free and 0.5 mm compressed, its force above six times the contacts'); CB-04 (the pocket, x ±25.65, y −28.55 to 38.55).

## Context

- ADR 0007 bonds the sheet onto ledges behind it. The back cover's foam pushes the pack toward the board, so that bond would be loaded in tension and peel.
- Whatever holds it, a 0.3 mm sheet spanning the pocket carries almost no load in bending. Between the ledges (58.7 mm), the net load that closes its 0.2 mm to the board's back parts is 0.07 to 0.11 N over the patch's 9 mm width. ADR 0006 puts at least five times the contacts' force onto the pack's face. On the sheet, that force would reach the inductors L601 and L4401 above the contact window.
- Thin arms from the walls to the window's edges were evaluated and rejected:
  - an arm thin enough to pass under the back parts bends by millimetres under one newton;
  - the back parts leave no lane to the window's left or top edge.
- Loading the board through dedicated pads was kept as the fallback. It puts the preload's excess into the board between H3 and H4, against the area-array strain check (core.toml `pin_load`).

## Decision

1. **Ledges in front of the sheet.** The sheet goes in from the back and the pack presses it onto ledges between its liner's face and the board.
   - The ledges run along both side walls: 0.8 mm wide, 0.6 mm deep in z, from z 2.098 to 2.698.
   - Each ledge stops 0.2 mm short of any back part in plan and in z, and 1.0 mm short of each side button's wall opening in y, which leaves room for the cap's flange.
   - The sheet bears 0.405 mm or more on them. At the hooks' 273 N bound, the stress is 5.6 MPa over 48.8 mm², against 20.7 MPa (PC's 62 MPa over 3).
   - The liner's face does not move, so the T1-031 stack is unchanged.
2. **Seat notches.** The sheet passes what stands on the walls behind it through notches in its edges, 0.2 mm clear: the back cover's seats 2 and 3 on the left wall and 4, 5 and 6 on the right wall, 0.9 mm deep.
3. **Dots, no bond.** Until the pack goes in, one pressure-sensitive adhesive dot per ledge piece holds the sheet. Each dot is 0.6 mm square and sits in a pocket of its ledge's face as deep as the dot, so the ledge bears on the liner directly. For repair, the sheet lifts off with a plastic pry tool at a notch.
4. **Rigid stops take the preload.** Stubs of the core reach from the side walls over the pocket's edge (to x ±24.65), 2.0 mm wide in y. Each is as tall as the board-side gap allows: from z 1.698 to 3.548, 0.2 mm short of the board. Their face toward the pack is 0.05 mm proud of the sheet's pack face, so the pack bottoms on them and never on the sheet or the board. A stub stands wherever no back part comes within 0.2 mm below its top. Four fit:

   | Stub | y | Sheet |
   |---|---|---|
   | left, bottom corner, joined to the H3 boss rib and datum pillar 1 | −26.625 to −24.625 | inside the corner notch |
   | right, bottom corner, joined to the H4 boss rib | −27.875 to −25.875 | inside the corner notch |
   | right wall | −11.0 to −9.0 | a new edge notch, 0.2 mm clear |
   | right wall | 34.625 to 36.625 | a new edge notch, 0.2 mm clear |

   - **Polygon:** the net preload (the patch's push less the contacts', at the patch's centre) sits 3.97 mm inside the stops' polygon, against 3.0 mm required.
   - **Left wall:** U2502 and U2602 stand against it, so the back parts leave no other run there.
5. **The contacts' working height follows from the stops, not the board.** With the pack on the stops and every tolerance at its worst, the contacts work at 2.00 to 2.50 mm on the power pads and 2.20 to 2.70 mm on the signal pads, within 1.6 to 2.8 mm. The pack's face stays in its own layer (z 1.698 ≤ 1.7).
6. **ADR 0006's patch pushes the pack onto the stops.** The foam compresses to 0.498 mm at the thickest pack (11.8 mm), as ADR 0006 states. It keeps about 0.3 mm to swell before its solid height.

## Consequences

- **Core rebuild:**
  - the ledges in front, with their dot pockets;
  - the four stubs;
  - the seat notches and two new edge notches in the sheet;
  - the ledges behind the sheet are removed.

  `case/pocket-floor/` cuts the new notches from the core's features, as it does the others.
- **Pack specification** (ADR 0006, T1-079):
  - the pack's face rests on the four stops;
  - it must be flat and rigid enough between them to keep 0.05 mm off the sheet, or at most 0.25 mm counting the sheet's own clearance;
  - its pads' recess tolerance is ±0.05 mm;
  - its least thickness must still compress the foam to at least the contacts' force.
- **The side buttons:** the ledge's 1.0 mm margin at each button opening stands until the case buttons ADR sets the caps' flanges. The ledge cut is then rerun with the buttons' own footprints.
- **The board:** nothing changes. The preload's path no longer crosses it.
- **Manufacturing, at prototype and small-batch scale and at production scale:**

  | Item | Low scale (prototype, small batches) | High scale (production) |
  |---|---|---|
  | Sheet | Laser-cut or etched, liner laminated; dots placed by hand, the sheet pressed in from the back | Stamped with its liner; dots from a reel, placed by fixture. Overmoulding (ADR 0007 item 3) is no longer needed: the sheet is held by the ledges and the pack |
  | Ledges and stubs | Machined or printed with the core | Moulded with the core; the stubs are short wall-fused blocks with no side action |
  | Assembly | The sheet clips in behind the ledges by hand, then the pack and the cover go on | Same, by fixture |
  | Repair | The sheet lifts off its dots with a plastic pry tool | Same |

- **UNVERIFIED:**
  - the contacts' force (KYOCERA AVX 201-01-252 not obtained; the data sheet TDS-BTB-0026 Rev 1 gives only the heights), and so the patch's force;
  - the foam's solid height (20 % of its free height, typical of PU foam);
  - the stops' face tolerance (±0.05 mm) and PC's modulus;
  - the pack's flatness and rigidity between the stops;
  - the dots' product.

  The prototype measures the pack's contact resistance and the sheet's gap to the back parts with the cover on.
