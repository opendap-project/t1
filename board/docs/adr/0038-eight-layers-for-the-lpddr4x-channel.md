# ADR 0038: Eight layers for the LPDDR4X channel (stackup v4)

- **Status:** Accepted (2027-01-01).
- **Date:** 2027-01-01 (decision taken by the maintainers on 2027-01-01)
- **Basis:** PCB-S-22 (a routing shortfall found at placement goes back to the maintainers as a stack-up question, under PCB-S-03); PCB-S-03 (the layers that are needed in the end are fine); PCB-S-01 (1.0–1.2 mm); the [LPDDR4X route study](../../studies/layout/ddr-route/README.md) and its [lever matrix](../../studies/layout/ddr-route/results/levers.md); the [8-layer candidate study](../../studies/si/stackup-8l/README.md); [`stackup-v4.toml`](../../hardware/stackup/stackup-v4.toml), checked with `odw stackup check` and `coupling`.
- **Supersedes:** [ADR 0030](0030-six-layer-stackup-v3-and-its-trades.md) for the layer count and the stack. Its trades 1 to 6 carry over to v4, as laid out below.

## Context

- Stackup v3 routes the core zone on L4 and L6, with no spare layer (ADR 0030 trade 8). PCB-S-22 sends a shortfall found at placement back to the maintainers.
- **The shortfall.** On the placed board the two LPDDR4X channels' flow capacity was λ 0.999, against the study's 1.2 bar:
  - no lever within the rules passed 1.2: spacing, dead copper, U2101 turned 180° (best 1.064);
  - the move the SoC shield frame allows (U2101 +4.5 mm) reached 1.225, but only with L4 at 2.7 × W;
  - the router's run 24 on that case left all 67 nets in conflict after seven rounds, the count no longer falling (lever matrix, study README).
- **The candidates.** Two 8-layer stacks, both 2+4+2 with v3's outer levels and RF geometry:
  - 8-P keeps the core-rail plane pair (L2/L3) and adds a second stripline, L6;
  - 8-D gives three striplines but drops the plane pair, and its L3/L4 broadside coupling is 12.35 % (PCB-S-12 and S-20 not met).
- **8-P's figures:**
  - 1.052 mm nominal. At the worst thickness tolerance it is 1.152 mm with the fab's ±0.10 mm (PCB-S-01), or 1.157 mm with ±10 %; the candidate study takes the worse of the two, 1.157 mm;
  - every impedance track at 77.5 µm or more, over the 3 mil floor.
  - flow capacity λ 1.460 on the placement as it stands, with L6 added as a third routing layer and 3 × W on both striplines (lever matrix); the bottleneck shrinks to a 0.6 × 0.3 mm spot.

## Decision

The maintainers decided the layer count. The stack, candidate 8-P, was chosen with it for the reasons below.

1. **The T1 main board is eight layers, HDI 2+4+2, 1.052 mm nominal** ([stackup v4](../../hardware/stackup/stackup-v4.toml), candidate 8-P).
   - **Dielectrics, top to bottom:** 2116 / 3313 / core 0.13 mm / 2116 / core 0.15 mm / 3313 / 2116.
   - **Vias:** stacked copper-filled microvias L1–L2–L3 and L8–L7–L6, buried vias L3–L6 (resin-filled, capped), through vias L1–L8.
   - **Presses:** three.
2. **Layer roles.**
   - L1: signal.
   - L2: the core and system rails' plane in the core zone, ground elsewhere.
   - L3: ground.
   - L4: stripline.
   - L5: ground, full layer.
   - L6: stripline.
   - L7: ground, full layer.
   - L8: signal (the SoC side).
3. **The LPDDR4X routes on L8, L6 and L4.** The SoC reaches L6 through the L8–L7–L6 microvias and L4 through the buried via. On both striplines the DDR tracks keep 3 × W from every other net, the two halves of a pair excepted (PCB-S-24). Near-end coupling at 3 × W: L4 0.93 %, L6 1.16 %. At 2 × W it is 2.70 % and 3.10 %, against 2.32 % on the outer layer (`odw stackup coupling`).
4. **ADR 0030's trades.**
   - **Kept:** 1 to 6. The core and system rails share L2, paired with L3 across 90 µm; the analog rails are joined by tracks; the I/O `VBUS` runs as outer pours; the power zone pours on L3 and L4; the audio rails run as tracks; the outer widths are 188 µm.
   - **Changed:** trade 7 becomes 3 × W on both striplines. Trade 8 is settled by this decision. Trade 9 improves, because the board gains two ground layers.
5. **The stack is confirmed by the fab's DFM review** before it is ordered, as v3 was: the stack as built, the buried drill and the coupons for every class.

## Consequences

- **Cost and DFM.** One process class above v3 at both scales: one more press, two more layers and a buried drill, with the same laser levels. At prototype scale the DFM review is the check. At production scale, layer registration across three presses drives the yield; warp is checked on the first panels (candidate study, "DFM at both scales").
- **Thickness in the body's stack (T1-031).** The case and board interface's thickness stack (its §1.1) gives the main board a 1.2 mm layer, PCB-S-01's maximum, not its nominal thickness. The 25.0 mm body therefore holds at 1.052 mm and at the worst thickness, 1.157 mm (the worse of the fab's +0.10 mm and +10 %, candidate study).
  - **Front face.** The board's front face stays at z +4.8, the top of its layer (case core spec §1). The board grows towards the back by 0.006 mm, so its back face (datum A, the boss tops) moves from +3.754 to +3.748.
  - **Back clearance.** The 1.5 mm back parts under the pocket go from 0.154 mm to 0.148 mm above the pocket floor.
    - The clearance is fixed by the datums, the boss tops and the floor, so the board's thickness tolerance does not reduce it.
    - It stays the open item it was: the pocket floor's check of the sheet face against the lowest back part, under its 0.2 mm limit, where the liner insulates (case ADR 0007, pocket-floor checks).
  - **Tolerance.** The board seats on its back face, so its thickness tolerance moves only the front face. The display-to-board gap absorbs that: 1.3 mm for front parts of at most 1.0 mm (PCB-Z-03), so at least 0.195 mm stays at the worst thickness.
  - **Who recomputes.** The case and its datums are rebuilt against the new back face.
- **Placement.** The U2101 move (+4.5 mm) and the relocation of U4101–U4103 are dropped unless v4's route needs them.
- **Applied in a following change:**
  - the stackup spec and the constraints (PCB-S-01 to S-03, S-14, S-15, S-19, S-22 to S-25, G-11, I-01 to I-10, P-22, P-23, A-20, R-03);
  - the net classes and the board's design rules;
  - the generator's layer count, planes and zones;
  - the BGA escape, rerun on v4;
  - the route data.

  Until then the board stays on stackup v3.
- **Proof on v4.** The lever matrix's v4 rows give the flow capacity on three DDR layers. The router's route on the v4 board is the proof, in stage S2.
