# ADR 0028: Flying-probe targets on passive pads instead of rail test pads

- **Status:** Accepted (2026-12-22).
- **Amends:** [ADR 0027](0027-flying-probe-test-for-prototypes-and-first-runs.md): the rails take no dedicated test pad
- **Date:** 2026-12-22
- **Basis:** PCB-T-02 as amended here (a flying-probe target and a hand-probe target on every rail); BRD-047 (must: UART pads for the earliest boot stages); BRD-040 (must: I2S/DSD capture pads); PCB-T-01, PCB-T-03, PCB-T-08, PCB-T-09, PCB-T-10 (test access); PCB-D-06 to PCB-D-09 (test-pad size, spacing and clearances); [ADR 0027](0027-flying-probe-test-for-prototypes-and-first-runs.md) (flying probe for prototypes and first runs, both sides); [placement v1](../specs/placement.md) v1.12 (996 parts, board need 102.0 % by the floorplan's method). Flying-probe capability: SPEA 4080 brochure, Main Specs, p. 3 (<https://file.elecfans.com/web2/M00/68/77/pYYBAGMasOGAFBdyADuc6ZfmiKQ402.pdf>); Seica Pilot VX announcement (<https://www.electronicsforu.com/news/new-products/seica-debuts-pilot-vx-flying-probe-tester>).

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
3. **The placement checks it, for the flying probe and for a hand probe.** The board's placement build fails when a rail has no target: every power-tree rail, battery-path net and net of a measurement link keeps a test pad or a passive's pad (`pcb/checks.py`, `probe_targets`). Prototypes are also brought up with a hand probe, which a 0201 pad does not serve (PCB-T-02 as amended): every rail also reaches a test pad or a pad of a passive whose land is at least a 0402's, measured on the land (the extent of its pads at least 1.5 × 0.6 mm; KiCad's stock 0402 lands are 1.52 × 0.62 and 1.56 × 0.64 mm, the 0201 lands 1.10 × 0.40 mm), on an outer layer (`hand_probe_targets`), and a rail without one keeps a 0.8 mm test pad. A pad inside a shield frame, under its removable lid, counts, and the build reports the rails whose only target is there (`placement-result.json`, `probe_targets.hand_under_lid`). At placement v1.13 there is none: no rail's only target is inside the SoC frame (A5901) or the radio frame (A5902). The target of each rail is listed below and in `placement-result.json` (`probe_targets.hand_targets`).
4. PCB-D-06 to PCB-D-09 keep their values for the pads that remain (ADR 0027 item 3).

## Consequences

- The board drops 103 test pads: 164 to 61 (51 signal pads of 0.8 mm, two ground pads and six contact pads of 1.0 mm, two cover-detect pads of 2.0 mm). With IPC-7351 level C courtyards on the chips of 0603 and larger (placement v1 decision 18), the board need goes from 102.0 % to 90.2 % by the floorplan's method (placement v1 v1.13).
- The narrower option, dropping only the rail pads that duplicate another pad on their net, is contained in this decision: no power net keeps a pad of its own. At placement v1.13 every one of the 85 rails reaches a passive with a land of 0402 or larger, none of them only inside a shield frame, so no rail keeps a test pad for the hand probe.
- Bring-up by hand probes a capacitor's or a link's pad instead of a 1.0 mm pad: harder with a scope probe. The scope ground points (PCB-T-10) do not change.
- A later bed-of-nails fixture for a volume run (ADR 0027) would need rail pads again: a new decision.
- Two tests share the nets. The bare board's net test, the fab's opens-and-shorts test against the netlist before assembly, probes the bare lands, the BGA lands among them, so it reaches every net whether or not the net has a target here; whether the fab runs it and against which netlist (the package's IPC-2581 file, or an IPC-D-356 netlist) is asked in the fab notes (Q17, **UNVERIFIED** until answered). The assembled board's flying probe reaches the nets with a target; the others, the BGA-to-BGA and connector signals (eMMC, DSI, UART, antenna feeds and the like), are covered by the functional bring-up test. `t1-main-board-probe.csv` lists each net's coverage (tools' `odw pcb probe` on `probe.toml`, checked on every commit), so a net that loses its target shows in its diff: at tools v0.5.82, 473 nets by the probe and 135 by the functional test.

## Rail targets

Each rail's hand-probe target at placement v1.13, with the ambient microphone's interlock switch (BRD-027) since: `MIC_AMB_SW` is a rail of its own, and `MIC_1V8` takes R6503.1: a test pad first, then a pad outside a shield frame, the larger land, the front side (generated by `pcb/build.py`; the current list is `placement-result.json`, `probe_targets.hand_targets`). Nets are named as in the schematic, with their sheet path.

| Rail | Target pad | Land | Side |
|---|---|---|---|
| `Ambient microphone/MIC_AMB_SW` | R3901.1 | R_0603_1608Metric | front |
| `Ambient microphone/MIC_AMB_VDD` | R3901.2 | R_0603_1608Metric | front |
| `Audio/Audio: DAC left/DACL_VA_IN` | R2506.2 | R_0603_1608Metric | front |
| `Audio/Audio: DAC right/DACR_VA_IN` | R2607.2 | R_0603_1608Metric | front |
| `Audio/Audio: DAC supplies/AUDIO_2V2_SRC` | L2301.2 | L_Murata_DFE201610E | back |
| `Audio/Audio: DAC supplies/DAC_DIG_1V8_SRC` | R2301.1 | R_0603_1608Metric | front |
| `Audio/Audio: balanced output stage/HPA_N6V0_BAL` | R3102.2 | R_Vishay_WSL1206_6m-200m | front |
| `Audio/Audio: balanced output stage/HPA_P6V0_BAL` | R3101.2 | R_Vishay_WSL1206_6m-200m | front |
| `Audio/Audio: master clocks/MCLK1V8_IN` | R2402.2 | R_0603_1608Metric | front |
| `Audio/Audio: master clocks/MCLK3V1_IN` | R2401.2 | R_0603_1608Metric | front |
| `Audio/Audio: single-ended output stage/HPA_N6V0_SE` | R3022.2 | R_Vishay_WSL1206_6m-200m | front |
| `Audio/Audio: single-ended output stage/HPA_P6V0_SE` | R3021.2 | R_Vishay_WSL1206_6m-200m | front |
| `CPU core supply/VDD_CPU_SRC` | L1201.2 | L_Coilcraft_XxL4020 | back |
| `Coprocessor/Coprocessor: supplies/RP_3V3_SRC` | R3511.1 | R_0603_1608Metric | front |
| `Coprocessor/Coprocessor: supplies/RP_IOVDD_1V8_SRC` | R3512.1 | R_0603_1608Metric | front |
| `Faceplate connector/FP_1V8_SRC` | R5304.1 | R_0603_1608Metric | front |
| `Faceplate connector/FP_3V3_SRC` | R5303.1 | R_0603_1608Metric | front |
| `Faceplate display supply/FP_VCI_OUT` | R6002.1 | R_0603_1608Metric | front |
| `Haptic driver/HAPTIC_VDD` | R6801.2 | R_0603_1608Metric | front |
| `Hardware key holder/TPM_VDD` | R5702.2 | R_0603_1608Metric | front |
| `LPDDR4X memory/VCC0V6_DDR_SRC` | R2103.1 | R_Vishay_WSL1206_6m-200m | front |
| `Motion sensor/IMU_VDD` | R6301.2 | R_0603_1608Metric | back |
| `NFC tag/NFC_TAG_VCC` | R6401.2 | R_0603_1608Metric | front |
| `Speaker amplifier/SPK_VDD` | R5502.2 | R_0603_1608Metric | front |
| `Status LED driver/LED_VDD` | R6601.2 | R_0603_1608Metric | front |
| `VCC_DDR_SRC` | R2102.1 | R_Vishay_WSL1206_2m-5m9 | front |
| `VDD_LOGIC_SRC` | R1339.1 | R_Vishay_WSL1206_2m-5m9 | front |
| `Wi-Fi and Bluetooth module/Radio: rails and PDn hold/WL_1V8_SRC` | L5101.2 | L_Coilcraft_XxL4020 | back |
| `Wi-Fi and Bluetooth module/Radio: rails and PDn hold/WL_3V3_SRC` | R5104.1 | R_Vishay_WSL1206_6m-200m | front |
| `eMMC storage/EMMC_VCC` | R3805.2 | R_0603_1608Metric | front |
| `eMMC storage/EMMC_VCCQ` | R3806.2 | R_0603_1608Metric | front |
| `microSD socket/SD_VDD` | C6201.1 | C_0603_1608Metric | front |
| `AUDIO_2V2` | R2303.2 | R_0603_1608Metric | front |
| `AUDIO_N7V0` | C2817.1 | C_1206_3216Metric | back |
| `AUDIO_P7V0` | C2807.1 | C_0805_2012Metric | back |
| `BAT_N` | R808.1 | R_Vishay_WSL1206_2m-5m9 | front |
| `DAC1_VA` | C2509.1 | C_0603_1608Metric | front |
| `DAC2_VA` | C2609.1 | C_0603_1608Metric | front |
| `DAC_DIG_1V8` | R2301.2 | R_0603_1608Metric | front |
| `DAC_VP` | C2507.1 | C_0603_1608Metric | back |
| `FP_1V8` | R5304.2 | R_0603_1608Metric | front |
| `FP_3V3` | R5303.2 | R_0603_1608Metric | front |
| `FP_VCI` | R6002.2 | R_0603_1608Metric | front |
| `FP_VCI_SRC` | C1129.1 | C_0402_1005Metric | front |
| `HAT_5V` | R4803.1 | R_0805_2012Metric | front |
| `HPA_N6V0` | R3022.1 | R_Vishay_WSL1206_6m-200m | front |
| `HPA_P6V0` | R3021.1 | R_Vishay_WSL1206_6m-200m | front |
| `MCLK_1V8` | C2405.1 | C_0402_1005Metric | front |
| `MCLK_3V1` | C2403.1 | C_0402_1005Metric | front |
| `MIC_1V8` | R6503.1 | R_0603_1608Metric | front |
| `MIC_1V8_FP` | R6503.2 | R_0603_1608Metric | front |
| `Net-(C1002-Pad1)` | L1001.2 | L_Coilcraft_XxL4020 | back |
| `Net-(U901-VOS)` | L901.2 | L_Coilcraft_XxL4020 | back |
| `RP_3V3` | R3511.2 | R_0603_1608Metric | front |
| `RP_IOVDD_1V8` | R3512.2 | R_0603_1608Metric | front |
| `USBC_VBUS` | R4604.1 | R_0402_1005Metric | front |
| `VBAT` | C618.1 | C_0805_2012Metric | back |
| `VBUS_CHG` | C605.1 | C_0603_1608Metric | front |
| `VSYS` | R4201.2 | R_Vishay_WSL2512_7m-500m | front |
| `VSYS_AUDIO` | R4205.2 | R_Vishay_WSL1206_6m-200m | front |
| `VSYS_LV` | R904.2 | R_Vishay_WSL1206_2m-5m9 | front |
| `VSYS_LV_AUDIO` | R4202.2 | R_Vishay_WSL1206_6m-200m | back |
| `VSYS_LV_BL` | L5401.2 | L_Coilcraft_XFL3012 | back |
| `VSYS_P5V1` | R4204.2 | R_Vishay_WSL2010_7m-500m | front |
| `VSYS_SRC` | R4201.1 | R_Vishay_WSL2512_7m-500m | front |
| `vcc0v6_ddr` | R2103.2 | R_Vishay_WSL1206_6m-200m | front |
| `vcc1v8_ddr` | R2104.2 | R_0603_1608Metric | front |
| `vcc1v8_wl` | R5111.2 | R_Vishay_WSL1206_6m-200m | front |
| `vcc3v3_pmu` | R4601.1 | R_0402_1005Metric | front |
| `vcc3v3_sd` | R6208.1 | R_0603_1608Metric | front |
| `vcc3v3_sys` | R1004.2 | R_Vishay_WSL1206_2m-5m9 | front |
| `vcc3v3_wl` | R5104.2 | R_Vishay_WSL1206_6m-200m | front |
| `vcc_1v8` | L1105.2 | L_Murata_DFE252012F | back |
| `vcc_ddr` | R2102.2 | R_Vishay_WSL1206_2m-5m9 | front |
| `vcca1v8_image` | C1134.1 | C_0402_1005Metric | front |
| `vcca1v8_pmu` | R2104.1 | R_0603_1608Metric | front |
| `vcca_1v8` | C1132.1 | C_0402_1005Metric | front |
| `vccio6_1v8` | R1340.2 | R_0603_1608Metric | front |
| `vccio_sd` | C1130.1 | C_0402_1005Metric | front |
| `vdd_cpu` | R1203.2 | R_Vishay_WSL1206_2m-5m9 | front |
| `vdd_gpu` | L1102.2 | L_Murata_DFE252012F | back |
| `vdd_logic` | R1339.2 | R_Vishay_WSL1206_2m-5m9 | front |
| `vdd_npu` | L1104.2 | L_Murata_DFE252012F | back |
| `vdda0v9_image` | C1126.1 | C_0402_1005Metric | front |
| `vdda0v9_pmu` | C1128.1 | C_0402_1005Metric | front |
| `vdda_0v9` | C1127.1 | C_0402_1005Metric | front |
