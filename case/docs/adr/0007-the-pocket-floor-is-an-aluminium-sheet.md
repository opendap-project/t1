# ADR 0007: The pocket floor is an aluminium sheet

- **Status:** Accepted (2026-12-31).
- **Amended by:** [case ADR 0008](0008-the-pocket-floor-rests-on-ledges-in-front-and-the-pack-bottoms-on-rigid-stops.md) (2027-01-01): the sheet is held by ledges in front of it, seat notches and adhesive dots instead of a bond, and is no longer overmoulded; the pack bottoms on rigid stops.
- **Date:** 2026-12-31
- **Basis:** [board ADR 0020](../../../board/docs/adr/0020-battery-connected-through-contacts.md) items 2 and 9 (a metal pocket floor, a contact window with an insulating liner and an insulated edge); CB-04 (the pocket); PCB-R-07 (the radiator at least 5 mm from metal); the envelope's pocket-floor layer (0.4 mm, front face z 2.1); the case core spec §7 (the tallest back parts 0.150 mm from the floor's front face); the [pocket floor study](../../studies/pocket-floor/README.md) (matrix and decision); the [device thermal model](../../../board/studies/thermal/device/README.md).

## Context

- The case core built the pocket floor as a 0.4 mm polycarbonate plate, moulded with the walls. Board ADR 0020 asks for a metal floor with an insulated window edge. The case and the board disagreed.
- The matrix compared PC 0.4 mm, aluminium 5052-H32 0.3 mm and stainless 304 0.2 mm, each metal with a 0.05 mm liner:

  | Option | Budget held / table | Puncture | Stiffness | RF | Left to the pack | Mass |
  |---|---|---|---|---|---|---|
  | PC 0.4 mm | 2.80 / 2.60 W | 24 N/mm | ×1.0 | — | 0 | 1.6 g |
  | Aluminium 0.3 mm | 3.18 / 3.37 W | 68 N/mm | ×12.8 | 7.75 mm, pass | +0.05 mm | 2.8 g |
  | Stainless 0.2 mm | 3.03 / 3.07 W | 103 N/mm | ×10.5 | 7.75 mm, pass | +0.15 mm | 5.5 g |

  The thermal budget is the dissipation the body sustains within IEC 62368-1 TS1 less the governor's 4 °C margin (product ADR 0010).

## Decision

1. **The floor is an aluminium 5052-H32 sheet, 0.3 mm thick, with a 0.05 mm polyimide liner on its board face.**
   - The liner's face lies at the layer's front face (z 2.1), so the clearance to the board's back parts does not change.
   - The liner wraps over the contact window's edge.
   - The metal keeps 0.5 mm from the battery contacts and the pack's pads.
2. **It is a part of its own.** The case core no longer builds a floor. It builds:
   - a ledge along each side wall, stopped at the side buttons' reliefs;
   - a rib from each datum pillar to its side wall.

   The sheet clears every core feature that passes through it by 0.2 mm. Where the holes would leave metal narrower than 0.6 mm, they merge into one notch from the sheet's edge. At each lower corner, the boss, its rib, the datum pillar and the pillar's rib share one notch.
3. **Low scale:** a laser-cut or etched sheet with the liner laminated, bonded to the ledges. **High scale:** a stamped sheet with its liner, insert-moulded into the core, the bosses and pillars overmoulded through its holes.
4. **Why aluminium:**
   - Against PC: +0.38 W of budget held and +0.77 W on a table, 2.9 times the puncture resistance, about 13 times the stiffness, and the RF rule met.
   - Against stainless: +0.15 W and +0.30 W of budget, at half the mass. Aluminium's puncture resistance is already about three times PC's, so the budget weighs more: it is what feeds the sustained headphone output before the device governs its dissipation (T1-083).

## Consequences

- `case/pocket-floor/` generates the sheet: `case/export/t1-pocket-floor.step` and its checks.
  - The liner sits 0.150 mm from the lowest back part, and the sheet 0.200 mm: with the board 1.052 mm (stack-up v4) the floor stands 0.002 mm under its layer's front face to keep them.
  - The STEP interference against the board (0.2 mm) and the core waits for a board STEP exported from the current board. The build refuses an older one. Until then, the plan's clearances above cover the sheet: it is flat, between z 1.75 and 2.1.
- Board ADR 0020 and the case now agree, and ADR 0020 stays as it is.
- The device thermal model takes the aluminium floor.
- **UNVERIFIED:**
  - the material values, until the sheet's certified values replace them;
  - the liner's part;
  - the sheet's support along its edges that have no ledge (the top end, and the left edge beside the side buttons), under the pack's preload. The prototype checks the sheet's flatness with the pack fitted;
  - the two clearances to the board's back parts, 0.150 mm from the liner and 0.200 mm from the sheet, which the floor now meets exactly. Neither has a cited basis: the sheet's 0.200 is the case's STEP interference clearance against the board, and the liner's 0.150 was set with it. What they must cover is the sheet's deflection toward the board under the pack's preload and swelling and under a drop, against the stiffest back parts, and the liner's wear where a part could touch it. The basis is the sheet's deflection, computed from the pack's pressure (its data sheet) and measured on the prototype with the pack fitted; the 0.048 mm left to the pack in the layer is the margin to move the floor if they must grow.
