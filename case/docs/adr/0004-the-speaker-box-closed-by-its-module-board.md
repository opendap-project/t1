# ADR 0004: The speaker box, closed by its module board and screwed into the core

- **Status:** Accepted (2026-12-31).
- **Amends:** [board ADR 0035](../../../board/docs/adr/0035-the-speaker-in-its-own-box-under-the-jacks.md) (the box's envelope, its clips into the core, its front gasket).
- **Date:** 2026-12-31
- **Basis:** board ADR 0035 (the speaker, its springs' window, the spring pins and their stack-up); T1-016 (the speaker audible and unobstructed); T1-040; the CMS-20143-158X data sheet (12/01/2025): 20 ± 0.2 × 14 ± 0.2 × 4.0 ± 0.15 mm, rated in a 1 cm³ box; the case core's data and checks; ISO 2338, ISO 286-2, ISO 273, ISO 7045.

## Context

- Board ADR 0035 left open the box's clips into the core and its front gasket, and reserved an envelope from the speaker search (x −27.55 to 1.25, y −46.0 to −28.75, z −10.55 to −3.0).
- The module board's top must sit at z −3.7: the spring pins work at 7.45 mm to the board's back face. Its underside is then at −4.3, and the speaker's springs need it 4.1 to 4.25 mm from the speaker's front seat.
- The speaker cannot pass through a 6.8 mm wide module board, so a box with an integral top would need a second closing part.
- With the module board's underside as the chamber's ceiling and a wall between the speaker and the duct, the envelope holds about 0.8 cm³, less than the 1 cm³ rating box. The HAT cable's fold starts at x 1.62 above y −38.91; below it, along the bottom wall, the space to x 18 is free from the back cover to the board parts.
- The pins push the box away from the board, toward the back cover, with about 2.2 to 3.0 N.

## Decision

1. **The module board is the box's lid.** It covers the body's main outline (less 0.05 mm a side) and rests on the walls' tops through a die-cut adhesive frame, which seals it. Its underside is the springs' datum: the walls' tops and the seat rim are one critical dimension of the body.
   - The speaker sits face down on a 0.8 mm rim with an adhesive ring, its front face at z −8.475: the springs at 4.175 mm, the middle of their window. Three locators and the −y wall hold it in plane.
   - The front volume is inside the rim, its floor at −9.55. A duct passes under the rim's −y side (z −9.55 to −9.0, a 0.425 mm bridge carried by three ribs) and through the −y wall to the core's slit, which moves to the same z.
   - A tower under the module board between the spring pins carries their load into the floor.
   - Three pegs pass through the module board: two beside the pins locate it, one beside the speaker's left spring holds it. All three are heat-staked, which also seals their holes. The module board's vias are tented.
2. **The back chamber extends along the bottom wall** under the USB-C, x 1.25 to 15.80 and y −46.0 to −39.42, its top at −3.0. The tool searches the shortest extension that gives **1.2 cm³** (the rating box and 20 % for the parts in it).
3. **Into the core: one screw, two dowels, two lugs.**
   - An ear at the extension's end takes one M1.6 pan-head screw from the back, into a lug on the core's bottom wall. A fin on the box's left end sits under a lug on the left wall. The lugs' undersides are the box's z seats.
   - Two ISO 2338 1.0 h6 dowels, pressed into the lugs, locate the box: a reamed round hole in the ear and a slot in the fin, 46 mm apart.
   - Snap clips were not chosen: the pins' load pushes the box toward the back cover, so a clip would carry it. One screw fixes the box both ways and makes repair the reverse of assembly.
4. **The front gasket** is die-cut, on the body's −y face around the duct, compressed to 0.3 mm against the acoustic membrane on the core wall's inner face, with a land of 1 mm or more.
5. **Material:** polycarbonate, machined at low scale and moulded at high scale. It is heat-stakeable. Decided for the prototype, provisional for production.

## Consequences

- **Checks** (`case/speaker-box/cad/checks.md`):

  | Check | Value |
  |---|---|
  | Springs' window | 4.110 to 4.240 mm at low scale, 4.100 to 4.250 at high scale (needs ±0.035 on the rim-to-walls dimension) |
  | Spring pins' working height | 7.454 mm |
  | Box at the spring pins, in plane | 0.064 mm at low scale (hole positions ±0.025) and 0.083 mm at high scale (±0.035), within the ADR 0035 budget of 0.10 |
  | Back volume | 1.206 cm³ by boxes, 1.203 cm³ measured on the solid |
  | Nearest thing | 0.2 mm |

- **Design for manufacturing:**

  | Item | Low scale (prototype, small batches) | High scale (production) |
  |---|---|---|
  | Body | Machined polycarbonate; critical dimensions in one setup | Moulded; the duct and the holes in the pull direction, no side action; critical dimensions in a precision mould |
  | Assembly | Adhesive ring, speaker, adhesive frame, module board over the pegs, three stakes with a soldering-iron tip, gasket; the box onto two dowels, one screw | Same steps by fixture; die-cut adhesives from a reel, a heat-staking press, an automatic screwdriver |
  | Yield risk | The springs' window; the stakes' seal; the gasket's compression | Same; a leak test of the closed box at incoming inspection |
  | Rework and repair | Back cover off, one screw: the box drops off its dowels without touching the board | Same |

- **Ingress:** the box is closed on its own. Its only opening is the duct, sealed to the slit by the gasket around the membrane (IP65 aimed at, never a blocker).
- The case core builds the two lugs, the dowels' blind holes and the screw's thread: a heat-set M1.6 insert (RAF M16X115H) in a 6.25 mm boss grown from the right lug, at both scales ([speaker-screw study](../../studies/speaker-screw/README.md); its pull-out in PC **UNVERIFIED**). The back cover's fixing stays clear of the box along the bottom wall from x −27.55 to 19.60.
- The speaker module board grows to the lid's outline (28.7 × 17.15 mm), with three 0.9 mm holes. Its speaker lands follow the speaker, 1.15 mm further toward +y than in board ADR 0035.
- **UNVERIFIED** until measured or stated by the makers: the speaker frame's width under the rim; the adhesives' thickness tolerance; the stake heads' size; the gasket's compression; the back volume's acoustic effect; the critical tolerances at both scales. The prototype measures the springs' window and the back chamber's leak.
