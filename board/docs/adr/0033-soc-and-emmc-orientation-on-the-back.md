# ADR 0033: The RK3566 and the eMMC turned 180° on the back

- **Status:** Accepted (2026-12-31).
- **Date:** 2026-12-31
- **Basis:** PCB-I-05 (LPDDR4X length and skew); ADR 0016 item 3 (the SoC's position and its decoupling under the ball field); the main board's placement (`hardware/main-board/pcb/plan.py`, `packer.transform`), its interface direction check (`hardware/main-board/pcb/facing.py`) and the BGA escape study on the placed board ([`studies/layout/bga-escape`](../../studies/layout/bga-escape/)).

## Context

- The placement puts a part on the back as KiCad's Flip left-right followed by the part's rotation. For the footprint, that is a mirror of its local y: at rotation 0 a ball on the footprint's left stays on the left, and a ball at its top goes to the bottom. Rotation 180 on the back is the left/right mirror.
- The plan placed the RK3566 (U1301), the LPDDR4X (U2101) and the eMMC (U3801) on the back at rotation 0, with the LPDDR4X to the SoC's right and the eMMC to its left, on the reasoning that the flip turns the SoC's DDR balls to the right and its eMMC balls to the left. With a top/bottom mirror they stay where the footprint draws them. The board measured, as the facing distance (the centroid of a part's balls on an interface, projected from the part's centre toward its partner):
  - RK3566 to LPDDR4X, 67 nets: −4.68 mm;
  - RK3566 to eMMC, 11 nets: −4.88 mm;
  - eMMC to RK3566: −1.40 mm;
  - RK3566 to the faceplate connector (DSI), 24 nets: −6.04 mm.
  Every LPDDR4X line would leave the SoC on the side away from the memory and cross or wrap around the SoC's ball field.
- The RK3566 has its interfaces on every edge of its ball field, so no orientation turns all of them toward their parts. At rotation 180, the HAT USB 3 pairs (−2.19 mm), the PMIC's control lines (−1.72 mm) and the RP2354A's control lines (−2.88 mm) face away. These are two differential pairs and twelve low-speed lines, against the 67 LPDDR4X lines, the eMMC bus and the DSI link.
- The LPDDR4X's balls are symmetric about the axis toward the SoC (facing distance −0.07 mm at any orientation that keeps its channels in order). Its channels A and B keep the SoC's order across the gap at rotation 180 of the SoC (channel A below channel B on both parts).

## Decision

1. **The RK3566 (U1301) and the eMMC (U3801) are placed on the back at rotation 180.** The LPDDR4X keeps rotation 0. The facing distances become +4.68 mm (LPDDR4X), +4.88 mm and +1.40 mm (eMMC, both ways) and +6.04 mm (DSI).
2. **The placement checks interface direction on every build** (`plan.FACING`, `facing.py`). A must row (the LPDDR4X, the eMMC both ways, the DSI link) or a crossed channel order (`plan.FACING_ORDER`, LPDDR4X channels A and B) fails the build. The other rows (the HAT USB 3 pairs, the PMIC's and the RP2354A's control lines, the LPDDR4X's own symmetric balls) are reported in `placement-result.json`.
3. The SoC's decoupling under its ball field and the parts next to the SoC's and the eMMC's balls are placed again by the incremental placement, at the targets a full run gives them (`place_under_bga`). The BGA escape (route stage S1) runs again on the result.

## Consequences

- The LPDDR4X channels (route stage S2) leave the SoC toward the memory: the S1 stubs end between x 99.7 and 108.1 mm, toward U2101 at x 113.3–120.5 mm. Before, they all ended at the SoC's left edge (x 92.6 mm).
- The HAT USB 3 pairs and the PMIC's and the RP2354A's control lines run around the SoC on their way.
- The incremental placement placed 140 parts again, each standing within 1.5 mm of the SoC's or the eMMC's footprint: 57 capacitors (the 42 under the two ball fields among them), 50 resistors, 32 test pads and the SoC's crystal (Y1301). No part changed side. Placement result: 896 parts placed, 0 capacitors beyond their bound, every must interface facing its partner. S1 escape: 238 signal balls out (136 on L6, 102 on L4), none failed. KiCad DRC on the board: 0 errors, schematic parity 0.
