# ADR 0030: Six-layer stackup v3 and its trades

- **Status:** Superseded by [ADR 0038](0038-eight-layers-for-the-lpddr4x-channel.md) (2027-01-01).
- **Date:** 2026-12-31 (decision taken by the maintainers on 2026-10-25)
- **Basis:** PCB-S-03 (the maintainers' rule: fewer layers is better; the layers that are needed in the end are fine); PCB-S-01 (1.0–1.2 mm); [stackup](../specs/stackup.md) v3 §0, §0.1, §6 and §7; the [BGA escape study](../../studies/layout/bga-escape/README.md); the fab's published stack-up, material and capability data (stackup, Sources).
- **Amended by:** [ADR 0032](0032-first-laser-level-0125-mm.md) (2026-12-31): every laser via 0.125 mm with a 0.275 mm land, on both laser levels.

ADR 0038 supersedes this decision for the layer count and the stack. Trades 1 to 6 carry over to stackup v4.

## Context

- Stackup v2 had eight layers, HDI 2+4+2, 1.002 mm, three press cycles, with a plane layer for the SoC core rails (L4), one for the system rails (L2), four pour layers in the power zone and a layer for the audio rails and the I/O `VBUS`.
- Before accepting eight layers, the maintainers asked (2026-10-25) for an exhaustive search of six layers with a tool and a full matrix. Every six-layer stack that passes needs the same nine concessions against v2; the core-rail pairing distance is not one of them: from 65 to 130 µm it moves the core rails' crossing frequency by 5 % or less in the PDN model, while the decoupling capacitor count moves it 2 to 6 times.
- The six-layer candidate closes the RK3566 escape and the core planes with Rockchip's decoupling under the SoC, and meets every impedance class at its target, the RF line's ground (PCB-R-03) and MCLK between two grounds (PCB-I-09) (stackup §0 item 2).

## Decision

1. **The T1 main board is six layers, HDI 2+2+2, 1.046 mm nominal**, dielectrics 2116 / 3313 / core 0.43 mm / 3313 / 2116 from top to bottom, two press cycles, four stacked copper-filled laser levels and one through drill: stackup v3.
2. **Its nine trades are accepted**, as stackup §0.1 lists them:
   1. In the core zone the SoC core rails and the system rails share one plane layer (L2), and the core rails also pour on L1 between the decoupling capacitors.
   2. The two interleaved analog rails (vcca_1v8, vdda_0v9) are joined by short tracks on L4, L2 or L1.
   3. The I/O zone has no inner power layer: HAT `VBUS` and USB-C `VBUS` run as outer pours, at least 2.4 mm and 1.4 mm wide.
   4. The power zone has two inner pour layers (L3, L4) for the battery path and VSYS.
   5. The audio rails run as tracks; there is no audio power layer.
   6. Outer impedance traces are wider (SE50 188 µm, from the 120 µm 2116 outer prepreg), at a cost in LPDDR4X routing room on the SoC side.
   7. Edge crosstalk on L4 is higher (430 µm to L3, 90 µm to L5), so LPDDR4X keeps 3 × W from every other net on L4.
   8. The core zone has no spare routing layer: it routes on L4 and L6, with low-speed nets on L1.
   9. The board is 1.046 mm (v2: 1.002 mm), with fewer copper planes to spread the SoC's heat.
3. **The stack is confirmed by the fab's DFM review** before it is ordered (stackup §7, Q0).

## Consequences

- Against v2: two copper layers and one lamination cycle fewer, with the same laser levels and through drill (stackup §0 item 3, §6).
- The constraints, the net classes and the board's design rules follow v3 (stackup §6, "Applied in"): PCB-S-20 to S-25, P-20 to P-23, A-20, the widths of §5.
- The open items are tracked by level in stackup §7: the DFM review (Q0); the core-rail PDN with the package, the coupons, the USB 3 loss budget and the core-zone routing capacity (Q1); stitching pitch, the thermal check of trade 9 and board flex (Q2).
