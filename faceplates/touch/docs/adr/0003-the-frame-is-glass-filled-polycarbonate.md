# ADR 0003: The frame is glass-filled polycarbonate, the anchors thread into captive nuts

- **Status:** Accepted
- **Date:** 2026-12-31
- **Notes:** (2026-12-31) Amended the same day, before it landed: the joint first decided, an M2 thread tapped in the frame, strips at about 0.11 N m, below what a repairer's screwdriver applies (T1-055). Items 3 to 5 now put the thread in a captive nut. (2026-12-31) Correction after it landed: items 3 and 6 put 2.07 mm of frame between the seat and the display's corners. The device's thickness stack (t1 `product/records/envelope.toml`, 25.0 mm, the T1-031 maximum) has no layer for it: the display module's back face is the seat, so the rigid module would rise by the frame's depth and the device would exceed T1-031 by 2.07 mm. The material (items 1 and 2) stands; the anchor joint (items 3 to 7) is open until it is decided within the stack; the flex's tests carry the check as an expected failure until then.
- **Basis:** t1 [faceplate interface](../../../../product/docs/specs/faceplate-interface.md) (`interfaces/faceplate/interface.toml`, `[mechanical]` anchors: four M2 screws from the back into standoffs from z 4.8 to the seat at z 6.1); the flex-anchors matrix's option C at a standoff OD of 3.8 mm; board [ADR 0018](../../../../board/docs/adr/0018-antennas-and-certification-route.md) (the antenna on the top wall, its top band non-metallic); case [ADR 0004](../../../../case/docs/adr/0004-the-speaker-box-closed-by-its-module-board.md) and [ADR 0005](../../../../case/docs/adr/0005-the-back-cover-snaps-into-recesses-in-the-core-walls.md) (the body's parts in polycarbonate); the t1 product requirement that faceplates are not swapped regularly; T1-055 (repair with common tools); ISO 724, ISO 898-1, ISO 2306, ISO 273, ISO 3506-1 and ISO 3506-2 (the M2 thread, its stress area, its tap drill, its clearance hole, A2-70 screws and thin nuts of class 035); DIN 562 (the thin square nut); the matrix [`hardware/studies/frame-material`](../../hardware/studies/frame-material/results.md).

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

3. **The anchors thread into captive nuts.** The M2 machine screw passes the standoff and threads into a thin square nut, DIN 562 M2 (s 4.0 mm, m 1.2 mm), stainless A2. The nut sits in a square pocket of the frame above the standoff:
   - the standoff takes a 2.2 mm clearance bore (ISO 273 fine, as the board's hole). Its wall is 0.8 mm, and the clamp's compression in it is about 13 MPa;
   - the frame reaches 2.07 mm above the seat at each anchor (item 6): **open, this exceeds T1-031** (see the Notes);
   - the pocket stops the nut turning and holds it when the screw is out; the display closes it.
4. **Why the nut** (the tool's joint matrix; the clamp 100 N per anchor, so the specified torque 0.040 N m; a repairer's precision screwdriver taken at 0.25 N m on an M2 screw, **UNVERIFIED**):

   | Option | Fails first, at | Margin over the specified torque | A repairer's screwdriver | Verdict |
   |---|---|---|---|---|
   | Captive DIN 562 nut | the nut, 0.29 N m (ISO 3506-2 class 035 proof load; the screw itself at 0.37 N m) | 7.2 × | survives | **chosen** |
   | Tapped M2 in the frame, 2.0 mm | the frame's thread, 0.11 N m | 2.8 × | strips | fail |
   | Thread-forming screw for thermoplastics, 30° flank, 2.0 mm | the frame's thread, 0.18 N m | 4.5 × | strips | fail; also a proprietary thread, not the interface's M2 |
   | Tapped M2, the frame deepened to 5 mm | the frame's thread, 0.28 N m | 7.1 × | survives | fail: the frame under the display grows 3 mm |
   | Press-in insert for plastics | — | — | — | fail: no wall round an insert in a 3.8 mm boss |

   A stripped or lost nut is a standard part, and so is the screw: the faceplate itself is never the part that fails.
5. **Assembly torque 0.04–0.09 N m.** The lower end gives the 100 N clamp, the upper end stays under a third of the nut's strength. The thread is metal, so it takes repair and the occasional faceplate change, 10 cycles and more.
6. **The pocket's keep-out, and the flex.** In plan the flex passes 2.10 mm from the H1 and H3 centres, and no M2 nut is narrower than 2.0 mm to its flats. So they are separated in z, and the flex keeps one level: it runs in a channel recessed into the frame's underside, and a frame floor covers it under each nut. The stack at each anchor, from the seat (z 6.1) up, is data in [`hardware/anchor-stack.toml`](../../hardware/anchor-stack.toml). The flex's tests check it:

   | Layer | Thickness (mm) | Source |
   |---|---|---|
   | Channel clearance below the flex | 0.05 | design choice |
   | The flex | 0.168 | faceplate flex spec §3 (finished 2-layer stack) |
   | Its adhesive to the channel's ceiling | 0.05 | design choice (**UNVERIFIED**, the tape's data sheet) |
   | Frame floor under the nut | 0.30 | design choice |
   | The nut | 1.20 | DIN 562 M2 |
   | Skin to the display | 0.30 | design choice |

   - The nut sits 0.30 mm of frame above the flex.
   - The frame reaches 2.07 mm above the seat at each anchor. **Open:** no layer of the device's stack holds it, so it exceeds T1-031 by 2.07 mm (see the Notes).
   - Within 3.0 mm of an anchor the flex is bare: no part and no stiffener.
   - The nut's flats lie on the body's x and y axes.
   - Board parts under the keep-out stay at least 0.1 mm under the seat.
7. **The nut near the antenna.** The nut sits at the screw's own place, inside the 4.0 mm pan head's footprint (ISO 7045), so the top anchors carry no metal beyond what they already have (board ADR 0018).

| DFM | Low scale (prototype) | High scale (production) |
|---|---|---|
| Frame | Machined from PC-GF stock (carbide tools); printed in PC for fit trials | Moulded; the gate sets the fibre's orientation; warp checked on the first shots |
| Anchors | A machined square pocket, flats on x and y; the nut dropped in before the display | A moulded pocket; the nut placed by hand or a feeder before the display; no tapping |
| Assembly | A torque driver at 0.04–0.09 N m | The same, on the line |

## Consequences

- **Prototype measurements** replace the joint matrix's assumptions: the torque a repairer applies, the nut's strip torque in its pocket, and 10 re-use cycles. They also check the rim's finish against the design system.
- **The data sheet.** The grade is chosen when its maker's data sheet can be read. Its values then replace the matrix's typical ones. With the nut carrying the thread, they no longer set the joint's torque.
- **The faceplate interface.** The anchors' standoff OD goes to 3.8 mm, with H3 at (−26.05, −27.0), and the interface records the joint: an M2 machine screw from the back into a nut the faceplate carries, at 0.04–0.09 N m. Both land with the board's hole move (flex-anchors option C), not in this change. The screw's length follows from the stack; it is interface data too.
- **Other faceplates** choose their own frame. This ADR fixes only the touch faceplate's. The interface still requires the four standoffs at the anchor centres.
