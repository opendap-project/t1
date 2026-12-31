# Power tree

- **Status:** Draft. Desk design: nothing here has been built or measured. Simulated: the amplifier rails ([output-stage simulation](../../studies/spice/output-stage/README.md)), the VSYS bucks and the MaskROM entry ([VSYS buck and MaskROM simulations](../../studies/README.md)); netlists in `sim/`. Every part is *Proposed* unless [BOM v1](bom.md) says *Decided*.
- **Version:** 0.12
- **Companion:** [BOM v1](bom.md) (parts, datasheet links and hashes).
- **Inputs:** [board requirements](../requirements/README.md) (BRD-001 to BRD-050); board ADRs [0012](../adr/0012-headphone-output-stage.md), [0014](../adr/0014-two-cell-battery.md), [0015](../adr/0015-amplifier-rails-from-vsys.md), [0017](../adr/0017-fuel-gauge-wiring-sense-resistor-and-configuration.md), [0019](../adr/0019-master-clock-divided-from-twice-the-frequency.md), [0020](../adr/0020-battery-connected-through-contacts.md), [0024](../adr/0024-lpddr4x-micron-mt53e1g32d2fw-with-cxmt-second-source-restated.md), [0026](../adr/0026-vdd-cpu-buck-ti-tps62870z4.md); the output-stage and VSYS buck simulations; touch-faceplate ADR 0001 (Focus E35GH); hats `standard/` [interface v2](https://github.com/opendap-project/hats/blob/main/standard/docs/specs/interface-v2.md); T1 and HAT Case Standard requirements; blackbird `os/` ADRs 0006–0008. [Pinout v1](pinout.md) gives the balls (§3.1). GPIO names below are net names.
- **Method:** datasheets were downloaded and read (revision and sha256 in the BOM's Datasheets table); the RK809 rail mapping follows the Radxa ROCK 3C v1.4 schematic (PMIC marked RK809-5) and the mainline device trees of RK3566 + RK809 boards (Orange Pi 3B, ROCK 3C, ODROID-M1S), with Anbernic RG353 (RK817) and the Radxa ZERO 3W schematic v1.12 for the rest. Calculations are shown inline.
- **Conventions:** **UNVERIFIED** = no primary source found. "Est." = engineering estimate, to be replaced by measurement (T1-026).

## 2. Power tree (text diagram)

Currents are design maxima (max) and estimated screen-off playback values (play). Arrows point from source to load.

```text
USB-C VBUS 5-12 V (PD sink, FUSB302B) --[TVS2200]--+
                                                   +--> TPS2121 IN1 (priority) --+
HAT VBUS (source or dual-role HAT) --[TVS0500]-----+--> TPS2121 IN2 (OV2 gate) --+--> VBUS_CHG (ILM 1.94-2.95 A, RILM 45.3 kohm 0.1 %)
                                                                                  |
VBUS_CHG --> BQ25798 (2S buck-boost charger 1.5 MHz, NVDC; OTG NOT used; VAC1/VAC2 = VBUS, no input FETs)
   |   TPS2121 OV1 forced by USB_SRC_ON, OV2 forced by HAT_SRC_ON (hardware OR)    |
   |                                                                              |
   +--> BAT --[ship FET CSD17575Q3, SDRV]--[fuse 5 A]--> 6 battery contacts 70-9258 (P+ x2, P- x2, mid-cell tap, NTC; ADR 0020) <--> made-to-order 2S1P pack (PCM + balancing; ADR 0014)
   |            P- --[sense 3 mohm, low side (ADR 0017)]--> GND; BQ28Z610-R1 gauge (VC2, PBI = pack side after the fuse; PACK = BAT node after the ship FET; VC1 = mid-cell tap, TS1 = board NTC); pack NTC on BQ25798 TS
   +--> VSYS 6.0-8.8 V (= VBAT on battery; VSYSMIN on adapter)   full output budget 1.82 A at 6.6 V on battery (BATFET 6 A); on adapter ISW <= 2.25 A; play ~0.12-0.17 A (est.)
          |
          +--> TPS62136 VSYS_LV 3.8 V 4 A, ALWAYS ON (EN = VSYS)   ~1.6 A continuous, 2 A peak (est.)
          |     |
          |     +--> TPS62827 vcc3v3_sys 3.3 V 4 A, ALWAYS ON (EN = VSYS_LV; EXT_EN unused)   play ~0.15 A, peak ~2.45 A (est.)
          |     |         +--> RK809 VCC5-VCC9 (LDO1-9, BUCK5, SWOUT1, SWOUT2)
          |     |         +--> eMMC VCC, TPS22916C RP_3V3 (RP2354A), TCA6416A VCCP, DRV2605L VDD, INA236 x5, USB PHY 3.3 V (UNVERIFIED)
          |     |         +--> TPS22916C vcc3v3_wl (Type 2EL AVDD33), ON = expander P06 WL_PWR_EN   0.24 A typ TX, 1.05 A peak
          |     |         +--> TPS22950 FP_3V3, 0.22-0.38 A limit (CTP VDD, ALS, HID identity controller, faceplate logic, privacy LED) ~80 mA
          |     +--> RK809-5 PMIC (VCC1-VCC4 = BUCK1-4 from VSYS_LV; VCC5-VCC9 from vcc3v3_sys)
          |     |      BUCK1 vdd_logic   0.90 V  2.5 A max   play ~0.30 A (est.)          [VCC1, VSYS_LV]
          |     |      BUCK2 vdd_gpu     0.90 V  2.5 A max   off with GPU idle (DT)       [VCC2, VSYS_LV]
          |     |      BUCK3 vcc_ddr     1.113 V 1.5 A max   play ~0.10 A (est.)          [VCC3, VSYS_LV] (47k/120k)
          |     |         +--> TPS7A1006 vcc0v6_ddr 0.60 V 0.3 A max (LPDDR4X VDDQ), play ~0.03 A; BIAS = vcc1v8_ddr
          |     |      BUCK4 vdd_npu     0.90 V  1.5 A max   OFF unless NPU used          [VCC4, VSYS_LV]
          |     |      BUCK5 vcc_1v8     1.80 V  2.5 A max   play ~0.10 A (est.)          [VCC9, vcc3v3_sys]
          |     |         +--> TPS22916C DAC_DIG_1V8  (2x VD+VL+VCP)       13 mA
          |     |         +--> TPS22945 FP_1V8, 100-200 mA limit (panel IOVCC, faceplate translator low side) ~5 mA
          |     |         +--> TPS22945 MIC_1V8, 100-200 mA limit (2x IM73D122 + privacy LED gate; ambient via TPS22916C, ON = FP_3V3) ~2 mA
          |     |         +--> TPS22916C RP_IOVDD_1V8 (RP2354A IOVDD, 12 MHz XO)
          |     |         +--> eMMC VCCQ, Type 2EL VIO + SD_VIO, SoC VCCIO2 and VCCIO4
          |     |         +--> 0 ohm link (ferrite-bead option) --> vccio6_1v8: SoC VCCIO6 (audio IO bank, pinout v1 B1)
          |     |         +--> SN74LVC2G66 controls = DAC_DIG_1V8: I2C2 to the CS43198 pair only while powered (G2)
          |     |      LDO1 vdda0v9_image 0.9 V 400 mA (CSI D-PHY: no consumer, off)  [VCC5]
          |     |      LDO2 vdda_0v9      0.9 V 400 mA (USB/PCIe/DSI PHY)            [VCC5]
          |     |      LDO3 vdda0v9_pmu   0.9 V 100 mA (always on)                   [VCC5]
          |     |      LDO4 FP_VCI        2.8 V 100 mA design (panel VCI; adjustable per faceplate in DT) [VCC6] --> TPS22945, 100-200 mA limit, ON = FP_IO_EN --> contact 44
          |     |      LDO5 vccio_sd      1.8/3.3 V 400 mA (microSD signalling)      [VCC6]
          |     |      LDO6 vcc3v3_pmu    3.3 V 400 mA (always on: PMUIO1, FUSB302B; ~3.3 V less dropout from a 3.3 V feed, as on the reference) [VCC6]
          |     |      LDO7 vcca_1v8      1.8 V 400 mA (PLL, PHY analog)             [VCC7]
          |     |      LDO8 vcca1v8_pmu   1.8 V 400 mA (always on)                   [VCC7]   ~157 mA (est., §4.13)
          |     |         +--> vcc1v8_ddr: LPDDR4X VDD1 + TPS7A1006 BIAS (link; DNP TPS7A2018 option)
          |     |         +--> IMU, TPM, NFC tag, EEPROM, TCA6416A VCCI, I2C2 pull-ups, SN74LVC1G57 (MCLK gate), SN74LVC2G66 VCC
          |     |      LDO9 vcca1v8_image 1.8 V 400 mA (CSI D-PHY: no consumer, off)  [VCC7]
          |     |      SWOUT1 unused                                                  [VCC9]
          |     |      SWOUT2 vcc3v3_sd  (microSD VDD)  3 A switch   [VCC8]  max 0.2 A
          |     |      RTC + 32.768 kHz crystal
          |     +--> TPS62870Z4 vdd_cpu 0.85-1.10 V cap (I2C DVS, 0x42), 6 A   max 3 A (est.), play ~0.15 A (est.) (ADR 0026)
          |     +--> TPS62826 vcc1v8_wl 1.8 V 3 A (EN = vcc3v3_wl, so WL_PWR_EN)  Type 2EL AVDD18: 0.39 A typ TX, 1.05 A peak
          |     +--> TPS22916C DAC_VP (CS43198 VP x2)           0.1 mA play, VP first/last
          |     +--> TPS62840 AUDIO_2V2 2.2 V 750 mA max        play 25 mA
          |     |         +--> TPS7A2018 DAC1_VA 1.8 V    7.8 mA
          |     |         +--> TPS7A2018 DAC2_VA 1.8 V    7.8 mA
          |     |         +--> TPS7A2018 MCLK_1V8 1.8 V   8.9 mA, EN = DAC_DIG_1V8 --> 2x SN74AUC1G74 (one per DAC, divide by two) (ADR 0019)
          |     +--> TPS7A2031 MCLK_3V1 3.1 V  15 mA (NSC5083D 45.1584 / 49.152 MHz, one active, other in standby; ADR 0019); EN = AUDIO_LN_EN AND DAC_DIG_1V8
          |     +--> TPS65131 boost only: AUDIO_P7V0 +7.0 V (ADR 0015; inverter half unused)
          |     |         +--> 2x LT3045 in parallel, HPA_P6V0 +6.04 V, RILIM 523 ohm each, pair limit 516-631 mA
          |     |                  +--> 6x OPA1622 V+ (selected output only: 2 packages SE, 4 balanced)
          |     +--> MAX98357A speaker amp (VDD = VSYS_LV, SD_MODE shutdown)
          |     +--> TPS61160 backlight boost, LEDA up to 16.5 V, <= 27 V open string, ILED 60 mA max (5S2P, 10 LEDs)
          |     +--> LP5521 RGB status LED driver (VDD = VSYS_LV, 1.5x charge pump ~4.5 V, 3 x <= 17.5 mA) --> faceplate RGB LED
          +--> LMR33630C inverting buck-boost (ADR 0015): AUDIO_N7V0 -7.06 V (IC ground = -7 V; EN via level shifter)
          |         +--> 2x LT3094 in parallel, HPA_N6V0 -6.04 V, RILIM 13.0 kohm each, pair limit 519-646 mA
          |                  +--> 6x OPA1622 V-   (rail peak 433 mA, ~288 mA average at full-scale sine)
          +--> TPS62903 5.1 V 3 A, 1.6 A design (EN = HAT5V_EN OR USB_SRC_ON)
          |    +--> TPS259470 #D shared limiter (RILM 1.47 kohm: 2.021 / 2.268 / 2.520 A)
          |         +--> TPS259470 #A (RILM 1.87 kohm: 1.589 / 1.783 / 1.981 A) --> HAT_5V = HAT port VBUS out, TCPM source (full budget on battery with a compliant pack, §4.6)
          |         +--> TPS259470 #C (RILM 1.87 kohm) --> USB-C VBUS source
```

## 3. Rail table

| Rail | Source | Voltage | Max current (design) | Screen-off playback (est.) | Gated by | Loads |
|---|---|---|---|---|---|---|
| VBUS_CHG | TPS2121 OUT | 5–12 V | 2.0 A (IINLIM, and ≤ 15 W); 1.9 A at VBUS ≤ 5.5 V; TPS2121 ILM 1.94–2.95 A hardware ceiling (RILM 45.3 kΩ 0.1 %) | 0 (battery) | TPS2121 priority, OV pins | BQ25798 VBUS, VAC1, VAC2 |
| VSYS | BQ25798 SYS ([ADR 0014](../adr/0014-two-cell-battery.md)) | 6.0–8.8 V (= VBAT less the path drop on battery; VSYSMIN on adapter) | ≈ 1.82 A on battery at the full output budget (VSYS 6.6 V, §4.7; BATFET 6 A continuous); ISW ≤ 2.25 A on adapter (15 W input cap at VSYS 6.0 V) | 0.11–0.17 A (est., scaled from 0.20–0.30 A at VSYS_LV through the pre-regulator) | ship FET (BOM line 120); storage: charger shutdown mode (ADR 0017) | VSYS_LV pre-regulator, the 5.1 V buck (HAT_5V / USB-C source), the LMR33630C |
| VSYS_LV | TPS62136 (ADR 0014; EN = VSYS) | 3.80 V (442 kΩ / 100 kΩ, VFB 0.7 V) | 4 A rating; ≈ 1.6 A continuous, 2 A peak (est.); ≈ 2.05 A with a 3 W system load and the full-scale balanced 32 Ω sine | 0.20–0.30 A (est.) | always on | RK809-5 VCC1–VCC4, TPS62870Z4, TPS62827, TPS65131, TPS61160, LP5521, MAX98357A, DAC_VP switch, TPS62840, TPS7A2031, vcc1v8_wl buck (0.22 A continuous, 0.59 A peak at its input, est.). All are rated ≤ 5.5 V (the TPS62840 6.5 V), below the 2S VSYS. Sum ≈ 2.1 A continuous, ≈ 2.9 A coincident peak (est., §4.10); both include the 0.29 A maximum of an NFC reader the board does not fit (BOM line 127), so they are upper bounds |
| vdd_cpu | TPS62870Z4WRXSR ([ADR 0026](../adr/0026-vdd-cpu-buck-ti-tps62870z4.md)) | 0.85–1.10 V (device-tree cap, BRD-049; 1.15 V only after the ADR 0026 item 7 measurement), 0.875 V at boot | 6 A rating; 3 A (est.) design, 4.8 A worst-case step | 0.15 A (est.) | I2C DVS; EN from vcc3v3_pmu (51 kΩ + 100 nF); on in suspend | RK3566 CPU |
| vdd_logic | RK809 BUCK1 (VCC1 ← VSYS_LV) | 0.90 V | 2.5 A | 0.30 A (est.) | off in suspend | RK3566 logic |
| vdd_gpu | RK809 BUCK2 (VCC2 ← VSYS_LV) | 0.90 V | 2.5 A | ~0 (GPU idle) | DT regulator | GPU (and NPU if tied) |
| vcc_ddr | RK809 BUCK3 (VCC3 ← VSYS_LV) | 1.113 V (FB3 divider 47 kΩ / 120 kΩ, ≈ 1.08–1.14 V worst case, §4.8) | 1.5 A | 0.10 A (est.) | on in suspend | LPDDR4X VDD2, SoC DDR_VDDQ, TPS7A1006 VIN |
| vdd_npu | RK809 BUCK4 (VCC4 ← VSYS_LV) | 0.90 V | 1.5 A | 0 | DT, off by default | NPU |
| vcc_1v8 | RK809 BUCK5 (VCC9 ← vcc3v3_sys) | 1.80 V | 2.5 A | 0.10 A (est.) | off in suspend; stays on in suspend while radio item tracking is enabled (RK809 sleep configuration) | IO banks VCCIO2 and VCCIO4, vccio6_1v8 (VCCIO6), eMMC VCCQ, Type 2EL VIO and SD_VIO (VCCIO4 domain, pinout v1), sub-switches (DAC_DIG_1V8, FP_1V8, MIC_1V8, RP_IOVDD_1V8) |
| vccio6_1v8 | vcc_1v8 through a 0603 0 Ω link (ferrite-bead option; BOM line 141) | 1.80 V | IO bank (mA class) | — | follows vcc_1v8 | SoC VCCIO6 balls 1L4 and 1L5, 100 nF each (HDG p. 32: ±5 % ripple): the audio IO bank (I2S1, PDM, audio enables) on its own branch, away from the switching currents of the eMMC and radio banks (pinout v1 B1). Bead value **UNVERIFIED**: fitted only if bring-up measures ripple above ±5 % |
| vcc0v6_ddr | TPS7A1006 (VIN vcc_ddr; BIAS vcc1v8_ddr) | 0.60 V | 0.3 A | 0.03 A (est.) | follows vcc_ddr (EN on vcc_ddr) | LPDDR4X VDDQ, SoC DDR_VDDQL |
| vcc1v8_ddr | vcca1v8_pmu through a measurement link (BOM line 132; DNP TPS7A2018 option) | 1.80 V | 100 mA allowance (est., **UNVERIFIED**) | — | always on (also in suspend) | LPDDR4X VDD1, TPS7A1006 BIAS |
| vcc3v3_sys | TPS62827 (EN = VSYS_LV) | 3.30 V | 4 A | 0.15 A (est.) | always on (EXT_EN unused, as on the ROCK 3C) | RK809 VCC5–VCC9 (LDO1–9, BUCK5, SWOUT1, SWOUT2), eMMC VCC, RP2354A, FP_3V3, expander and translators, the vcc3v3_wl switch, the INA236 ×5, the USB PHY 3.3 V supplies (B16). Peak ≈ 2.45 A (est.: BUCK5 input 0.40, LDOs 0.30, AVDD33 switch 1.05, SWOUT2 0.20, eMMC 0.25, haptics 0.10, rest 0.15) = **61 %** of 4 A (§4.10). In 100 % mode it regulates down to ≈ 3.39 V input at a 1.85 A peak (BOM line 6), so it stays in regulation on the 3.8 V VSYS_LV |
| vcc3v3_wl | TPS22916C from vcc3v3_sys | 3.30 V less ≤ 158 mV at the 1.05 A peak (150 mΩ, the 1.8 V row's −40 to 85 °C maximum; 74 mV at the 3.6 V row's 70 mΩ typical, SLVSDO5F §6.5) | 2 A switch | 0 (radio off) | expander P06 `WL_PWR_EN` (holds through suspend; pull-down: off) | Type 2EL AVDD33 (pins 12–13): 240 mA typical transmit, 1.05 A peak; also the EN of the vcc1v8_wl buck. Off in suspend by default; on in suspend only while item tracking is enabled (decision 2026-10-24). Supply range **UNVERIFIED** |
| vcc1v8_wl | TPS62826 (VSYS_LV; BOM line 129) | 1.80 V (200 kΩ / 100 kΩ) | 3 A rating; 0.39 A typical, 1.05 A design peak | 0 (radio off) | EN = vcc3v3_wl (so `WL_PWR_EN`) | Type 2EL AVDD18 (pins 30–31): 323–390 mA typical in Bluetooth and 802.15.4 transmit (Murata E2B-09-1413 Tables 20–21); both module rails can exceed 1 A at start-up calibration (EA M.2 PA4). Its own buck keeps radio bursts off vcc_1v8, which feeds the DAC digital switch |
| vcc3v3_sd | RK809 SWOUT2 (VCC8 ← vcc3v3_sys) | 3.30 V | 3 A switch (DC table; the ROCK 3C labels both switches 2.1 A, so design to 1.5 A) | 0–0.1 A | RK809 I2C | microSD VDD |
| FP_VCI | RK809 LDO4 (VCC6 ← vcc3v3_sys) → TPS22945 | 2.80 V (DT-adjustable; panel absolute maximum 3.3 V) less ≤ 0.08 V across the switch at 100 mA (est.) | 100 mA design (400 mA in the DC table, 100 mA in Table 4-1); switch limit 100–200 mA (≤ 0.2 A ceiling, faceplate interface v1) | 0 (screen off) | RK809 I2C, and the switch on `FP_IO_EN` | panel VCI |
| vcc3v3_pmu | RK809 LDO6 (VCC6) | 3.3 V less dropout | 400 mA | — | always on | PMUIO1, FUSB302B |
| vdda0v9_pmu, vcca1v8_pmu | RK809 LDO3 (VCC5), LDO8 (VCC7) | 0.9 V, 1.8 V | 100 mA, 400 mA (LDO8: 400 mA at VIN 3.6 V, 200 mA at VIN 2 V, RK809 p. 18) | — | always on (also in suspend) | SoC PMU domain, MaskROM gates; vcc1v8_ddr (LPDDR4X VDD1, TPS7A1006 BIAS), IMU, TPM, NFC tag, EEPROM, expander VCCI, I2C2 pull-ups, the G2/G3 switch and gate: ≈ 157 mA (est., §4.13) |
| FP_3V3 | TPS22950 (vcc3v3_sys) | 3.30 V | 200 mA faceplate budget; limit 0.22–0.38 A (≤ 0.4 A ceiling, faceplate interface v1) | 0 (screen off) | `FP_IO_EN` (expander P00) | CTP VDD, ALS, faceplate logic, privacy LED (the status LED runs from the LP5521). Off in suspend by default (decision 2026-10-24); the expander can hold it on for a faceplate that wakes the T1 |
| FP_1V8 | TPS22945 (vcc_1v8) | 1.80 V less ≤ 0.11 V at 100 mA | 100 mA faceplate budget; limit 100–200 mA (≤ 0.2 A ceiling) | 0 (screen off) | `FP_IO_EN` | panel IOVCC, faceplate translators |
| DAC_VP | TPS22916C (VSYS_LV) | 3.8 V | 2 A switch | 0.06 mA | `DAC_VP_EN` | 2× CS43198 VP (3.0–5.25 V, DS1156F2) |
| DAC_DIG_1V8 | TPS22916C (vcc_1v8) | 1.80 V | 2 A switch | 13.2 mA | `DAC_DIG_EN` | 2× CS43198 VD, VL, VCP; the controls of the I2C2 isolation switch and one input of the MCLK gate |
| AUDIO_2V2 | TPS62840 | 2.20 V | 0.75 A | 25 mA | `AUDIO_LN_EN` | three TPS7A2018 (two VA, MCLK_1V8) |
| DACx_VA | TPS7A2018 ×2 | 1.80 V | 0.3 A | 7.8 mA each | `AUDIO_LN_EN` | CS43198 VA |
| MCLK_3V1 | TPS7A2031 (from VSYS_LV) | 3.10 V | 0.3 A | 15 mA | EN = `AUDIO_LN_EN` AND DAC_DIG_1V8 (SN74LVC1G57) | 2× NSC5083D, 45.1584 / 49.152 MHz, into the dividers (one in standby, ST pulled down; ADR 0019) |
| MCLK_1V8 | TPS7A2018 (AUDIO_2V2; BOM line 29) | 1.80 V | 0.3 A | 8.9 mA (typ, est.) | EN = DAC_DIG_1V8 ([ADR 0019](../adr/0019-master-clock-divided-from-twice-the-frequency.md)) | 2× SN74AUC1G74 MCLK dividers (one per CS43198); the dividers run only while the DACs' VL is up |
| RP_3V3 | TPS22916C (vcc3v3_sys) | 3.30 V | 2 A switch | RP2354A dependent | `RP_PWR_EN` | RP2354A VREG_VIN + VREG_AVDD, QSPI_IOVDD, USB_OTP_VDD, ADC_AVDD |
| RP_IOVDD_1V8 | TPS22916C (vcc_1v8) | 1.80 V | 2 A switch | RP2354A dependent | `RP_PWR_EN` | RP2354A IOVDD, 12 MHz XO (≤ 2.5 mA at 1.8 V) |
| AUDIO_P7V0 | TPS65131 boost (from VSYS_LV; boost half only, [ADR 0015](../adr/0015-amplifier-rails-from-vsys.md)) | +6.975 V | 433 mA peak, ≈ 288 mA average at the full-scale sine; boost 56–78 % of its minimum switch limit, ≈ 99 % at the positive LDOs' maximum trip (§4.10.1) | 12.7 mA (SE idle), 23 mA (balanced idle) | `HPA_RAIL_EN` (ENP) | 2 × LT3045 |
| AUDIO_N7V0 | LMR33630C inverting buck-boost (from VSYS; [ADR 0015](../adr/0015-amplifier-rails-from-vsys.md)) | −7.06 V (100 kΩ / 16.5 kΩ) | 433 mA peak, ≈ 288 mA average; switch 47 % (sine) / 55 % (LDO limit case) of its minimum high-side limit (§4.10.1) | 12.9 mA (SE idle), 23 mA (balanced idle) | `HPA_RAIL_EN` through a level shifter to EN | 2 × LT3094 |
| HPA_P6V0 | 2 × LT3045 in parallel | +6.04 V | 2 × 0.5 A; pair limit 516–631 mA (RILIM 523 Ω each) | 10.4 mA (SE idle) / 20.8 mA (balanced idle) at the amplifiers | `HPA_LDO_EN` (≥ 10 ms after `HPA_RAIL_EN`) | OPA1622 V+ |
| HPA_N6V0 | 2 × LT3094 in parallel | −6.04 V | 2 × 0.5 A; pair limit 519–646 mA (RILIM 13.0 kΩ each) | as HPA_P6V0 | `HPA_LDO_EN` | OPA1622 V− |
| BL_LEDA | TPS61160 | 13–16.5 V on the touch faceplate; ≤ 27 V open string; strings ≤ 22 V | 60 mA | 0 (screen off) | `BL_PWM` (CTRL, 1 µA off) | panel LED string |
| HAT_5V (out): HAT port `VBUS` | TPS62903 5.1 V (VSYS) → TPS259470 #D → #A | 5.1 V | 1.5 A offered over USB PD; trip 1.589 / 1.783 / 1.981 A at RILM 1.87 kΩ; on battery the full budget with a compliant pack (§4.6) | 0 | `HAT5V_EN` (expander P02) as the TCPM `vbus-supply` of the HAT port; also forces TPS2121 OV2 | A sink HAT (interface v2) |
| LED_R/G/B | LP5521 current sources (VDD = VSYS_LV) | ≤ 4.55 V (charge pump) | 25.5 mA per channel, 17.5 mA DT cap | 0 (LED off) | LP5521 CHIP_EN (I2C) | faceplate RGB status LED |
| USB-C VBUS (out) | TPS62903 5.1 V → TPS259470 #D → #C | 5.1 V | 1.5 A offered; trip 1.589 / 1.783 / 1.981 A at RILM 1.87 kΩ; on battery 1.5 A advertised with a compliant pack while HAT_5V is idle (§4.6) | 0 | TCPM source role → `USB_SRC_ON` (also forces OV1) | USB host mode |
| USB PHY 3.3 V | vcc3v3_sys (assumed) | 3.30 V | mA class (**UNVERIFIED**) | — | always on with vcc3v3_sys | SoC `USB_AVDD1_3V3`, `USB_AVDD2_3V3` supply balls (pinout v1 CSV, B16); the rail the Rockchip reference schematic uses is **UNVERIFIED** |

**Schematic net names.** The schematic names the USB-C input `USBC_VBUS` (TPS2121 IN1), the pack's negative contacts `BAT_N` (P−, ahead of the 3 mΩ low-side sense resistor) and RK809 LDO4's output `FP_VCI_SRC` (the FP_VCI switch input); the shunted branches (`VSYS_SRC`, `VSYS_AUDIO`, `VSYS_P5V1`, `VSYS_LV_AUDIO`, `VSYS_LV_BL`, `MIC_1V8_FP`) are in §4.12. The generator reads every rail from the board's [`power/rails.toml`](../../power/rails.toml).

**vdd_cpu ([ADR 0026](../adr/0026-vdd-cpu-buck-ti-tps62870z4.md)).** TPS62870Z4WRXSR with an XEL4012-920NEC: ±1 % over TJ −40–125 °C, differential remote sense, 3 MHz, 0.875 V start-up, I2C0 0x42; the range is capped at 1.10 V in the device tree (BRD-049) until the bring-up measurement of ADR 0026 item 7. Output 45.7 µF effective at 1.1 V; a 4.8 A release (80 % of 6 A) peaks at 1.149 V. Limiter trip 16.6 A worst case = 69 % of the inductor's 24 A. Quiescent 1.75 mA typical while enabled (4 µA disabled): ≈ 6.7 mW from VSYS_LV in playback and in suspend (§6.5).

**RK809-5 supply mapping.** The RK809-5 regulators come up at OTP default voltages before Linux runs, so the T1 copies the reference rail mapping: the Radxa ROCK 3C v1.4 schematic (RK809-5) and the mainline device trees of the ROCK 3C, Orange Pi 3B and ODROID-M1S agree that every VCC pin is on a free-running vcc3v3_sys (the ROCK 3C leaves the EXT_EN option on its 3.3 V buck unfitted). The T1 keeps VCC5–VCC9 on an always-on vcc3v3_sys and feeds VCC1–VCC4 (BUCK1–4) from VSYS_LV, as the datasheet application circuit feeds them from the system rail (Fig. 1-1). Supply-pin mapping (RK809 datasheet §2.5): VCC1–VCC4 → BUCK1–4, VCC5 → LDO1–3, VCC6 → LDO4–6, VCC7 → LDO7–9, VCC9 → BUCK5 and SWOUT1, VCC8 → SWOUT2. The RK809-5 OTP defaults are not public (**UNVERIFIED**).

### 3.1 IO-domain rails

From [pinout v1](pinout.md) §1. A domain's supply and its software setting must match: a 1.8 V setting on a 3.3 V supply damages the pads over time, a 3.3 V setting on a 1.8 V supply makes them misbehave (HDG pp. 30–31; IO domain guide p. 2). Each supply ball takes at least one 100 nF capacitor and ±5 % ripple (HDG p. 32). I2C0, I2C1 and I2C2 are on PMUIO2 at 1.8 V (the CS43198 control port shares the bank and is 1.8 V-only); the faceplate bank VCCIO5 is at 3.3 V.

| Domain | Supply balls | Rail | Voltage | `pmu_io_domains` |
|---|---|---|---|---|
| PMUIO0 | PMUPLL_AVDD_1V8 (1N18) | vcca1v8_pmu | 1.8 V fixed | none (fixed) |
| PMUIO1 | PMUIO1 (1P16) | vcc3v3_pmu | 3.3 V fixed | none (fixed) |
| PMUIO2 | PMUIO2 (1N15) | vcca1v8_pmu | 1.8 V | `pmuio2-supply` = 1.8 V |
| VCCIO1 | 1D13 | vcc3v3_sys | 3.3 V | `vccio1-supply` = 3.3 V |
| VCCIO2 | 1C13 | vcc_1v8 | 1.8 V | none: `FLASH_VOL_SEL` high (HDG p. 19) |
| VCCIO3 | 1F17 | vccio_sd (RK809 LDO5) | 1.8 / 3.3 V | `vccio3-supply` = vccio_sd, switched by the SD driver |
| VCCIO4 | 1E16 | vcc_1v8 | 1.8 V | `vccio4-supply` = 1.8 V |
| VCCIO5 | 1N5, 1N6 | vcc3v3_sys | 3.3 V | `vccio5-supply` = 3.3 V |
| VCCIO6 | 1L4, 1L5 | vccio6_1v8 | 1.8 V | `vccio6-supply` = 1.8 V |
| VCCIO7 | 1N8 | vcc3v3_sys | 3.3 V | `vccio7-supply` = 3.3 V |

In suspend only PMUIO0–PMUIO2 keep their state and can wake the SoC (HDG pp. 17, 35, 53); vcc_1v8 (VCCIO2, VCCIO4, VCCIO6) is off unless radio item tracking keeps it on (§6.5).

## 4. Calculations

### 4.1 Headphone amplifier rails (OPA1622)

[ADR 0012](../adr/0012-headphone-output-stage.md) (Accepted) sets the stage; [ADR 0015](../adr/0015-amplifier-rails-from-vsys.md) sets its rails. Figures are from ADR 0012 and are desk estimates until measured.

**Topology:**

- Six OPA1622. Every package runs both halves in parallel: one package per balanced leg (L+, L−, R+, R−) and one per single-ended channel.
- Each half is its own difference amplifier fed from the same CS43198 output pair: R1 = R3 = 1.00 kΩ, R2 = R4 = 1.62 kΩ, 100 pF across R2 and R4 (gain 1.62, pole at 982 kHz), feedback taken before a 1.0 Ω ballast resistor (BOM lines 37, 107, 108).
- CS43198 at `+1dB_EN` = 0: 1.73 Vrms full scale (4.66 Vpp minimum), −115 dB THD+N typ, −109 dB max (DS1156F2 Table 3-4).

**Limits (SBOS727B):** ≈ 100 mA peak per half at ±5 V (Table 2: 109 mA into 16 Ω, 97 mA into 32 Ω, both current-limited); swing headroom ≈ 1.9 V at ≈ 100 mA (derived from Table 2), 0.8–0.9 V at low current (§6.5). Swing against current at ±6 V is **UNVERIFIED** (Figure 38 is plotted at ±18 V).

**Expected output (est., ADR 0012):**

| Output | 16 Ω | 32 Ω | 300 Ω | Limited by |
|---|---|---|---|---|
| 3.5 mm SE | ≈ 320 mW | **≈ 240 mW** (3.92 V peak, 122 mA) | 26 mW | current at 16 Ω, DAC level × gain at 32 and 300 Ω |
| 4.4 mm balanced | ≈ 320 mW | **≈ 640 mW** (490–760 mW with imperfect sharing) | 102 mW | current (175–218 mA per leg) at 16 and 32 Ω, gain at 300 Ω |

**Supply current per rail** (sine, both channels; a rail supplies one half-cycle of each leg's current, average Ipk/π per leg):

- Quiescent: 2.6 mA per enabled half (3.3 mA max; 5 µA in shutdown). SE: 4 halves = **10.4 mA**; balanced: 8 halves = **20.8 mA** per rail. A disabled package cannot drop to one half, since its outputs are not high-impedance in shutdown (SBOS727B §7.4.1).
- SE 32 Ω full scale (122 mA peak per channel): 2 × 122 / π + 10.4 = **88 mA** per rail. SE 16 Ω (200 mA): **138 mA**.
- Balanced 32 Ω full scale (≈ 200 mA peak per leg, current limit): 2 channels × 2 legs × 200 / π + 20.8 = **275 mA** average per rail. The converters follow the 433 mA peak of the same case (§4.10.1).

**Thermal (est.):** per package, balanced 32 Ω full-scale sine (each leg into 16 Ω): ≈ 0.44 W at the 200 mA limit plus 0.06 W quiescent = **≈ 0.5 W**, +24 °C at θJA 47.6 °C/W (SBOS727B §6.4). Whole stage at the full-scale sine: ≈ 2.0 W in the four balanced packages, ≈ 0.6 W in the LDOs, plus converter losses, ≈ 3.5 W into the body: a bench condition (music sits 10–20 dB lower). A balanced 32 Ω full-scale soak in the closed body is a prototype test.

### 4.2 Rail generator choice

The pre-rails are **+7.0 V from the TPS65131 boost on VSYS_LV and −7.06 V from an LMR33630C inverting buck-boost on VSYS**, each followed by two paralleled LDOs (2 × LT3045 to +6.04 V, 2 × LT3094 to −6.04 V; [ADR 0015](../adr/0015-amplifier-rails-from-vsys.md)), sized for the 433 mA rail peak and the LDO current-limit case ([output-stage simulation](../../studies/spice/output-stage/README.md)). Rejected:

- **LM27762 alone** (SNVSAF7C): its positive output is an LDO from VIN, so at 3.5 V in the rail is at most 3.5 − 0.045 = 3.45 V, a 2.45 Vpk swing, 1.7 Vrms per leg; 4 Vrms balanced needs 3.83 V.
- **TPS63710 inverter:** \|VOUT\| < 0.7 × VIN, so at most −2.45 V from 3.5 V.
- **TPS7A4901 / TPS7A3001 LDOs:** 150 / 200 mA ratings, 183 % / 138 % at 275 mA.
- **TPS65131 inverter half:** 101 % of its minimum switch limit at the full-scale peak, even at 3.8 V in (output-stage simulation, ADR 0015).

TPS65131 (SLVS493E): input 2.7–5.5 V, 1.25 MHz, switch current limit 1.8 / 1.95 / 2.2 A, maximum output current given only as typical curves (Figures 6-2, 6-4). VPOS = 1.213 V × (1 + 475 k / 100 k) = 6.97 V (Eq. 1; BOM line 111). The margin check is in §4.10.1.

**Ripple and PSRR chain** (assume 20 mVpp switching ripple on each pre-rail, **UNVERIFIED** until the output capacitors are sized):

- Forced PWM (PSP = 0): ripple at 1.25 MHz, outside the audio band. LT3045 / LT3094 PSRR at 1 V headroom ≈ 65–75 dB / ≈ 65 dB near 1 MHz (curves G45 / G47, read from the plot) → ≤ 12 µVpp at the OPA1622. A ferrite bead + 10 µF π-filter before each LDO adds another 20 dB.
- Power-save (PFM bursts can land in the audio band): 20 mV × 10^(−72/20) = 5 µV at the amplifier supply is an upper bound; the LT3045 is specified higher (117 dB at 120 Hz with CSET 4.7 µF, ≈ 110 dB at 1 kHz from curve G41; the figure with CSET 0.47 µF is not tabulated). The OPA1622 PSRR is 0.1 µV/V typ at DC (−140 dB); even at an assumed −100 dB in band, the residue is 0.05 nV, far below the DAC floor (0.63 µVrms, §4.3). **Conclusion: power-save mode can stay enabled during playback**, which matters for battery life. Verify by measurement.

**LDO headroom and dissipation:**

| LDO | In → out | Maximum dropout, full range (datasheet) | Headroom | Pd at idle (SE, 10.4 mA) | Pd at 275 mA |
|---|---|---|---|---|---|
| LT3045 (Rev. D) | +7.0 → +6.04 V | 350 mV at 300 mA | ≈ 0.96 V | ≈ 25 mW | ≈ 0.34 W (+12 °C at 34 °C/W) |
| LT3094 (Rev. B) | −7.0 → −6.04 V | 280 mV at 100 mA, 410 mV at 500 mA | ≈ 0.96 V | ≈ 27 mW | ≈ 0.33 W |

Ground currents: LT3045 2.2 mA typ at 10 µA load, 4.3 mA typ (7 mA max) at 100 mA in dropout; LT3094 2.35 mA typ, 3.8 mA typ (6.5 mA max) at 100 mA in dropout. Pd at idle counts the ground current at 7 V. The TPS65131 3 % output accuracy and the ±2 % SET current leave ≥ 0.7 V of headroom (est.), above the dropout. PSRR is specified at 2 V headroom; the 1 V curves above are the design basis.

**Ramp symmetry.** The OPA1622 wants V+ and V− to ramp symmetrically with EN held low (SBOS727B §7.4.2). The LT3045 and LT3094 share the soft-start law tSS ≈ 2.3 × RSET × CSET (LT3045 Rev. D p. 19, LT3094 Rev. B p. 22): with RSET 60.4 kΩ and CSET 0.47 µF on both, each rail ramps on the same RC curve in ≈ 65 ms. Fast start-up is disabled (PGFB tied to IN), because its SET currents differ (2 mA and 1.8 mA typ). All EN/UV pins share the 3.3 V `HPA_LDO_EN` net, raised after the pre-rails settle (`HPA_RAIL_EN` first), so the LDO soft-start alone sets the ramp. The residual mismatch is the CSET tolerance: a bring-up measurement.

**Rejected positive LDOs:** TPS7A94 (15 mA typical ground current at 5.1 V out, SBVS336C Electrical Characteristics: ≈ 80 mW wasted); TPS7A2050 (VIN absolute maximum 6.0 V, below the +7 V pre-rail); TPS7A4901 (150 mA).

### 4.3 DAC analog rails: noise budget versus PSRR

The CS43198 needs a battery-class VP = 3.0–5.25 V (charge-pump supply for its output stage) plus four 1.8 V rails (VA, VCP, VD, VL); VP comes up first and goes down last (DS1156F2 §5.2).

- DAC noise floor: 130 dB A-weighted dynamic range re 2 Vrms → 2 × 10^(−130/20) = **0.63 µVrms**.
- CS43198 VA PSRR: 75 dB at 217 Hz (DS1156F2, Table 3-15; the only point given).
- TPS7A2018 output noise 7 µVrms (SBVS338H). Coupled to the output: 7 µV × 10^(−75/20) = **1.2 nV**, 54 dB below the floor. Even with PSRR falling to 40 dB at 20 kHz: 70 nV, still 19 dB below.
- **Conclusion:** an ultra-low-noise LDO (LT3042 class, 0.8 µVrms, about 2 mA Iq) buys nothing measurable on VA; the TPS7A2018 costs 6.5 µA quiescent. One LDO per DAC keeps dual mono independent.

**DAC power (Table 3-17, PCM playback, VA = VCP = VD = VL = 1.8 V, VP = 3.6 V):** VCP 3.808 mA, VA 7.835 mA, VD 2.786 mA, VP 0.028 mA, **26.1 mW per DAC**. Standby (HP detect on) 0.58 mW; off (VP only) 11 µW.

**Efficiency of the 1.8 V analog path** (two DACs' VA = 15.7 mA at 1.8 V = 28 mW):

| Feed | Chain efficiency | Power at VSYS_LV |
|---|---|---|
| LDO straight from VSYS_LV (3.8 V) | 1.8 / 3.8 = 47 % | 117 mW |
| TPS62840 2.2 V (~90 %, **UNVERIFIED** at 31 mA) + LDO (1.8 / 2.2 = 82 %) | 74 % | 75 mW |

The pre-buck saves about **42 mW**, roughly 4–6 % of screen-off playback power. TPS62840 has 60 nA Iq and 25 nA shutdown (SLVSEC6D). The battery-side figures grow by the pre-regulator efficiency (≈ 0.88–0.92, est.).

### 4.4 Master clocks

- **Frequencies.** The CS43198 accepts an external MCLK only at its nominal internal frequencies, **22.5792 MHz and 24.576 MHz** (or PLL references 9.6–26 MHz; DS1156F2 §4.6, Table 3-13), with 45–55 % duty at XTI. The NZ2520SDA symmetry (40–60 %) can violate that, and two XTI pins at 10 pF overload a weak oscillator. So NSC5083D-45.158M / -49.152M oscillators on MCLK_3V1 feed one SN74AUC1G74 per DAC that divides by two, on MCLK_1V8 (TPS7A2018 from AUDIO_2V2, EN = DAC_DIG_1V8), so no clock reaches an unpowered XTI ([ADR 0019](../adr/0019-master-clock-divided-from-twice-the-frequency.md)). The XTI input is in the 1.8 V VL domain. Simulated XTI duty 45.08–54.35 %, oscillator net 13.7 pF ≤ 15 pF (`studies/spice/mclk-divider`).
- **Oscillators (NZ2520SDA family):** 15 mA operating (catalogue maximum; the typical figure is not given), 35 µA standby, **tri-state output in standby** (NDK catalog 1703A). Both oscillator outputs share one net to the dividers, with exactly one enabled: no clock multiplexer in the path.
- **MCLK_3V1 supply:** a TPS7A2031 from VSYS_LV. 3.1 V is inside the NSC5083D 2.97–3.63 V supply range with 0.7 V of LDO headroom at every battery state. Power: 15 mA at 3.1 V = 47 mW at the oscillator, 15 mA × 3.8 V / 0.9 ≈ 63 mW from the battery (est.). The idle family costs 35 µA.
- **Phase noise:** NDK catalogues 49.152 MHz at −158 / −172 dBc/Hz (1 kHz / 100 kHz) and 43 fs; after an ideal division −164 / −178 dBc/Hz. With the divider estimates (**UNVERIFIED**: TI publishes no additive jitter for the AUC family) the budget is −157.9 / −159.0 dBc/Hz, 55.9 / 43.0 dB under the CS43198 mask; RMS jitter 73 fs against the 46.3 ps the mask allows. The NSC5083D phase noise at 45.1584 MHz and at 3.1 V is **UNVERIFIED** until measured (§8 item 3).
- **Divider power:** ≈ 8.9 mA at 1.8 V (typical Cpd 44 pF, SCES537D p. 5) from MCLK_1V8, ≈ 20 mW at AUDIO_2V2 (est.).

### 4.5 Backlight (Focus E35GH-I-MW800-CB)

From the Focus spec sheet (rev 1.0): 10 LEDs, edge-lit, IF 60 mA, VF 14.0 / 15.0 / 16.5 V (min/typ/max), so 5 in series × 2 parallel strings, single LEDA/LEDK pair. Panel VCI 2.5–3.3 V (2.8 V typ), IOVCC 1.65–3.3 V (1.8 V typ). CTP normal current 8 mA typ, 14.5 mA max.

**TPS61160** (SLVS791E; t1 faceplate interface v1 §2.3, t1 ADR 0005): 2.7–18 V in, 600 kHz (500–700 kHz), switch limit 0.56 / 0.7 / 0.84 A at Dmax, 200 mV reference (196–204 mV), open-LED threshold **25 / 26 / 27 V** at SW. An open string holds BL_LEDA at ≤ 27 V (minus the rectifier drop), below the FH35C's 30 V rating in every state. Strings stay ≤ 22 V at their maximum current (25 V − 3 V).

- Sense resistor: 0.200 V / 0.060 A = 3.33 Ω → **3.32 Ω** 1 % (60.2 mA, 12 mW).
- Full brightness: Pout = 16.5 V × 60 mA = 0.99 W (max VF); at VIN 3.8 V (VSYS_LV) and η = 85 %, Iin ≈ 0.31 A.
- Maximum output current (SLVS791E Equations 3, 4) at VIN 3.8 V, worst case ILIM 0.56 A, fS 500 kHz, η 0.85 (est.), rectifier 0.4 V: with 10 µH 51 mA at a 16.5 V string, below the 60 mA full scale, so the inductor is **22 µH** (TI's 10–22 µH range): 82 mA at 16.5 V (60 mA = 73 %), 75 mA at 18 V (80 %), 61 mA at 22 V (99 %). A faceplate whose string exceeds 18 V declares a lower full-scale current until a VSYS-fed driver is studied (§8).
- Ripple at 16.5 V and 60 mA, 22 µH, 500 kHz: Iin = 16.7 × 0.06 / (3.8 × 0.85) = 0.31 A, ΔIL = 0.27 A, peak **0.44 A** = 79 % of the 0.56 A minimum limit, just under the XFL3012-223MEC's 0.45 A at 20 % drop (Coilcraft Document 747-1; BOM line 52). With the inductance 20 % down at the peak, the worst case gives 77 mA at a 16.5 V string (60 mA = 78 %), 70 mA at 18 V (86 %), 56 mA at 22 V: the 80 % guideline holds to 16.5 V.
- Rectifier: a 60 V, 1 A Schottky (Nexperia PMEG6010CEH, BOM line 53).
- Indoor 200 nit: about 15 mA if luminance is linear in current (**UNVERIFIED**), VF about 13.5 V (est.) → 0.20 W out, about 0.25 W from the battery. Full 800 nit outdoors: about 1.1 W.
- Dimming: PWM on CTRL scales the internal reference (analog dimming of the LED current, flicker-free), driven by the ALS through Blackbird OS (`pwm-backlight`, Debian `=m`).
- Placement: on the main board, so the faceplate FPC carries LEDA/LEDK.

### 4.6 HAT power: eFuse current limits and inrush

The HAT port has one power net, `VBUS` (board net `HAT_5V`), under USB Power Delivery (hats `standard/` [interface v2](https://github.com/opendap-project/hats/blob/main/standard/docs/specs/interface-v2.md) and [ADR 0006](https://github.com/opendap-project/hats/blob/main/standard/docs/adr/0006-hats-are-usb-only.md); [RFC 0014](https://github.com/opendap-project/rfcs/blob/main/text/0014-hat-interface-v2-usb-only.md)): 3.0 A continuous, 4.5 A fault ceiling. A device's limiter stays inside the ceiling at its maximum trip, tolerance included. The connector is the pogo field on the device-side piece, reached through one DF40C-50 per cable end ([RFC 0015](https://github.com/opendap-project/rfcs/blob/main/text/0015-hat-connector-pogo-field-and-usb-c-port-hat.md); BOM lines 66, 67, 102; contacts in §4.10).

TPS259470 (SLVSFC9C): 2.7–23 V, RON 28.3 mΩ, ILIM set by RILM (1.65 kΩ → 2.03 A, 3.32 kΩ → 1.007 A, so ILIM ≈ 3,350 Ω·A / RILM; Equation 7 gives 3,334), true reverse-current blocking, IMON.

**Source.** A **TPS62903 buck from VSYS** (6.0–8.8 V) feeds eFuse #D and behind it #A and #C at 5.1 V (VSET 95.3 kΩ), because the BQ25798 OTG converter cannot run while charging, so a sink HAT keeps 5 V while the T1 charges. Design output 1.6 A at 5.1 V = 53 % of the 3 A rating. Inductor peak at 1.6 A, VIN 8.8 V, 1 µH − 20 %, 2.5 MHz: ΔIL = 5.1 × (1 − 5.1 / 8.8) / (0.8 µH × 2.5 MHz) = 1.07 A, peak 2.14 A, 29 % of the BOM line 92 inductor's 7.3 A (XGL4015-102MEC, 30 % drop; Coilcraft Document 1660-1, revised 02/19/26). The buck's high-side limit is 4.0 / 4.6 / 5.5 A (SLVSES3A §6.5); the 5.5 A maximum plus its 50 ns overshoot (≈ 5.7 A) stays below the inductor's 7.3 A (78 %). 100 % mode keeps 5.1 V at 1.6 A down to VSYS ≈ 5.29 V, below the 6.0 V minimum. On adapter power only HAT_5V can be sourced (the USB-C port is then the input).

**eFuse #A (HAT `VBUS` out) and #C (USB-C source): RILM 1.87 kΩ 1 %**, so the 1.5 A both ports offer sits below the minimum trip (SLVSFC9C Equation 7, ±10 % above 1 A):

| Corner | RILM | Equation 7 | ±10 % | Trip |
|---|---|---|---|---|
| Minimum | 1.8887 kΩ (+1 %) | 1.765 A | −10 % | **1.589 A** |
| Typical | 1.870 kΩ | 1.783 A | — | **1.783 A** |
| Maximum | 1.8513 kΩ (−1 %) | 1.801 A | +10 % | **1.981 A** |

| Check | Rating or limit (source) | Value | Use | Result |
|---|---|---|---|---|
| 1.5 A offer against the minimum trip, #A and #C | 1.589 A | 1.5 A | 94 % | OK |
| #A maximum trip against the HAT `VBUS` fault ceiling | 4.5 A (interface v2) | 1.981 A | 44 % | OK |
| #A maximum trip against the HAT `VBUS` continuous rating | 3.0 A (interface v2) | 1.981 A | 66 % | OK |
| #C maximum trip against the USB-C receptacle | 5.00 A for the VBUS pins together (GCT USB4105 drawing) | 1.981 A | 40 % | OK |
| eFuse switch | 5.5 A (SLVSFC9C, title) | 1.981 A | 36 % | OK |

Datasheet cross-check: the 1.65 kΩ row gives 1.800 / 2.028 / 2.200 A (SLVSFC9C §6.5), consistent with Equation 7 and ±10 %. Conduction loss at the typical trip: 28.3 mΩ × 1.783² = 90 mW.

**eFuse #D, shared 5.1 V limiter: RILM 1.47 kΩ 1 %**, between the 5.1 V buck and the inputs of #A and #C ([RFC 0015](https://github.com/opendap-project/rfcs/blob/main/text/0015-hat-connector-pogo-field-and-usb-c-port-hat.md)):

| Corner | RILM | Equation 7 (SLVSFC9C) | ±10 % | Trip |
|---|---|---|---|---|
| Minimum | 1.4847 kΩ (+1 %) | 2.246 A | −10 % | **2.021 A** |
| Typical | 1.470 kΩ | 2.268 A | — | **2.268 A** |
| Maximum | 1.4553 kΩ (−1 %) | 2.291 A | +10 % | **2.520 A** |

| Fault case (BRD-049) | Limited by | Buck current | Of the 3 A rating | Of the 4.0 A minimum high-side limit |
|---|---|---|---|---|
| Normal, full budget | software (1.6 A design) | 1.6 A | 53 % | 40 % |
| One port shorted or overloaded, the other idle | its eFuse, #A or #C (≤ 1.981 A, below #D's 2.021 A minimum) | ≤ 1.981 A | 66 % | 50 % |
| One port overloaded, the other loaded | #D, or the overloaded port's eFuse | ≤ 2.520 A | 84 % | 63 % |
| Both ports at their maximum trip (software fault) | #D | ≤ 2.520 A | **84 %** | 63 % |
| #D failed short, one port at its maximum | #A or #C | ≤ 1.981 A | 66 % | 50 % |
| #D failed short and both ports at their maximum (two independent faults) | the buck's high-side limit | ≤ 3.96 A | 132 % | 99 % |

Every single-fault case stays at or below 84 % of the buck's rating. Inductor peak in the worst single fault: 2.520 + 0.535 = 3.06 A, 42 % of the 7.3 A Isat; in the double fault 3.96 A + ΔIL / 2 = 4.5 A, 62 % (still under the 5.0 A at 20 % drop). #D: switch 2.520 A = 46 % of 5.5 A; conduction 28.3 mΩ × 1.6² = 72 mW at the design load, 180 mW at its maximum trip. The added drop at 1.5 A is 42 mV (RON 28.3 mΩ), so a port sees 5.1 − 2 × 0.042 = 5.02 V nominal at 1.5 A, inside vSafe5V (4.75–5.5 V). EN from the buck's output (UVLO divider); fault on expander P16 (`EFUSE_5V_FLT_N`); IMON to a test pad. The fast trips of #D (2 × ILIM) and of #A and #C coordinate on the bench (V2-P04).

**HAT `VBUS` source.** eFuse #A is enabled by `HAT5V_EN` (expander P02), which the port controller's TCPM source path drives as the `vbus-supply` regulator of the HAT `usb-c-connector`. The offer is 5 V at 1.5 A, shared with the USB-C source (one 5.1 V converter, 1.6 A design).

**HAT `VBUS` sink (source or dual-role HAT, a powerbank).** It feeds the T1 through TPS2121 IN2. ILM 1.94 / 2.45 / 2.95 A at RILM 45.3 kΩ 0.1 % (SLVSEA3F Equation 2: 65.2 / 45.25^0.861 = 2.448 A; ±0.5 A at every characterised value, §7.5, assumed at 45.3 kΩ: **UNVERIFIED**; a 44.2 kΩ 1 % resistor would reach 3.02 A, 101 %): the maximum is 66 % of the 4.5 A fault ceiling and 98 % of the 3.0 A continuous rating. Because the TPS2121 minimum is 1.94 A, the BQ25798 IINDPM is 1.9 A at VBUS ≤ 5.5 V (§4.7).

**5 V only from a HAT.** The HAT `VBUS` input path is rated for 5 V: TVS0500 5 V stand-off and 7.5 V minimum breakdown (SLVSED2C §7.4, §7.6), FUSB302B `CC` 6.0 V absolute maximum (FUSB302B/D Rev. 5 p. 14), TPD4E05U06 5.5 V stand-off (SLVSBO7O). The HAT port controller's sink capabilities list vSafe5V only. **TPS2121 OV2 divider R1 464 kΩ / R2 100 kΩ (1 %):** VTRIP = VREF × (1 + R1/R2) = 1.06 × 5.64 = 5.98 V typ, **5.60–6.31 V** over VREF 1.01–1.1 V and the resistor tolerance: above the 5.5 V vSafe5V maximum, 84 % of the TVS's minimum breakdown at its maximum. A `CC`-to-`VBUS` short at vSafe5V reaches at most 5.5 V, 92 % of the `CC` absolute maximum.

**No self-feeding, dual-role power.** The T1's own 5 V must not re-enter the charger. When the T1 sources HAT_5V, `HAT_SRC_ON` (= `HAT5V_EN`) drives TPS2121 OV2 high so IN2 cannot connect; when it sources USB-C VBUS, `USB_SRC_ON` drives OV1 high. The interlock is a hardware OR, not a software ordering rule. IN1 (main USB-C) keeps priority over IN2 (HAT). A power-role swap goes through TCPM: it first drops one direction (eFuse #A off, or the sink contract released so the HAT turns its `VBUS` off), then enables the other; the interlock holds at every step. With a USB-C adapter present and a powerbank HAT attached, the T1 may charge the HAT (source role, IN2 off) or leave it idle; it never feeds the adapter's power back through IN2. eFuse #A blocks reverse current while it is off, so a source HAT's `VBUS` never reaches the 5.1 V buck.

**Dead battery.** With the T1 unpowered, the HAT port controller presents its sink pull-down on `CC` (FUSB302B/D Rev. 5 p. 1, "dead battery support"; VUFPDB ≤ 2.18 V, p. 15), so a source HAT can turn on `VBUS`, which reaches the charger through TPS2121 IN2 (enabled by default, §5).

**`VBUS` discharge on detach.** SLVSFC9C describes no output discharge for the TPS25947, so the HAT `VBUS` has a discharge path: an N-FET (the line 35 DMG1012T-7) with a series resistor to GND, gate on expander P01 `HAT_VBUS_DISCH` with a pull-down, driven by Blackbird OS through TCPM after the source turns off. The resistor value, sized for the USB PD discharge time with the port's capacitance, is **UNVERIFIED** until the schematic.

**Measurement.** eFuse #A IMON on SARADC_VIN2, eFuse #C IMON on SARADC_VIN3. The INA236 HAT channel at the 5.1 V buck input sees #A and #C together (§4.12).

**Fault transients.** Transients above the trips are bounded and short: the eFuse's scalable fast trip at 2 × ILIM ends any excess within its response, with ITIMER left open for the shortest blanking (SLVSFC9C §7.3.5); the TPS2121's fast trip at ≈ 2.4 × ILM acts within 1 µs (SLVSEA3F §9.3.3). Neither heats a contact whose rating is set by temperature rise.

- **Full output budget (BRD-050):** the same on battery as on adapter power: 1.5 A at 5.1 V shared by HAT_5V and the USB-C source (one 5.1 V converter, 1.6 A design). Serving both 5 V ports at 1.5 A together is not in the budget. The battery current is derived in §4.7. With a compliant 2S pack, USB-C advertises 1.5 A on battery while HAT_5V is idle.
- **Inrush:** with CdVdt = 1.8 nF the rising slew is 0.87 V/ms at 2.7 V and 1.09 V/ms at 12 V; take 0.92 V/ms at 5 V. A HAT with 100 µF bulk draws I = C·dV/dt = 100 µF × 920 V/s = **92 mA** for 5.4 ms; 470 µF draws 0.43 A, still under ILIM. The HAT standard should cap HAT bulk capacitance at 470 µF per rail.

### 4.7 Charger, battery and input path

- **Charger ([ADR 0014](../adr/0014-two-cell-battery.md)): BQ25798** (SLUSDV2C): VBUS 3.6–24 V, IVBUS ≤ 3.3 A, ISW ≤ 5 A, charge ≤ 5 A, battery discharge 6 A RMS continuous and 10 A for ≤ 1 s, IBAT_OCP 9.3 A minimum, BATFET 11 mΩ (§6.3, §6.5). 1.5 MHz with a 1 µH inductor (BOM line 40), SYS 5 × 10 µF + 0.1 µF. VREG 8.40 V for 4.2 V cells, up to 2 × 4.40 V for LiHV in 10 mV steps (ADR 0008); charge current per pack. Battery-only quiescent 17 µA typ (BATFET on, ADC off), 11 µA in ship mode, 0.5 µA in shutdown. OTG not used.
- **Pack:** a made-to-order 2S1P pack (a T1-038 exception) accepted against ADR 0014 item 2: ≥ 4.0 A continuous, PCM trip 4.0–5.0 A with cell balancing, contact interface ≥ 4.6 A per pole ([ADR 0020](../adr/0020-battery-connected-through-contacts.md) item 3), UN 38.3 (IEC 62133-2 for the Commercial edition), 4.2 V or LiHV cells. It connects through six spring contacts on the board (KYOCERA AVX 70-9258-001-120-006: P+ ×2, P− ×2, mid-cell tap, NTC, at 3.5 mm pitch with one empty position between P+ and the tap) pressing on recessed hard-gold pads of the pack's terminal board, with no lead or plug; a listener replaces the pack without a cable or a solder joint. The BQ28Z610-R1 reads both cells (VC2 at BAT+, VC1 at the tap) and the BQ25798 TS takes the pack NTC. No available pack meets the criteria; bring-up uses a bench supply or a protected 2S pack on the bench.
- **Full output budget on battery (BRD-050, ADR 0014).** Loads at VSYS = 6.6 V (3.3 V per cell), below which Blackbird OS sheds HAT and USB-C source load through the gauge:

  | Load | Output | Efficiency | From VSYS |
  |---|---|---|---|
  | TPS62903, HAT_5V + USB-C source | 5.1 V × 1.6 A = 8.16 W | 0.93 (est.) | 8.77 W |
  | System, screen on with CPU load, through the TPS62136 | 3.0 W (est.) | 0.92 (est.) | 3.26 W |
  | **Total** | | | **12.0 W → 1.82 A at 6.6 V** |

  Every element of the battery chain is sized for the worst continuous case of ≈ 3.2 A (ADR 0014): pack ≥ 4.0 A continuous (80 %), PCM trip 4.0–5.0 A, contact interface ≥ 4.6 A per pole (70 %; ADR 0020); on the board, two 6 A contacts per pole (33 % on the hotter contact, §4.7.1), the 5 A fuse (64 %, 0451005.MRL), the BQ25798 battery discharge rating 6 A (53 %; IBAT_OCP 9.3 A minimum), the 10 mΩ VSYS shunt (0.10 W) and the 3 mΩ gauge sense resistor (31 mW, 12 % of 0.25 W; [ADR 0017](../adr/0017-fuel-gauge-wiring-sense-resistor-and-configuration.md)). The 3.2 A design point is ADR 0014's and is kept on purpose: it sits above the ≈ 2.56 A this tree computes for the full budget with full-scale headphones (next item) and the 1.82 A without them, so the battery chain keeps margin for the system estimate (T1-026). The rows below quote both the 1.82 A full budget and the 3.2 A design point. Path resistance ≈ 65 mΩ (est.: BATFET 11 mΩ, fuse 12.5 mΩ cold, sense 3 mΩ, shunt 10 mΩ, ship FET 3.2 mΩ max, battery contacts ≈ 25 mΩ for both poles at end of life, **UNVERIFIED**) → ≈ 0.12 V and ≈ 0.22 W at 1.82 A, ≈ 0.21 V and ≈ 0.66 W at 3.2 A. The cell pair must hold ≈ 6.8 V under load for VSYS = 6.6 V.
- **Headphones on top of the full budget ([ADR 0015](../adr/0015-amplifier-rails-from-vsys.md), [ADR 0014](../adr/0014-two-cell-battery.md)).** The 3.0 W system term includes no full-scale headphone stage. At the full-scale balanced 32 Ω sine the −7 V rail draws 2.12 W from VSYS through the LMR33630C (simulated at VSYS 6.0 V, ≈ 288 mA average per rail); the +7 V rail on the TPS65131 boost from VSYS_LV draws 7 V × 0.288 A / 0.8 ≈ 2.52 W, ≈ 2.74 W from VSYS. Headphones ≈ 4.86 W from VSYS; everything together 8.77 + 3.26 + 4.86 ≈ **16.9 W → ≈ 2.56 A at 6.6 V**, inside the 3.2 A design point and the 5 A fuse. The pre-regulator carries (3.0 + 2.52) W / 3.8 V ≈ 1.45 A (36 % of 4 A). A fault that holds both LDO pairs at their maximum trip (≈ 0.65 A per rail: LMR33630C ≈ 5.9 W in, boost ≈ 6.2 W from VSYS) is not a continuous case; with everything else at full budget it would reach ≈ 4.2 A (84 % of the fuse), where the pack PCM (4.0–5.0 A) may act, as intended. No output limit follows from the battery (§4.11).
- **Storage and the off state ([ADR 0017](../adr/0017-fuel-gauge-wiring-sense-resistor-and-configuration.md)).** The gauge's PACK pin sits on the BQ25798 BAT node, on the switched side of the ship FET (BOM line 120); VC2, PBI, VC1 and the 3 mΩ sense resistor stay on the pack side. For storage and at a critical-battery power-off, Blackbird OS (no adapter present) sends gauge MAC 0x0010 twice and then sets BQ25798 SDRV_CTRL = 01 (shutdown mode, wake on adapter): **board drain ≈ 1 µA typical, 4.7 µA maximum** (gauge SHUTDOWN 0.5 / 2 µA, charger ISD_BAT 0.5 / 0.7 µA, ship FET IDSS ≤ 1 µA, PACK leakage ≤ 1 µA), against a target of ≤ 5 µA and a hard limit of 15 µA (ADR 0017 §1). Ship mode (SDRV_CTRL = 10) costs up to 20 µA and is not used for storage. With the T1 off but not in storage (ship FET on, charger idle), the gauge sits in SLEEP at ≈ 100 µA typical (≈ 0.74 mW at 7.4 V), plus RPACK(PD) (30–50 kΩ) if it is connected permanently (**UNVERIFIED**, ADR 0017 item 6).
- **Input limits.** BQ25798 IVBUS is rated 3.3 A and ISW 5 A (SLUSDV2C §6.3). IINLIM ≤ 2.0 A and VBUS × IINLIM ≤ 15 W keep IVBUS at 61 %. At VBUS ≤ 5.5 V IINDPM is 1.9 A, because the TPS2121 minimum is 1.94 A (§4.6); IINDPM regulates at or below its setting (1.80–1.96 A at 2.0 A, SLUSDV2C §6.5), so ≈ 1.86 A at most at 1.9 A (est.); 5 V charging input is 9.5 W. TPS2121 ILM maximum 2.95 A = 89 % of IVBUS. ISW ≤ 15 W × 0.9 / 6.0 V = 2.25 A (45 %). Charging a ≈ 1.5 Ah 2S pack at 0.5C is ≈ 0.75 A × 8.4 V ≈ 6.3 W, inside the 15 W cap with the system load.
- Input: PD sink at 9 V, 1.65–1.67 A (15 W, see input limits above), against ≈ 6.3 W + 1 W system needed for charging a 2S pack at 0.75 A (est.). TPS2121 conduction loss at 2 A input: 56 mΩ typ → 0.22 W; 100 mΩ maximum over −40 to 125 °C (SLVSEA3F §7.5) → 0.40 W, a 29 °C rise at RθJA 72.2 °C/W (JEDEC board; check in the board thermal model).
- TPS2121 OV1: R1 = 1.02 MΩ, R2 = 100 kΩ (1 %), VTRIP = VREF × (1 + R1/R2) = 1.06 × 11.2 = 11.9 V typ; 11.1–12.6 V over VREF 1.01–1.1 V and resistor tolerance: above a 9 V PD contract (9.45 V at +5 %) and below the BQ25798's 24 V operating maximum. OV2 (HAT input) is in §4.6.
- USB-C VBUS surge: TVS2200 (22 V flat clamp, 28.4 V max at 40 A 8/20 µs). The TPS2121 (24 V absolute maximum, OV1 at 11.9 V) sits between the connector and the BQ25798 (VBUS absolute maximum 30 V, SLUSDV2C §6.1). A 40 A surge clamp of 28.4 V exceeds the TPS2121 rating, so the TVS is sized for ESD and hot-plug ringing, not for an IEC 61000-4-5 surge (**risk**, §9).

### 4.7.1 Battery contacts

Six KYOCERA AVX **70-9258-001-120-006** spring contacts, two per power pole, one each for the mid-cell tap and the NTC ([ADR 0020](../adr/0020-battery-connected-through-contacts.md) item 2). Rating 6 A per contact (KYOCERA AVX TDS-BTB-0026 Rev 1; the rating's basis, temperature rise or contact resistance, is in product specification 201-01-252, not yet obtained: **UNVERIFIED**); working height 1.6–2.8 mm (drawing 70-9258-001-1X0-00XS Rev F sheet 2), used at 2.1 mm nominal, 1.8–2.4 mm with ± 0.3 mm assumed. The two contacts of a pole share the current with a factor k = 1.25 on the hotter one (assumption until CB-01, ADR 0020).

**BRD-049 check** (rule of §4.10: ≤ 70 % for connector contacts with all contacts loaded, the protecting limiter's worst-case trip ≤ 100 %):

| Case | Pole current | Hotter contact (× 1.25 / 2) | Use of 6 A | Rule | Verdict |
|---|---|---|---|---|---|
| Full output budget (§4.7) | 1.82 A | 1.14 A | 19 % | ≤ 70 % | OK |
| Worst continuous (headphones at full scale with the full budget) | 3.2 A | 2.0 A | **33 %** | ≤ 70 % | OK |
| PCM trip upper limit, fuse rating | 5.0 A | 3.1 A | **52 %** | trip ≤ 100 % | OK |
| ADR 0014 per-pole criterion | ≥ 4.6 A | pole rating 0.8 × 2 × 6 A = 9.6 A | 3.2 A = 33 % of 9.6 A | ≥ 4.6 A | OK |
| One contact of a pole not touching (fault, not a design case; arithmetic) | 3.2 A / 5.0 A | 3.2 A / 5.0 A | 53 % / 83 % | recorded only | Within the rating |

**Contact resistance and heat** (generic method §3.2), with an end-of-life resistance of ≤ 20 mΩ per contact (**UNVERIFIED** until 201-01-252 or CB-01) and a pole taken as 12.5 mΩ (two contacts with unequal sharing, ADR 0020 item 3):

| | 3.2 A (worst continuous) | 5.0 A (PCM trip time only) |
|---|---|---|
| Drop per pole | 40 mV | 63 mV |
| Drop, both poles | 80 mV (1.1 % of 7.4 V) | 125 mV |
| Loss per pole | 0.13 W | 0.31 W |
| Loss, four power contacts | ≈ 0.26 W | ≈ 0.63 W |
| Hotter contact | 0.08 W | 0.19 W |

- **Temperature rise: UNVERIFIED.** The contact's thermal resistance is not published; CB-02 measures contact and pad temperature at 3.2 A continuous and at 5 A for the PCM's trip time, against the pack's charge-temperature limit at the pocket. At ≤ 0.08 W each (3.2 A, est.) the contacts are not `Thermal = hot` parts under PCB-L-01, but they sit at the pack's terminal end, so their ≈ 0.26 W counts in the device's sustained budget (PCB-L-03), next to the fuse (0.13 W), ship FET (33 mW) and sense resistor (31 mW) on the same path.
- **Accuracy:** the coulomb counter sits on the board's 3 mΩ sense resistor, outside the contacts; cell voltages read ≤ 40 mV low per cell at 3.2 A and zero at rest; the contacts can only make charging stop short, never overcharge (ADR 0020).
- **Insertion:** with no adapter the BQ25798 is unpowered when the pack goes in, so the ship FET is off; it powers up from BATP and turns the ship FET on through SDRV's 100 nA charge pump, ≈ 0.3 V/ms on BAT and ≈ 30 mA inrush (est., SLUSDV2C §7.3.12). With an adapter present, the pack charges the BAT node (2 × 10 µF) through ≈ 0.1 Ω: ≈ 63 A peak, ≈ 2 µs, I²t ≈ 0.004 A²s (0.07 % of the fuse's 5.566 A²s melting I²t; est.); whether the pack PCM ignores that pulse is a pack-specification item (**UNVERIFIED**). BATP: 100 Ω in series and 47 nF to GND (SLUSDV2C Figure 8-2 note 2; BOM line 115). Ringing up to 2 × 8.8 V = 17.6 V stays under BAT and BATP's 20 V absolute maximum only at 88 %, so PCB-P-15 and CB-07 check the node, and a P+ TVS footprint (standoff ≥ 9 V, clamp < 20 V) is kept DNP (BOM line 142).
- **Removal under load:** at ≤ 8.8 V no sustained arc forms (gold's minimum arc voltage 15 V, generic method §4.4); with an adapter present the BQ25798 keeps SYS regulated and reports the missing battery.

### 4.8 LPDDR4X VDDQ (0.6 V)

- LPDDR4X needs a separate 0.6 V VDDQ rail: the Radxa ZERO 3W schematic table gives VDDQ 1.10 V and VDDQL 0.60 V for LPDDR4X, with a 0 Ω option (R122) that ties VCC0V6_DDR to VCC_DDR only for plain LPDDR4. HDG 1.1 confirms the two supplies, DDR_VDDQ 1.10 V and DDR_VDDQL 0.60 V (p. 23, Fig. 2-8; p. 40, Fig. 2-26), and gives no current.
- TPS7A1006 (SBVS314B): 0.6 V fixed, 300 mA, VIN from vcc_ddr (1.1 V), BIAS from vcc1v8_ddr (1.7–5.5 V), 70 mV maximum dropout at 300 mA (VOUT > 1.0 V; larger at 0.6 V, still inside the 0.5 V headroom).
- Dissipation at an estimated 0.2 A peak: (1.1 − 0.6) × 0.2 = 0.10 W; efficiency 0.6 / 1.1 = 55 % on a small rail, against about 35 % from a 1.8 V rail. The current figure is **UNVERIFIED**.
- **VDD1 always on.** VDD1 (1.8 V) and the TPS7A1006 BIAS sit on vcca1v8_pmu, which stays on in suspend, because vcc_1v8 (BUCK5) is off in suspend (`regulator-off-in-suspend` in `rk3566-rock-3c.dts`) while vcc_ddr and vcc0v6_ddr stay up for self-refresh (§6.5). Every RK3566 reference keeps the DRAM 1.8 V always on: ZERO 3W v1.12 ties VCC1V8_DDR to VCCA1V8_PMU through 0 Ω (R123), Quartz64-A v2.0 through 0.1 Ω (R3807), ROCK 3C v1.4 feeds it from a dedicated LDO enabled by VCC3V3_PMU. The T1 follows the ZERO 3W.

**LPDDR4X supplies at the memory and at the SoC** (Micron MT53E1G32D2FW, [ADR 0024](../adr/0024-lpddr4x-micron-mt53e1g32d2fw-with-cxmt-second-source-restated.md)):

| Supply | Memory pin | SoC pin | Need | Source | In suspend | Check |
|---|---|---|---|---|---|---|
| 1.8 V | VDD1 | — | LPDDR4X VDD1 1.8 V, window 1.70–1.95 V (Micron z42n Rev. C) | **vcc1v8_ddr = vcca1v8_pmu** through a 0.1 Ω link (BOM line 132) | on (LDO8 on in suspend) | 1.8 V nominal less the 10 mV link drop at 100 mA: 1.79 V, 90 mV over the 1.70 V minimum and 160 mV under 1.95 V; the RK809 LDO8 output tolerance is not read from the RK809 datasheet Rev 1.01 (**UNVERIFIED**) |
| 1.1 V | VDD2 | DDR_VDDQ (8 balls) | 1.10 V at the SoC with LPDDR4X (HDG p. 23); VDD2 window 1.06–1.17 V (z42n Rev. C) | vcc_ddr, RK809 BUCK3 | on | 0.8 V × (1 + 47 k / 120 k) = 1.113 V; VFB3 0.784–0.816 V (RK809 p. 17) and 1 % resistors → ≈ 1.083–1.143 V, inside VDD2 with 23 mV and 27 mV to spare; the RK3566 DC table gives 1.0–1.21 V for DDRPHY_VDDQ in LPDDR4 mode (RK3566 DS 1.1, Table 3-2) |
| 0.6 V | VDDQ | DDR_VDDQL (5 balls) | 0.54–0.66 V at the SoC (RK3566 DS 1.1 p. 52); memory VDDQ 0.57–0.65 V (z42n Rev. C) | vcc0v6_ddr, TPS7A1006 (VIN vcc_ddr, **BIAS vcc1v8_ddr**) | on | ±1.5 % over load, line and temperature (SBVS314B): 0.591–0.609 V, 21 mV and 41 mV to the VDDQ limits; BIAS ≥ VOUT + 1.05 V = 1.65 V met at 1.8 V; VIN − VOUT = 0.483 V at the vcc_ddr low corner, 17 mV under the 0.5 V of SBVS314B §9 (BOM §7 item 33) |

- **Order.** HDG 1.1 p. 34 brings VCCA1V8_PMU up before VCC_DDR, so VDD1 rises before VDD2 and VDDQ, the order LPDDR4-class parts ask for (JEDEC JESD209-4 not retrieved: **UNVERIFIED**); the RK809-5 OTP order is **UNVERIFIED** (§3).
- **Currents.** The Micron IDD tables are public (z42n pp. 50–57); their transcription into the VDD1 (§4.13) and VDDQ budgets is open (BOM §7 item 33). Until then the 100 mA VDD1 allowance and the 0.2 A VDDQ estimate are placeholders, to be checked on the BOM line 137 links.

### 4.9 Screen-off playback budget and runtime

| Block | Load at the rail | From the battery | Basis |
|---|---|---|---|
| SoC, LPDDR4X, eMMC, PMIC losses | — | 450–800 mW | **Est., UNVERIFIED** (no RK3566 measurement yet) |
| 2× CS43198 (VA, VCP, VD, VL, VP) | 52 mW | 65 mW | Table 3-17 + chain efficiency |
| Active MCLK oscillator | 47 mW | 56 mW | NDK catalog maximum at 3.1 V, LDO from VSYS_LV |
| MCLK dividers (ADR 0019) | 16 mW | ≈ 20 mW at AUDIO_2V2 | 8.9 mA at 1.8 V (typ Cpd, est.) |
| OPA1622, SE output (2 packages, 4 halves), quiescent, with the LT3045/LT3094 | 125 mW | 256 mW | 10.4 mA × 12 V at the amplifiers; (10.4 + 2.3) mA and (10.4 + 2.45) mA at ±7 V = 179 mW at the pre-rails; pre-rail converter η ≈ 70 % (**UNVERIFIED**) |
| Headphone load, 1 mW per channel | 2 mW | 4 mW | — |
| IMU, gauge, TCPC, charger | — | ≈ 5 mW (BQ25798 17 µA and BQ28Z610-R1 250 µA in normal mode at 7.4 V) | datasheets |
| Pre-regulator loss (TPS62136) | — | +8–14 % of everything above (η 0.88–0.92 at 0.1–0.4 A, est.) | est. |
| **Total** | — | **≈ 0.92–1.36 W** (est.) | — |

- Runtime, 90 % usable energy: the pack is made to order (ADR 0014) and its energy is not known yet. At 9.4 Wh, for comparison: **≈ 6.2–9.2 h** (est.). The core session runs ≈ 10.1–10.4 h typical with ADR 0012 (est.), above the 8 h warning of T1-039; the quoted pack should hold the largest energy the pocket allows (ADR 0014 item 2). The SoC estimate dominates (risk 1).
- The OPA1622 quiescent current (256 mW from the battery on the SE output) is the largest audio term. Only the selected output is enabled. The balanced output enables 8 halves: (20.8 + 2.3) mA and (20.8 + 2.45) mA at ±7 V = 324 mW at the pre-rails, **≈ 464 mW** from the battery (est.).
- Screen on at 200 nit adds about 0.25 W backlight + 0.05 W panel and touch + GPU/VOP (**UNVERIFIED**, est. 0.2 W).

### 4.10 Power margin check (BOM v1.2)

BRD-049 check of every rail, converter, connector and cable. Rule: continuous load ≤ 80 % of the rating for converters, regulators, switches and diodes (fuses ≤ 75 %), ≤ 70 % for connector contacts with all contacts loaded; the worst-case trip of the protecting limiter ≤ 100 % of the rating. Loads marked est. are estimates (T1-026). "Full" = the full output budget on battery, 1.82 A at VSYS 6.6 V; "worst case" = ADR 0014's 3.2 A design point (§4.7).

| Item | Rating (source) | Design load | Use | Worst-case ceiling | Verdict |
|---|---|---|---|---|---|
| USB-C receptacle VBUS (USB4105) | 5 A (GCT drawing) | 2.0 A in / 1.5 A out | 40 % | 2.95 A (TPS2121 ILM max) | OK |
| TPS2121 power mux | 4.5 A (SLVSEA3F §7.3) | 2.0 A (IINLIM; 1.9 A at 5 V) | 44 % | 2.95 A ILM = 66 % | OK (RILM 45.3 kΩ 0.1 %) |
| BQ25798 input | IVBUS 3.3 A (SLUSDV2C §6.3) | 2.0 A (IINLIM) | 61 % | ILM 2.95 A = 89 % | OK |
| BQ25798 SW output (VSYS on adapter) | ISW 5 A (§6.3) | 2.25 A (15 W input cap at VSYS 6.0 V) | 45 % | — | OK |
| Charger inductor XGL4015-102MEC (BOM line 40; 1 µH at 1.5 MHz) | Isat 7.3 A (30 % drop), 5.0 A (20 %); Irms 6.5 A (20 °C rise), 8.9 A (40 °C rise) (Coilcraft Document 1660-1, revised 02/19/26) | ≈ 3.5 A peak at the design point (est.); ≤ 2.25 A continuous (ISW on adapter) | 48 % of Isat; 35 % of Irms | 6.3 A peak at the 5 A ISW rating (D = 0.5, L − 20 %) = 86 % of Isat; 5 A continuous = 77 % of Irms | OK (≤ 100 % limiter rule; the 5 A point is the charger's rating, not a current the design commands) |
| BQ25798 battery discharge | 6 A RMS continuous, 10 A ≤ 1 s, IBAT_OCP 9.3 A min (SLUSDV2C §6.3, §6.5) | 3.2 A worst case (1.82 A full) | 53 % (30 %) | 9.3 A OCP | OK |
| Battery fuse 0451005.MRL (NANO2) | 5 A | 3.2 A worst case (1.82 A full budget) | 64 % (36 %) | pack PCM trip 4.0–5.0 A | OK (≤ 75 %) |
| Battery contacts, 2 × KYOCERA AVX 70-9258-001-120-006 per power pole (ADR 0020) | 6 A per contact (TDS-BTB-0026 Rev 1; basis **UNVERIFIED**, spec 201-01-252) | 3.2 A worst case → 2.0 A on the hotter contact, k = 1.25 assumed (1.82 A full → 1.14 A) | 33 % (19 %) | 5 A fuse / PCM trip → 3.1 A = 52 % (≤ 100 % trip rule) | OK (≤ 70 %; §4.7.1) |
| Pack (made-to-order 2S1P) | ≥ 4.0 A continuous (ADR 0014 item 2 criterion) | 3.2 A worst case | ≤ 80 % | PCM trip 4.0–5.0 A | OK by the criterion; no pack built yet |
| VSYS INA236 shunt 10 mΩ | ≥ 1 W required | 33 mW at 1.82 A; 0.10 W at 3.2 A | 3 % (10 %) | 0.36 W at 6 A | OK |
| Gauge sense WSL12063L000FEA 3 mΩ (ADR 0017) | 0.25 W at 70 °C (Vishay 30100) | 31 mW at 3.2 A | 12 % | 75 mW at 5 A = 30 % | OK |
| VSYS_LV pre-regulator TPS62136 | 4 A; high-side limit 4.8 / 5.6 / 6.5 A; VIN ≤ 17 V (SLVSDV2) | 1.6 A continuous, 2 A peak (est.); ≈ 1.45 A with full-scale headphones and a 3 W system; ≈ 2.2 A = 55 % with the vcc1v8_wl buck, the MCLK dividers and the haptic term (est., an upper bound: it includes 0.29 A for an NFC reader the board does not fit) | 36–55 % | VIN ≤ 9.9 V (VSYS OVP) = 58 % of 17 V | OK; loop: 49° phase margin at VSYS 6.0 V, 54° at 8.8 V (TI model, [VSYS buck and MaskROM simulations](../../studies/README.md)) |
| Pre-regulator inductor XGL4020-152MEC | Isat 7.5 A (30 % drop), 5.3 A (20 %); Irms 8.0 A (20 °C) (Doc 1529) | **3.03 A peak at 2.0 A**, VSYS 9.9 V, L −20 % (ΔIL = 250 ns × VIN / L = 2.06 A; TI model agrees) | 40 % of 7.5 A; switch peak 63 % of the 4.8 A minimum limit | 6.5 A maximum limit < 7.5 A | OK. If the system peak (2.0 A) and the radio calibration peak (0.59 A at the buck input) coincide: ≤ 3.62 A = 75 % of the 4.8 A minimum high-side limit (≈ 0.1 A more with the haptic term, est.), a transient of estimated peaks inside the ≤ 100 % limiter rule |
| vcc3v3_sys buck TPS62827 | 4 A; high-side limit 4.8 / 5.6 / 6.4 A (SLVSEF9I p. 6) | ≈ 2.45 A peak (est., §3) | **61 %** | inductor peak 2.45 + 0.21 A (half of 0.42 A ripple at VIN 3.8 V) = 2.66 A = 55 % of the 4.8 A minimum limit | OK; the 3 A TPS62826 would be 82 % (fails the 80 % rule) |
| vcc3v3_sys inductor XGL4015-471MEC (BOM line 106) | Isat 10.5 A (30 % drop), 7.3 A (20 %); Irms 9.6 A (20 °C rise) (Coilcraft Document 1660-1, revised 02/19/26) | 2.66 A peak; ≈ 2.45 A (est., §3) | 25 % of Isat; 26 % of Irms | ILIM max 6.4 A = 61 % of Isat (88 % of the 20 % figure) | OK (≤ 100 % limiter rule) |
| TPS62870Z4 vdd_cpu (ADR 0026) | 6 A (SLVSGC5E p. 1); high-side limit 14 A maximum (p. 11); VIN 6 V recommended maximum | 3 A (est.); 4.8 A worst-case step | 50 % (80 % at the worst-case step); VIN 63 % | peak at the 1.1 V cap for a 4.8 A release 1.149 V, 51 mV under the 1.2 V SoC absolute maximum (ADR 0026 item 4) | OK |
| vdd_cpu inductor XEL4012-920NEC | Isat 24 A at 25 °C (SLVSGC5E Table 9-2) | 3 A | — | 16.6 A worst-case limiter trip (14 A + VIN / L × 50 ns at L − 20 %) = 69 % of Isat | OK (≤ 100 % limiter rule) |
| RK809 BUCK1–5 | 2.5 / 2.5 / 1.5 / 1.5 / 2.5 A (RK809 DC table) | play 0.1–0.3 A; peaks **UNVERIFIED** | — | — | Open: measure on a reference board |
| RK809 LDO4 FP_VCI | 100 mA design (tables disagree, 100/400 mA) | panel VCI (spec gives no current) | — | no LDO4 trip value in the datasheet; the TPS22945 behind it limits at 100–200 mA (≤ 0.2 A ceiling) | Open with the panel current |
| RK809 SWOUT2 (SWOUT1 unused) | 3 A (designed to 1.5 A) | 0.2 A (est.) | 13 % | — | OK |
| TPS22916C vcc3v3_wl | 2 A (SLVSDO5F §6.1) | 0.24 A typical, 1.05 A peak | 12 % / 53 % | ≤ 158 mV drop at the peak (150 mΩ maximum) | OK |
| TPS7A1006 vcc0v6_ddr | 0.3 A | 0.2 A (est., **UNVERIFIED**) | 67 % | — | OK pending the IDD transcription (§4.8) |
| TPS62826 vcc1v8_wl | 3 A; ILIM ≥ 3.7 A (SLVSEF9I) | 0.39 A typical, 1.05 A peak | 13 % / 35 % | inductor peak 1.51 A = 41 % of ILIM min | OK |
| vcc1v8_wl inductor XGL4015-471MEC (BOM line 130) | Isat 10.5 A (30 % drop), 7.3 A (20 %); Irms 9.6 A (20 °C rise) (Coilcraft Document 1660-1, revised 02/19/26) | 1.51 A peak; 1.05 A design peak load | 14 % of Isat; 11 % of Irms | ILIM max 5.0 A = 48 % of Isat (68 % of the 20 % figure) | OK |
| RK809 LDO8 vcca1v8_pmu | 400 mA (VIN 3.6 V) / 200 mA (VIN 2 V) (RK809 p. 18) | ≈ 157 mA (est., §4.13) | 39 % / 79 % | — | OK on either figure; measure (BOM §7 item 35) |
| Block measurement links (§4.12) | WSL1206 0.25 W; 0603 thick film 0.1 W (Yageo RC/RL, **UNVERIFIED**, data sheet not read) | per §4.12 | ≤ 18 % | — | OK |
| TPS22916C load switches | 2 A | ≤ 0.08 A | ≤ 4 % | — | OK |
| Faceplate rail switches: TPS22950 FP_3V3; TPS22945 FP_1V8, MIC_1V8, FP_VCI | limits 0.22–0.38 A; 100–200 mA | 200 / 100 / 20 / 100 mA budgets | at or below each minimum limit | maxima 0.38 A = 96 % of 0.4 A; 0.2 A = 100 % of 0.2 A (faceplate interface v1 ceilings, per FH35C contact 0.2 A) | OK; TPS22945 limit at 1.8 V and 2.8 V **UNVERIFIED** |
| TPS62840 AUDIO_2V2 | 0.75 A | 25 mA | 3 % | — | OK |
| TPS7A2018 ×3, TPS7A2031 | 0.3 A | 7.8 / 8.9 / 15 mA | ≤ 5 % | — | OK |
| SN74AUC1G74 ×2 | ±20 mA continuous output, IOH/IOL 8 mA at 1.65 V (SCES537D p. 3) | Q into ≤ 15 pF at 22.5792 / 24.576 MHz | — | VI 3.1 V oscillator ≤ 3.6 V rating (simulated peak 3.146 V) | OK (ADR 0019) |
| TPS65131 +7 V boost (boost half only) | switch limit 1.8 A min | 433 mA rail peak (full-scale sine) | 56–78 % in operation (simulated, [output-stage simulation](../../studies/spice/output-stage/README.md)) | ≈ 99 % at the positive LDO pair's maximum trip (0.65 A, worst-case parameters) | OK by the ≤ 100 % limiter rule; bench confirmation before freeze ([ADR 0015](../adr/0015-amplifier-rails-from-vsys.md)) |
| LMR33630C −7 V inverting buck-boost | high-side 3.85 A min, valley 2.9 A min; VIN−VOUT 36 V recommended (SNVSAN3F) | 1.80 A inductor peak at the full-scale sine; 2.13 A (valley 1.39 A) at the 0.78 A LDO-limit case (TI model, VSYS 6.0 V) | 47 % / 55 % of high-side; 48 % of valley; 17.1 V = 48 % of 36 V | Eq. 6 cross-check ≤ 63 % | OK |
| LMR33630C inductor XGL4020-222MEC | Isat 6.2 A (30 % drop), 4.4 A (20 %); Irms 6.7 A (20 °C) | 1.80 / 2.13 A peak | 29 % / 34 % of 6.2 A | 5.05 A maximum high-side limit < 6.2 A | OK |
| 2 × LT3045 HPA_P6V0 | 0.5 A per device | 165 mA per device continuous (330 mA model average / 2) | 33 % | 315 mA per device at the maximum trip = 63 %; pair limit 516–631 mA, +13 % over the 457 mA design peak | OK |
| 2 × LT3094 HPA_N6V0 | 0.5 A per device | 165 mA per device | 33 % | 323 mA = 65 %; pair limit 519–646 mA, +14 % | OK |
| TPS61160 backlight | switch ≥ 0.56 A | 0.44 A peak (16.5 V string, 60 mA, 22 µH) | 79 % | open string ≤ 27 V = 90 % of the FH35C's 30 V | OK; strings above 18 V derate (§4.5) |
| Backlight inductor XFL3012-223MEC (BOM line 52) | Isat 0.45 A (20 % drop), 0.52 A (30 %); Irms 0.58 A (Document 747-1) | 0.44 A peak | just under the 20 % Isat | inductance −20 % at the peak: 77 mA available at a 16.5 V string (§4.5) | OK to a 16.5 V string |
| PMEG6010CEH rectifier | 1 A, 60 V | 0.06 A avg, ≤ 27 V (open-LED threshold maximum) | 6 % / 45 % | — | OK |
| TPS62903 5.1 V buck | 3 A; high-side limit 4.0 / 4.6 / 5.5 A (SLVSES3A §6.5) | 1.6 A | 53 % | 2.520 A at eFuse #D's maximum trip = 84 % in any single fault; 3.96 A (99 % of the minimum limit) only with #D failed short and both ports at their maximum (§4.6) | OK |
| 5.1 V buck inductor XGL4015-102MEC (BOM line 92) | Isat 7.3 A (30 % drop), 5.0 A (20 %); Irms 6.5 A (20 °C rise) (Coilcraft Document 1660-1, revised 02/19/26) | 2.14 A peak at 1.6 A, VIN 8.8 V | 29 % of Isat; 25 % of Irms | ≈ 5.7 A maximum dynamic limit = 78 % of Isat | OK |
| TPS259470 eFuses #A, #C, #D | 5.5 A switch | 1.5 / 1.5 / 1.6 A | 27 % / 27 % / 29 % | 1.981 A (#A, #C) = 36 %; 2.520 A (#D) = 46 % | OK |
| DF40C-50, `VBUS` (board net `HAT_5V`; interface v2 §5.1, HAT flat cable spec) | 15 × 0.3 A (DF40 catalog Jan. 2025 p. 5) | 3.0 A (interface rating) | 67 % | the T1's trips 1.981 A out (eFuse #A) = 44 %, 2.95 A in (TPS2121 IN2) = 66 %; interface ceiling 4.5 A = 100 % | OK (BRD-049: ≤ 70 % / ≤ 100 %). The 2.95 A input trip needs 15 contacts per rail under the 70 % rule, so the board keeps the DF40C-50 (maintainer decision 2026-10-28): the 40-position part would need the HAT sink capped near 2 A in hardware, cutting charging from a source HAT from about 15 W to about 10 W |
| DF40C-50, `GND` (power return) | 15 × 0.3 A, plus 5 pair grounds | 3.0 A | 67 % | 2.95 A = 66 %; ceiling 4.5 A = 100 % | OK |
| HAT flat cable (FPC) power conductors | sized per IPC-2152 for ≤ 10 °C rise | 3.0 A `VBUS` and return | — | 4.5 A interface ceiling | Requirement for the FPC drawing (HAT flat cable spec; widths **UNVERIFIED**) |
| HAT pogo contacts (device-side piece, Mill-Max 0965 or Harwin P70-1000045R; interface v2 §5.1: `VBUS` ×4, return ×4) | 2.0 A per contact | 3.0 A | 38 %; 50 % with one contact open | 4.5 A ceiling = 56 %; 75 % with one contact open | OK. The `VBUS` TVS sits on the device-side piece at the field |
| Faceplate FH35C contacts | 0.2 A, 0.14 A all loaded | FP_VCI 0.1 A ×1; FP_3V3 ≈ 0.08 A ×2; BL 60 mA; LED ≤ 17.5 mA | ≤ 71 % of the derated figure | — | OK |
| LP5521 outputs / LED | 25.5 mA; LED IF 25 mA | 17.5 mA DT cap (the LP5521's VSAT is specified at 17.5 mA, SNVS441I p. 7) | 69 % / 70 % | — | OK |

### 4.10.1 Headphone stage margin

Simulated in the [output-stage simulation](../../studies/spice/output-stage/README.md) ([ADR 0015](../adr/0015-amplifier-rails-from-vsys.md)). The full-scale sine into balanced 32 Ω, both channels, makes each pre-rail draw a full-wave rectified current: **433 mA peak** (33 mA + 400 mA × \|sin\|), ≈ 288 mA average; the converters follow the peak. The design peak at the LDO outputs is 457 mA (OPA1622 clip point, 2 channels in phase plus quiescent).

| Item | Rating (source) | Load | Use | Verdict |
|---|---|---|---|---|
| LMR33630C −7 V switch (high side) | 3.85 A min (SNVSAN3F) | 1.80 A peak at the sine; 2.13 A at the 0.78 A LDO-limit case (TI model, VSYS 6.0 V) | **47 % / 55 %** | OK |
| LMR33630C valley | 2.9 A min | 1.39 A (limit case) | 48 % | OK |
| LMR33630C VIN − VOUT | 36 V recommended, 38 V absolute | 9.9 + 7.24 = 17.1 V | 48 % / 45 % | OK |
| XGL4020-222MEC | 6.2 A (30 % drop) | 1.80 / 2.13 A | 29 % / 34 % | OK |
| TPS65131 boost switch (+7 V, VIN 3.8 V) | 1.8 A min | 433 mA rail peak; 0.65 A at the positive pair's maximum trip | **56–78 %**; **≈ 99 %** at the trip (worst-case parameters; ≈ 90 % typical) | OK by the ≤ 100 % limiter rule; bench item |
| TPS65131 boost inductor DFE252012F-4R7M (BOM line 23) | 2.1 A (ΔL/L −30 %) | near −30 % inductance at the boost's limiting case | — | Bench item with the boost (BOM D31) |
| TPS65131 boost rectifier PMEG2010AEH (BOM line 24) | 1 A, 20 V (listing) | 288 mA average; ≤ 7 V reverse | 29 % | OK |
| 2 × LT3045 / 2 × LT3094 | 500 mA per device | 165 mA per device continuous; 315 / 323 mA at the maximum trip | 33 %; 63 % / 65 % | OK |
| LDO headroom at the peak, worst corner | ≤ 350 mV maximum dropout | 0.50 V (positive) / 0.65 V (negative) | +0.15 / +0.30 V | OK |
| −7 V ripple | — | 6 mVpp at 2.1 MHz; ≈ 2 µVpp after the LDOs (≈ 68–72 dB) | — | OK |

- The TPS65131 inverter half is not used: the simulation gives 1.82 A = 101 % of its minimum switch limit even at 3.8 V in (§4.2).
- Bench items: LMR33630C PFM bursts at idle, its heat (0.4–0.9 W est. at 0.78 A), LDO current sharing (BOM §7 items 29–30).

### 4.11 Headphone output and the battery

The battery imposes no headphone output ceiling ([ADR 0014](../adr/0014-two-cell-battery.md) item 3): with a compliant 2S pack the full output budget is available on battery, and the combined case of full-scale headphones with the full HAT and USB-C load is covered by the battery path (§4.7). The only limits are safety limits, documented and visible (BRD-049, T1-045). Bring-up runs on a bench supply or a protected 2S pack on the bench, sized for the load.

### 4.12 Block measurement links and current monitors

Rule (feature blocks G12, RFC 0011 rule 3): one link per block supply, on the block side of its switch or at the input of the block's own regulator; the link's own pads are its Kelvin points ([ADR 0028](../adr/0028-flying-probe-targets-on-passive-pads.md); BOM line 137); a shunt in `full`, 0 Ω in `production` (the H5 positions keep their 5 mΩ, BOM line 137). Classes: **H5** WSL12065L000FEA 5 mΩ 1206; **H20** WSL1206R0200FEA 20 mΩ 1206; **M** RL0603FR-070R1L 0.1 Ω 0603; **L1** RC0603FR-071RL 1.0 Ω; **L10** RC0603FR-0710RL 10 Ω. Where a regulator's feedback can be taken on the load side of its link (RK809 FB1, FB3; TPS62826 FB), it is, so the drop is regulated out. Currents marked est. come from §3; drop and power are I × R and I² × R.

| # | Block | Position | Class | Design current | Drop | Dissipation |
|---|---|---|---|---|---|---|
| 1 | `blk.vdd-cpu` | vdd_cpu, TPS62870Z4 output before the SoC bulk capacitors, inside the differential sense loop (ADR 0026 item 5) | H5 | 3 A (est.) | 15 mV, regulated out (VOSNS senses at the SoC) | 45 mW (18 %) |
| 2 | `blk.soc` | vdd_logic, BUCK1 output | H5 | 2.5 A rating (0.3 A play) | 12.5 mV, inside FB1 | 31 mW (13 %) |
| 3 | `blk.lpddr4x` | vcc_ddr, BUCK3 output | H5 | 1.5 A rating | 7.5 mV, inside the FB3 divider | 11 mW |
| 4 | `blk.pwr-3v3-sys` | vcc3v3_sys, TPS62827 output | H5 | 2.45 A peak (est.) | 12 mV | 30 mW (12 %) |
| 5 | `blk.pwr-vsys-lv` | VSYS_LV, TPS62136 output (G11) | H5 | 2.1 A continuous, 2.9 A peak (est., upper bounds, §3) | 14.5 mV (0.4 %) | 42 mW (17 %) |
| 6 | `blk.lpddr4x` | vcc0v6_ddr | H20 | 0.2 A (est.) | 4 mV (0.7 %) | 0.8 mW |
| 7–8 | `blk.hpa-se` | HPA_P6V0 and HPA_N6V0, SE branch, before the group's local capacitors | H20 | ≤ 0.46 A peak | ≤ 9 mV (0.15 %) | ≤ 4 mW |
| 9–10 | `blk.hpa-bal` | HPA_P6V0 and HPA_N6V0, balanced branch | H20 | 0.457 A peak, 0.275 A average | 9 mV peak | 1.5 mW average |
| 11 | `blk.radio` | vcc3v3_wl (AVDD33), at the TPS22916C output | H20 | 1.05 A peak, 0.24 A typical | 21 mV peak (0.6 %) | 22 mW peak |
| 12 | `blk.radio` | vcc1v8_wl (AVDD18), inside the TPS62826 feedback | H20 | 1.05 A peak, 0.39 A typical | regulated out | 22 mW peak |
| 13 | `blk.lpddr4x` | vcc1v8_ddr (VDD1, BIAS) | M | 0.1 A (est.) | 10 mV (0.6 %) | 1 mW |
| 14 | `blk.emmc` | VCC branch of vcc3v3_sys | M | 0.25 A (est.) | 25 mV (0.8 %) | 6 mW |
| 15 | `blk.emmc` | VCCQ branch of vcc_1v8 | M | 0.1 A (est.) | 10 mV (0.6 %) | 1 mW |
| 16 | `blk.microsd` | vcc3v3_sd | M | 0.2 A | 20 mV (0.6 %) | 4 mW |
| 17 | `blk.speaker` | MAX98357A VDD (VSYS_LV branch) | M | 0.3 A peak (est.) | 30 mV (0.8 %) | 9 mW |
| 19 | `blk.haptics` | DRV2605L VDD | M | 0.1 A (est.) | 10 mV | 1 mW |
| 20 | `blk.tpm` | VDD (vcca1v8_pmu branch) | M | 30 mA (est.) | 3 mV | — |
| 21 | `blk.rp2354` | RP_3V3 | M | 50 mA (est.) | 5 mV | — |
| 22 | `blk.status-led` | LP5521 VDD (VSYS_LV branch) | M | 0.1 A (est.) | 10 mV | 1 mW |
| 23 | `blk.fp-connector` | FP_3V3 | M | 80 mA | 8 mV | — |
| 24 | `blk.fp-display` | FP_VCI (LDO4 output) | M | 0.1 A design | 10 mV (0.4 %) | 1 mW |
| 25 | `blk.audio-supply` | DAC_DIG_1V8 | L1 | 13.2 mA | 13 mV (0.7 %) | — |
| 26 | `blk.audio-supply` | AUDIO_2V2 (TPS62840 output, both VA LDO inputs and the MCLK_1V8 LDO) | L1 | 25 mA | 25 mV (1.1 %) | — |
| 27 | `blk.mclk` | TPS7A2031 input (VSYS_LV branch) | L1 | 15 mA | 15 mV | — |
| 28–29 | `blk.dac-l`, `blk.dac-r` | each VA LDO input | L1 | 7.8 mA | 8 mV | — |
| 30 | `blk.rp2354` | RP_IOVDD_1V8 | L1 | ≤ 10 mA (est.) | ≤ 10 mV | — |
| 31 | `blk.fp-connector` | FP_1V8 | L1 | 5 mA | 5 mV | — |
| 32 | `blk.imu` | VDD + VDDIO (vcca1v8_pmu branch) | L10 | 0.65 mA | 6.5 mV | — |
| 33 | `blk.nfc-tag` | VCC (vcca1v8_pmu branch) | L10 | ≤ 1 mA (est., **UNVERIFIED**) | ≤ 10 mV | — |
| 34–35 | `blk.mic-main`, `blk.mic-ambient` | each MIC_1V8 branch (G10): #34 the faceplate microphone (rail `MIC_1V8_FP`, contact 40), #35 the ambient microphone, after its TPS22916C privacy interlock (ON = FP_3V3, BRD-027; net `MIC_AMB_SW`) | L10 | ≤ 1 mA (est.) | ≤ 10 mV | — |
| 36 | `blk.mclk` | MCLK_1V8 LDO input (AUDIO_2V2 branch, after link 26) | L1 | 8.9 mA | 9 mV (0.4 %) | — |

Number 18 is not assigned. The DAC VP pair (0.06 mA) and the always-on logic (expander, EEPROM, gates) have no link: they are read through vcca1v8_pmu or not attributed. Blocks without a row share a parent's link.

**INA236 positions (G11)**, I2C1 at 1.8 V, BOM lines 54 and 136. Debian enables the INA236 through the IIO `ina2xx-adc` driver (`CONFIG_INA2XX_ADC=m`, compatible `ti,ina236`), while the hwmon INA2xx/INA238 drivers are off.

| Address | Channel | Position | Shunt | Full scale (81.92 mV) | Design load |
|---|---|---|---|---|---|
| 0x40 | VSYS | BQ25798 SYS output | 10 mΩ | 8.2 A | 1.82 A full budget; 3.2 A design point (ADR 0014) |
| 0x41 | Audio, VSYS_LV side | dedicated VSYS_LV branch to the TPS65131, TPS62840, TPS7A2031 and DAC_VP switch | 20 mΩ | 4.1 A | ≈ 0.71 A at the full-scale sine, ≈ 1.5 A at the positive LDO pair's maximum trip (est.) |
| 0x49 | Display | TPS61160 VIN; INA236B, A0 = VS (BOM line 54) | 100 mΩ | 0.82 A | 0.33 A |
| 0x43 | HAT | 5.1 V buck input | 20 mΩ | 4.1 A | ≈ 1.3 A |
| 0x48 | Audio, VSYS side | LMR33630C VIN | 20 mΩ | 4.1 A | 0.35 A sine, ≈ 1.0 A LDO-trip case |

Rail names of the measured branches in the schematic (`blk.current-monitors`): `VSYS_SRC` is the BQ25798 SYS node, the supply side of the 0x40 shunt, whose load side is `VSYS`; the load sides of the other shunts are `VSYS_LV_AUDIO` (0x41), `VSYS_LV_BL` (0x49), `VSYS_P5V1` (0x43) and `VSYS_AUDIO` (0x48). Each feeds only the consumers named in its row.

### 4.13 vcca1v8_pmu budget

RK809 LDO8 from VCC7 = vcc3v3_sys. The DC table gives 400 mA at VIN 3.6 V / VOUT 3.3 V and 200 mA at VIN 2 V / VOUT 1.8 V (RK809 Rev 1.01 p. 18); the T1's 3.3 V in, 1.8 V out is not tabulated, so both figures are checked.

| Load | Current | Basis |
|---|---|---|
| SoC PMU domain (PMUIO2 IO, PMUPLL, VCCA1V8_PMU analog) | 20 mA | est.; Rockchip's power report not retrieved (HDG p. 41) |
| LPDDR4X VDD1 (vcc1v8_ddr) | 100 mA | allowance, **UNVERIFIED** |
| TPS7A1006 BIAS | 0.06 mA | SBVS314B (60 µA max at 300 mA) |
| TPM SLB9673 | 30 mA | allowance, **UNVERIFIED** |
| Board EEPROM (write) | 3 mA | est. |
| I2C2 pull-ups, 2 × 2.2 kΩ, both lines low | 1.6 mA | 1.8 V / 2.2 kΩ × 2 |
| NFC tag VCC (NT3H2111) | ≤ 2 mA | est., **UNVERIFIED** |
| IMU, gyroscope and accelerometer | 0.65 mA | DS13510 Table 4 |
| TCA6416A VCCI, TPS3808, three LVC gates, SN74LVC2G66, LP5521 EN | < 0.1 mA | µA-class supply currents (datasheets) |
| **Total** | **≈ 157 mA** | 39 % of 400 mA, 79 % of 200 mA |

VDD1 dominates and is the least known. If the BOM line 137 link (0.1 Ω, 10 mV at 100 mA) shows more, fit the DNP TPS7A2018 (BOM line 132) and remove the link.

## 5. Power-gating map

Default state is the state with no software running (pull resistors). "SoC GPIO" means a RK3566 GPIO; the balls and their domains are in [pinout v1](pinout.md) §3 (1.8 V unless noted).

| Block | Rail(s) | Switch / enable | Control | Default | Discharge | Notes |
|---|---|---|---|---|---|---|
| DAC digital (both) | DAC_DIG_1V8 | TPS22916C | SoC GPIO `DAC_DIG_EN` | off (pull-down) | QOD in TPS22916C (150 Ω) | Park I2S lines low before removal (back-powering). The I2C2 branch to both DACs passes an SN74LVC2G66 whose controls are DAC_DIG_1V8 itself (G2); `DAC_INT` pull-up on DAC_DIG_1V8 |
| DAC VP (both) | DAC_VP | TPS22916C | SoC GPIO `DAC_VP_EN` | off | QOD | VP first on, last off |
| DAC analog + clocks | AUDIO_2V2, DACx_VA, MCLK_3V1 | TPS62840 EN, TPS7A2018 EN, TPS7A2031 EN | SoC GPIO `AUDIO_LN_EN` | off | TPS7A20 smart pulldown, TPS62840 active discharge | The TPS7A2031 EN is `AUDIO_LN_EN` AND DAC_DIG_1V8 (SN74LVC1G57 on vcca1v8_pmu, G3), so MCLK cannot drive an unpowered XTI. MCLK_1V8 (dividers) EN = DAC_DIG_1V8 directly (ADR 0019) |
| MCLK family select | NSC5083D ×2 (NZ2520SDA family, 45.1584 / 49.152 MHz) | ST pin (tri-state) | `MCLK441_EN`, `MCLK48_EN` on native 3.3 V balls GPIO4_C2, GPIO4_C3 (VCCIO7, pinout v1), 0 Ω series footprints | both standby (pull-down on each ST pin; an open ST enables the output) | — | Never both enabled. ST rating at 3.3 V drive into a 3.1 V or unpowered oscillator **UNVERIFIED** (pinout O11) |
| MCLK dividers | MCLK_1V8, 2× SN74AUC1G74 | CLR̅ | `MCLK_DIV_RUN` (GPIO4_C4, pinout v1 §3) | held (100 kΩ pull-down) | — | ADR 0019 decision 6: CLR̅ low before the rails rise, released while the oscillator net is low, before ST rises |
| HP amp rails | AUDIO_P7V0/N7V0, HPA_P6V0/N6V0 | TPS65131 ENP (ENN, PSN tied to GND); LMR33630C EN through a level shifter (DMG1012T + DMP3099L, SNVA856B Figure 7-1); 2 × LT3045 and 2 × LT3094 EN/UV | `HPA_RAIL_EN` (both pre-rail converters), then `HPA_LDO_EN` (all four LDOs) **≥ 10 ms later**, 3.3 V logic (EN/UV thresholds 1.24 V and +1.26 V; GPIO4_C5, GPIO4_C6 on VCCIO7, pinout v1) | off | — | Symmetric ramp from equal SET networks, ≈ 65 ms (§4.2, OPA1622 §7.4.2) |
| HP amp outputs | per package | OPA1622 EN (×6: 2 SE, 4 balanced) | SoC GPIO `HPA_SE_EN`, `HPA_BAL_EN` | low (shutdown, 5 µA/ch) | — | EN low during rail ramps; no battery ceiling (§4.11) |
| Speaker amp | VSYS_LV | MAX98357A SD_MODE | SoC GPIO `SPK_SD_MODE` (GPIO3_A6, 3.3 V, through the 634 kΩ select resistor) | shutdown | — | Device shutdown, no extra switch |
| Microphones + privacy LED | MIC_1V8 | TPS22945 (current limit 100–200 mA) | SoC GPIO `MIC_EN` | off | 10 kΩ discharge resistor | On the touch faceplate, MIC_1V8 feeds the microphone through a TPS22916C enabled by FP_3V3, and that switch's output drives the LED gate: no microphone power while the indicator's supply is off (BRD-027) |
| Faceplate logic | FP_VCI, FP_3V3, FP_1V8 | RK809 LDO4 → TPS22945; TPS22950 (FP_3V3); TPS22945 (FP_1V8) | RK809 I2C, expander `FP_IO_EN` (P00), which also switches FP_VCI at the connector | off | 10 kΩ discharge resistors (TPS22945); TPS22950 QOD | Panel and touch reset low first. The TPS22945 has no output discharge and no reverse blocking (SLVS832D §9.1.3), so each switch opens before its source rail goes down (FP_VCI before LDO4; FP_1V8 and MIC_1V8 before vcc_1v8 in suspend). FP_VCI's switch exists because the RK809 datasheet states no LDO4 trip value and the RK809-5's OTP start-up state of LDO4 is unknown. Off in suspend by default (decision 2026-10-24); the expander holds `FP_IO_EN`, so FP_3V3 can stay on for a faceplate wake (`FP_HID_INT_N`, PMUIO1); FP_1V8 follows vcc_1v8 |
| Backlight | BL_LEDA | TPS61160 CTRL | SoC PWM `BL_PWM` | off (1 µA) | — | ALS-driven |
| Status LED (RGB) | LED_R/G/B | LP5521 CHIP_EN bit, charge pump in power-save | I2C2 (`leds-lp5521`) | standby (1 µA, EN high, CHIP_EN = 0) | — | EN tied to vcca1v8_pmu; works with the screen off and in suspend if the driver keeps it on |
| Wi-Fi/BT | vcc3v3_wl, vcc1v8_wl | TPS22916C; TPS62826 EN on vcc3v3_wl | expander P06 `WL_PWR_EN` (holds through suspend) | off | TPS22916C QOD, TPS62826 output discharge (the 1 kΩ DNP footprint of G13 stays a spare) | Plus module PDn. VIO and SD_VIO on vcc_1v8 (VCCIO4, pinout v1); sequencing between AVDD33, AVDD18 and VIO **UNVERIFIED** (datasheet), GPIO-EN option DNP. Off in suspend by default (decision 2026-10-24); on in suspend only while item tracking is enabled, with vcc_1v8 kept on; `WL_PDN` held through suspend by expander P07 through an SN74AXC1T45 (`WL_PD_HOLD_N`, pinout v1 §3) |
| IMU, TPM, NFC tag | vcca1v8_pmu | none (always on) | — | on | — | Low-power modes by software; measured by their links (§4.12) |
| Haptics | vcc3v3_sys | DRV2605L EN | expander `HAPTIC_EN` | off (pull-down) | — | G20 |
| Cover detect (should, BOM line 143) | vcc3v3_pmu | — | GPIO0_A6 input (PMUIO1, 3.3 V) | pull-up | — | 100 kΩ to vcc3v3_pmu draws 33 µA with the cover closed (arithmetic) and keeps VIH (2.0 V, RK3566 DS 1.1 Table 3-3) with up to 13 µA of input leakage |
| microSD | vcc3v3_sd, vccio_sd | RK809 SWOUT2, LDO5 | RK809 I2C | per DT | **UNVERIFIED** | UHS-I voltage switch |
| RP2354A | RP_3V3, RP_IOVDD_1V8 | TPS22916C ×2 | SoC GPIO `RP_PWR_EN` | **open question** (§8) | QOD | SoC boots without it (BRD-019). VREG_VIN and VREG_AVDD share RP_3V3, so they ramp together (DS §6.1.8); IOVDD may come up in any order |
| NPU | vdd_npu | RK809 BUCK4 | DT | off | — | Enabled only by an AI overlay |
| GPU | vdd_gpu | RK809 BUCK2 | DT + devfreq | on with display | — | — |
| Camera PHY | LDO1, LDO9 | RK809 I2C | — | off | — | The CSI-2 receiver has no consumer (RFC 0014; pinout v1 O2 decides the unused-PHY handling); the LDOs stay off |
| USB3 PHY (HAT port) | SoC `PD_PIPE` | SoC power domain | USB host controller driver | off | — | USB3 HOST1 (combphy1) to the HAT port; the PCIe PHY has no HAT consumer (RFC 0014) |
| HAT `VBUS` out | HAT_5V | TPS62903 5.1 V + TPS259470 #D, #A | expander P02 `HAT5V_EN` (= `HAT_SRC_ON`), driven as the TCPM `vbus-supply` of the HAT port | off | discharge FET on expander P01 `HAT_VBUS_DISCH` (§4.6) | Same net forces TPS2121 OV2 |
| HAT `VBUS` in (source or dual-role HAT) | HAT_5V → VBUS_CHG | TPS2121 IN2 | OV2 (released when `HAT_SRC_ON` is low) | enabled | — | Dead-battery boot from a source HAT: the port controller's unpowered sink pull-down on `CC` |
| USB-C VBUS out | VBUS | TPS62903 5.1 V + TPS259470 #D, #C | TCPM source role → `USB_SRC_ON` | off | eFuse | Forces TPS2121 OV1; on battery 1.5 A advertised with a compliant 2S pack while HAT_5V is idle (§4.6) |
| Instrumentation | vcc3v3_sys | INA236 power-down mode (I2C), five devices | Blackbird OS | power-down | — | Shunts and block links stay in circuit (§4.12) |

**Load switches (TPS22916C, BOM line 50).** Rating 2 A; RON 70 mΩ typical at 3.6 V, 100 mΩ at 1.8 V (SLVSDO5F §6.5); turn-on 1700 µs at 3.6 V and 3000 µs at 1.8 V, rise 900 µs and 1400 µs (§6.6); quick output discharge 150 Ω, fixed: fall time about 2.2 × 150 Ω × CL, 3150 µs at 10 µF (§6.6). Reverse-current blocking is always on; the part has no output current limit. Sequencing: CS43198 VP first on and last off (VP and the digital supply both discharge through 150 Ω; the driver orders them); RP2354A VREG_VIN and VREG_AVDD ramp together on RP_3V3; the Type 2EL supply rise (900 µs at 3.6 V) is inside the carrier's 40 µs to 100 ms window. Driver delays (`startup-delay-us`, off time before a power cycle) follow these figures.

## 6. Sequencing

### 6.1 System power-up

1. A battery is present (or VBUS / powerbank HAT on TPS2121) → the BQ25798 regulates VSYS: at VSYSMIN or above while an input source is present; on battery alone VSYS follows the 2S VBAT (6.0–8.8 V) less the BATFET drop. The TPS62136 (EN tied to VSYS) brings up VSYS_LV = 3.8 V, which feeds the PMIC, the vdd_cpu buck and vcc3v3_sys.
2. Power button → RK809 PWRON. RK809-5 runs its OTP sequence. RK809-1 defaults (datasheet Table 4-1) step every 2 ms: BUCK5 (1) → BUCK1, BUCK2, LDO3 (2) → LDO1, LDO2 (3) → BUCK3 (4) → BUCK4, LDO4–6 (5). **The RK809-5 OTP table is UNVERIFIED** and must be read from Rockchip's RK3566 hardware design guide before the rail mapping is frozen.
3. vcc3v3_sys is already up: the TPS62827 runs from VSYS_LV with EN tied high, as the 3.3 V rail of the ROCK 3C runs free, because it feeds RK809 VCC5–VCC9 (always-on LDO3, LDO6, LDO8 and BUCK5). EXT_EN is unused. eMMC VCC is therefore up before the BootROM reads it. Off-state cost: the TPS62827 quiescent current (4 µA, SLVSEF9I), the TPS62136 (18 µA typ, 46 µA max, SLVSDV2), the BQ25798 (17 µA typ) and the RK809 input leakage; with the T1 off but not in storage, the gauge adds ≈ 100 µA in SLEEP. Storage uses the charger's shutdown mode after gauge SHUTDOWN, ≈ 1 µA typical, 4.7 µA maximum (§4.7, ADR 0017).
4. The TPS62870Z4 brings vdd_cpu up at 0.875 V from EN (ADR 0026): EN from vcc3v3_pmu through 51 kΩ + 100 nF, then the 1 ms default soft start of the Z4 option (SLVSGC5E p. 5), after VCC3V3_PMU as HDG 1.1 p. 34 orders; RESETB releases the SoC. That vdd_cpu is up before the RK809-5 releases RESETn is checked on the first boards (the RK809-5 OTP sequence is not public).
5. Everything behind a load switch or EN pin stays off until Linux (or U-Boot, for the display) turns it on.

### 6.2 Audio power-up (pop-free)

1. `DAC_VP_EN` (VP first, DS1156F2 §5.2).
2. `DAC_DIG_EN`, `AUDIO_LN_EN`, with both ST and `MCLK_DIV_RUN` low before these rails rise (ADR 0019 decision 6). Release `MCLK_DIV_RUN` while the oscillator net is held low, then raise one `MCLKxx_EN`. Wait for the XO start-up (≤ 4 ms) and LDO settling. A family change: DACs to their internal RCO (DS1156F2 §4.5), `MCLK_DIV_RUN` low, swap ST, repeat.
3. Release the CS43198 RESET (≥ 1 ms low pulse already done), program over I2C, keep outputs muted (Popguard).
4. `HPA_RAIL_EN`: the TPS65131 boost (ENP) and, through its level shifter, the LMR33630C (TPS65131 current-limit ramp ≈ 1 ms, LMR33630C soft start 2.9–6 ms); **≥ 10 ms** later `HPA_LDO_EN` raises all four LDO EN/UV pins together, so the ±6 V rails ramp on equal RSET × CSET soft-starts, ≈ 65 ms (§4.2, OPA1622 §7.4.2). OPA1622 EN stays low.
5. After the rails are in regulation (a fixed delay: PG is unused because fast start-up is disabled), raise the OPA1622 EN for the selected output only.
6. Unmute with the DAC's soft ramp.

### 6.3 Audio power-down

Reverse order: soft-mute → OPA1622 EN low → rails off → CS43198 RESET low → ST low and `MCLK_DIV_RUN` low → VA/VCP/VL/VD off in any order (I2S lines parked low first) → VP off last.

### 6.4 HAT

Under hats `standard/` interface v2 (RFC 0014):

1. The HAT port controller (FUSB302B01MPX, I2C1 0x23) watches `CC` with VDD on vcc3v3_pmu; an attach raises `HAT_PD_INT_N` (AG37, PMUIO1, wake-capable).
2. TCPM resolves the roles. A sink HAT (Rd): enable `HAT5V_EN` (5.1 V buck and eFuse #A; the same net forces TPS2121 OV2), offer 5 V within the budget of §4.6. A source or dual-role HAT offering power (Rp): keep `HAT5V_EN` low and sink through TPS2121 IN2 at 5 V (§4.6); IN1 keeps priority.
3. USB enumeration on USB3 HOST1; Blackbird OS reads the identity capability from the USB descriptors (interface v2).
4. Detach or power-role swap: `HAT5V_EN` low, then `HAT_VBUS_DISCH` until `VBUS` is discharged; the OV2 interlock holds throughout.

### 6.5 Suspend

- **vdd_cpu stays on in suspend** at 1.75 mA typical converter quiescent (§3). The TPS62870 keeps its registers with EN low (SLVSGC5E p. 20), so a later revision can gate it. Cost: the converter's quiescent current plus the CPU cluster's leakage at the voltage left in place; not measured (**UNVERIFIED**).
- Stay on: vdda0v9_pmu, vcca1v8_pmu (with vcc1v8_ddr for the LPDDR4X VDD1 and the VDDQ LDO bias, the IMU, TPM, NFC tag, expander VCCI and I2C2 pull-ups), vcc3v3_pmu, vcc_ddr + vcc0v6_ddr (self-refresh), RK809 RTC, BQ25798 and BQ28Z610-R1, VSYS_LV (TPS62136), FUSB302B, IMU (wake on motion), vcc3v3_sys (eMMC stays powered: **open question**, could be dropped if the eMMC power-off notification is used).
- Everything in §5 goes to its default state. The OPA1622, DAC and oscillators are all off, so suspend audio cost is about 0.
- **Radio (decision 2026-10-24; BRD-030, T1-069):** vcc3v3_wl and vcc1v8_wl are off in suspend by default. While the listener enables Bluetooth item tracking, `WL_PWR_EN` (expander P06, which holds its outputs) keeps both on, and vcc_1v8 stays on too (RK809 sleep configuration), so the module VIO, SD_VIO and the VCCIO4 bank stay powered together and no module output drives an unpowered pad. Suspend draw with tracking on: **UNVERIFIED** until measured on M-RF (§4.12 links 11, 12). `WL_PDN` loses its state in standby (HDG p. 35), so expander P07 holds it through an SN74AXC1T45 (pinout v1 §3).
- **Faceplate (decision 2026-10-24; T1-060):** FP_3V3 and FP_1V8 off by default; the T1 wakes from the body buttons on the always-on domain (power key on RK809 PWRON, Action on PMUIO2). The hardware can keep FP_3V3 on (`FP_IO_EN` on the expander) for a faceplate that wakes the T1 through `FP_HID_INT_N` (PMUIO1).
- **HAT:** the HAT port controller stays powered (vcc3v3_pmu) and its bus (I2C1, vcca1v8_pmu) stays up, so an attach or a `CC` event wakes the T1 through `HAT_PD_INT_N`; `HAT5V_EN` holds its state on the expander. A HAT's own wake request is USB remote wakeup on HOST1, whose behaviour from the T1's deep suspend is open (§8 item 31).

## 7. References

Datasheets with revision, date and sha256 are listed once, in the [BOM v1 Datasheets table](bom.md#datasheets). The ones used for calculations here:

- TI OPA1622, SBOS727B (May 2016): <https://www.ti.com/lit/ds/symlink/opa1622.pdf>
- Cirrus Logic CS43198, DS1156F2 (Dec 2022): <https://www.cirrus.com/docs/ds/cs43198-datasheet.pdf>
- Rockchip RK809 datasheet Rev 1.01 (2018-08-28): <https://rockchip.fr/RK809%20datasheet%20V1.01.pdf>
- TI TPS65131, SLVS493E (Apr 2022): <https://www.ti.com/lit/ds/symlink/tps65131.pdf>
- TI LM27762, SNVSAF7C (Oct 2025): <https://www.ti.com/lit/ds/symlink/lm27762.pdf>
- TI TPS7A49, SBVS121E (May 2015): <https://www.ti.com/lit/ds/symlink/tps7a49.pdf>
- TI TPS7A30, SBVS125D (Jun 2015): <https://www.ti.com/lit/ds/symlink/tps7a30.pdf>
- ADI LT3045, Rev. D (Nov 2022), and LT3094, Rev. B (Jan 2020), read through a distributor mirror (BOM Datasheets table)
- TI LMR33630C, SNVSAN3F, and SNVA856B (BOM Datasheets table)
- TI TPS62826, SLVSEF9I (Mar 2024), Table 8-5; TPS62827 in the same document, pp. 4–6, 13–14: <https://www.ti.com/lit/ds/symlink/tps62826.pdf>
- TI TPS7A20, SBVS338H (Jul 2024): <https://www.ti.com/lit/ds/symlink/tps7a20.pdf>
- TI TPS7A94, SBVS336C (Jun 2023): <https://www.ti.com/lit/ds/symlink/tps7a94.pdf>
- TI TPS62840, SLVSEC6D (Mar 2020): <https://www.ti.com/lit/ds/symlink/tps62840.pdf>
- TI TPS61160, SLVS791E (Jul 2016); TPS22950, SLVSFJ2B (Feb 2023); TPS22945, SLVS832D (Jul 2014); TPS22916C, SLVSDO5F; Coilcraft XFL3012 (Document 747-1); Hirose DF40 catalog (Jan. 2025) pp. 5, 8, 14; NXP UM10204 (I2C rise time). Hashes in the BOM Datasheets table.
- TI TPS25947, SLVSFC9C (May 2026): <https://www.ti.com/lit/ds/symlink/tps25947.pdf>
- TI TPS2121, SLVSEA3F (Aug 2020): <https://www.ti.com/lit/ds/symlink/tps2121.pdf>
- [ADR 0014](../adr/0014-two-cell-battery.md) parts: TI BQ25798, SLUSDV2C (Jun 2026): <https://www.ti.com/lit/ds/symlink/bq25798.pdf>; TI BQ28Z610-R1, SLUSE07B (Jan 2022): <https://www.ti.com/lit/ds/symlink/bq28z610-r1.pdf>; TI TPS62136, SLVSDV2 (Mar 2017): <https://www.ti.com/lit/ds/symlink/tps62136.pdf>; TI TPS62903, SLVSES3A (Mar 2021): <https://www.ti.com/lit/ds/symlink/tps62903.pdf>; Coilcraft XGL4020 (Document 1529, rev. 2026-02-19) and XEL4020 (Document 1302); Littelfuse 451/453 (Revised 06/15/17); Vishay WSL (Document 30100, Rev. 23-Nov-2023). Hashes in the BOM Datasheets table.
- TI TPS7A10, SBVS314B (Oct 2018): <https://www.ti.com/lit/ds/symlink/tps7a10.pdf>
- TI TVS2200, SLVSED5C (Aug 2023): <https://www.ti.com/lit/ds/symlink/tvs2200.pdf>; TI TVS0500, SLVSED2C; onsemi FUSB302B/D Rev. 5; TI TPD4E05U06, SLVSBO7O
- NDK NZ2520SDA catalog 1703A and catalogue (49.152 MHz rows): <https://www.ndk.com/images/products/catalog/c_NZ2520SDA_e.pdf>
- TI SN74AUC1G74, SCES537D (Jun 2007); [ADR 0019](../adr/0019-master-clock-divided-from-twice-the-frequency.md) and `studies/spice/mclk-divider`
- Focus LCDs E35GH-I-MW800-CB spec rev 1.0: <https://focuslcds.com/wp-content/uploads/2025/09/E35GH-I-MW800-CB_Spec.pdf>
- Raspberry Pi, Hardware design with RP2350 (build 2026-08-20): <https://datasheets.raspberrypi.com/rp2350/hardware-design-with-rp2350.pdf>
- Murata E2B-09-1413 Rev. 9.0 and Embedded Artists 2EL/2DL M.2 datasheet PA4; TI SN74LVC2G66, SCES325N (Aug 2018); TI SN74LVC1G58, SCES415N (Dec 2013)
- Rockchip RK3566 Hardware Design Guide V1.1.0 (2022-02-06) pp. 17, 19, 23, 30–32, 34–36, 38–41, 53, 59; RK3566 DS 1.1 pp. 51–52, Tables 3-2, 3-3; [pinout v1](pinout.md)
- [ADR 0020](../adr/0020-battery-connected-through-contacts.md): KYOCERA AVX TDS-BTB-0026 Rev 1 (9258-100, 2025-09-10) and drawing 70-9258-001-1X0-00XS Rev F; TI SLUSDV2C §6.5, §7.3.12, Figure 8-2 notes; TI SLUUCB5E §1; TI SLPS489A p. 2. KYOCERA AVX product specification 201-01-252 not obtained.
- [ADR 0024](../adr/0024-lpddr4x-micron-mt53e1g32d2fw-with-cxmt-second-source-restated.md): Micron z42n LPDDR4X/LPDDR4 data sheet Rev. C (Feb 2023); CXMT CXDB5CBAM-MA-B datasheet Version 1.0 (2024-04-17).
- [ADR 0026](../adr/0026-vdd-cpu-buck-ti-tps62870z4.md): TI TPS62870, SLVSGC5E; Coilcraft XEL4012.
- [ADR 0017](../adr/0017-fuel-gauge-wiring-sense-resistor-and-configuration.md) (gauge wiring and storage).
- Reference designs: Radxa ZERO 3W schematic v1.12 <https://dl.radxa.com/zero3/docs/hw/3w/radxa_zero_3w_v1.12_schematic.pdf> (sheet 14); Radxa ROCK 3C schematic v1.4 (2024-03-05, RK809-5): <https://dl.radxa.com/rock3/docs/hw/3c/v1400/radxa_rock_3c_v1400_schematic.pdf> (sheet 16, PMIC); Pine64 Quartz64-A v2.0 (LPDDR4 sheet); mainline DTs [`rk3566-orangepi-3b.dtsi`](https://github.com/torvalds/linux/blob/master/arch/arm64/boot/dts/rockchip/rk3566-orangepi-3b.dtsi) (RK809 + SYR827), [`rk3566-anbernic-rgxx3.dtsi`](https://github.com/torvalds/linux/blob/master/arch/arm64/boot/dts/rockchip/rk3566-anbernic-rgxx3.dtsi) (RK817 + FAN53555-class vdd_cpu, handheld battery power), [`rk3566-rock-3c.dts`](https://github.com/torvalds/linux/blob/master/arch/arm64/boot/dts/rockchip/rk3566-rock-3c.dts) and [`rk3566-odroid-m1s.dts`](https://github.com/torvalds/linux/blob/master/arch/arm64/boot/dts/rockchip/rk3566-odroid-m1s.dts), read 2026-10-22 and 2026-10-24.

## 8. Open questions

| Item | Open question |
|---|---|
| 3 | **MCLK dividers on the first boards ([ADR 0019](../adr/0019-master-clock-divided-from-twice-the-frequency.md)):** the divider's additive phase noise, the NSC5083D phase noise at 45.1584 MHz and 3.1 V, opposite-phase divider start. |
| 4 | **RK809-5 OTP sequence:** confirm with Rockchip (or the RK3566 hardware design guide) the OTP defaults. VCC5–VCC9 on vcc3v3_sys follows the ROCK 3C v1.4 (RK809-5) and three mainline device trees; feeding VCC1–VCC4 from the system rail follows the datasheet application circuit only. |
| 5 | **Is the NPU supply separate on the RK3566 (BUCK4) or shared with the GPU** as on RK817 handhelds? This decides whether BUCK4 is free. |
| 6 | **RP2354A power default:** on at boot (always-available orchestrator) or off until Blackbird OS enables it (lowest standby)? |
| 7 | **Backlight driver location:** main board (current design, keeps faceplates passive) or on each faceplate? |
| 8 | **Battery pack makers ([ADR 0014](../adr/0014-two-cell-battery.md)):** two independent pack makers building to the ADR 0014 specification. |
| 9 | **eMMC power in suspend:** keep vcc3v3_sys on, or power the eMMC down in suspend? |
| 13 | **Gauge configuration (ADR 0014):** the BQ28Z610-R1 gauge-only configuration (BOM §7 items 21–22). The BQ25798 register map matches the BQ25792 and the binding is in linux-next; `BATTERY_BQ27XXX_I2C` is not set on Debian arm64 (DKMS, ADR 0014 item 5). |
| 14 | **VSYS_LV voltage:** 3.8 V keeps every part on the rail inside the range it was chosen for; a higher value (up to about 5.0 V) would help the TPS65131 and the speaker amplifier, with more MCLK LDO and DAC_VP losses. The design uses 3.8 V. |
| 15 | **TPS65131 boost-only connection ([ADR 0015](../adr/0015-amplifier-rails-from-vsys.md)):** the single-output connection, to confirm with TI, and the bench items of BOM §7 items 29–31. |
| 16 | **Radio rail sequencing:** AVDD33 and AVDD18 rise together from one switch; the module datasheet decides whether an order is needed (GPIO-EN option on BOM line 131). |
| 17 | **vcca1v8_pmu load (§4.13):** ≈ 157 mA (est.) with a 100 mA VDD1 allowance; measure, and fit the dedicated VDD1 LDO if needed. |
| 18 | **vcc_ddr setpoint and the VDDQ LDO headroom (§4.8):** keep 1.113 V (ROCK 3C values) or move toward 1.125 V. |
| 20 | **Radio in suspend:** the suspend draw with tracking on (M-RF), the `WL_PDN` hold through standby and the module's rail order, measured on the first boards. |
| 22 | **USB PHY 3.3 V supplies (B16):** vcc3v3_sys assumed; the reference schematic's choice is **UNVERIFIED**. |
| 23 | **Battery contacts ([ADR 0020](../adr/0020-battery-connected-through-contacts.md)):** the contact resistance at end of life, the rating basis and the force (KYOCERA AVX product specification 201-01-252), the sharing factor of a pole (CB-01), the contact temperature at 3.2 A and 5 A (CB-02), the insertion transient on BAT and BATP (CB-07) and whether the P+ TVS is fitted (§4.7.1, BOM §7 item 42). |
| 24 | **HAT input limiter:** the TPS2121 limit spread at 45.3 kΩ (TI characterises other values only) and the 0.1 % resistor's availability; measure the trip on the first boards against 3.0 A. |
| 25 | **Faceplate rail switches:** the TPS22945 limit at 1.8 V (FP_1V8, MIC_1V8) and 2.8 V (FP_VCI), which TI specifies at 3.3 V only; the TPS22950 spread at 3.57 kΩ (interpolated); the RK809-5 OTP state of LDO4. |
| 26 | **Backlight above an 18 V string:** from VSYS_LV the TPS61160 cannot guarantee 60 mA above ≈ 18 V with margin (§4.5); a faceplate with a longer string declares less current, or the driver input moves to VSYS (2.7–18 V input rating allows 6.0–8.8 V), to study with that faceplate. |
| 27 | **vdd_cpu on the first boards ([ADR 0026](../adr/0026-vdd-cpu-buck-ti-tps62870z4.md)):** the release step and peak at the SoC with the remote sense (ADR 0026 item 7), vdd_cpu before RESETn, the cluster's peak current on the H5 link, the suspend draw with vdd_cpu on, the efficiency at 3.8 V and 0.15 A. |
| 28 | **LPDDR4X currents ([ADR 0024](../adr/0024-lpddr4x-micron-mt53e1g32d2fw-with-cxmt-second-source-restated.md)):** transcribe the Micron IDD tables (z42n pp. 50–57) into the VDD1 allowance of §4.13 and the VDDQ estimate of §4.8 (BOM §7 item 33). |
| 31 | **USB3 HOST1 remote wakeup from deep suspend (RFC 0014):** the HAT's wake path; whether the RK3566 keeps HOST1 able to wake the system in its deep standby is **UNVERIFIED**. |

## 9. Risks

| Risk | Description | Mitigation |
|---|---|---|
| 1 | **SoC power is unmeasured.** The 450–800 mW SoC estimate dominates the runtime figure; a ±30 % error moves runtime by hours. | Measure on a Radxa ZERO 3W or Quartz64 with mainline 7.2 and the INA236 plan. |
| 2 | **RK809-5 OTP defaults unknown.** A wrong mapping can put a wrong voltage on a rail at boot. | The VCC feeds and rail names copy the ROCK 3C v1.4 (RK809-5); confirm the OTP table with Rockchip. |
| 3 | **TPS65131 boost at its limit:** ≈ 99 % of its minimum switch limit in the positive LDOs' maximum-trip case (§4.10.1). | Bench confirmation before freeze ([ADR 0015](../adr/0015-amplifier-rails-from-vsys.md)). |
| 4 | **OPA1622 parallel halves** on every package are not described by TI. | Simulate current sharing and stability with the 1.0 Ω ballast and 400 pF loads (TINA-TI model availability **UNVERIFIED**), then measure maximum power, THD+N and output impedance on the first board. |
| 5 | **VBUS surge coordination:** the TVS2200 clamp at 40 A (28.4 V) is above the TPS2121's 24 V absolute maximum (the BQ25798 VBUS absolute maximum is 30 V). | Decide whether IEC 61000-4-5 applies to the USB-C port; if it does, add series OVP or choose a lower-clamp TVS with a 14 V standoff and accept the 20 V fault case. |
| 6 | **Self-feeding loops** through TPS2121 IN1/IN2 when the T1 sources 5 V. | Hardware OR of `USB_SRC_ON`/`HAT_SRC_ON` into OV1/OV2 (§4.6); verify the OV pin drive levels against SLVSEA3F. |
| 7 | **MCLK dividers** ([ADR 0019](../adr/0019-master-clock-divided-from-twice-the-frequency.md)): their additive phase noise is unpublished, and their supply sensitivity is unknown. | MCLK phase noise at XTI, inter-channel delay, J-test and THD+N on the first boards; fallback in ADR 0019 decision 7. |
| 8 | **Battery pack** is made to order and needs two independent makers building to the ADR 0014 specification. | Bring-up runs on a bench supply. |
| 9 | **0.6 V LPDDR4X rail sizing** is an estimate. | Micron IDD tables (§8 item 28), Rockchip guide, Radxa/Firefly LPDDR4X schematics. |
| 10 | **Thermal:** RK3566 + RK809 + TPS62870Z4 + charger in a 25 mm sealed body. The [device model](../../studies/thermal/device/README.md) puts T1-083's worst case at 7.95 W into the body, against 2.99–3.37 W that the body holds within IEC 62368-1 TS1 less a 4 °C margin, with the aluminium pocket floor (case ADR 0007); with perfect spreading the bound is 4.10 W. | TS1 is met with the dissipation governed ([product ADR 0010](../../../product/docs/adr/0010-the-device-governs-its-sustained-dissipation.md), T1-091): charging current first, then the HAT budget, then the headphone stage's limit lower as the device warms, so the sustained total stays within the budget; the board NTC is the governing input. Governed, the internal air stays within the RK809 study's 60 °C (51.6 °C at worst). The prototype measures the faces (evaluation v5-08) and replaces the model's **UNVERIFIED** inputs. |
| 12 | **Ratings not yet published:** the RK3566 vdd_cpu peak current (**UNVERIFIED**; Rockchip's power report is not public) and the RK809 BUCK1–4 peak loads of the RK3566 (§4.10). | Measure on a reference board. |
| 14 | **2S software path:** the BQ25798 binding is in linux-next but not yet in master, and Debian builds neither `MFD_BQ257XX`/`CHARGER_BQ257XX` nor `BATTERY_BQ27XXX_I2C` for arm64 (ADR 0014 item 5). | DKMS (ADR 0014 item 5, OS-023) until upstream and Debian carry them. |
| 15 | **TPS62903 5.1 V thermal:** ≈ 0.6 W at 8.16 W out (est.) in a 1.5 × 2 mm package, ≈ +44 °C at the EVM's 73.5 °C/W. | Copper and placement in the board thermal model; the full budget is a worst case, not a playback load. |
| 16 | **VSYS_LV coincident peaks:** the TPS62136 reaches 75 % of its minimum switch limit if the system peak and the radio's calibration peak coincide (§4.10). | Both are estimates; measure on the VSYS_LV link (§4.12). |
| 17 | **LPDDR4X self-refresh:** VDD1 and the VDDQ bias are on the always-on vcca1v8_pmu by design (§4.8). | Confirm suspend and resume with memory intact at bring-up. |
| 18 | **Battery contact pressure after drops ([ADR 0020](../adr/0020-battery-connected-through-contacts.md)):** the recorded failure of contact battery interfaces is loss of contact pressure after a drop (generic method §1.2), which resets the T1 on battery. | The back cover's foam preloads the pack above the six contact forces; drop tests with event detection on BAT (CB-04); the BAT node's 2 × 10 µF and the system capacitance ride through a short opening only as far as CB-04 shows (**UNVERIFIED**). |
