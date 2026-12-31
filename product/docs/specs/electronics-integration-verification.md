# T1 electronics integration and verification

- **Status:** Draft v0.1 (2026-10-24): specialised modules per domain are built, provided the integration is verified as well and never inferred from the parts.
- **Version:** 0.2
- **Updated 2026-12-26:** the evaluation rows of §4 are data, one case each, in [`integration/evaluation.toml`](../../integration/evaluation.toml); this spec keeps the method, modules, interaction matrix and gates.
- **Updated 2026-10-28:** V2-C06 added, the bring-up check that decides the RK3566's 1800 MHz operating point ([board ADR 0026](../../../board/docs/adr/0026-vdd-cpu-buck-ti-tps62870z4.md)).
- **Updated 2026-10-25 ([RFC 0014](https://github.com/opendap-project/rfcs/blob/main/text/0014-hat-interface-v2-usb-only.md), [RFC 0015](https://github.com/opendap-project/rfcs/blob/main/text/0015-hat-connector-pogo-field-and-usb-c-port-hat.md)):** HATs are USB only (HAT standard interface v2): M-HAT, the interaction matrix, V2-P02, V2-H01, V2-H02 and V3-07 cover one USB port with USB PD through the DF40C-50, the flat cable and the 2 × 10 pogo field; the PCIe, CSI-2, DLN2-on-the-board, I2S, power-class and `HAT_3V3` items are gone.
- **Method:** this spec applies the OpenDAP electronics integration and verification method to the T1: integration levels I0–I6 ([RFC 0018](https://github.com/opendap-project/rfcs/blob/main/text/0018-digital-thread.md) §7; written L0–L6 before it), domain modules with rules M1–M4, an interaction matrix, evaluation rows and gates between levels. This file holds the T1's modules, its interaction matrix, its evaluation rows and how its gates apply.
- **Levels:** `[Qn]` after a row ID is the RFC 0010 quality level at which the row becomes mandatory; a row without it is Q1. Compliance rows follow T1-071 to T1-086.
- **Scope:** the T1's electronics, from parts to the assembled product. Case, mechanical and physical-simulation work is out of scope; the levels that need it (I5, I6) list only their electrical evaluations.

## 0. Principles

Five principles apply:

1. **Parts passing does not make the whole pass.** An interaction between two domains is signed off only at the lowest level that reproduces its physical mechanism (conduction, proximity, shared ground, shared clock, heat, software timing). A mechanism that a level cannot reproduce is marked there as *not representative*, never as passed.
2. **What is tested is what ships.** Every module is built from the same hierarchical schematic sheets as the main board, and its layout block is copied from or into the main board's, with the same stackup class, part numbers and values (rule M4).
3. **Every row traces to a requirement or a constraint** and carries the three thresholds where the metric has them.
4. **Regression follows the dependency graph.** A change to a block reruns its I1 and I2 rows and every I3 and I4 row of each interaction it takes part in (§3).
5. **Measurement before shrinking.** A level's exit gate is evidence (data file, capture, photo), stored with the component that was tested; a result without evidence counts as not run.

For the T1, the IDs a row names are T1-, BRD-, PCB-, ADR and BOM §7 items, and the thresholds are those of T1-048 (ideal, warning, hard limit).

## 1. Integration levels

Each level integrates more of the product: I0 one part against its datasheet, I1 one circuit block, I2 one domain on its own test board, I3 two or more modules connected through the core module (conducted coupling, protocol, sequencing; not proximity, radiated or thermal coupling), I4 the integrated main board, I5 the product assembly in the case, I6 the product in use. Each level's exit gate is that every row of the level passes with evidence. For the T1:

| Level | T1 specifics |
|---|---|
| **I0 Part** | libs manifest entry and generator data (every value citing its datasheet page), the generated symbol, footprint and 3D model, fab rule test boards; lifecycle and second source recorded per PLIB-003 (generator-data fields) and in the board BOM's Sourcing and Second source columns |
| **I1 Block** | board `sim/` studies |
| **I2 Domain module** | Module boards of §2; the bench items of BOM §7 |
| **I3 Domain pair** | Module stack of §2.2 |
| **I4 Integrated board** | Main board (prototype 1) with faceplate and HAT device-side piece on the bench; lives in board |
| **I5 Product assembly** | Board, faceplate, battery pack and HAT piece in the case; lives in t1 |
| **I6 Product in use** | The T1 running Blackbird OS through real sessions; lives in t1 and tools' `odw verify`. Autonomy (T1-039), endurance and scale (T1-046, T1-047), experience budgets (T1-048), compliance pre-scans |

## 2. Domain modules (I2) and the module stack (I3)

### 2.1 Modules

| Module | Contents (BOM v1.7) | Main questions it answers | IDs |
|---|---|---|---|
| **M-CORE** | RK3566, LPDDR4X, eMMC, RK809-5, RK860-0, 24 MHz crystal, boot and MaskROM circuit, USB-C OTG0 for flashing, UART pads | HDI stackup and BGA escape; LPDDR4X at full speed; PMIC power-up defaults (measured on the module); SoC power by mode, the measurement t1 ADR 0003 waits for; MaskROM and eMMC timing | BRD-001, BRD-016, BRD-019, BRD-035, BRD-043, BRD-047; PCB-S, PCB-G-02/03, PCB-I-05/06 |
| **M-PWR** | 2S battery path, BQ25798, BQ28Z610-R1, TPS2121, FUSB302B + USB-C, TPS62136, TPS62903 5.1 V, eFuses ×3 (#A HAT, #C USB-C, #D shared limiter), fuse, ship FET, protections | Charging and power path across sources; full output budget on battery; converter stability (§7.27), thermal (§7.24); VBUS surge; eFuse limits and inrush | BRD-007, BRD-026, BRD-049, BRD-050; ADR 0014; PCB-P |
| **M-AUD** | 2 × CS43198, 6 × OPA1622, TPS65131, LMR33630C, LT3045/LT3094 pairs, AUDIO_2V2, master clocks and attenuator, both jacks with detection, output networks | Noise floor, distortion, output power and impedance, channel balance, pops at every transition, rail and clock behaviour; BOM §7.1, §7.29–§7.31 | BRD-011, BRD-022 to BRD-024, BRD-052, T1-049, T1-050, ADR 0010, 0012, 0015; PCB-A |
| **M-RF** | Murata Type 2EL, U.FL ×2, matching networks, antennas | Throughput and range per band, Bluetooth audio, coexistence; adherence to Murata's reference design (pre-certification) | BRD-025, BRD-029; PCB-R |
| **M-UI** | Board side of the faceplate interface: FH35C, backlight driver, LP5521, level shifting; with the touch faceplate prototype | DSI 1-lane bring-up, touch over I2C, HID-over-I2C controls, LED, PDM microphone | T1-018, T1-036, BRD-048; faceplate interface v0 |
| **M-IO** | RP2354A, buttons, IMU, DRV2605L + LRA, NTAG / PN7160, SLB9673 TPM, MAX98357A + speaker, microSD (SDR104) | Coprocessor flashing from the SoC; button behaviour with the screen off; peripherals on mainline or DKMS drivers; SD at SDR104 | BRD-014, BRD-015, BRD-036, BRD-051, BRD-056 to BRD-059, T1-060 |
| **M-HAT** | HAT port controller (FUSB302B01MPX) and `VBUS` source and sink paths, DF40C-50 pair, flat cable, device-side piece with the 2 × 10 pogo field (Mill-Max 0965) and its ESD, a test HAT: USB 3 Gen 1 and USB 2.0 loopback or test device, a USB PD sink and a USB PD source (powerbank role), the identity capability | Signal integrity at 5 Gb/s through DF40, FPC and pogo pins (hats `standard/` ADR 0004 coupon); USB PD roles, attach and detach, `VBUS` limits and discharge, 5 V only from a HAT; identity read over USB; HAT firmware recovery over USB | BRD-004, BRD-006, BRD-013, BRD-026, BRD-044, BRD-049; HAT standard interface v2 |
| **M-SI** | Impedance and loss coupons of the main-board HDI stackup and of the two flat cables | Impedance per class (TDR), loss, microvia reliability (cross-section) | PCB-I-01 to PCB-I-07, PCB-S |

Module rules: **M1** each module is a KiCad project built from the same hierarchical sheets as the main board; **M2** the core module uses the main board's stackup and fab process, and a module whose performance depends on the ground and plane arrangement keeps the main board's arrangement under its block; **M3** modules connect to the core module through one documented module connector per boundary, whose map is a machine-readable interface file checked against the main-board netlist; **M4** after the main board is laid out, a module whose layout block differs is updated and re-tested, or its I2 results are marked *superseded by I4*. For the T1: M-CORE uses the main board's stackup and fab process (M2); M-AUD keeps the main board's ground and plane arrangement under the audio block (M2); the module connector maps are interface files checked against the main-board netlist (M3).

### 2.2 Module stack (I3)

M-CORE is the hub: every other module attaches to it, so pairs and the full stack run real Blackbird OS. M-PWR powers the stack through the same rails as on the board. The stack is representative for conducted effects through its defined interconnect only; every proximity, radiated or thermal interaction is first signed off at I4.

## 3. Interaction matrix

Each cell names the coupling mechanism, the level where it is first testable, and the level where it is signed off (the lowest level that reproduces the mechanism). Domains: PWR (power and charging), CORE (SoC, memory, storage), AUD (DAC, amplifiers, clocks, jacks), RF (radio), UI (faceplate), HAT, IO (coprocessor and peripherals), EXT (USB-C and the outside world).

| | CORE | AUD | RF | UI | HAT | IO | EXT |
|---|---|---|---|---|---|---|---|
| **PWR** | Load transients of DVFS on VSYS_LV and vdd_cpu; sequencing; suspend and wake. First I3, signed off I4 | Converter ripple and PFM bursts into the amplifier rails and DAC supplies (PSRR budget, §7.31); ground return of the switchers. First I3 (conducted), signed off I4 (proximity) | Switching harmonics in the radio bands (desense). I4 | Backlight current steps on VSYS_LV. I3 | HAT inrush and fault on the shared 5.1 V converter and its shared limiter; a source HAT under USB PD; dead-battery charge from a HAT. I3, signed off I4 | Haptic and speaker current pulses. I3 | Source switching, PD negotiation, surge and ESD on VBUS. I2, signed off I5 |
| **CORE** | | I2S/DSD timing, DAC as clock master, bit-perfect paths, sample-rate changes without pops. First I3. DDR and SoC noise coupling into analog: I4 | DDR and SDIO harmonics into the radio bands; SDIO timing. I3 (protocol), I4 (desense) | DSI timing, touch interrupt latency against the experience budgets. I3 | USB 3 link training through the cable and pogo field; enumeration, identity capability, remote wakeup. I3, signed off I4 | I2C bus loading and addresses; coprocessor flashing (BRD-015). I3 | USB OTG roles, MaskROM recovery, USB serial console (BRD-046). I3 |
| **AUD** | | | Radio bursts (TDMA, BT) demodulated in the amplifiers: audible buzz. I4, signed off I5 | Display and backlight noise into the headphone path. I4 | A USB audio HAT on its own clock (no shared clock with the DACs); ground return of HAT `VBUS` current near the audio reference. I3, signed off I4 | Speaker amplifier and haptics against the headphone path; jack detect and speaker never chosen unasked (T1-053). I3 | Ground loops when USB-connected to a computer (USB DAC mode, T1-054). I4, signed off I5 |
| **RF** | | | | Faceplate and display as antenna loading. I5 | HAT shielding and metal near the antennas. I5 | NFC field against nearby metal and the TPM I2C. I4 | Antenna in the enclosure; certification adherence. I5 |
| **UI** | | | | | — | Buttons and faceplate controls agree (one press, one action). I3 | ESD into the faceplate through the cover. I5 |
| **HAT** | | | | | | — | ESD and hot-plug at the pogo field. I4, signed off I5 |
| **IO** | | | | | | | ESD at the side buttons and the microSD slot. I5 |

## 4. Evaluation matrices

Row IDs: `V0-nn` (I0), `V1-nn` (I1), `V2-<module letter><nn>` (I2), `V3-nn` (I3, with the pair named), `V4-nn` (I4), `V5-nn` and `V6-nn` (I5 and I6); at I4 every I2 and I3 row is repeated on the board. Each row fixes a case and its expected values; *observed* and *evidence* are filled when the level runs, with the evidence stored next to the module or board that was tested. Thresholds come from the requirement, the ADR or the constraint named; where none exists yet, the case says what sets it.

The rows are data, one case each with its level, quality level, module or pair, expected values and the requirements it verifies: [`integration/evaluation.toml`](../../integration/evaluation.toml), rendered with `odw verify render` in [evaluation](../../integration/evaluation.md). Observed values, evidence and status are recorded there as each level runs.

## 5. Gates between levels

The gates between levels, for the T1:

- A module goes to I3 only after its I2 rows pass or each failure has a recorded fix in the main-board design.
- The main board is released for fabrication only after every I2 bench item of BOM §7 is closed or carried into the board with a decision, and every I3 row that can fail on the board's design (not only on the module interconnect) has passed.
- The product enters I6 only when every interaction of §3 is signed off at its level.

## 6. Open

- Open for the first modules: instruments and their residuals (a measurement's instrument residual sits at least 10 dB below the expected value, **UNVERIFIED** margin), KiCad layout-block reuse between projects (rules M1, M4), and thresholds marked "set at I2", which are filled from the first measurements and confirmed by the maintainers in the [experience budgets](experience-budgets.md).
