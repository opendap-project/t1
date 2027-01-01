# ADR 0003: The frame is glass-filled polycarbonate, the standoffs are threaded 17-4PH sleeves

- **Status:** Accepted
- **Date:** 2026-12-31
- **Notes:** (2026-12-31) Amended the same day, before it landed: the joint first decided, an M2 thread tapped in the frame, strips at about 0.11 N m, below what a repairer's screwdriver applies (T1-055). Items 3 to 5 now put the thread in a captive nut. (2026-12-31) Correction after it landed: items 3 and 6 put 2.07 mm of frame between the seat and the display's corners. The device's thickness stack (t1 `product/records/envelope.toml`, 25.0 mm, the T1-031 maximum) has no layer for it: the display module's back face is the seat, so the rigid module would rise by the frame's depth and the device would exceed T1-031 by 2.07 mm. (2026-12-31) Items 3 to 7 rewritten: the thread moves into the standoff, a threaded steel sleeve in the display gap, so nothing of the faceplate lies between the seat and the display and the stack holds. (2027-01-01) Item 8 added: what locates the frame in plane, which the interface left to the case. (2027-01-01) Item 8 corrected the same day: the posts first decided stood over the board's outline, which enters from the front after the core is prepared; the frame now locates on grooves in the walls.
- **Basis:** t1 [faceplate interface](../../../../product/docs/specs/faceplate-interface.md) (`interfaces/faceplate/interface.toml`, `[mechanical]` anchors: four M2 screws from the back into standoffs from z 4.8 to the seat at z 6.1); the flex-anchors matrix's option C at a standoff OD of 3.8 mm; board [ADR 0018](../../../../board/docs/adr/0018-antennas-and-certification-route.md) (the antenna on the top wall, its top band non-metallic); case [ADR 0004](../../../../case/docs/adr/0004-the-speaker-box-closed-by-its-module-board.md) and [ADR 0005](../../../../case/docs/adr/0005-the-back-cover-snaps-into-recesses-in-the-core-walls.md) (the body's parts in polycarbonate); the t1 product requirement that faceplates are not swapped regularly; T1-055 (repair with common tools); ISO 724, ISO 898-1, ISO 2306, ISO 273, ISO 3506-1 and ISO 3506-2 (the M2 thread, its stress area, its tap drill, its clearance hole, A2-70 screws and thin nuts of class 035); ASTM A564 (17-4PH, H1025); FED-STD-H28 (thread shear areas); ISO 7045 (the pan head screw); ISO 2768 (general tolerances); t1 `product/records/envelope.toml` (the 25.0 mm stack, T1-031); the matrices [`hardware/studies/frame-material`](../../hardware/studies/frame-material/results.md) and [`hardware/studies/anchor-joint`](../../hardware/studies/anchor-joint/results.md).

## Context

- The frame carries the display module. The four anchor standoffs sit under the display's corners: the anchors (x ±26.05 mm) fall inside the display footprint (54.46 mm wide). Above each standoff there is frame, then the display, and no room beside it.
- An M2 machine screw comes from the back through the case boss and the board hole and threads into the standoff. With option C the standoff is 3.8 mm across. An M2 tap drill (1.6 mm, ISO 2306) leaves a 1.1 mm wall. A heat-set or moulded-in insert does not fit a boss this small with any wall.
- The faceplate's material was not set by any faceplate or product document. FPT-009 (an aluminium tray) is withdrawn.
- None of the resin makers' data sheets could be read: their sites refused or did not render for automated access. Every material value in the matrix is **UNVERIFIED**, and the decision rests on what does not depend on those values.

## Decision

1. **The frame is polycarbonate with 10 % glass fibre (PC-GF10).** It is the only candidate that passes every column of the matrix:
   - **Thread and creep:** the fibre gives a stronger thread and less creep under the screw's standing preload than unfilled PC (**UNVERIFIED**).
   - **Antenna:** a polymer frame keeps the top band non-metallic (board ADR 0018).
   - **Colour and finish:** it has the core's base resin, so the colour matches. The visible rim is textured, because fibre at the surface lowers gloss.
   - **Manufacture:** machined from PC-GF stock for the prototype, moulded for production.
2. **Rejected.**

   | Candidate | Verdict | Why |
   |---|---|---|
   | PC, the core's resin | marginal | A tapped thread in unfilled PC is notch-sensitive and prone to stress cracking under a standing preload, and the preload relaxes by creep (**UNVERIFIED**). It is the fallback if PC-GF10's finish does not meet the design system on the first parts. |
   | PC/ABS | fail | It creeps more than PC under the standing preload, and it is another resin from the core's. |
   | PA66-GF30 | fail | It gives the strongest plastic thread, but it is another resin family: its colour and texture do not match the PC body, and humidity moves its dimensions and the display frame's flatness. |
   | Aluminium (machined or die cast) | fail | It gives a reusable metal thread, but the frame reaches the top band, which board ADR 0018 keeps non-metallic for the antenna. |

3. **The standoffs are threaded 17-4PH sleeves.** Each anchor's standoff is a sleeve of 17-4PH stainless (1.4542), aged to H1025, 3.8 mm across and 1.3 mm long, tapped M2, from the board's front face (z 4.8) to the seat (z 6.1). The seat is the display module's back face, and the device's stack (25.0 mm, T1-031) has no room between them, so nothing of the faceplate lies above the seat under the display. At x ±26.05 the sleeve reaches x ±27.95, past the display's edge at ±27.23: the frame holds it by that part of its ring, outside the display footprint.
4. **Why the sleeve, and why 17-4PH** (the anchor-joint matrix). The screw's tip can rise only to 0.1 mm under the display, so at the tolerances' root-sum-square the thread engages at least 0.72 mm. At that length the thread that strips first decides what a repairer breaks: the A2-70 screw's external thread strips at 1124 N (0.45 N m); a 17-4PH sleeve's internal thread at 2559 N (Rm 1070 MPa, ASTM A564, **UNVERIFIED**: not read). The joint passes when the sleeve outlives the screw by 1.5 × and at least its proof load (931 N, 0.37 N m), when its first failure stays above a repairer's 0.25 N m (**UNVERIFIED**), and at 3 × the specified 0.040 N m:

   | Option | Device | Fails first | Antenna, the head's face to the wall | Verdict |
   |---|---|---|---|---|
   | 17-4PH sleeves, H1 at y 41.57, H2 at y 41.3 | 25.00 mm | the screw's thread (the sleeve 2.28 ×) | 2.73 mm, 0.29 dB | **chosen** |
   | A4-80 sleeves, H1 at y 41.57, H2 at y 41.3 | 25.00 mm | the screw's thread (the sleeve 1.70 ×) | 2.73 mm, 0.29 dB | passes; class 80 is not assured in a sleeve turned from bar |
   | 17-4PH sleeves, the holes where they were | 25.00 mm | the screw's thread | 2.0 mm, 0.66 dB | fail: antenna |
   | Zinc-plated steel or brass sleeves | 25.00 mm | the sleeve's thread (0.98 × or 0.77 ×) | — | fail: a stripped sleeve scraps the frame |
   | PA66-GF30 or PEEK sleeves at H1 and H2 | 25.00 mm | the sleeve's thread (0.23 ×), 0.105 N m | 2.0 mm of 2.0 | fail: under the hand torque |
   | A DIN 562 nut in the gap at H1 and H2 | 25.00 mm | the screw's thread, the nut 1.06 × | 2.0 mm of 2.0 | fail: not 1.5 ×; its corners cross the flex at H1 and PCB-H-01 |
   | A metal tray in the gap | 25.00 mm | the screw's thread | 3.3 mm of 5.0 (large metal) | fail: antenna; a sheet in the display gap |
   | Captive DIN 562 nut above the seat (the joint first landed) | 27.07 mm | — | — | fail: T1-031 |
   | The same, the height taken from the battery layer | 25.00 mm | — | — | fail: −19 % battery (reference only) |
   | Anchors in the case walls | 25.00 mm | — | — | fail: no corner position clears the board (the case core's column search); the flex's arm takes the left wall band |

   An over-torque strips or snaps a standard M2 × 3, never the sleeve. The first prototype measures a precision screwdriver's torque on M2, the sleeve's hold in the frame, the thread's strip, the seat's yield and the joint over repeated re-use.
5. **The screw: ISO 7045 M2 × 3, cross recess H (PH0), A2-70, 0.04–0.08 N m.** PH0 is the speaker box's M1.6 bit, so the device opens with one driver (T1-055). The case boss sinks the head's seat 1.06 mm (a 4.2 mm counterbore), so the tip stays 0.1 mm under the display (z 5.53 to 6.00). The boss's length is a critical dimension of the case core, ISO 2768-f. The wall round the counterbore is 0.6 mm or none, never a thin skin: at H2, H3 and H4 a 5.4 mm collar over the counterbore's depth; at H1 the Action button on the board's back stands 2.1 mm from the centre, so that boss is as wide as the counterbore (4.2 mm) and starts at its floor: the head's seat is the boss's end, and the screwdriver's 4.2 mm path clears the button. The case core's plan sets each anchor's form from the back parts that reach into the counterbore's band. The upper torque stays under a third of the screw's first thread failure.

   The head bears on the counterbore's floor in the case core's PC, the annulus from its 4.0 mm to the boss's 2.7 mm bore (opened with the board's hole for the board datum, board ADR 0036). At PC's 62 MPa yield (**UNVERIFIED**, conservative for a confined seat) that seat yields at 424 N, 0.170 N m: before either thread and under a repairer's 0.25 N m. The failure is benign: the head sinks a little into the floor, the clamp relaxes, and nothing strips or breaks. The design clamp (100 N) loads it to 14.6 MPa, 24 % of the yield, so a seat that has yielded still takes the clamp on re-tightening. The load is compressive under a flat head, with no wedge to open the boss, and the counterbore's floor meets its wall in a 0.1 mm radius, inside the clearance the head leaves (PC is notch-sensitive). So the hand torque is met two ways: by the joint for the threads, where the screw fails first and the sleeve survives, and by the tool for the seat: the repair notes specify a torque-limited PH0 driver at 0.08 N m. If the prototype shows the seat creeping, a steel washer under the head at H3 and H4 is the allowed upgrade; those anchors are far from the antenna, and H1 and H2 keep the bare head.
6. **The flex at the anchors.** The flex's arm and head pass the anchors outside the display footprint, 2.10 mm from the H1 and H3 centres, 0.2 mm off the sleeves. There the frame stands in the display layer, and the flex runs in a channel in its underside just above the seat. The stack is data in [`hardware/anchor-stack.toml`](../../hardware/anchor-stack.toml); the flex's tests check it, that no layer lies under the display, and that the screw's tip stays under it:
   - within 3.0 mm of an anchor the flex is bare: no part and no stiffener;
   - board parts under the keep-out stay at least 0.1 mm under the seat.
7. **The top anchors and the antenna.** The joint's metal (the screw, its 4.0 mm head and the sleeve, about 4.6 mm) falls under the 3.0 mm tier of board ADR 0018 item 5's note for metal within a 4.0 × 5.0 mm cylinder (**UNVERIFIED** until the prototype's measurement). The joint itself, run in the same model, loses 0.66 dB at 2.0 mm, 0.38 dB at 2.5, 0.29 dB at 2.73 and 0.23 dB at 3.0 against a 0.5 dB limit, so it passes from 2.5 mm. H2 sits at y 41.3 (the head 3.0 mm from the wall). H1 sits at y 41.57 (2.73 mm, 0.29 dB): the Action button under it bounds the hole, with PCB-H-01's entry for a washerless pan head (the head's diameter plus 0.2 mm for the driver). The sleeve is floating: it bears on the board's solder mask round an unplated hole, as the screw does.

8. **The frame locates on three grooves in the core's walls; the screws only clamp.** The frame's edge carries three tabs, 1.5 mm wide at z 6.4 to 7.6, reaching 0.79 mm past it: on its top and bottom edges at x 18.0 and on its right edge at y 0. Each drops into a groove in the core's wall, 1.6 mm wide and 0.72 deep, open to the front rim down to z 6.3 ([faceplate interface](../../../../product/docs/specs/faceplate-interface.md) §8, `[mechanical] alignment`). The top and bottom grooves set x and the rotation, the right one y. The four M2 screws float in the board's and the case's 2.7 mm bores (board ADR 0036), so they cannot locate the frame. The case's [`faceplate-location`](../../../../case/studies/faceplate-location/README.md) tool stacks five options for the visible gap between the frame's edge and the core's walls, and for the picture's centre:
   - the edge on the core's opening rests on a wall;
   - spigots on the H3 and H4 sleeves carry the board's own error into the frame;
   - posts on shelves from the walls stand over the board's outline, which enters from the front after them, so they need notches in the board;
   - pins through the board pass at ±0.065, with two pins, two board holes and two pillars;
   - the wall grooves pass at ±0.045, with no new part and no change to the board.

   At ±0.045 on each feature of the chain (the grooves, the walls, the tabs and the frame's edges), the gap spreads ±0.145 (RSS) about a 0.43 mm nominal, and the location moves the picture ±0.13. A tab's worst shift normal to its wall is ±0.26, so it engages its groove 0.36 and stays 0.1 clear of its floor. Those features are critical dimensions, machined to the drawing at the prototype and held in the tools at production (**UNVERIFIED**: confirmed on the first shots), and the 0.48 mm of wall behind each groove is for the moulder to confirm. The pins are the fallback. The top and bottom tabs sit east of the flex's head and foot, and the right one clear of the flex's arm on the left; the sites are provisional with the flex's geometry.

| DFM | Low scale (prototype) | High scale (production) |
|---|---|---|
| Frame | Machined from PC-GF stock (carbide tools); printed in PC for fit trials | Moulded; the gate sets the fibre's orientation; warp checked on the first shots |
| Anchors | Turned 17-4PH sleeves, aged to H1025, pressed or bonded into the frame's ring outside the display | Sleeves insert-moulded into the frame; no tapping |
| Head seat | A printed or machined core, as drawn | The wall round each counterbore is 0.6 mm or none: at H2, H3 and H4 a 5.4 mm collar over the counterbore's depth (no back part comes down into it); at H1 the Action button leaves 0.01 mm, so the seat is open, the boss starting at the counterbore's floor. A moulded PC wall of 0.5–0.6 mm is **UNVERIFIED**: the moulder confirms it with a mould-flow analysis of the core |
| Case boss | Machined counterbore; the boss's length held to ±0.05 mm | Moulded counterbore; the boss's length a critical dimension, checked on first shots |
| Location (item 8) | The frame's tabs and edges machined to ±0.045 mm; the core's grooves machined with its walls | The frame's tabs and edges and the core's grooves critical dimensions at ±0.045 mm, the tools tuned on the first shots (**UNVERIFIED**) |
| Assembly | A PH0 torque driver at 0.04–0.08 N m | The same, on the line |

## Consequences

- **Prototype measurements** replace the joint matrix's assumptions: the torque a repairer applies to an M2 screw, the sleeve's strip torque and its hold in the frame, and 10 re-use cycles. They also check the rim's finish against the design system.
- **The data sheet.** The grade is chosen when its maker's data sheet can be read. Its values then replace the matrix's typical ones. With the sleeve carrying the thread, they no longer set the joint's torque.
- **The faceplate interface** records the joint in the anchors' `fastener` table: an ISO 7045 M2 × 3 into the faceplate's threaded sleeve, 0.04–0.08 N m.
- **The case core** sinks each boss's screw seat 1.06 mm and calls out the boss's length as a critical dimension (case `core/core.toml` `[board_mount]`).
- **An over-torque** strips or snaps the standard M2 × 3, never the sleeve, which is part of the frame.
- **Other faceplates** choose their own frame. This ADR fixes only the touch faceplate's. The interface still requires the four standoffs at the anchor centres.
