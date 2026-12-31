# ADR 0031: Through vias in and near pads resin-filled and capped

- **Status:** Accepted (2026-12-31).
- **Date:** 2026-12-31
- **Basis:** PCB-G-10 (a via in a pad is filled and capped, IPC-4761 type VII; exposed-pad thermal vias resin-filled and capped, a stated fab requirement); PCB-D-10 (an open via keeps its hole 0.2 mm from an SMD pad); PCB-P-10 (the SoC's decoupling on the front, under it); PCB-S-02 (the HDI build); [stackup v3](../specs/stackup.md) §1 (through vias 0.20 / 0.46 mm, copper-filled microvias); the fab's "filled with resin and capped" via option [P11, P16]; the BGA escape study on the placed board ([`studies/layout/bga-escape`](../../studies/layout/bga-escape/), `ESCAPE_BOARD`, routing stage S1).

## Context

- The SoC sits on the back and its decoupling on the front, under it (PCB-P-10). Its supply balls reach their planes through through vias placed at the interstitial sites between the balls, and the front capacitors stand over the same area.
- Run on the placed board, the escape engine treats a capacitor pad on one of the SoC's supply nets as part of that net: a through via of the rail may land on the pad of a capacitor of the same rail. That is the shortest path from the capacitor to the ball, and PCB-G-10 already asks every decoupling capacitor to reach its plane through a via in its pad.
- On the placed board of 2026-12-31 the escape closes: 238 signal balls out (136 on L6, 102 on L4), every supply ball on its rail, KiCad DRC 0 errors. It uses 61 through vias, all inside the RK3566 escape area (rule area `BGA_ESCAPE`); 35 of them touch a capacitor pad of their own rail (8 with their centre inside the pad), and 38 have their hole within 0.2 mm of an SMD pad, where PCB-D-10 allows only a filled and capped via.
- PCB-G-10 already requires IPC-4761 type VII for a via in a pad and for the exposed-pad thermal vias, so the order carries the fab's resin fill and cap option either way (fab note, question Q4). No fab source states that this HDI build fills every through via in one process, so the treatment is scoped to the vias that need it.

## Decision

1. **A plated through via is resin-filled and capped, plated over (IPC-4761 type VII), when it touches an SMD pad or its hole is within 0.2 mm of one (PCB-D-10), or when it stands in the RK3566 escape area (`BGA_ESCAPE`)**, where the through vias sit among the SoC's balls and under its front decoupling. The exposed-pad thermal vias are already in this class (PCB-G-10). Other through vias stay open.
2. The board's build marks each via of that class filled and capped once the route data is applied (`hardware/main-board/pcb/via_treatment.py`), so the routing stages carry the treatment and PCB-D-10 reads it.
3. The laser microvias stay copper-filled and plated over (stackup v3 §1); the build marks them filled and capped too, which is what they are.

## Consequences

- PCB-D-10 holds on the routed board: a through via near an SMD pad is filled and capped, and an open one keeps its distance.
- The fab notes state the treatment for the through vias in and near pads and in the escape area, and question Q4 asks the fab to confirm it for them as well as for the exposed-pad vias.
- A flat, capped surface lets the decoupling capacitors sit on via-in-pad lands under the SoC (PCB-G-10).
- The resin fill and cap step was already in the order for the exposed-pad vias; this decision adds the escape area's through vias and those beside pads to it.
