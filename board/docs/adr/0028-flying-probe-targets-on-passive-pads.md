# ADR 0028: Flying-probe targets on passive pads instead of rail test pads

- **Status:** Accepted (2026-12-22). Amends [ADR 0027](0027-flying-probe-test-for-prototypes-and-first-runs.md): the rails take no dedicated test pad.
- **Date:** 2026-12-22
- **Basis:** BRD-047 (must: bring-up access); BRD-040 (must: I2S/DSD capture pads); PCB-T-01, PCB-T-02, PCB-T-03, PCB-T-08, PCB-T-09, PCB-T-10 (test access); PCB-D-06 to PCB-D-09 (test-pad size, spacing and clearances); [ADR 0027](0027-flying-probe-test-for-prototypes-and-first-runs.md) (flying probe for prototypes and first runs, both sides); [placement v1](../specs/placement-v1.md) v1.12 (996 parts, board need 102.0 % by the floorplan's method). Flying-probe capability: SPEA 4080 brochure, Main Specs, p. 3 (<https://file.elecfans.com/web2/M00/68/77/pYYBAGMasOGAFBdyADuc6ZfmiKQ402.pdf>); Seica Pilot VX announcement (<https://www.electronicsforu.com/news/new-products/seica-debuts-pilot-vx-flying-probe-tester>).

## Context

PCB-T-02 asked for a test pad on every regulated rail and on VSYS, VSYS_LV and VBAT. The schematic drew one on every power net it probed: the rails' own pads, the Kelvin pads beside each measurement link (PCB-T-08) and a pad on every rail no other sheet probed. At placement v1.12 the board carried 164 test pads, 103 of them 1.0 mm pads on power nets (PCB-D-06), and needed 102.0 % of its area by the floorplan's method: over the board, with every feature kept.

PCB-D-06 to PCB-D-09 are bed-of-nails figures (a 1.0 mm pad at a 2.54 mm pitch). ADR 0027 replaced the fixture with a flying probe, which lands on smaller targets than a pad:

- SPEA 4080: minimum pad 30 µm, minimum pitch 160 µm, smallest SMD package 008004.
- Seica Pilot VX: probes 20 µm pads.

Every rail of the board reaches the pad of a resistor, capacitor, inductor, fuse or net tie: its converter's output capacitors, its isolation link (PCB-T-08) or its decoupling. A pad of 0201 size (about 0.3 × 0.3 mm) is above each tester's minimum, and the SPEA figure names the smallest SMD package the tester probes. The fab's own pad rule for an assembled-board flying-probe test is not published (**UNVERIFIED**; the DFM review confirms it).

Signals other than the rails often reach only a ball or a fine-pitch pin, and some must be reachable by hand at bring-up: those keep their pads.

## Decision

1. **A rail's flying-probe target is a pad on its net.** PCB-T-02 asks for a target a flying probe can reach on every rail: a test pad or the pad of a resistor, capacitor, inductor, fuse or net tie on that net. The rails take no dedicated test pad, the Kelvin pads beside the measurement links among them: the link's own two pads are its Kelvin points.
2. **The other test pads stay:** the UART pads (BRD-047, PCB-T-01), the I2S and DSD pads (BRD-040), the RP2354A SWD pads (PCB-T-03), the PCB-T-09 pads (reset, PMIC power-on, sleep and interrupt, `WINDOW_N`, the coprocessor's RUN and BOOTSEL, the spare SoC and RP2354A GPIOs), the status and sense signals on pads (power-good lines, the vdd_cpu output sense, the charger, input-mux, eFuse and USB-C lines, the PMIC's battery and sense inputs), the ground pads, and the contact pads of the parts in the case (speaker, LRA, NFC tag antenna, cover detect).
3. **The placement checks it.** The board's placement build fails when a rail has no target: every power-tree rail, battery-path net and net of a measurement link keeps a test pad or a passive's pad (`pcb/checks.py`, `probe_targets`).
4. PCB-D-06 to PCB-D-09 keep their values for the pads that remain (ADR 0027 item 3).

## Consequences

- The board drops 103 test pads: 164 to 61 (51 signal pads of 0.8 mm, two ground pads and six contact pads of 1.0 mm, two cover-detect pads of 2.0 mm). With IPC-7351 level C courtyards on the chips of 0603 and larger (placement v1 decision 18), the board need goes from 102.0 % to 90.2 % by the floorplan's method (placement v1 v1.13).
- One pad per power net (PCB-T-02 as first written) is contained in this decision: no power net keeps a pad of its own.
- Bring-up by hand probes a capacitor's or a link's pad instead of a 1.0 mm pad: harder with a scope probe. The scope ground points (PCB-T-10) do not change.
- A later bed-of-nails fixture for a volume run (ADR 0027) would need rail pads again: a new decision.
