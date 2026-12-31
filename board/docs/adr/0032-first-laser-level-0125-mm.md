# ADR 0032: First laser level at 0.125 mm, 0.275 mm land

- **Status:** Accepted (2026-12-31).
- **Date:** 2026-12-31
- **Basis:** PCB-G-03 (laser microvia); PCB-R-03 (RF microstrip 230–240 µm over its ground, L1 to L3 and L6 to L4); PCB-S-12 (the core-rail plane pair L2–L3 at most 90 µm apart); PCB-S-01 (1.0–1.2 mm); [stackup v3](../specs/stackup.md) §1; the fab's laser drill, 4 mil standard and 8 mil maximum in a dielectric of at most 0.15 mm [P3], and its blind-via aspect ratio of 1:1 ([rigid-flex capabilities](https://www.pcbway.com/fpc-rigid-flex-pcb/rigid-flex-pcb.html), the only aspect ratio the fab publishes for blind vias); the BGA escape study on the placed board ([`studies/layout/bga-escape`](../../studies/layout/bga-escape/), `ESCAPE_BOARD`, `ESCAPE_MV`); `odw stackup stack`.
- **Amends:** [ADR 0030](0030-six-layer-stackup-v3-and-its-trades.md): the first laser level's drill and land

## Context

- Stackup v3 drills the first laser level (L1–L2 and L6–L5) at 0.10 mm in 120 µm of 2116 prepreg: an aspect ratio of 1.2:1. The fab publishes a blind-via aspect ratio of 1:1 on its rigid-flex page and no other figure for its rigid HDI builds, so the first level is over the only published limit. The second level (L2–L3 and L5–L4) sits in 90 µm of 3313: 0.9:1 at 0.10 mm, and 0.72:1 at the 0.125 mm / 0.275 mm the escape study and the board's route profile already give it.
- Two ways bring the first level to 1:1 or less: a wider laser hole in the same prepreg, or a thinner outer prepreg with the same hole.
- A thinner outer prepreg does not fit the stack's other constraints. PCB-R-03 holds L1 to L3, and L6 to L4, at 230–240 µm: the outer prepreg, the 25 µm of L2 (L5) and the inner prepreg. PCB-S-12 holds the inner prepreg on the core side at 90 µm or less. The outer prepreg is therefore at least 115 µm, and a 0.10 mm hole in it is at least 1.15:1. `odw stackup stack` on the stack with a 100 µm outer prepreg: L1 to L3 and L6 to L4 at 215 µm, under PCB-R-03's 230 µm.
- A 0.125 mm hole in the 120 µm prepreg is 0.96:1, inside the fab's 4–8 mil laser range [P3]. With a 0.275 mm land it keeps the 0.075 mm (3 mil) ring of the fab's microvia ring rule, and it is the size the escape study and the route profile already give the second level.
- The escape study on the placed board with the first level at 0.125 / 0.275 mm (`ESCAPE_MV=0.275,0.125`) gives the same result as at 0.10 / 0.25 mm: 238 signal balls out (136 on L6, 102 on L4), every supply ball on its rail, no ball failed, KiCad DRC 0 errors.

## Decision

1. **Both laser levels are drilled at 0.125 mm with a 0.275 mm land**: L1–L2 and L6–L5 in the 120 µm outer prepreg (0.96:1), L2–L3 and L5–L4 in the 90 µm inner prepreg (0.72:1). The stack's dielectrics stay as stackup v3 sets them.
2. PCB-G-03, the stackup, the product rules, the fab notes, the board's route profile and the escape study use 0.125 / 0.275 mm for every laser via.
3. The OpenDAP craft via set (CRAFT-45) gains the 0.125 / 0.275 mm laser microvia, a size within the fab's published laser range [P3].

## Consequences

- Every laser via is at or under the fab's published 1:1, and one laser size serves both levels.
- The land grows by 0.025 mm; the escape still closes on the placed board with the same balls on the same layers.
- The 0.10 mm laser stays allowed by the composed fab rules but is no longer used on the T1 main board.
