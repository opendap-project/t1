# ADR 0003: The frame is glass-filled polycarbonate

- **Status:** Accepted
- **Date:** 2026-12-31
- **Basis:** t1 [faceplate interface](../../../../product/docs/specs/faceplate-interface.md) (`interfaces/faceplate/interface.toml`, `[mechanical]` anchors: four M2 screws from the back into standoffs from z 4.8 to the seat at z 6.1); the flex-anchors matrix's option C at a standoff OD of 3.8 mm; board [ADR 0018](../../../../board/docs/adr/0018-antennas-and-certification-route.md) (the antenna on the top wall, its top band non-metallic); case [ADR 0004](../../../../case/docs/adr/0004-the-speaker-box-closed-by-its-module-board.md) and [ADR 0005](../../../../case/docs/adr/0005-the-back-cover-snaps-into-recesses-in-the-core-walls.md) (the body's parts in polycarbonate); the t1 product requirement that faceplates are not swapped regularly; T1-055 (repair with common tools); ISO 724, ISO 898-1, ISO 2306 and ISO 3506-1 (the M2 thread, its stress area, its tap drill, A2-70); the matrix [`hardware/studies/frame-material`](../../hardware/studies/frame-material/results.md).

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

3. **The thread.** A tapped M2 × 0.4 thread:
   - it is cut in a 1.6 mm bore, machined for the prototype and cored then tapped after moulding for production;
   - its wall is at least 1.0 mm (1.1 mm at OD 3.8);
   - it engages at least 2.0 mm: the standoff's 1.3 mm plus 0.7 mm in the frame;
   - the frame therefore reaches at least 2.0 mm above the seat at each anchor: 0.7 mm of engagement, 1.0 mm of the blind tap's run-out and 0.3 mm of skin to the display.
4. **Torque-limited.** PC-GF10 would need about 6.6 mm of engagement to carry the screw's proof load (A2-70, 931 N), against the 2.0 mm the anchors have. So the joint is specified by its assembly torque:
   - at most **0.057 N m**, the modelled strip torque over 2 (**UNVERIFIED**: yield, nut factor and the thread's shear area are typical or simplified, the tool's inputs);
   - the clamp at that torque is about 140 N per screw.
5. **Re-use.** The thread is meant for repair and the occasional faceplate change, 10 cycles, not for regular swaps.

| DFM | Low scale (prototype) | High scale (production) |
|---|---|---|
| Frame | Machined from PC-GF stock (carbide tools); printed in PC for fit trials | Moulded; the gate sets the fibre's orientation; warp checked on the first shots |
| Anchors | Drilled 1.6 mm and tapped M2 | Cored 1.6 mm, tapped after moulding |
| Assembly | A torque driver set to the specified torque | The same, on the line |

## Consequences

- **Prototype measurements** replace the matrix's assumptions:
  - the strip torque at 2.0 mm engagement;
  - the preload's relaxation over time;
  - 10 re-use cycles at the specified torque;
  - the finish of the rim against the design system.

  If the strip torque is too low for a repairer's small screwdriver, there are two fixes: a deeper frame (more engagement) or a coarser-pitch thread-forming screw for plastics. Either one changes the interface's screw and is a new decision.
- **The data sheet.** The grade is chosen when its maker's data sheet can be read. Its values then replace the matrix's typical ones. The torque is set again with them.
- **The faceplate interface.** The anchors' standoff OD goes to 3.8 mm, with H3 at (−26.05, −27.0). That lands with the board's hole move (flex-anchors option C), not in this change.
- **Other faceplates** choose their own frame. This ADR fixes only the touch faceplate's. The interface still requires the four standoffs at the anchor centres.
