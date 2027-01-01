# Pinout of the T1 main board

- **Status:** Draft. Desk design: nothing here is drawn or measured; the schematic is checked against it, and every **UNVERIFIED** item names what closes it. It replaces the ball allocation of pin multiplexing v0 (§2 and §4.3 there). No decision, priority or requirement status changes here; what the BOM and power tree still need is listed in §9 for their owner.
- **Version:** 1
- **Machine-readable copy:** [`../../hardware/pinout/pinout.csv`](../../hardware/pinout/pinout.csv), all 565 balls (ball, pad, function, domain, voltage, net, block, reset_state, notes). The CSV is the reference: the schematic generator reads it. The §3 tables repeat its pad, domain, net and block for every GPIO ball, and the expander table repeats [`../../interfaces/soc-balls/expander.toml`](../../interfaces/soc-balls/expander.toml), which the generator also reads; `interfaces/soc-balls/tests` fails when a table and its data disagree, so a change edits both.
- **Inputs:** pin multiplexing v0; board [ADR 0006](../adr/0006-pin-plan-decisions.md); [BOM v1](bom.md) and [power tree v0](power-tree.md); [feature blocks](feature-blocks.md) (block IDs, gaps); [PCB design constraints](pcb-design-constraints.md); Rockchip HDG 1.1 and HSPCB 1.0; t1 [faceplate interface](../../../product/docs/specs/faceplate-interface.md) and [RFC 0001](https://github.com/opendap-project/rfcs/blob/main/text/0001-faceplate-interface-v0-pinout.md); hats `standard/` [HAT interface v2](https://github.com/opendap-project/hats/blob/main/standard/docs/specs/interface-v2.md) ([RFC 0014](https://github.com/opendap-project/rfcs/blob/main/text/0014-hat-interface-v2-usb-only.md)); [RFC 0010](https://github.com/opendap-project/rfcs/blob/main/text/0010-quality-levels.md) and [RFC 0011](https://github.com/opendap-project/rfcs/blob/main/text/0011-feature-blocks-and-variants.md).

## Sources

Every document is listed in the libs `parts/manifest.toml` (URL, revision, sha256) and read from the local cache; none is committed.

| Short | Document | Revision |
|---|---|---|
| DS | Rockchip *RK3566 Datasheet*: package pp. 21–22, pin list Table 2-1 pp. 23–30, power balls pp. 30–31, function IO and power domain §2.7 pp. 32–35, electrical pp. 51–53 | Rev 1.1, 2021-03-05 |
| HDG | Rockchip *RK3566 Hardware Design Guide* | V1.1.0, 2022-02-06 |
| IOD | Rockchip *RK3566 RK3568 IO Domain Configuration Developer Guide* (RK-SM-YF-905) | V1.0.2, 2021-06-02 |
| HSPCB | Rockchip *RK3568 High Speed PCB Design Guide* (RK-YH-YJ-6012) | V1.0.0, 2021-04-12 |
| RK809 | Rockchip *RK809 Datasheet* | Rev 1.01, 2018 |
| RP2350 | Raspberry Pi *RP2350 Datasheet* | build 2026-01-10 (libs parts manifest, RP2354A entry) |
| — | TI SCPS194F (TCA6416A), SLUSE07B (BQ28Z610-R1); onsemi FUSB302B/D Rev. 5; Analog Devices MAX98357A; Goodix GT911 v09 | as cached |
| — | Murata *Type 2EL/2DL/2LL/2KL Unified Design Guide* E2B-54-1953 (Table 3) and *Type 2EL/2DL Hardware Application Note* E2B-09-1413 | Rev. 2.0, 2025-08-21; Rev. 9.0, 2026-05-21 |

The *RK3566_PinOut* document (with "usage of unused pins") and the *RK3566 IO Power Domain Checklist* that HDG p. 4 names were not found; what depends on them is open item O2.

## 0. Summary

1. **142 GPIO balls** (DS Table 2-1, counted; GPIO4_B7 is ball AC2), **105 assigned**, 30 spare, 7 reserved (CSV). Every assignment is checked against DS 1.1 (pin multiplexing v0 used the RK3568 datasheet): ball, pad name, mux functions, power domain (DS §2.7 and the HDG function-domain tables), reset pull (pad suffix, HDG p. 31) and whether the ball sits in the 0.4 mm ring.
2. **IO-domain map (§1):** PMUIO0 1.8 V fixed, PMUIO1 3.3 V fixed, PMUIO2 1.8 V, VCCIO1 3.3 V (coprocessor enable, reserved PCIe sidebands), VCCIO2 1.8 V (eMMC, `FLASH_VOL_SEL` high), VCCIO3 1.8/3.3 V (microSD UHS-I), VCCIO4 1.8 V (radio), VCCIO5 3.3 V (faceplate, speaker), VCCIO6 1.8 V (audio), VCCIO7 3.3 V (3.3 V audio controls). Confirmed on the RK3566 (DS 1.1).
3. **Conflicts in v0** (§5). The ones that change hardware: the radio host-wake lines were on GPIO2, which cannot wake the SoC from Rockchip's standby (HDG pp. 17, 35, 53), and the coprocessor relayed wakes (BRD-014 context): every wake line now sits on a PMU ball and nothing relays through the RP2354A. Speaker, headphone-amplifier and SWD lines sat on FSPI balls the BootROM drives at boot, one with a pull-up that would enable the speaker amplifier at reset. The RP2354A BOOTSEL line would have put 3.3 V on a 1.8 V ball. The faceplate interrupts were at 1.8 V against the faceplate interface's 3.3 V. The fuel gauge has no alert pin.
4. **Feature-block gaps:** TPM reset and PIRQ, the NFC tag field detect, the expander interrupt, `HAPTIC_EN` and the cover detect all have balls or expander lines (§7), at the voltage of the device they drive.
5. **Ring escape (§6):** of the 174 signal balls the T1 uses outside the LPDDR4X interface, 44 are inner-ring balls behind an outer ball and need a microvia. The DAC data and clock path never needs a ring microvia: SCLK_TX and LRCK_RX are core balls, LRCK_TX is on the outer ring row, SDO0, SDO2 and SCLK_RX are inner-ring balls behind a gap. The speaker bit clock and data, the faceplate PDM clock and the DAC interrupt are inner-ring balls behind an outer ball and need a microvia.
6. **Faceplate (§8):** a 51-contact order on the FH35C-51S in RFC 0001's group order: DSI pairs fenced by grounds at contacts 1–16, low-speed groups 17–38 with a ground before the PDM pair, supplies 40–46 with the backlight anode at 46 next to its return and a reserved contact, five reserved contacts 47–51.
7. **For the BOM and power-tree owner (§9):** three items stay open: the VCCIO6 filter value, the `USB_OTG0_VBUSDET` divider values and the USB AVDD rail against the reference schematic.

## 1. IO-domain voltage assignment

This table constrains every block. A domain's supply voltage and its software setting must match: a 1.8 V setting on a 3.3 V supply damages the pads over time, a 3.3 V setting on a 1.8 V supply makes them misbehave (HDG pp. 30–31; IOD p. 2). The SDK sets every configurable domain to 3.3 V until the device tree says otherwise (IOD p. 9), so a 1.8 V domain is safe before Linux configures it. PMUIO0 and PMUIO1 are fixed; VCCIO2 follows the `FLASH_VOL_SEL` strap, not software (HDG p. 31). Each supply ball takes at least one 100 nF capacitor and ±5 % ripple (HDG p. 32).

| Domain | GPIO | Supply balls | Voltage | Rail (T1 net) | Software setting (`pmu_io_domains`) | Serves | Why this voltage |
|---|---|---|---|---|---|---|---|
| PMUIO0 | GPIO0_D3–D6 (and XIN/XOUT24M) | PMUPLL_AVDD_1V8 (1N18) | 1.8 V fixed | vcca1v8_pmu | none (fixed) | TPM reset, NFC tag field detect, expander interrupt; GPIO0_D5 spare | Fixed by the SoC (HDG p. 32, Table 2-8); on in suspend and wake-capable (HDG pp. 17, 35) |
| PMUIO1 | GPIO0_A0–A7, nPOR | PMUIO1 (1P16) | 3.3 V fixed | vcc3v3_pmu | none (fixed) | PMIC control, reset, straps, SD detect, HAT port controller interrupt, cover detect, faceplate HID interrupt | Fixed by the SoC (DS p. 52: 2.97–3.63 V) |
| PMUIO2 | GPIO0_B0–D1 | PMUIO2 (1N15) | 1.8 V | vcca1v8_pmu | `pmuio2-supply` = 1.8 V | I2C0, I2C1, I2C2 (every board control part), RP2354A UART, debug UART, wake interrupts | CS43198 control port tolerates VL + 0.3 V only (BOM §4.2); every I2C device meets a 1.8 V pull-up (FUSB302B VIH 1.32 V, FUSB302B/D Rev. 5 p. 16); precedent Quartz64-B and Radxa ZERO 3 (v0 §1.3) |
| VCCIO1 | GPIO1_A0–B3 | VCCIO1 (1D13) | 3.3 V | vcc3v3_sys | `vccio1-supply` = 3.3 V | RP2354A power enable, the PCIe sideband balls reserved for a radio variant, spares | 3.3 V bank |
| VCCIO2 | GPIO1_B4–D4 | VCCIO2 (1C13) | 1.8 V | vcc_1v8 | none: `FLASH_VOL_SEL` high (HDG p. 19) | eMMC HS200, TPM PIRQ | eMMC 5.1 HS200 at 1.8 V VCCQ |
| VCCIO3 | GPIO1_D5–GPIO2_A2 | VCCIO3 (1F17) | 1.8 / 3.3 V | vccio_sd (RK809 LDO5) | `vccio3-supply` = vccio_sd, switched by the SD driver | microSD | UHS-I SDR104 needs the 3.3 → 1.8 V switch (BRD-051; HDG p. 52) |
| VCCIO4 | GPIO2_A3–C6 | VCCIO4 (1E16) | 1.8 V | vcc_1v8 | `vccio4-supply` = 1.8 V | Type 2EL SDIO 3.0 and Bluetooth UART, BT wake; GPIO2_C0 and GPIO2_C6 spare | SDIO 3.0 needs 1.8 V (HDG p. 53); the module VIO and SD_VIO are on vcc_1v8 (feature blocks record 39) |
| VCCIO5 | GPIO3_A1–C5 | VCCIO5 (1N5, 1N6) | 3.3 V | vcc3v3_sys | `vccio5-supply` = 3.3 V | Faceplate low-speed groups, speaker I2S, backlight PWM | Faceplate interface: 3.3 V for the low-speed groups |
| VCCIO6 | GPIO3_C6–GPIO4_C1 | VCCIO6 (1L4, 1L5) | 1.8 V | vccio6_1v8 (vcc_1v8 through a 0 Ω link with a ferrite-bead option, BOM line 141, B1) | `vccio6-supply` = 1.8 V | I2S1 to the DACs, DSD lines, PDM microphones, audio enables, DAC reset and interrupt, RP2354A SWD, RUN, BOOTSEL | CS43198 digital I/O at VL = 1.8 V; the DAC clock and data nets are never translated (ADR 0010) |
| VCCIO7 | GPIO4_C2–D1 | VCCIO7 (1N8) | 3.3 V | vcc3v3_sys | `vccio7-supply` = 3.3 V | master-clock select, headphone-rail enables, spares | NSC5083D ST needs VIH ≥ 2.17 V (BOM §4.3); the LT3045/LT3094 and TPS65131 enables are 3.3 V logic (power tree §5) |

Domain boundaries: DS §2.7 (pp. 32–35) and the HDG function-domain tables: UART (p. 61, Table 2-15), I2C (p. 63, Table 2-16), PWM (pp. 64–65, Table 2-17), SPI (p. 65, Table 2-18), I2S and PDM (pp. 69–72), SPDIF (p. 73, Table 2-24). GPIO4_D1 is VCCIO7 (SPI3_CS1_M1, HDG Table 2-18).

**Wake.** In Rockchip's standby solution only PMUIO0, PMUIO1 and PMUIO2 balls can wake the SoC; GPIO1–GPIO4 lose their state and their interrupts unless VDD_LOGIC and the domain stay powered (HDG pp. 17, 35, 53). Every wake source of the T1 is therefore on a GPIO0 ball, and every output whose state must survive suspend is on a PMU ball or on the expander (VCCI on vcca1v8_pmu, BOM line 93).

**Reset state.** The pad suffix gives the state after reset: `_u` pull-up, `_d` pull-down, `_z` high impedance; every ball is an input after reset except the boot-related ones (HDG p. 31). Internal pulls are 16–43 kΩ (DS p. 53, Table 3-3). Rules applied in §3: enables sit on `_d` balls; active-low lines that must idle high sit on `_u` balls or carry an external pull-up of 4.7 kΩ or less (2.2 kΩ where the receiver needs 0.7 × VCC), which wins against the 16 kΩ minimum internal pull-down until the pin controller disables it. PCB-P-18 still requires the external default resistor on every enable: an internal pull only exists while its bank is powered.

## 2. Method

1. Ball names and pad names from DS Table 2-1 (pp. 23–30), extracted to text and cross-checked against §2.7 (pp. 32–35) for every GPIO ball. Nine balls whose §2.7 row is overprinted by the domain label were checked in Table 2-1 by hand (1U1, 1E18, 1F19, 1P18, AJ37, AP12, AR10, B22, B27). Ball C1 (LPDDR4_A1_A) is wrapped in the text extraction and was read from the raw page.
2. Mux options: one option group per controller ("only one of them can be used at the same time … the same group of function pins can only be used in combination with the same suffix", HDG p. 31), so each controller has one route.
3. Ring position from the ball name: rows A and AR and columns 1 and 38 are the outer ring, rows B and AP and columns 2 and 37 the inner ring (DS pp. 21–30; layout rules §3). An inner-ring ball is "behind" when the outer ball in front of it exists, and then needs a microvia; otherwise it escapes on L1 through the gap.
4. The schematic check compares each SoC symbol pin with the CSV row of the same ball: net, and for supply balls the rail.

## 3. Ball assignment by function block

Columns: ball; pad (the GPIO name with its reset suffix; the full mux list is in the CSV); chosen function; domain, voltage and rail; reset state and why; net; block (feature-block ID); ring escape class; notes. Dedicated balls (PHY, SARADC, clock, reset) follow the GPIO rows of their block. The 73 LPDDR4X balls, the 80 supply balls and the 188 ground balls are in the CSV only: LPDDR4X balls connect to the same-named DRAM balls in the Rockchip template order, which may not be swapped (HDG p. 22). The six rank-1 outputs (`LPDDR4_CS1n_A`/`_B`, `LPDDR4_CKE1_A`/`_B`, `LPDDR4_ODT1_CA_A`/`_B`: A3, 1A5, 1C3, 1A2, 1C2, 1A4) are not connected: both DRAM parts are single rank ([ADR 0022](../adr/0022-lpddr4x-micron-mt53e1g32d2fw-with-cxmt-second-source.md)).

### SoC, reset, PMIC, buttons and debug

| Ball | Pad | Function | Domain | Reset state and why | Net | Block | Escape | Notes |
|---|---|---|---|---|---|---|---|---|
| 1R20 | GPIO0_A1_z | TSADC_SHUT_M0 | PMUIO1, 3.3 V fixed, vcc3v3_pmu | high-Z: no fight with the reset pull-up | `SOC_RESET_N` | `blk.soc` | core | Watchdog/thermal reset out to the nPOR and RK809 RESETB net (HDG p. 18, Fig. 2-2) |
| 1P19 | GPIO0_A2_d | PMIC_SLEEP | PMUIO1, 3.3 V fixed, vcc3v3_pmu | pull-down: PMIC not in sleep while the SoC resets | `PMIC_SLEEP` | `blk.pmic` | core | RK809 SLEEP; RK809 pin rating 6.5 V (RK809 DS p. 16) |
| 1R19 | GPIO0_A3_u | GPIO in | PMUIO1, 3.3 V fixed, vcc3v3_pmu | pull-up: matches the open-drain idle level | `PMIC_INT_N` | `blk.pmic` | core | RK809 INT, open drain (RK809 DS p. 14); wake (RTC, power key) |
| AF38 | GPIO0_A7_u | FLASH_VOL_SEL | PMUIO1, 3.3 V fixed, vcc3v3_pmu | pull-up; external pull-up to vcc3v3_pmu holds it high during reset | `FLASH_VOL_SEL` | `blk.soc` | ring, outer | Boot strap: high = VCCIO2 at 1.8 V (HDG p. 19, p. 20 Table 2-3). Nothing else on this net |
| 1T20 | GPIO0_B0_u | CLK32K_IN | PMUIO2, 1.8 V, vcca1v8_pmu | pull-up | `CLK32K_PMIC` | `blk.pmic` | core | RK809 CLK32K is open drain (RK809 DS p. 15): pull-up to vcca1v8_pmu; level 0.65 × VDD to VDD + 0.3 (HDG p. 17, Table 2-2) |
| AJ37 | GPIO0_B1_u | I2C0_SCL | PMUIO2, 1.8 V, vcca1v8_pmu | pull-up | `I2C0_SCL` | `blk.pmic` | ring, inner (microvia) | RK809 0x20, TPS62870Z4 0x42 (ADR 0026; TPS62869 0x42 BOM v1.12–v1.17, ADR 0021; RK860-0 0x40 until BOM v1.11). Pull-ups to vcca1v8_pmu |
| AK38 | GPIO0_B2_u | I2C0_SDA | PMUIO2, 1.8 V, vcca1v8_pmu | pull-up | `I2C0_SDA` | `blk.pmic` | ring, outer | As I2C0_SCL |
| AJ38 | GPIO0_A6_d | GPIO in | PMUIO1, 3.3 V fixed, vcc3v3_pmu | pull-down until pinctrl: reads the cover closed, as with the block unfitted | `COVER_DET_N` | `blk.cover-detect` | ring, outer | Back-cover detect (BOM line 143, ADR 0020 item 7; G22, 2026-10-26): low with the cover closed, 100 kΩ pull-up to vcc3v3_pmu; wake (RFC 0014: was `HAT_INT_N`, then `SPARE_0A6`) |
| AM37 | GPIO0_C2_d | GPIO in | PMUIO2, 1.8 V, vcca1v8_pmu | pull-down until pinctrl; external pull-up to vcca1v8_pmu wins | `ACTION_BTN_N` | `blk.buttons` | ring, inner (microvia) | Action button (BRD-036); wake |
| 1V19 | GPIO0_D0_u | UART2_RX_M0 | PMUIO2, 1.8 V, vcca1v8_pmu | pull-up: idle UART level | `DBG_UART_RX` | `blk.debug` | core | BootROM/TPL/U-Boot console (HDG p. 61); 1.8 V pads (BRD-047) |
| 1U18 | GPIO0_D1_u | UART2_TX_M0 | PMUIO2, 1.8 V, vcca1v8_pmu | pull-up | `DBG_UART_TX` | `blk.debug` | core | As DBG_UART_RX |
| 1D17 | SARADC_VIN0 | SARADC_VIN0 | SARADC, 0–1.8 V | - | `SARADC_VOLUP` | `blk.buttons` | core | Vol+ and recovery key: 10 kΩ to vcca_1v8, 1 nF at the pin (HDG p. 60, Table 2-14); low at boot = loader Rockusb (HDG p. 59, BRD-017) |
| AG38 | nPOR_u | nPOR | PMUIO1, 3.3 V | internal pull-up | `SOC_RESET_N` | `blk.soc` | ring, outer | RK809 RESETB, 100 nF at the pin, pull-up to the PMUIO1 rail, ground guard (HDG pp. 17-18); internal pull-up |
| 1C17 | SARADC_VIN1 | SARADC_VIN1 | SARADC, 0–1.8 V | - | `VOLDN_N` | `blk.buttons` | core | Vol- (BOM line 77), also the MaskROM gate input (blk.maskrom); 1 nF at the pin |
| AD37 | XIN24M | XIN24M | PMUIO0, 1.8 V | - | `XIN24M` | `blk.soc` | ring, inner (microvia) | 24 MHz crystal, 2 × 18 pF matched to CL, 1 MΩ across (HDG pp. 16-17) |
| AD38 | XOUT24M | XOUT24M | PMUIO0, 1.8 V | - | `XOUT24M` | `blk.soc` | ring, outer | 22 Ω series, keep (HDG p. 16) |

### Storage

| Ball | Pad | Function | Domain | Reset state and why | Net | Block | Escape | Notes |
|---|---|---|---|---|---|---|---|---|
| AF37 | GPIO0_A4_u | SDMMC0_DET | PMUIO1, 3.3 V fixed, vcc3v3_pmu | pull-up = no card: SDMMC0 balls carry JTAG/UART2 M1 at reset (HDG p. 20, Table 2-3) | `SD_DET_N` | `blk.microsd` | ring, inner (microvia) | Boot strap. Socket switch pulls low with a card; 100 Ω series (HDG p. 52); hot-plug wake |
| A32 | GPIO1_B4_u | EMMC_D0 | VCCIO2, 1.8 V, vcc_1v8 | pull-up | `EMMC_D0` | `blk.emmc` | ring, outer | Also the MaskROM pull through 1 kΩ (blk.maskrom, BOM line 35); test point (HDG p. 27); 10 kΩ pull-up (HDG p. 26) |
| B27 | GPIO1_B5_u | EMMC_D1 | VCCIO2, 1.8 V, vcc_1v8 | pull-up | `EMMC_D1` | `blk.emmc` | ring, inner (microvia) |  |
| B32 | GPIO1_B6_u | EMMC_D2 | VCCIO2, 1.8 V, vcc_1v8 | pull-up | `EMMC_D2` | `blk.emmc` | ring, inner (microvia) |  |
| B29 | GPIO1_B7_u | EMMC_D3 | VCCIO2, 1.8 V, vcc_1v8 | pull-up | `EMMC_D3` | `blk.emmc` | ring, inner (microvia) |  |
| B33 | GPIO1_C0_u | EMMC_D4 | VCCIO2, 1.8 V, vcc_1v8 | pull-up | `EMMC_D4` | `blk.emmc` | ring, inner (microvia) |  |
| A30 | GPIO1_C1_u | EMMC_D5 | VCCIO2, 1.8 V, vcc_1v8 | pull-up | `EMMC_D5` | `blk.emmc` | ring, outer |  |
| B30 | GPIO1_C2_u | EMMC_D6 | VCCIO2, 1.8 V, vcc_1v8 | pull-up | `EMMC_D6` | `blk.emmc` | ring, inner (microvia) |  |
| A33 | GPIO1_C3_u | EMMC_D7 | VCCIO2, 1.8 V, vcc_1v8 | pull-up | `EMMC_D7` | `blk.emmc` | ring, outer |  |
| A27 | GPIO1_C4_u | EMMC_CMD | VCCIO2, 1.8 V, vcc_1v8 | pull-up | `EMMC_CMD` | `blk.emmc` | ring, outer | 10 kΩ pull-up (HDG p. 26) |
| A29 | GPIO1_C5_d | EMMC_CLKOUT | VCCIO2, 1.8 V, vcc_1v8 | pull-down | `EMMC_CLK` | `blk.emmc` | ring, outer | 22 Ω series at the SoC (HDG p. 26); MaskROM test point (HDG p. 27) |
| 1A16 | GPIO1_C6_d | EMMC_DATA_STROBE | VCCIO2, 1.8 V, vcc_1v8 | pull-down | `EMMC_DS` | `blk.emmc` | core | Reserve a pull-down (HDG p. 26) |
| 1B16 | GPIO1_C7_d | EMMC_RSTn | VCCIO2, 1.8 V, vcc_1v8 | pull-down | `EMMC_RST_N` | `blk.emmc` | core | Also FSPI_D2: the BootROM FSPI probe may toggle it |
| 1E20 | GPIO1_D5_u | SDMMC0_D0 | VCCIO3, 1.8/3.3 V, vccio_sd | pull-up | `SD_D0` | `blk.microsd` | core | 22 Ω series (HDG p. 52). UART2_TX_M1 while SD_DET_N is high |
| 1F19 | GPIO1_D6_u | SDMMC0_D1 | VCCIO3, 1.8/3.3 V, vccio_sd | pull-up | `SD_D1` | `blk.microsd` | core | 22 Ω series. UART2_RX_M1 while SD_DET_N is high |
| 1D20 | GPIO1_D7_u | SDMMC0_D2 | VCCIO3, 1.8/3.3 V, vccio_sd | pull-up | `SD_D2` | `blk.microsd` | core | 22 Ω series. ARM_JTAG_TCK while SD_DET_N is high |
| 1F18 | GPIO2_A0_u | SDMMC0_D3 | VCCIO3, 1.8/3.3 V, vccio_sd | pull-up | `SD_D3` | `blk.microsd` | core | 22 Ω series. ARM_JTAG_TMS while SD_DET_N is high |
| 1E19 | GPIO2_A1_u | SDMMC0_CMD | VCCIO3, 1.8/3.3 V, vccio_sd | pull-up | `SD_CMD` | `blk.microsd` | core | 22 Ω series |
| G38 | GPIO2_A2_d | SDMMC0_CLK | VCCIO3, 1.8/3.3 V, vccio_sd | pull-down | `SD_CLK` | `blk.microsd` | ring, outer | 22 Ω series near the SoC (HDG p. 52) |

### Power path and expander

| Ball | Pad | Function | Domain | Reset state and why | Net | Block | Escape | Notes |
|---|---|---|---|---|---|---|---|---|
| AK37 | GPIO0_B3_u | I2C1_SCL | PMUIO2, 1.8 V, vcca1v8_pmu | pull-up | `I2C1_SCL` | `blk.charger` | ring, inner (microvia) | FUSB302B 0x22 (main USB-C), FUSB302B01MPX 0x23 (HAT port, 2026-10-25; FUSB302B/D Rev. 5 p. 18 Table 15), BQ28Z610-R1 0x55, BQ25798 0x6B, INA236 0x40, 0x41, 0x43, 0x48, 0x49 (BOM v1.22 item 1: no A0 = SDA). FUSB302B VIH 1.32 V (FUSB302B/D Rev. 5 p. 16) |
| AM38 | GPIO0_B4_u | I2C1_SDA | PMUIO2, 1.8 V, vcca1v8_pmu | pull-up | `I2C1_SDA` | `blk.charger` | ring, outer | As I2C1_SCL |
| 1U20 | GPIO0_B5_u | I2C2_SCL_M0 | PMUIO2, 1.8 V, vcca1v8_pmu | pull-up | `I2C2_SCL` | `blk.gpio-expander` | core | Board control bus: TCA6416A 0x21, TPM 0x2E, CS43198 0x30/0x31 (behind the G2 isolator), LP5521 0x32, AT24C02D 0x50, NTAG 0x55, DRV2605L 0x5A, LSM6DSV16X 0x6A. Pull-ups to vcca1v8_pmu (G16) |
| 1R16 | GPIO0_B6_u | I2C2_SDA_M0 | PMUIO2, 1.8 V, vcca1v8_pmu | pull-up | `I2C2_SDA` | `blk.gpio-expander` | core | As I2C2_SCL |
| AN38 | GPIO0_C3_d | GPIO in | PMUIO2, 1.8 V, vcca1v8_pmu | pull-down until pinctrl; external pull-up wins | `CHG_INT_N` | `blk.charger` | ring, outer | BQ25798 INT, open drain; wake |
| AN37 | GPIO0_C4_d | GPIO in | PMUIO2, 1.8 V, vcca1v8_pmu | pull-down until pinctrl; external pull-up wins | `USBC_INT_N` | `blk.usb-c` | ring, inner (microvia) | FUSB302B INT_N, open drain; wake |
| 1P20 | GPIO0_D6_d | GPIO in | PMUIO0, 1.8 V fixed, vcca1v8_pmu | pull-down until pinctrl; 4.7 kΩ pull-up to vcca1v8_pmu wins | `EXP_INT_N` | `blk.gpio-expander` | core | TCA6416A INT, open drain (SCPS194F p. 17); wake (jack, faceplate detect, eFuse faults). Replaces the wired-OR with RP_IRQ (C3) |
| 1A19 | SARADC_VIN3 | SARADC_VIN3 | SARADC, 0–1.8 V | - | `EFUSE_VBUS_IMON` | `blk.usb-vbus-out` | core | eFuse #C IMON (USB-C VBUS source, BOM line 44); 1 nF; range set by RIMON ≤ 1.8 V. 2026-10-25 (RFC 0014): was eFuse #B IMON, removed; closes C10 |
| 1B18 | SARADC_VIN2 | SARADC_VIN2 | SARADC, 0–1.8 V | - | `EFUSE_HAT5V_IMON` | `blk.hat-5v` | core | eFuse #A IMON (BOM line 44); 1 nF; range set by RIMON ≤ 1.8 V |
| T37 | USB_OTG0_ID | USB_OTG0_ID | USB PHY, - | - | `NC` | `blk.usb-c` | ring, inner (microvia) | Micro-B only (HDG p. 59); role comes from the FUSB302B. Internal 1.8 V pull-up |
| R38 | USB_OTG0_DM | USB_OTG0_DM | USB PHY, - | - | `USBC_DM` | `blk.usb-c` | ring, outer | As USBC_DP |
| R37 | USB_OTG0_DP | USB_OTG0_DP | USB PHY, - | - | `USBC_DP` | `blk.usb-c` | ring, inner (microvia) | Main USB-C, 2.2 Ω series (HDG p. 59); MaskROM download port (HDG p. 18) |
| T38 | USB_OTG0_VBUSDET | USB_OTG0_VBUSDET | USB PHY, - | - | `USBC_VBUSDET` | `blk.usb-c` | ring, outer | VBUS through a resistor divider (HDG p. 59, Table 2-13); divider not in the BOM (B8) |

### Audio

| Ball | Pad | Function | Domain | Reset state and why | Net | Block | Escape | Notes |
|---|---|---|---|---|---|---|---|---|
| AP10 | GPIO3_A3_d | I2S3_SCLK_M0 | VCCIO5, 3.3 V, vcc3v3_sys | pull-down | `SPK_BCLK` | `blk.speaker` | ring, inner (microvia) | 22 Ω series at the SoC (HDG p. 71) |
| AR9 | GPIO3_A4_d | I2S3_LRCK_M0 | VCCIO5, 3.3 V, vcc3v3_sys | pull-down | `SPK_LRCK` | `blk.speaker` | ring, outer | 22 Ω series at the SoC |
| AP9 | GPIO3_A5_d | I2S3_SDO_M0 | VCCIO5, 3.3 V, vcc3v3_sys | pull-down | `SPK_SDIN` | `blk.speaker` | ring, inner (microvia) | Direct |
| 1U4 | GPIO3_A6_d | GPIO out | VCCIO5, 3.3 V, vcc3v3_sys | pull-down: amplifier in shutdown | `SPK_SD_MODE` | `blk.speaker` | core | MAX98357A SD_MODE through its select resistor (MAX98357A DS Figure 5, Table 6); 100 kΩ internal pull-down in the amplifier. I2S3_SDI_M0 not needed. Was 1_D1 (1.8 V, pull-up) in v0 (C5, C14) |
| 1U1 | GPIO3_C7_d | I2S1_SCLK_TX_M1 | VCCIO6, 1.8 V, vccio6_1v8 | pull-down | `I2S_BCLK` | `blk.audio` | core | Input: bit clock from the CS43198 L (clock master). 22 Ω at the source, the DAC (HDG p. 70). Test pad (BRD-040), RP2354A tap (BRD-041), HAT I2S_BCLK buffer tap RP2354A GPIO4 (PIO input, tap; §3 Coprocessor allocation) |
| AP1 | GPIO3_D0_d | I2S1_LRCK_TX_M1 | VCCIO6, 1.8 V, vccio6_1v8 | pull-down | `I2S_LRCK` | `blk.audio` | ring, outer | Input: frame clock from the CS43198 L. Test pad, taps as I2S_BCLK RP2354A GPIO5 (PIO input, tap; §3 Coprocessor allocation) |
| AN2 | GPIO3_D1_d | I2S1_SDO0_M1 | VCCIO6, 1.8 V, vccio6_1v8 | pull-down: parked low into unpowered DACs | `I2S_SDO0` | `blk.audio` | ring, inner (gap) | PCM to both CS43198 (dual mono). Test pad, RP2354A tap RP2354A GPIO6 (PIO input, tap; §3 Coprocessor allocation) |
| AL2 | GPIO3_D6_d | PDM_CLK0_M1 | VCCIO6, 1.8 V, vccio6_1v8 | pull-down: parked low while MIC_1V8 is off (G10) | `PDM_CLK0` | `blk.mic-main` | ring, inner (microvia) | Faceplate contact 34; 22 Ω series (HDG p. 72) |
| AL1 | GPIO3_D7_d | PDM_SDI0_M1 | VCCIO6, 1.8 V, vccio6_1v8 | pull-down | `PDM_DATA0` | `blk.mic-main` | ring, outer | Faceplate contact 35 |
| AK2 | GPIO4_A0_d | PDM_CLK1_M1 | VCCIO6, 1.8 V, vccio6_1v8 | pull-down: parked low while MIC_1V8 is off | `PDM_CLK1` | `blk.mic-ambient` | ring, inner (gap) | Ambient microphone; 22 Ω series |
| 1P2 | GPIO4_A1_d | PDM_SDI1_M1 | VCCIO6, 1.8 V, vccio6_1v8 | pull-down: defined level with the microphone unfitted | `PDM_DATA1` | `blk.mic-ambient` | core |  |
| 1R1 | GPIO4_A2_d | GPIO out | VCCIO6, 1.8 V, vccio6_1v8 | pull-down: both DACs in reset | `DAC_RST_N` | `blk.audio` | core | Shared CS43198 RESET |
| AJ2 | GPIO4_A3_d | GPIO in | VCCIO6, 1.8 V, vccio6_1v8 | pull-down until pinctrl; pull-up on DAC_DIG_1V8 (G2) | `DAC_INT_N` | `blk.audio` | ring, inner (microvia) | Wired-OR CS43198 INT; I2C2 reaches the DACs through the SN74LVC2G66 controlled by DAC_DIG_1V8 (BOM v1.8 line 133), no SoC enable needed |
| AH2 | GPIO4_A6_d | I2S1_SCLK_RX_M1 | VCCIO6, 1.8 V, vccio6_1v8 | pull-down | `I2S_BCLK_RX` | `blk.audio` | ring, inner (gap) | DNP 0 Ω to I2S_BCLK: fallback if RX cannot take the TX clocks internally (pin plan v0 4.3) |
| 1N1 | GPIO4_A7_d | I2S1_LRCK_RX_M1 | VCCIO6, 1.8 V, vccio6_1v8 | pull-down | `I2S_LRCK_RX` | `blk.audio` | core | DNP 0 Ω to I2S_LRCK, as above |
| 1L2 | GPIO4_B0_d | I2S1_SDO1_M1 | VCCIO6, 1.8 V, vccio6_1v8 | pull-down: parked low | `DSD_L` | `blk.audio` | core | Reserved for native DSD to DAC L DSDA (blackbird `os/` ADR 0006). Test pad, RP2354A tap RP2354A GPIO7 (PIO input, tap; §3 Coprocessor allocation) |
| AG2 | GPIO4_B1_d | I2S1_SDO2_M1 | VCCIO6, 1.8 V, vccio6_1v8 | pull-down: parked low | `DSD_R` | `blk.audio` | ring, inner (gap) | Reserved for native DSD to DAC R DSDA RP2354A GPIO8 (PIO input, tap; §3 Coprocessor allocation) |
| AF2 | GPIO4_B2_d | GPIO out | VCCIO6, 1.8 V, vccio6_1v8 | pull-down: off | `DAC_DIG_EN` | `blk.audio-supply` | ring, inner (microvia) | TPS22916C ON (DAC_DIG_1V8) |
| AE2 | GPIO4_B3_d | GPIO out | VCCIO6, 1.8 V, vccio6_1v8 | pull-down: off | `DAC_VP_EN` | `blk.audio-supply` | ring, inner (gap) | TPS22916C ON (DAC_VP) |
| AF1 | GPIO4_B4_d | GPIO out | VCCIO6, 1.8 V, vccio6_1v8 | pull-down: off | `AUDIO_LN_EN` | `blk.audio-supply` | ring, outer | TPS62840 and TPS7A2018 x2 EN directly; TPS7A2031 EN through the SN74LVC1G57 AND with DAC_DIG_1V8 (BOM v1.8 line 135, G3). Gate VCC on vcca1v8_pmu, VIH 0.65 × VCC: a 1.8 V ball drives it |
| 1L1 | GPIO4_B6_d | GPIO out | VCCIO6, 1.8 V, vccio6_1v8 | pull-down: off | `HPA_SE_DRV_EN` | `blk.hpa-se` | core | OPA1622 EN, 3.5 mm group (`HPA_SE_EN`) through 1 kΩ, so the thermal backstop can hold it low (board ADR 0037); was on the expander in v0 |
| AC2 | GPIO4_B7_d | GPIO out | VCCIO6, 1.8 V, vccio6_1v8 | pull-down: off | `HPA_BAL_DRV_EN` | `blk.hpa-bal` | ring, inner (gap) | OPA1622 EN, 4.4 mm group (`HPA_BAL_EN`) through 1 kΩ, so the thermal backstop can hold it low (board ADR 0037); was 1_D0, an FSPI ball, in v0 (C5) |
| AB2 | GPIO4_C0_d | GPIO out | VCCIO6, 1.8 V, vccio6_1v8 | pull-down: off, privacy LED off | `MIC_EN` | `blk.mic-main` | ring, inner (microvia) | TPS22945 ON (MIC_1V8; TPS22919 until 2026-10-24, BOM v1.11 line 146); settles the SoC-or-expander question of the block record |
| 1U7 | GPIO4_C2_d | GPIO out | VCCIO7, 3.3 V, vcc3v3_sys | pull-down: oscillator tri-stated | `MCLK441_EN` | `blk.mclk` | core | NSC5083D ST, VIH ≥ 0.7 × 3.1 V = 2.17 V needs a 3.3 V ball (BOM 4.3). Series resistor footprint; ST pin rating against 3.3 V with MCLK_3V1 at 3.1 V or off is UNVERIFIED (G3) |
| AP12 | GPIO4_C3_d | GPIO out | VCCIO7, 3.3 V, vcc3v3_sys | pull-down: oscillator tri-stated | `MCLK48_EN` | `blk.mclk` | ring, inner (microvia) | As MCLK441_EN; never both high |
| 1U6 | GPIO4_C5_d | GPIO out | VCCIO7, 3.3 V, vcc3v3_sys | pull-down: off | `HPA_RAIL_EN` | `blk.hpa-rails` | core | TPS65131 ENP and the LMR33630C EN level shifter (3.3 V logic, power tree 5) |
| 1T6 | GPIO4_C6_d | GPIO out | VCCIO7, 3.3 V, vcc3v3_sys | pull-down: off | `HPA_LDO_DRV_EN` | `blk.hpa-rails` | core | LT3045 x2, LT3094 x2 EN/UV (`HPA_LDO_EN`) through 1 kΩ, so the thermal backstop can hold them off (board ADR 0037), ≥ 10 ms after HPA_RAIL_EN |

### Radio, NFC, sensors, key holder

| Ball | Pad | Function | Domain | Reset state and why | Net | Block | Escape | Notes |
|---|---|---|---|---|---|---|---|---|
| 1R17 | GPIO0_B7_d | GPIO in | PMUIO2, 1.8 V, vcca1v8_pmu | pull-down: no wake while the module is off | `WL_WAKE_OUT` | `blk.radio` | core | Type 2EL WL_WAKE_OUT (pin 73). Moved from 2_C0 (VCCIO4) to a PMU ball (C2, HDG p. 53). Wakes from deep standby only if the radio stays powered in suspend, which BOM v1.8 does not do (O9) |
| 1U19 | GPIO0_C5_d | GPIO in | PMUIO2, 1.8 V, vcca1v8_pmu | pull-down: no wake with the IMU unfitted | `IMU_INT1` | `blk.imu` | core | LSM6DSV16X INT1, wake on motion (BRD-032); IMU on vcca1v8_pmu (G1) |
| 1T18 | GPIO0_C6_d | GPIO in | PMUIO2, 1.8 V, vcca1v8_pmu | pull-down: no wake while the module is off | `BT_WAKE_OUT` | `blk.radio` | core | Type 2EL BT15.4_WAKE_OUT (pin 76). Moved from 2_C1 (VCCIO4) to a PMU ball (C2, HDG p. 53); same suspend condition as WL_WAKE_OUT (O9) |
| 1N19 | GPIO0_D3_d | GPIO out | PMUIO0, 1.8 V fixed, vcca1v8_pmu | pull-down until pinctrl; 2.2 kΩ pull-up to vcca1v8_pmu wins (≥ 1.58 V against the 16 kΩ minimum internal pull, DS p. 53): TPM out of reset | `TPM_RST_N` | `blk.tpm` | core | SLB9673 reset (G5). TPM on vcca1v8_pmu (BOM v1.8 line 122), so its reset sits in a domain that stays on in suspend and holds inactive |
| 1M19 | GPIO0_D4_d | GPIO in | PMUIO0, 1.8 V fixed, vcca1v8_pmu | pull-down until pinctrl; 4.7 kΩ pull-up to vcca1v8_pmu wins | `NFC_FD_N` | `blk.nfc-tag` | core | NTAG I2C plus field detect, open drain; wake on tap (G6) |
| 1N20 | GPIO0_D5_d | GPIO (spare) | PMUIO0, 1.8 V fixed, vcca1v8_pmu | pull-down | `SPARE_0D5` | `blk.debug` | core | Spare 1.8 V always-on GPIO, left unconnected (no-connect flag). Maintainer decision 2026-10-27, the NFC reader removed: was `NFC_IRQ` |
| 1A18 | GPIO1_D2_u | GPIO in | VCCIO2, 1.8 V, vcc_1v8 | pull-up: idle level of an active-low IRQ | `TPM_PIRQ_N` | `blk.tpm` | core | SLB9673 PIRQ, open drain (G5). Board pull-up on vcc_1v8 (the VCCIO2 rail), never on vcca1v8_pmu: in suspend the line sits at 0 V with no current. FSPI_D1 is an input during an x1 probe |
| 1C19 | GPIO2_A3_u | SDMMC1_D0 | VCCIO4, 1.8 V, vcc_1v8 | pull-up | `WL_SD_D0` | `blk.radio` | core | SDIO 3.0 (HDG p. 54) |
| 1E18 | GPIO2_A4_u | SDMMC1_D1 | VCCIO4, 1.8 V, vcc_1v8 | pull-up | `WL_SD_D1` | `blk.radio` | core |  |
| 1D18 | GPIO2_A5_u | SDMMC1_D2 | VCCIO4, 1.8 V, vcc_1v8 | pull-up | `WL_SD_D2` | `blk.radio` | core |  |
| 1A20 | GPIO2_A6_u | SDMMC1_D3 | VCCIO4, 1.8 V, vcc_1v8 | pull-up | `WL_SD_D3` | `blk.radio` | core |  |
| B35 | GPIO2_A7_u | SDMMC1_CMD | VCCIO4, 1.8 V, vcc_1v8 | pull-up | `WL_SD_CMD` | `blk.radio` | ring, inner (microvia) |  |
| B37 | GPIO2_B0_d | SDMMC1_CLK | VCCIO4, 1.8 V, vcc_1v8 | pull-down | `WL_SD_CLK` | `blk.radio` | ring, inner (microvia) | 22 Ω series near the SoC, ground guard (HDG p. 54) |
| 1C20 | GPIO2_B3_u | UART1_RX_M0 | VCCIO4, 1.8 V, vcc_1v8 | pull-up | `BT_UART_TXD` | `blk.radio` | core | From module UART_TX (pin 49) |
| F38 | GPIO2_B4_u | UART1_TX_M0 | VCCIO4, 1.8 V, vcc_1v8 | pull-up | `BT_UART_RXD` | `blk.radio` | ring, outer | To module UART_RX (pin 51) |
| F37 | GPIO2_B5_u | UART1_RTSn_M0 | VCCIO4, 1.8 V, vcc_1v8 | pull-up | `BT_UART_CTS` | `blk.radio` | ring, inner (microvia) | To module UART_CTS (pin 50) |
| G37 | GPIO2_B6_u | UART1_CTSn_M0 | VCCIO4, 1.8 V, vcc_1v8 | pull-up | `BT_UART_RTS` | `blk.radio` | ring, inner (microvia) | From module UART_RTS (pin 52) |
| D38 | GPIO2_B7_d | GPIO out | VCCIO4, 1.8 V, vcc_1v8 | pull-down: module held in power-down until Linux | `SPARE_2B7` (was `WL_PDN`) | `blk.radio` | ring, outer | Type 2EL PDn (pin 10). Same rail as the module VIO (vcc_1v8, BOM v1.8 item 1), so it never drives an unpowered module |
| A37 | GPIO2_C0_d | GPIO (spare) | VCCIO4, 1.8 V, vcc_1v8 | pull-down | `SPARE_2C0` | `blk.debug` | ring, outer | Spare 1.8 V GPIO, left unconnected (no-connect flag). Maintainer decision 2026-10-27, the NFC reader removed: was `NFC_VEN` |
| D37 | GPIO2_C5_d | GPIO out | VCCIO4, 1.8 V, vcc_1v8 | pull-down | `BT_WAKE_IN` | `blk.radio` | ring, inner (microvia) | Module BT15.4_WAKE_IN (pin 75), host to module. Was 2_C4 in v0 |
| B38 | GPIO2_C6_d | GPIO (spare) | VCCIO4, 1.8 V, vcc_1v8 | pull-down | `SPARE_2C6` | `blk.debug` | ring, outer | Spare 1.8 V GPIO, left unconnected (no-connect flag). Maintainer decision 2026-10-27, the NFC reader removed: was `NFC_DWL_REQ`; CLK32K_OUT1 not needed (the radio module has no 32.768 kHz input, C21) |

### Coprocessor

| Ball | Pad | Function | Domain | Reset state and why | Net | Block | Escape | Notes |
|---|---|---|---|---|---|---|---|---|
| 1T19 | GPIO0_C0_d | UART0_RX | PMUIO2, 1.8 V, vcca1v8_pmu | pull-down: no current into an unpowered RP2354A | `RP_UART_TX` | `blk.rp2354` | core | From an RP2354A FT GPIO (GPIO0-25): FT pads accept 3.63 V with IOVDD = 0 V (BOM line 134), so the always-on 1.8 V line stays inside the rating (G4) RP2354A GPIO0 (UART0 TX; §3 Coprocessor allocation) |
| 1R18 | GPIO0_C1_d | UART0_TX | PMUIO2, 1.8 V, vcca1v8_pmu | pull-down | `RP_UART_RX` | `blk.rp2354` | core | To an RP2354A FT GPIO (GPIO0-25); park low while RP_IOVDD_1V8 is off (G4) RP2354A GPIO1 (UART0 RX; §3 Coprocessor allocation) |
| 1V20 | GPIO0_C7_d | GPIO in | PMUIO2, 1.8 V, vcca1v8_pmu | pull-down; keep a board pull-down, never a pull-up (G4) | `RP_IRQ` | `blk.rp2354` | core | RP2354A interrupt and wake, active high, push-pull from an RP2354A FT GPIO RP2354A GPIO2 (SIO output; §3 Coprocessor allocation) |
| A23 | GPIO1_A2_d | GPIO out | VCCIO1, 3.3 V, vcc3v3_sys | pull-down: RP2354A off at reset (BRD-019) | `RP_PWR_EN` | `blk.rp2354` | ring, outer | Both TPS22916C ON pins (ON rated independently of VIN, BOM line 50). Default on or off is power tree open question 6; a board pull-up reverses it. RP rails are off in suspend anyway (RP_IOVDD_1V8 from vcc_1v8) |
| 1T2 | GPIO3_C6_d | GPIO open drain | VCCIO6, 1.8 V, vccio6_1v8 | pull-down: FET off, RP2354A boots normally | `RP_BOOTSEL_DRV` | `blk.rp2354` | core | Gate of an N-FET that pulls RP2354A QSPI_SS low; QSPI_SS is on RP_3V3 (C6). I2S1_MCLK_M1 not needed (the DAC is clock master) |
| 1N2 | GPIO4_A4_d | GPIO out | VCCIO6, 1.8 V, vccio6_1v8 | pull-down: parked low while the RP2354A is off | `RP_SWCLK` | `blk.rp2354` | core | Moved off the FSPI balls (C5). Also SWD pads (BOM line 89) |
| AJ1 | GPIO4_A5_d | GPIO in/out | VCCIO6, 1.8 V, vccio6_1v8 | pull-down: parked low while the RP2354A is off | `RP_SWDIO` | `blk.rp2354` | ring, outer | Moved off the FSPI balls (C5) |
| AB1 | GPIO4_C1_d | GPIO open drain | VCCIO6, 1.8 V, vccio6_1v8 | pull-down until pinctrl; 4.7 kΩ pull-up to RP_IOVDD_1V8 wins (≥ 1.39 V) | `RP_RUN` | `blk.rp2354` | ring, outer | RP2354A RUN, IOVDD domain (RP2350 DS p. 17). SoC pulls low to reset |
| V1 | USB_HOST2_DM | USB_HOST2_DM | USB PHY (usb2phy1 otg), - | - | `RP_USB_DM` | `blk.rp2354` | ring, outer | 2.2 Ω series |
| V2 | USB_HOST2_DP | USB_HOST2_DP | USB PHY (usb2phy1 otg), - | - | `RP_USB_DP` | `blk.rp2354` | ring, inner (microvia) | EHCI/OHCI host 0 to the RP2354A (topology report 3); 2.2 Ω series |

#### RP2354A GPIO allocation

For `blk.rp2354`. Basis: BOM v1 lines 12, 89 and 134, the feature-block record 46 and G4, power tree §4.12 and the RP2350 data sheet (Release 8). Every line the SoC side reaches lands on an FT pad (GPIO0–25), which accepts 3.63 V with IOVDD at 0 V (G4), and GPIO0–15 come out of reset pulled down (RP2350 datasheet).

| RP2354A pin | GPIO | Net | Function | Why |
|---|---|---|---|---|
| 2 | GPIO0 | `RP_UART_TX` | UART0 TX (F2) | To the SoC's UART0_RX (1T19); UART0's lowest pair (DS Table 3, §1.2.3) |
| 3 | GPIO1 | `RP_UART_RX` | UART0 RX (F2) | From the SoC's UART0_TX (1R18) |
| 4 | GPIO2 | `RP_IRQ` | SIO output, push-pull, active high | To 1V20 (wake); the reset pull-down and the board pull-down keep it low while the RP2354A is off or in reset |
| 5 | GPIO3 | `RP_SPARE` | test pad | The spare coprocessor GPIO on a pad (PCB-T-09) |
| 7, 8 | GPIO4, GPIO5 | `RP_TAP_BCLK`, `RP_TAP_LRCK` | PIO inputs | `I2S_BCLK`, `I2S_LRCK` through the tap branch's 0 Ω positions (BOM line 134) |
| 9, 10, 12 | GPIO6–GPIO8 | `RP_TAP_SDO0`, `RP_TAP_DSD_L`, `RP_TAP_DSD_R` | PIO inputs | `I2S_SDO0`, `DSD_L` (SDO1), `DSD_R` (SDO2), as above |
| 13–19, 27–29, 31–37, 40–43 | GPIO9–GPIO29 | — | not connected | Free for firmware; no other function asks for a line |

The five taps sit on consecutive GPIOs, clocks first: a PIO state machine reads them in one `IN` from `PINCTRL_IN_BASE` = 4, since the IN bus is the GPIO inputs rotated by IN_BASE (DS §11.5.6), so BRD-041 capture needs no remapping. The I2C2 option of record 46 is not wired: G16 keeps the RP2354A off I2C2 unless isolated. SWD, RUN, BOOTSEL and USB stay on the RP2354A's dedicated pins (table above).

### Faceplate

| Ball | Pad | Function | Domain | Reset state and why | Net | Block | Escape | Notes |
|---|---|---|---|---|---|---|---|---|
| 1P18 | GPIO0_A0_d | GPIO in | PMUIO1, 3.3 V fixed, vcc3v3_pmu | pull-down until pinctrl; 4.7 kΩ pull-up on FP_3V3 wins (≥ 2.55 V) | `FP_HID_INT_N` | `blk.fp-controls` | core | Faceplate HID controller interrupt, open drain on the faceplate; wake (PMUIO1). Was 0_B7 at 1.8 V in v0 (C4). Masked while FP_3V3 is off |
| 1U5 | GPIO3_A1_d | SPI1_CS0_M1 | VCCIO5, 3.3 V, vcc3v3_sys | pull-down: add a pull-up on FP_3V3 so CS is inactive when the faceplate powers up | `FP_SPI_CS_N` | `blk.fp-controls` | core | Faceplate contact 23 |
| AR10 | GPIO3_A2_d | GPIO out | VCCIO5, 3.3 V, vcc3v3_sys | pull-down | `FP_DBI_DC` | `blk.fp-display` | ring, outer | Faceplate contact 24. I2S3_MCLK_M0 not needed by the MAX98357A |
| 1V3 | GPIO3_A7_d | GPIO out | VCCIO5, 3.3 V, vcc3v3_sys | pull-down: panel in reset | `FP_LCD_RST_N` | `blk.fp-display` | core | Faceplate contact 27 |
| AR7 | GPIO3_B0_d | GPIO in | VCCIO5, 3.3 V, vcc3v3_sys | pull-down | `FP_LCD_TE` | `blk.fp-display` | ring, outer | Faceplate contact 28 |
| AP7 | GPIO3_B1_d | PWM8_M0 | VCCIO5, 3.3 V, vcc3v3_sys | pull-down: backlight off | `BL_PWM` | `blk.fp-backlight` | ring, inner (microvia) | TPS61160 CTRL (enable and PWM dimming; TPS61169 until 2026-10-24, BOM v1.11 line 51); board-side, not on the faceplate connector |
| AR6 | GPIO3_B2_d | GPIO in | VCCIO5, 3.3 V, vcc3v3_sys | pull-down until pinctrl; 4.7 kΩ pull-up on FP_3V3 wins | `FP_ALS_INT_N` | `blk.fp-controls` | ring, outer | Faceplate contact 30, open drain on the faceplate. Was 0_C6 at 1.8 V in v0 (C4). Not a deep-standby wake source |
| AP6 | GPIO3_B3_d | GPIO in/out | VCCIO5, 3.3 V, vcc3v3_sys | pull-down: GT911 address strap level at reset (G9) | `FP_TP_INT` | `blk.fp-controls` | ring, inner (microvia) | Faceplate contact 25; also the GT911 address strap, keep a board pull-down footprint |
| 1U3 | GPIO3_B4_d | GPIO out | VCCIO5, 3.3 V, vcc3v3_sys | pull-down: touch in reset | `FP_TP_RST_N` | `blk.fp-controls` | core | Faceplate contact 26 |
| 1T4 | GPIO3_B5_d | I2C3_SCL_M1 | VCCIO5, 3.3 V, vcc3v3_sys | pull-down until pinctrl; pull-up on FP_3V3 | `FP_I2C_SCL` | `blk.fp-controls` | core | Faceplate contact 2; pull-ups on FP_3V3 (G8), 2.2 kΩ for 400 kHz with ≤ 100 pF from the faceplate (2026-10-24, BOM v1.11) |
| 1V2 | GPIO3_B6_d | I2C3_SDA_M1 | VCCIO5, 3.3 V, vcc3v3_sys | pull-down until pinctrl; pull-up on FP_3V3 | `FP_I2C_SDA` | `blk.fp-controls` | core | Faceplate contact 18; 2.2 kΩ pull-up on FP_3V3 |
| AP4 | GPIO3_C1_d | SPI1_MOSI_M1 | VCCIO5, 3.3 V, vcc3v3_sys | pull-down | `FP_SPI_MOSI` | `blk.fp-controls` | ring, inner (microvia) | Faceplate contact 21 |
| AP3 | GPIO3_C2_d | SPI1_MISO_M1 | VCCIO5, 3.3 V, vcc3v3_sys | pull-down | `FP_SPI_MISO` | `blk.fp-controls` | ring, inner (gap) | Faceplate contact 22 |
| AR2 | GPIO3_C3_d | SPI1_CLK_M1 | VCCIO5, 3.3 V, vcc3v3_sys | pull-down | `FP_SPI_SCLK` | `blk.fp-controls` | ring, outer | Faceplate contact 20 |
| 1V15 | MIPI_DSI_TX0_CLKN/LVDS_TX0_CLKN | MIPI_DSI_TX0_CLKN | DSI0/LVDS0 D-PHY, - | - | `FP_DSI_CLK_N` | `blk.fp-display` | core | Faceplate contact 17 |
| 1V16 | MIPI_DSI_TX0_CLKP/LVDS_TX0_CLKP | MIPI_DSI_TX0_CLKP | DSI0/LVDS0 D-PHY, - | - | `FP_DSI_CLK_P` | `blk.fp-display` | core | Faceplate contact 15; core ball |
| AR30 | MIPI_DSI_TX0_D0N/LVDS_TX0_D0N | MIPI_DSI_TX0_D0N | DSI0/LVDS0 D-PHY, - | - | `FP_DSI_D0_N` | `blk.fp-display` | ring, outer | Faceplate contact 14 |
| AP30 | MIPI_DSI_TX0_D0P/LVDS_TX0_D0P | MIPI_DSI_TX0_D0P | DSI0/LVDS0 D-PHY, - | - | `FP_DSI_D0_P` | `blk.fp-display` | ring, inner (microvia) | Faceplate contact 12 |
| AP29 | MIPI_DSI_TX0_D1N/LVDS_TX0_D1N | MIPI_DSI_TX0_D1N | DSI0/LVDS0 D-PHY, - | - | `FP_DSI_D1_N` | `blk.fp-display` | ring, inner (microvia) | Faceplate contact 11 |
| AR29 | MIPI_DSI_TX0_D1P/LVDS_TX0_D1P | MIPI_DSI_TX0_D1P | DSI0/LVDS0 D-PHY, - | - | `FP_DSI_D1_P` | `blk.fp-display` | ring, outer | Faceplate contact 9 |
| AR27 | MIPI_DSI_TX0_D2N/LVDS_TX0_D2N | MIPI_DSI_TX0_D2N | DSI0/LVDS0 D-PHY, - | - | `FP_DSI_D2_N` | `blk.fp-display` | ring, outer | Faceplate contact 8 |
| AP27 | MIPI_DSI_TX0_D2P/LVDS_TX0_D2P | MIPI_DSI_TX0_D2P | DSI0/LVDS0 D-PHY, - | - | `FP_DSI_D2_P` | `blk.fp-display` | ring, inner (microvia) | Faceplate contact 6 |
| AP26 | MIPI_DSI_TX0_D3N/LVDS_TX0_D3N | MIPI_DSI_TX0_D3N | DSI0/LVDS0 D-PHY, - | - | `FP_DSI_D3_N` | `blk.fp-display` | ring, inner (microvia) | Faceplate contact 5 |
| AR26 | MIPI_DSI_TX0_D3P/LVDS_TX0_D3P | MIPI_DSI_TX0_D3P | DSI0/LVDS0 D-PHY, - | - | `FP_DSI_D3_P` | `blk.fp-display` | ring, outer | Faceplate contact 3 |

### HAT

HATs are USB only ([RFC 0014](https://github.com/opendap-project/rfcs/blob/main/text/0014-hat-interface-v2-usb-only.md), hats `standard/` interface v2): the HAT port carries USB3 HOST1 (SuperSpeed pairs and D±), and its Type-C port controller's interrupt is on AG37.

| Ball | Pad | Function | Domain | Reset state and why | Net | Block | Escape | Notes |
|---|---|---|---|---|---|---|---|---|
| AG37 | GPIO0_A5_d | GPIO in | PMUIO1, 3.3 V fixed, vcc3v3_pmu | pull-down until pinctrl; 4.7 kΩ pull-up to vcc3v3_pmu wins | `HAT_PD_INT_N` | `blk.hat-5v` | ring, inner (microvia) | INT_N of the HAT port's Type-C port controller (FUSB302B01MPX, I2C1 0x23), open drain; wake. RFC 0014: was `HAT_DET_N` (presence is USB attach) |
| 1J20 | USB3_HOST1_DM | USB3_HOST1_DM | USB PHY (usb2phy0 host), - | - | `HAT_USB3_DM` | `blk.hat-signals` | core | 2.2 Ω series |
| 1J19 | USB3_HOST1_DP | USB3_HOST1_DP | USB PHY (usb2phy0 host), - | - | `HAT_USB3_DP` | `blk.hat-signals` | core | USB 2 half of the HAT port, 2.2 Ω series |
| V37 | USB3_HOST1_SSRXN/SATA1_RXN | USB3_HOST1_SSRXN | USB3 PHY (combphy1), - | - | `HAT_USB3_SSRX_N` | `blk.hat-signals` | ring, inner (microvia) | Direct |
| V38 | USB3_HOST1_SSRXP/SATA1_RXP | USB3_HOST1_SSRXP | USB3 PHY (combphy1), - | - | `HAT_USB3_SSRX_P` | `blk.hat-signals` | ring, outer | Direct (HDG p. 59) |
| W38 | USB3_HOST1_SSTXN/SATA1_TXN | USB3_HOST1_SSTXN | USB3 PHY (combphy1), - | - | `HAT_USB3_SSTX_N` | `blk.hat-signals` | ring, outer | 100 nF series |
| W37 | USB3_HOST1_SSTXP/SATA1_TXP | USB3_HOST1_SSTXP | USB3 PHY (combphy1), - | - | `HAT_USB3_SSTX_P` | `blk.hat-signals` | ring, inner (microvia) | 100 nF series (BOM line 70) |

#### Unconnected PCIe and CSI-2 PHY balls

| Ball | Pad | Net | Handling |
|---|---|---|---|
| 1U9 | MIPI_CSI_RX_CLK0N | `NC` | No consumer; unused-PHY handling per O2 |
| 1V9 | MIPI_CSI_RX_CLK0P | `NC` | No consumer; unused-PHY handling per O2 |
| AR18 | MIPI_CSI_RX_D0N | `NC` | No consumer; unused-PHY handling per O2 |
| AP18 | MIPI_CSI_RX_D0P | `NC` | No consumer; unused-PHY handling per O2 |
| AP17 | MIPI_CSI_RX_D1N | `NC` | No consumer; unused-PHY handling per O2 |
| AR17 | MIPI_CSI_RX_D1P | `NC` | No consumer; unused-PHY handling per O2 |
| AR15 | MIPI_CSI_RX_D2N | `NC` | No consumer; unused-PHY handling per O2 |
| AP15 | MIPI_CSI_RX_D2P | `NC` | No consumer; unused-PHY handling per O2 |
| AP14 | MIPI_CSI_RX_D3N | `NC` | No consumer; unused-PHY handling per O2 |
| AR14 | MIPI_CSI_RX_D3P | `NC` | No consumer; unused-PHY handling per O2 |
| 1K20 | PCIE20_REFCLKN | `NC` | No consumer; unused-PHY handling per O2 |
| 1K19 | PCIE20_REFCLKP | `NC` | No consumer; unused-PHY handling per O2 |
| AB38 | PCIE20_RXN/SATA2_RXN | `NC` | No consumer; unused-PHY handling per O2 |
| AB37 | PCIE20_RXP/SATA2_RXP | `NC` | No consumer; unused-PHY handling per O2 |
| AA38 | PCIE20_TXN/SATA2_TXN | `NC` | No consumer; unused-PHY handling per O2 |
| AA37 | PCIE20_TXP/SATA2_TXP | `NC` | No consumer; unused-PHY handling per O2 |

The PCIe 2.0 and CSI RX PHY balls above are unconnected. Reserved for a possible radio module variant on PCIe with USB 2×2 (a swap that needs a `blk.radio` revision, feature blocks record 39): the PCIe sideband balls B26, 1B13 and A26 (`RSVD_PCIE_PERST_N`, `RSVD_PCIE_CLKREQ_N`, `RSVD_PCIE_WAKE_N`, unconnected with no-connect flags) and USB 2.0 HOST3 (Y1, Y2, unconnected). The HAT GPIO balls freed by RFC 0014 are in the spare table.

### Spare and reserved GPIO

| Ball | Pad | Domain | Reset | Net | Why it is spare |
|---|---|---|---|---|---|
| B23 | GPIO1_A3_d | VCCIO1, 3.3 V, vcc3v3_sys | _d | `SPARE_1A3` | Spare 3.3 V GPIO, test pad |
| 1A13 | GPIO1_A4_d | VCCIO1, 3.3 V, vcc3v3_sys | _d | `SPARE_1A4` | Spare 3.3 V GPIO, test pad |
| B25 | GPIO1_A7_d | VCCIO1, 3.3 V, vcc3v3_sys | _d | `SPARE_1A7` | Spare 3.3 V GPIO, test pad |
| 1A15 | GPIO1_D0_d | VCCIO2, 1.8 V, vcc_1v8 | _d | `SPARE_1D0` | FSPI_CLK: driven by the BootROM FSPI probe (HDG p. 18 boot order), so no load; test pad only (C5) |
| 1A17 | GPIO1_D1_u | VCCIO2, 1.8 V, vcc_1v8 | _u | `SPARE_1D1` | FSPI_D0: driven by the BootROM FSPI probe, so no load; test pad only (C5) |
| 1B17 | GPIO1_D3_u | VCCIO2, 1.8 V, vcc_1v8 | _u | `SPARE_1D3` | FSPI_CS0n: driven by the BootROM, so no load; test pad only (C5) |
| B36 | GPIO2_C1_d | VCCIO4, 1.8 V, vcc_1v8 | _d | `RSVD_15P4_SPI_CLK` | Kept free: SPI2_CLK_M0, the only 1.8 V SPI that can reach the module 802.15.4 SPI (pins 4-8). Not connected in v1 (O6 closed 2026-10-24: unassigned spare reserved for a variant) |
| C37 | GPIO2_C2_d | VCCIO4, 1.8 V, vcc_1v8 | _d | `RSVD_15P4_SPI_MISO` | Kept free: SPI2_MISO_M0 (O6 closed 2026-10-24: unassigned spare reserved for a variant) |
| 1D19 | GPIO2_C3_d | VCCIO4, 1.8 V, vcc_1v8 | _d | `RSVD_15P4_SPI_MOSI` | Kept free: SPI2_MOSI_M0 (O6 closed 2026-10-24: unassigned spare reserved for a variant) |
| 1B20 | GPIO2_C4_d | VCCIO4, 1.8 V, vcc_1v8 | _d | `RSVD_15P4_SPI_CS` | Kept free: SPI2_CS0_M0 (O6 closed 2026-10-24: unassigned spare reserved for a variant) |
| 1V6 | GPIO4_C4_d | VCCIO7, 3.3 V, vcc3v3_sys | _d, plus 100 kΩ pull-down | `MCLK_DIV_RUN` | Clear of both MCLK dividers (ADR 0019; `blk.audio.clock`). Held low at reset, so the dividers stay cleared until the driver releases them after MCLK_1V8 is up; the SN74AUC1G74 inputs tolerate 3.6 V at any VCC (SCES537D p. 3). Driven high only while MCLK_1V8 is on (Ioff is specified at 2.7 V only). Assigned 2026-10-24, BOM v1.9 item 39 |
| 1V5 | GPIO4_D1_u | VCCIO7, 3.3 V, vcc3v3_sys | _u | `SPARE_4D1` | Spare 3.3 V GPIO, test pad; pull-up at reset, so not for an enable |
| A22 | GPIO1_A0_u | VCCIO1, 3.3 V, vcc3v3_sys | _u | `SPARE_1A0` | Spare 3.3 V GPIO, test pad (RFC 0014: was `HAT_EXT_SEL`) |
| B22 | GPIO1_A1_u | VCCIO1, 3.3 V, vcc3v3_sys | _u | `SPARE_1A1` | Spare 3.3 V GPIO, test pad (RFC 0014: was `HAT_EXT_PD`) |
| B24 | GPIO1_A5_d | VCCIO1, 3.3 V, vcc3v3_sys | _d | `SPARE_1A5` | Spare 3.3 V GPIO, test pad (RFC 0014: was `HAT_ID_EN`) |
| 1A14 | GPIO1_A6_d | VCCIO1, 3.3 V, vcc3v3_sys | _d | `SPARE_1A6` | Spare 3.3 V GPIO, test pad (RFC 0014: was `HAT_MCLK_EN`) |
| 1B13 | GPIO1_B0_d | VCCIO1, 3.3 V, vcc3v3_sys | _d | `RSVD_PCIE_CLKREQ_N` | Reserved for a PCIe + USB 2×2 radio module variant (PCIE20_CLKREQn_M2, 2026-10-25); not connected in v1, no-connect flag (RFC 0014: was `HAT_EXT_SB1`) |
| A26 | GPIO1_B1_d | VCCIO1, 3.3 V, vcc3v3_sys | _d | `RSVD_PCIE_WAKE_N` | Reserved for a PCIe + USB 2×2 radio module variant (PCIE20_WAKEn_M2, 2026-10-25); not connected in v1, no-connect flag (RFC 0014: was `HAT_EXT_SB2`) |
| B26 | GPIO1_B2_d | VCCIO1, 3.3 V, vcc3v3_sys | _d | `RSVD_PCIE_PERST_N` | Reserved for a PCIe + USB 2×2 radio module variant (PCIE20_PERSTn_M2, 2026-10-25); not connected in v1, no-connect flag (RFC 0014: was `SOC_EXT_SB0`) |
| 1B14 | GPIO1_B3_d | VCCIO1, 3.3 V, vcc3v3_sys | _d | `SPARE_1B3` | Spare 3.3 V GPIO, test pad (RFC 0014: was `HAT_RST_N`) |
| 1C15 | GPIO1_D4_u | VCCIO2, 1.8 V, vcc_1v8 | _u | `SPARE_1D4` | Spare 1.8 V GPIO on an FSPI ball the BootROM probes (C5), left unconnected (RFC 0014: was `HAT_AUD_OE_N`) |
| A35 | GPIO2_B1_d | VCCIO4, 1.8 V, vcc_1v8 | _d | `SPARE_2B1` | Spare 1.8 V GPIO, test pad (RFC 0014: was `HAT_ID_SDA_1V8`) |
| B34 | GPIO2_B2_u | VCCIO4, 1.8 V, vcc_1v8 | _u | `SPARE_2B2` | Spare 1.8 V GPIO, test pad (RFC 0014: was `HAT_ID_SCL_1V8`) |
| AP5 | GPIO3_B7_d | VCCIO5, 3.3 V, vcc3v3_sys | _d | `SPARE_3B7` | Spare 3.3 V GPIO, test pad (RFC 0014: was `HAT_GPIO0`) |
| AR4 | GPIO3_C0_d | VCCIO5, 3.3 V, vcc3v3_sys | _d | `SPARE_3C0` | Spare 3.3 V GPIO, test pad (RFC 0014: was `HAT_GPIO1`) |
| 1P3 | GPIO3_C4_d | VCCIO5, 3.3 V, vcc3v3_sys | _d | `SPARE_3C4` | Spare 3.3 V GPIO, test pad (RFC 0014: was `HAT_GPIO2`) |
| 1P4 | GPIO3_C5_d | VCCIO5, 3.3 V, vcc3v3_sys | _d | `SPARE_3C5` | Spare 3.3 V GPIO, test pad (RFC 0014: was `HAT_GPIO3`) |
| AM2 | GPIO3_D2_d | VCCIO6, 1.8 V, vccio6_1v8 | _d | `SPARE_3D2` | Spare 1.8 V GPIO on the audio bank, left unconnected (no stub beside the I2S1 lines) (RFC 0014: was `HAT_I2S_DIN0_1V8`) |
| AM1 | GPIO3_D3_d | VCCIO6, 1.8 V, vccio6_1v8 | _d | `SPARE_3D3` | Spare 1.8 V GPIO on the audio bank, left unconnected (no stub beside the I2S1 lines) (RFC 0014: was `HAT_I2S_DIN1_1V8`) |
| 1R2 | GPIO3_D4_d | VCCIO6, 1.8 V, vccio6_1v8 | _d | `SPARE_3D4` | Spare 1.8 V GPIO on the audio bank, left unconnected (no stub beside the I2S1 lines) (RFC 0014: was `HAT_I2S_DIN2_1V8`) |
| 1T1 | GPIO3_D5_d | VCCIO6, 1.8 V, vccio6_1v8 | _d | `SPARE_3D5` | Spare 1.8 V GPIO on the audio bank, left unconnected (no stub beside the I2S1 lines) (RFC 0014: was `HAT_I2S_DIN3_1V8`) |
| AD1 | GPIO4_B5_d | VCCIO6, 1.8 V, vccio6_1v8 | _d | `SPARE_4B5` | Spare 1.8 V GPIO on the audio bank, left unconnected (no stub beside the I2S1 lines) (RFC 0014: was `HAT_I2S_DOUT_1V8`) |
| AR12 | GPIO4_C7_u | VCCIO7, 3.3 V, vcc3v3_sys | _u | `SPARE_4C7` | Spare 3.3 V GPIO, test pad (RFC 0014: was `HAT_I2C_SCL`) |
| AP11 | GPIO4_D0_u | VCCIO7, 3.3 V, vcc3v3_sys | _u | `SPARE_4D0` | Spare 3.3 V GPIO, test pad (RFC 0014: was `HAT_I2C_SDA`) |

### Expander lines (TCA6416A, I2C2 0x21)

VCCI on vcca1v8_pmu, VCCP on vcc3v3_sys (BOM line 93); every port is an input after power-up (SCPS194F p. 1), so each output carries a board pull-down to its off state (PCB-P-18). Its interrupt is `EXP_INT_N` on GPIO0_D6. Lines here are slow (I2C latency) and hold their state through suspend.

| Port | Net | Direction | Default (board pull) | Block | Why on the expander |
|---|---|---|---|---|---|
| P00 | `FP_IO_EN` | out | low (off) | `blk.fp-connector` | Power tree §5: ON of the FP_3V3 TPS22950 and of the FP_1V8 and FP_VCI TPS22945; off in suspend by default, held on for a faceplate that must wake the T1 |
| P01 | `HAT_VBUS_DISCH` | out | low (off) | `blk.hat-5v` | Gate of the HAT `VBUS` discharge FET, driven after the source turns off (power tree §5) |
| P02 | `HAT5V_DRV_EN` (= `HAT_SRC_ON`) | out | low (off) | `blk.hat-5v` | Power tree §5; through 1 kΩ to `HAT5V_EN`, which the thermal backstop can hold low (board ADR 0037); the HAT `VBUS` source enable, driven as the TCPM `vbus-supply` of the HAT port; also forces TPS2121 OV2 |
| P03 | `USB_SRC_ON` | out | low (off) | `blk.usb-vbus-out` | Power tree §5; also forces TPS2121 OV1 |
| P04 | `HAPTIC_EN` | out | low (off) | `blk.haptics` | G20, BOM line 93 |
| P05 | `THERM_TRIP_N` | in | input | `blk.thermal-backstop` | Low while the hardware thermal backstop has tripped (board ADR 0037), from its own DMG1012T so the port never reaches `THERM_TRIP`; a change raises `EXP_INT_N` |
| P06 | `WL_PWR_EN` | out | low (radio off) | `blk.radio` | Radio 3.3 V load switch and, through it, AVDD18; holds through suspend when item tracking is on |
| P07 | `WL_PD_HOLD_N` | out | low (power-down) | `blk.radio` | Radio PDn through an SN74AXC1T45 (A = expander 3.3 V, B = `vcc1v8_wl`, DIR high), so PDn holds through suspend; with the radio rail off the B port is unpowered and Ioff protects it (SCES882E) |
| P10 | `HP_DET_SE` | in | jack switch pull-up | `blk.jack-se` | BRD-052; interrupt latency in milliseconds is enough |
| P11 | `HP_DET_BAL` | in | jack switch pull-up | `blk.jack-bal` | BRD-052 |
| P12 | `FP_DET_N` | in | pull-up (absent) | `blk.fp-connector` | Faceplate contact 36 |
| P13 | `FP_GPIO0` | in/out | pull-down | `blk.fp-connector` | Faceplate contact 37 (RFC 0001: slow lines) |
| P14 | `FP_PRIV_IND_RB` | in | input: reads PRIV_IND through 100 kΩ, which an output here cannot drive past the switch's VIL | `blk.fp-connector` | Faceplate contact 38 (PRIV_IND, interface v3.0 §2.1), read back from `blk.mic-ambient` |
| P15 | `EFUSE_HAT5V_FLT_N` | in | pull-up | `blk.hat-5v` | eFuse #A fault |
| P16 | `EFUSE_5V_FLT_N` | in | pull-up | `blk.usb-vbus-out` | eFuse #D fault (shared 5.1 V limiter, BOM line 44, [RFC 0015](https://github.com/opendap-project/rfcs/blob/main/text/0015-hat-connector-pogo-field-and-usb-c-port-hat.md)) |
| P17 | `EFUSE_VBUS_FLT_N` | in | pull-up | `blk.usb-vbus-out` | eFuse #C fault |

The fuel gauge has no alert line (v0 §2.3 planned one): the BQ28Z610-R1 has no alert pin (SLUSE07B p. 3, Figure 6-1), so the gauge is read over I2C1 and charger events arrive on `CHG_INT_N` (C25).

## 4. Boot strapping, MaskROM and recovery

| Item | Ball | Level at reset | How it is set | Source |
|---|---|---|---|---|
| `FLASH_VOL_SEL` | AF38 (GPIO0_A7_u) | High: VCCIO2 is 1.8 V | Internal pull-up plus an external pull-up to vcc3v3_pmu; nothing else on the net. A low here with a 1.8 V VCCIO2 makes the flash interface misbehave (HDG p. 19, p. 31) | HDG p. 19, p. 20 Table 2-3 |
| `SDMMC0_DET` | AF37 (GPIO0_A4_u) | Low with a card (SDMMC function), high without (JTAG and UART on the SDMMC0 balls) | Socket switch to ground, 100 Ω series (HDG p. 52) | HDG p. 19, p. 20 Table 2-3 |
| Boot order | — | FSPI NOR, FSPI NAND, NAND, eMMC, SD; MaskROM over USB OTG0 when nothing boots | The T1 has no FSPI or NAND part, so the BootROM probes the FSPI balls first at every boot (§5 C5) | HDG p. 18 |
| MaskROM (BRD-016, BRD-035) | eMMC_D0 A32 (GPIO1_B4) | — | Power + Vol− held at power-on: `blk.maskrom` pulls `EMMC_D0` low through 1 kΩ inside the boot window, so the eMMC does not answer and, with no bootable card, the BootROM falls to MaskROM on `USBC_DP`/`USBC_DM` (BOM lines 35, 78, 97, 98; t1 controls spec §1.2). `EMMC_D0` (A32) and `EMMC_CLK` (A29) are outer-ring balls with test points (HDG p. 27) | HDG pp. 18, 27 |
| Vol− for the MaskROM gate | 1C17 (SARADC_VIN1) | — | Kept on SARADC_VIN1 as in BOM line 77. A GPIO would not do: every free PMU ball is `_d`, and the internal pull-down against the 100 kΩ pull-up would read "pressed" at every power-on and trigger MaskROM with the power button alone | BOM lines 77, 98; DS p. 53 |
| Recovery key (BRD-017) | 1D17 (SARADC_VIN0) | High (10 kΩ to vcca_1v8) | Vol+ held low at boot enters the loader's Rockusb mode (HDG p. 59); 1 nF at the pin (HDG p. 60, Table 2-14) | HDG pp. 59–60 |
| SD recovery (BRD-043) | SDMMC0 balls | — | A card in the slot pulls `SD_DET_N` low, so SDMMC is selected and the BootROM boots it when the eMMC is empty or masked | HDG pp. 18–20 |
| Reset | AG38 (nPOR_u) | — | RK809 RESETB; 100 nF at the pin, pull-up to the PMUIO1 rail; `TSADC_SHUT_M0` (GPIO0_A1, 1R20) joins the same net (HDG p. 18, Fig. 2-2). Minimum pulse 4 µs (HDG p. 17) | HDG pp. 17–18 |
| Debug console (BRD-047) | 1V19, 1U18 (UART2 M0) | Idle high | 1.8 V pads, 1.5 Mbaud default (HDG pp. 61–62). With no card, `UART2_TX_M1`/`RX_M1` and ARM JTAG also appear on the microSD contacts at VCCIO3 level (HDG p. 20) | HDG pp. 20, 61 |

## 5. Conflicts in v0 and their resolution

"v0" is pin multiplexing v0; "v1" is §3.

| # | Conflict | Evidence | Resolution in v1 |
|---|---|---|---|
| C2 | Radio host-wake lines on GPIO2_C0/C1 (VCCIO4) cannot wake from standby | HDG pp. 17, 35, 53 ("WIFI/BT control signal should be connected to the GPIO of the PMUIO power domain") | `WL_WAKE_OUT` → GPIO0_B7, `BT_WAKE_OUT` → GPIO0_C6 |
| C3 | Expander interrupt on an FSPI ball or wired-OR with the RP2354A IRQ; BRD-014 context forbids must functions relayed by the coprocessor | Requirements context (BRD-014) | `EXP_INT_N` on its own PMUIO0 ball (GPIO0_D6); `RP_IRQ` stays the RP2354A's own line |
| C4 | Faceplate `HID_INT` and `ALS_INT` at 1.8 V (PMUIO2) while the faceplate interface says 3.3 V for the low-speed groups | t1 faceplate interface | `FP_HID_INT_N` → GPIO0_A0 (PMUIO1, 3.3 V, wake); `FP_ALS_INT_N` → GPIO3_B2 (VCCIO5, 3.3 V, not a standby wake source; spec edit in §8.3) |
| C5 | FSPI balls (GPIO1_D0–D4) carried the 4.4 mm amplifier enable, the speaker SD_MODE and the RP2354A SWD; the BootROM probes FSPI first at every boot | HDG p. 18 boot order | Only the TPM PIRQ (an input) remains on an FSPI ball; GPIO1_D4 (1C15) is an unconnected spare; FSPI_CLK, FSPI_D0 and FSPI_CS0n are test pads only |
| C6 | RP2354A BOOTSEL wired to a 1.8 V ball; BOOTSEL is the QSPI chip select, powered by QSPI_IOVDD = RP_3V3 (the internal flash needs 2.7–3.6 V) | RP2350 pp. 18, 340, 1329; BOM line 12 | `RP_BOOTSEL_DRV` (GPIO3_C6) drives the gate of an N-FET that pulls QSPI_SS low; no 3.3 V reaches the SoC (BOM line 35) |
| C7 | Bluetooth PCM reserved through DNP links on I2S2 M0 balls that v0 also gave to RP2354A RUN/BOOTSEL and BT_WAKE | v0 §2.2 | Dropped: Bluetooth audio runs over HCI (ADR 0006). I2S2 M1 balls went to audio enables |
| C9 | Master-clock ST lines on 1.8 V balls cannot reach VIH ≥ 2.17 V | BOM §4.3 | `MCLK441_EN`, `MCLK48_EN` on GPIO4_C2/C3 (VCCIO7, 3.3 V); ST rating at 3.3 V into a 3.1 V oscillator **UNVERIFIED** (O11) |
| C10 | Four SARADC inputs for Vol+, Vol− and the eFuse IMON outputs | HDG p. 59 (four inputs); BOM lines 44, 77 | VIN2 = eFuse #A (HAT 5 V), VIN3 = eFuse #C (USB-C VBUS out). The INA236 HAT channel at the 5.1 V buck input sees #A + #C together |
| C11 | TPM and haptic lines unassigned | Feature blocks G5, G20 | Native 1.8 V balls in the device's domain (§7); `HAPTIC_EN` on an expander line |
| C12 | Speaker SD_MODE on GPIO1_D1, a `_u` ball: the amplifier (always supplied from VSYS_LV) would be enabled at reset | DS Table 2-1; MAX98357A SD_MODE high = on | `SPK_SD_MODE` on GPIO3_A6 (`_d`, VCCIO5 3.3 V) with the select resistor of MAX98357A Figure 5 |
| C14 | GPIO4_D1 domain and VCCIO7 extent **UNVERIFIED** | v0 risk 12 | VCCIO7 = GPIO4_C2–D1 (DS §2.7 p. 35; HDG Tables 2-17, 2-18) |
| C15 | Domain map taken from the RK3568 datasheet | v0 risk 1 | Every domain re-read on DS 1.1 and HDG (§1). PMUIO0 holds four free 1.8 V GPIO (GPIO0_D3–D6), used for always-on lines |
| C16 | FUSB302B on a 1.8 V I2C1 **UNVERIFIED** | v0 §5.1 | VIH 1.32 V (FUSB302B/D Rev. 5 p. 16): fits |
| C17 | `CLK32K_IN` level not stated | v0 §2.3 | RK809 CLK32K is open drain (RK809 p. 15): pull-up to vcca1v8_pmu, level 0.65 × VDD to VDD + 0.3 (HDG p. 17, Table 2-2) |
| C18 | `CLK32K_OUT1` reserved as the radio sleep clock | v0 §2.2 | Not needed: the Type 2EL has no 32.768 kHz input (E2B-54-1953 Table 3). GPIO2_C6 is a spare |
| C19 | Radio PDn must not drive an unpowered module and must hold through suspend while item tracking keeps the radio on | Module VIO on vcc_1v8 (feature blocks record 39); GPIO1–GPIO4 lose their state in standby (HDG p. 35) | PDn from expander P07 (`WL_PD_HOLD_N`) through an SN74AXC1T45 to `vcc1v8_wl` (Ioff with the radio rail off); GPIO2_B7 (`SPARE_2B7`, on the module VIO rail) keeps a 0 Ω option to the translator output as a fallback |
| C20 | RP2354A RUN with an open-drain driver on a `_d` ball: the internal pull-down and a weak pull-up leave RUN between thresholds at reset | DS p. 53; RP2350 p. 17 (RUN in the IOVDD domain) | `RP_RUN` (GPIO4_C1) with 4.7 kΩ to RP_IOVDD_1V8 (≥ 1.39 V at reset); SoC pulls low to reset |
| C21 | Open-drain interrupts on `_d` balls with "a pull-up": undefined strength | DS p. 53 (16–43 kΩ) | External pull-ups ≤ 4.7 kΩ on every open-drain line that lands on a `_d` ball (BOM line 141) |
| C22 | `HPA_SE_EN` on the expander, `HPA_BAL_EN` on an FSPI ball | v0 §2.1 | Both on VCCIO6 `_d` balls (GPIO4_B6, GPIO4_B7), same timing for both outputs |
| C23 | Backlight enable line (v0 GPIO3_A6) on the faceplate connector; the faceplate interface has none (the TPS61160 on the board takes `BL_PWM` on CTRL) | RFC 0001 | Removed from the faceplate; GPIO3_A6 reused for `SPK_SD_MODE` |
| C24 | Status LED PWM (GPIO3_B2) | The status LED driver is the LP5521 on I2C2 (`blk.status-led`) | Ball reused for `FP_ALS_INT_N` |
| C25 | Fuel-gauge alert line to the expander | SLUSE07B p. 3: no alert pin on the BQ28Z610-R1 | Removed (BOM line 42) |
| C26 | Wake-capable lines needed exceed the free GPIO0 balls when the RP2354A relays nothing | v0 §3.11–3.12 | Faceplate HID interrupt to the free 3.3 V PMUIO1 ball, ALS off the wake set, and the four PMUIO0 balls (C15) |

## 6. The 0.4 mm ring

Of the 154 signal balls the T1 uses outside the LPDDR4X interface, 66 are core balls (0.65 mm), 39 sit on the outer ring and escape on L1, 12 are inner-ring balls behind a gap (L1 between two outer balls, 0.55 mm copper gap at 0.8 mm spacing), and 37 are inner-ring balls behind an outer ball, which need a laser microvia in the ring-to-core channel (layout rules §3: dog-bone microvias fit, through vias do not). A ball counts when the schematic connects it (spares left without a pad and reserved balls do not). The class per ball comes from the footprint's pad positions: [`ring.py`](../../studies/layout/bga-escape/ring.py) lists it, and `ring.py --check` fails when this paragraph disagrees.

Audio balls in the ring (DS Table 2-1):

| Ball | Net | Class | Consequence |
|---|---|---|---|
| AP1 | `I2S_LRCK` | outer | L1 escape, straight to the DAC side |
| AN2 | `I2S_SDO0` | inner, gap | L1 escape |
| AG2 | `DSD_R` | inner, gap | L1 escape |
| AH2 | `I2S_BCLK_RX` | inner, gap | L1 escape (DNP fallback link) |
| AD1 | `SPARE_4B5` | outer | left unconnected: no escape |
| AM1 | `SPARE_3D3` | outer | left unconnected: no escape |
| AM2 | `SPARE_3D2` | inner, behind AM1 | left unconnected: no escape |
| AL1 | `PDM_DATA0` | outer | L1 |
| AL2 | `PDM_CLK0` | inner, behind AL1 | microvia; a clock next to its data ball, guard per PCB-I-08 |
| AK2 | `PDM_CLK1` | inner, gap | L1 |
| AJ2 | `DAC_INT_N` | inner, behind AJ1 | microvia (static line) |
| AR9 | `SPK_LRCK` | outer | L1 |
| AP9 | `SPK_SDIN` | inner, behind AR9 | microvia |
| AP10 | `SPK_BCLK` | inner, behind AR10 | microvia |
| AR10 | `FP_DBI_DC` | outer | (I2S3_MCLK ball, used as a GPIO) |

`I2S_BCLK` (1U1), `I2S_LRCK_RX` (1N1), `DSD_L` (1L2) and the I2S1 SDI2/SDI3 balls (1R2, 1T1) are core balls. So the DAC path (BCLK, LRCK, SDO0, both DSD lines) needs no ring microvia; only the speaker, the faceplate PDM clock and the DAC interrupt do. The audio enables in the ring (AB2, AC2, AE2, AF1, AF2) are static lines.

Every DSI0, CSI and HDMI pair in the ring has one ball on row AP (inner) and its partner on row AR (outer) in the same column (for example `FP_DSI_D0_P` AP30, `FP_DSI_D0_N` AR30), so the inner ball of each pair is behind its own partner and takes a microvia. `FP_DSI_CLK_P`/`_N` are core balls (1V16, 1V15): their length to the ring lanes counts against the 0.91 mm data-to-clock limit (layout rules PCB-I-04).

## 7. Pins for the feature-block gaps

Gap numbers are those of [feature blocks](feature-blocks.md) §7, where closed gaps are folded into the block records.

| Gap | What the pinout gives | Consistent with |
|---|---|---|
| G1 IMU | `IMU_INT1` on GPIO0_C5 (PMUIO2, vcca1v8_pmu): same always-on rail as the IMU | BOM line 59 |
| G2 DAC back-powering | No SoC enable needed: the SN74LVC2G66 is controlled by DAC_DIG_1V8. `DAC_INT_N` (GPIO4_A3) pull-up on DAC_DIG_1V8; I2S1 balls are `_d` and parked low by the pin controller before DAC_DIG_1V8 drops | BOM lines 133, 134 |
| G3 MCLK into an unpowered DAC | `AUDIO_LN_EN` (GPIO4_B4, 1.8 V) into the SN74LVC1G57 AND on vcca1v8_pmu (VIH 0.65 × VCC); `MCLK441_EN`/`MCLK48_EN` on GPIO4_C2/C3 at 3.3 V | BOM line 135 |
| G4 RP2354A taps | Taps on RP2354A FT GPIO0–25; UART0 (GPIO0_C0/C1) and `RP_IRQ` (GPIO0_C7, board pull-down) also to FT GPIO; SWD (GPIO4_A4/A5) and RUN (GPIO4_C1) parked low or released while RP_IOVDD_1V8 is off; BOOTSEL through the N-FET (C6) | BOM v1.8 line 134 |
| G5 TPM | `TPM_RST_N` on GPIO0_D3 (PMUIO0, vcca1v8_pmu, 2.2 kΩ pull-up: inactive and held through suspend); `TPM_PIRQ_N` on GPIO1_D2 (VCCIO2) with its pull-up on vcc_1v8, so in suspend the line rests at 0 V with no current into either side | BOM line 122 |
| G6 NFC tag | `NFC_FD_N` on GPIO0_D4 (PMUIO0, 1.8 V, wake); pull-up to vcca1v8_pmu, the tag's supply. Not GPIO0_A0 (PMUIO1): a 3.3 V pull-up on a 1.8 V-supplied tag pin would exceed its supply | BOM line 125 |
| G8 Faceplate pull-ups | I2C3 pull-ups on FP_3V3 (2.2 kΩ); `FP_HID_INT_N` and `FP_ALS_INT_N` are 3.3 V lines with 4.7 kΩ pull-ups on FP_3V3; both masked while FP_3V3 is off | BOM §4.2 |
| G9 GT911 strap | `FP_TP_INT` on GPIO3_B3 (`_d`) plus a board pull-down footprint; the address the low level selects is read from GT911 v09 pp. 9–10 timing figures, **UNVERIFIED** in text (O7) | — |
| G10 PDM clocks | Both PDM clock balls `_d`, pinctrl sleep state drives low while MIC_1V8 is off | — |
| G15, G16 | `EXP_INT_N` on PMUIO0; I2C2 on PMUIO2 with pull-ups on vcca1v8_pmu, the same rail as the bank | BOM line 93, §4.2 |
| G20 Haptics | `HAPTIC_EN` on expander P04 | BOM line 93 |
| G21 I2S parking | Same as G2: `_d` balls and a pinctrl sleep state | BOM line 134 |
| G22 Cover detect | `COVER_DET_N` on GPIO0_A6 (AJ38, PMUIO1, 3.3 V, wake-capable); low with the cover closed. Basis: a spare GPIO that wakes from suspend (feature blocks record 50), BOM line 143; the ball's reset pull-down reads the cover-closed level, the absent state the block record gives | BOM line 143 |

G11–G13 and G17–G19 need no SoC ball.

## 8. Faceplate contact positions on the FH35C-51S (faceplate pinout v2)

The contact, line and group of each position are the T1's faceplate interface data ([`interfaces/faceplate/contacts.toml`](../../../interfaces/faceplate/contacts.toml), rendered in its §1.1); the board net and source of each are the board's map of it ([`hardware/pinout/faceplate-host.toml`](../../hardware/pinout/faceplate-host.toml)), which `blk.fp-connector` reads. The §8.2 table is rendered from both (`python3 interfaces/interfaces.py render`, from the t1 root).

### 8.1 Rules

Faceplate pinout v2 (t1 product [ADR 0009](../../../product/docs/adr/0009-faceplate-pinout-v2-dsi-pairs-on-one-row.md)); the FH35C's contacts alternate between its two rows, odd contacts on the 26-land row and even contacts on the 25-land row as the libs footprint numbers them (**UNVERIFIED** until Hirose's drawing for approval; `interfaces/interfaces.py` checks the footprint and stops if it changes).

- RFC 0001's group order, in the order of the t1 table: display, I2C, SPI/DBI, touch, panel, interrupts, status LED, microphone, detect and spare GPIO, power, reserved.
- Each DSI pair sits on two neighbouring contacts of one row, with ground on its row on either side, and a ground of the other row between its members (Hirose FH35C catalog p. 1, feature 3; faceplate interface §8). Lane 0 (12/14) and the clock (15/17) sit together, so a single-lane faceplate (the touch faceplate's panel is one lane, BOM line 81) uses contacts 10–19 only. I2C_SCL (2) and I2C_SDA (18) fill the two places of the DSI block that no pair needs.
- Seven grounds frame the DSI block (1, 4, 7, 10, 13, 16, 19); the eighth (39) separates the low-speed group from the supplies.
- The PDM clock (about 3 MHz, contact 34) sits on the 25-land row between LED_G (32) and FP_DET# (36), a static line; LED_B (33) is on the other row.
- The backlight anode (13–16.5 V, power tree §3) is at contact 46, with its own return (45) on one side and a reserved contact (47) on the other. Contact 47 never becomes a logic line in a later revision; it may become a ground.
- Contact numbering follows the Hirose drawing; the land pattern decides how the 0.3 mm contacts escape on the board.

### 8.2 Positions

<!-- generated:faceplate-host:start -->

| Contact | Line | Group | Board net | Board source |
|---|---|---|---|---|
| 1 | GND | Ground | GND | — |
| 2 | I2C_SCL | I2C | `FP_I2C_SCL` | 1T4 (GPIO3_B5, I2C3_SCL_M1) |
| 3 | DSI_D3+ | Display | `FP_DSI_D3_P` | AR26 |
| 4 | GND | Ground | GND | — |
| 5 | DSI_D3− | Display | `FP_DSI_D3_N` | AP26 |
| 6 | DSI_D2+ | Display | `FP_DSI_D2_P` | AP27 |
| 7 | GND | Ground | GND | — |
| 8 | DSI_D2− | Display | `FP_DSI_D2_N` | AR27 |
| 9 | DSI_D1+ | Display | `FP_DSI_D1_P` | AR29 |
| 10 | GND | Ground | GND | — |
| 11 | DSI_D1− | Display | `FP_DSI_D1_N` | AP29 |
| 12 | DSI_D0+ | Display | `FP_DSI_D0_P` | AP30 |
| 13 | GND | Ground | GND | — |
| 14 | DSI_D0− | Display | `FP_DSI_D0_N` | AR30 |
| 15 | DSI_CLK+ | Display | `FP_DSI_CLK_P` | 1V16 |
| 16 | GND | Ground | GND | — |
| 17 | DSI_CLK− | Display | `FP_DSI_CLK_N` | 1V15 |
| 18 | I2C_SDA | I2C | `FP_I2C_SDA` | 1V2 (GPIO3_B6, I2C3_SDA_M1) |
| 19 | GND | Ground | GND | — |
| 20 | SPI_SCLK | SPI/DBI | `FP_SPI_SCLK` | AR2 (GPIO3_C3, SPI1_CLK_M1) |
| 21 | SPI_MOSI | SPI/DBI | `FP_SPI_MOSI` | AP4 (GPIO3_C1) |
| 22 | SPI_MISO | SPI/DBI | `FP_SPI_MISO` | AP3 (GPIO3_C2) |
| 23 | SPI_CS# | SPI/DBI | `FP_SPI_CS_N` | 1U5 (GPIO3_A1, SPI1_CS0_M1) |
| 24 | DBI_D/C | SPI/DBI | `FP_DBI_DC` | AR10 (GPIO3_A2) |
| 25 | TP_INT | Touch | `FP_TP_INT` | AP6 (GPIO3_B3) |
| 26 | TP_RST# | Touch | `FP_TP_RST_N` | 1U3 (GPIO3_B4) |
| 27 | LCD_RST# | Panel | `FP_LCD_RST_N` | 1V3 (GPIO3_A7) |
| 28 | LCD_TE | Panel | `FP_LCD_TE` | AR7 (GPIO3_B0) |
| 29 | HID_INT# | Interrupts | `FP_HID_INT_N` | 1P18 (GPIO0_A0, PMUIO1, wake) |
| 30 | ALS_INT# | Interrupts | `FP_ALS_INT_N` | AR6 (GPIO3_B2) |
| 31 | LED_R | Status LED | `LED_R` | LP5521 R output |
| 32 | LED_G | Status LED | `LED_G` | LP5521 G output |
| 33 | LED_B | Status LED | `LED_B` | LP5521 B output |
| 34 | PDM_CLK | Microphone | `PDM_CLK0_FP` | AL2 (GPIO3_D6, PDM_CLK0_M1, 1.8 V) through 22 Ω |
| 35 | PDM_DATA | Microphone | `PDM_DATA0` | AL1 (GPIO3_D7, PDM_SDI0_M1, 1.8 V) |
| 36 | FP_DET# | Detect | `FP_DET_N` | Expander P12 |
| 37 | GPIO0 | Spare GPIO | `FP_GPIO0` | Expander P13 |
| 38 | PRIV_IND | Detect | `FP_PRIV_IND` | 4.7 kΩ pull-down; the ambient microphone switch's ON; expander P14 through 100 kΩ (read only) |
| 39 | GND | Ground | GND | — |
| 40 | MIC_1V8 | Power | `MIC_1V8_FP` | TPS22945 (`MIC_EN`) through link #34 |
| 41 | FP_1V8 | Power | `FP_1V8` | TPS22945 (`FP_IO_EN`) |
| 42 | FP_3V3 | Power | `FP_3V3` | as 42 |
| 43 | FP_3V3 | Power | `FP_3V3` | as 42 |
| 44 | FP_VCI | Power | `FP_VCI` | RK809 LDO4 through a TPS22945 (`FP_IO_EN`) |
| 45 | BL_LEDK | Power | `BL_LEDK` | TPS61160 FB side |
| 46 | BL_LEDA | Power | `BL_LEDA` | TPS61160 output, ≤ 27 V open string |
| 47 | Reserved | Reserved | NC | Never a logic line (next to BL_LEDA) |
| 48–51 | Reserved | Reserved | NC | — |

<!-- generated:faceplate-host:end -->

Counts: 10 DSI + 21 low-speed signals + 7 power + 8 ground + 5 reserved = 51 (RFC 0001: 46 used, 5 reserved). Current per contact stays as BOM line 71 computed (FP_3V3 on two contacts, FP_VCI 0.1 A on one); the contact voltage rating for BL_LEDA is RFC 0001's open question (O8).

## 9. Changes the BOM and the power tree need

For the owner of `bom.md` and `power-tree.md`; nothing here edits them.

### 9.2 Change list

The items still open; the other items of this list are in the BOM and the power tree.

| # | Document | Open item | Reason |
|---|---|---|---|
| B1 | Power tree §3, BOM line 141 | `vccio6_1v8` is vcc_1v8 through a 0603 0 Ω link with a ferrite-bead option and 100 nF per VCCIO6 ball (1L4, 1L5); a bead replaces the link only if bring-up measures more than ±5 % ripple on the bank (HDG p. 32). Bead part and value **UNVERIFIED** | The audio IO bank (I2S1, PDM) shares nothing with the radio and eMMC banks' switching currents |
| B8 | BOM line 141 | `USB_OTG0_VBUSDET` divider values, per the reference schematic (HDG p. 59, Table 2-13), and the pin's rating against VBUS up to 12.6 V: **UNVERIFIED** (BOM §7 item 41) | HDG |
| B16 | Power tree §3 | `USB_AVDD1_3V3`/`USB_AVDD2_3V3` on vcc3v3_sys: **UNVERIFIED** against the Rockchip reference schematic | CSV supply rows |

No new level shifter is needed: the master-clock and headphone-rail enables sit on native 3.3 V balls, the TPM controls on native 1.8 V balls, and the faceplate stays at 3.3 V on its own bank.

## 10. Open items

| # | Item | What closes it |
|---|---|---|
| O2 | Unused-ball and unused-PHY handling (eDP, HDMI, DSI1, CSI CLK1, the CSI-2 receiver and PCIe 2.0, USB host 3, OTG0 ID, the DDR ball without an LPDDR4 function, spare GPIO) | Rockchip *RK3566_PinOut* (HDG p. 4), not retrieved; until then, supplies of unused PHYs are connected as the reference boards do. CSI-2 receiver supplies (1N9, 1P9): straight to vdda_0v9 and vcca_1v8 with no bead and no capacitor of their own; HDG 1.1 p. 84 gives the bead and close decoupling for the receiver's performance, and nothing in the HDG lets the supply go unpowered (its p. 32 rule for unpowered domains covers GPIO domains only) |
| O3 | Rockchip IO Power Domain Checklist (HDG pp. 4, 31) | Retrieve and fill in from §1 |
| O4 | I2S1 RX on the TX clocks | HDG p. 69 states that SDI lines referring to one clock group use SCLKTX/LRCKTX by default, which supports it; the DNP links to GPIO4_A6/A7 stay until the first prototype |
| O5 | Native DSD on SDO1/SDO2 | As pin multiplexing v0 §3.4 |
| O7 | GT911 address selected by INT low at reset | GT911 v09 timing figures (pp. 9–10) read as images |
| O8 | FH35C contact voltage rating against BL_LEDA (16.5 V) | RFC 0001 open question |
| O11 | NSC5083D ST pin rating at 3.3 V drive with MCLK_3V1 at 3.1 V or off | NDK datasheet |
| O12 | Type 2EL WL_WAKE_IN, IND_RST_WL/BT, SD_INT and wake polarity | Module datasheet (missing) |
| O13 | Which FSPI balls the BootROM drives (x1 or quad probe) | Scope capture on M-CORE; affects only `TPM_PIRQ_N` (1C15 is an unconnected spare) |
