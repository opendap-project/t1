# ADR 0037: A hardware thermal backstop sheds charging, the HAT supply and the headphone rails

- **Status:** Accepted (2026-12-31).
- **Date:** 2026-12-31
- **Amends:** [product ADR 0010](../../../product/docs/adr/0010-the-device-governs-its-sustained-dissipation.md) item 4 (the governor's margin 4 °C) and its T1-086 consequence (a hardware backstop under the governor)
- **Basis:** T1-086 (no safety function on software alone), T1-083 (TS1 in the worst case), T1-091 and [product ADR 0010](../../../product/docs/adr/0010-the-device-governs-its-sustained-dissipation.md) (the governor), BRD-049 (limits visible); the [backstop sizing](../../studies/thermal/backstop/README.md) and the [device thermal model](../../studies/thermal/device/README.md); TI SLVSE13J (TLV7041); BQ25798 SLUSDV2C; the expander's ports (`interfaces/soc-balls/expander.toml`); the power tree (vcc3v3_sys always on).

**Sources.**

- TLV7041 (SLVSE13J):
  - open-drain output; supply current 335 nA typical, 900 nA maximum (p. 8);
  - offset ±8 mV maximum, internal hysteresis 2–17 mV (p. 8);
  - "North West" SOT-23-5 pinout: 1 OUT, 2 V−, 3 IN+, 4 IN−, 5 V+ (p. 3);
  - below its minimum supply, the power-on reset keeps the open-drain output at high impedance (p. 17);
  - its inputs are fault tolerant and stay at high impedance when the comparator is unpowered (p. 17).
- BQ25798 (SLUSDV2C): CE is an active-low charge enable that is never left floating, rated −0.3 to 6 V (Table 5-1 pin 13; p. 7).
- vcc3v3_sys is always on: its EN is tied to VSYS_LV, whose EN is tied to VSYS (`blk.pwr-3v3-sys`, `blk.pwr-vsys-lv`).

## Context

- **Why a backstop.** The governor of product ADR 0010 holds the accessible faces within TS1, and it is software. TS1 is a safeguard against thermal burns, so under T1-086 it may not rest on software alone.
- **What the hardware already limits.** The charger's T5 suspend (SLUSDV2C p. 14), its die regulation, and the RK3566 and RK809 thermal shutdowns. They protect the cells and the silicon. None of them limits the headphone stage or the HAT supply.
- **What happens without the governor.** T1-083's worst case puts the front face at 66.5 °C (device model).
- **Which sensor.** The device model gives the board node's temperature in two cases:
  - with the governor holding the face at TS1 less 4 °C: 53.6 °C held (53.7 °C on stackup v3's 1.046 mm board), 56.1 °C on a table;
  - with the face at TS1 (48 °C): 59.9 °C held, 62.9 °C on a table.

  The window between the governed maximum and the coolest TS1 crossing, 56.1–59.9 °C, opens on the board node in both poses. On the pocket floor, by contrast, the hottest governed reading is above the coolest reading at TS1. So the backstop reads the board.
- **Why a 4 °C margin.** With the governor at TS1 less 3 °C the window is 57.8–59.9 °C. No combination of standard parts keeps the worst-case trip inside it. At 4 °C the chosen values pass with 0.79 °C to spare (the sizing tool).

## Decision

1. **A new block, `blk.thermal-backstop`.**
   - A TLV7041 comparator, powered from vcc3v3_sys with 100 nF.
   - An NTC that reads the board's mean temperature, in its own divider: Rtop 31.6 kΩ 0.1 % from vcc3v3_sys, a 100 kΩ NTC to ground, into IN−.
   - The reference: R1 365 kΩ and R2 301 kΩ, both 0.1 %, into IN+.
   - The hysteresis: Rh 4.22 MΩ 1 % from IN+ to OUT.
   - OUT pulled up to vcc3v3_sys by 100 kΩ: the net `THERM_TRIP`, high when tripped.
2. **Trip and release.**
   - Trip at a board temperature of 57.8 °C nominal, 56.9–59.1 °C over every part tolerance.
   - Release at 54.0 °C nominal.
   - Standby draw 30 µA at 25 °C, from the always-on rail.
3. **It sheds all three loads at once.**
   - **Charging:** `THERM_TRIP` drives the BQ25798 CE pin through 1 kΩ, in place of the 10 kΩ pull-down CE had. CE is an active-low charge enable (SLUSDV2C Table 5-1, pin 13). The comparator sinks while the board is cool, so charging runs under the `EN_CHG` bit as before. When the comparator trips, CE goes high and charging stops. CE has no software driver, so no register setting and no watchdog reset undoes it.
   - **The HAT supply:** a DMG1012T on `THERM_TRIP` pulls `HAT5V_EN` low on the load side, at the eFuse #A EN and the 5.1 V buck's OR. That turns off the HAT's 5 V.
   - **The headphone stage, amplifiers first:** DMG1012Ts pull `HPA_SE_EN` and `HPA_BAL_EN`, the OPA1622 enables, low, and one more pulls `HPA_LDO_EN`, which turns off the four headphone LDOs (LT3045 × 2, LT3094 × 2), and with them the stage's dissipation. All three fall together. The amplifiers shut down while the ±6 V rails still decay on the LDOs' output capacitors into amplifiers that draw 5 µA per half in shutdown (power tree §4.1; their outputs are not high impedance in shutdown, SBOS727B §7.4.1). That is the order of the normal power-down (power tree §6.3: OPA1622 EN low, then the rails), without its first step, the DAC's soft-mute, which only software reaches.
   - Each software driver reaches its enable through a 1 kΩ series resistor, so a FET never shorts a push-pull output: expander P02 for `HAT5V_EN`, SoC balls 1T6, 1L1 and AC2 for `HPA_LDO_EN`, `HPA_SE_EN` and `HPA_BAL_EN`. The driver-side nets are `HAT5V_DRV_EN`, `HPA_LDO_DRV_EN`, `HPA_SE_DRV_EN` and `HPA_BAL_DRV_EN`; each enable's pull-down stays on its load side (PCB-P-18). The software controls and the backstop therefore combine as a wired-AND: either one can turn a load off, and software cannot turn one on against the backstop.
4. **Readable, never drivable.** A third DMG1012T on `THERM_TRIP` pulls `THERM_TRIP_N` low, against its own 100 kΩ pull-up, and `THERM_TRIP_N` goes to expander P05. That port was a spare output and becomes an input, so its change raises `EXP_INT_N`. Even configured as an output, P05 reaches only `THERM_TRIP_N`, never `THERM_TRIP`. The governor reads the readback, and the user is told which limit acted and why (BRD-049, product ADR 0010).
5. **The transient at the jack is accepted for a failure backstop only.** A trip mutes the output without the DAC's soft ramp, so a click can reach the headphones. Its size is not known until measured (**UNVERIFIED**; evaluation v5-15 records it at both jacks). The backstop acts only when the governor has failed, so a click then is accepted (T1-040 governs normal use, where the governor acts first). If the measured click is audible, the output mute shunts' footprints (BOM line 100, DNP) are the fix, driven from `THERM_TRIP`.
6. **Powered first, fails safe.**
   - The comparator, its divider and both pull-ups sit on **vcc3v3_sys**. Its EN is tied to VSYS_LV, whose EN is tied to VSYS, so it rises with the battery or the adapter, before any software runs.
   - Every shed enable's driver is powered from vcc3v3_sys or from a rail behind it: expander P02 (VCCP on vcc3v3_sys), ball 1T6 (VCCIO7, vcc3v3_sys), balls 1L1 and AC2 (VCCIO6, vccio6_1v8 from vcc_1v8, RK809 BUCK5, whose input is vcc3v3_sys). No load can be enabled before the comparator has power, and software enables them only after boot.
   - While vcc3v3_sys ramps, below the comparator's minimum supply, the power-on reset holds OUT at high impedance, so `THERM_TRIP` follows the pull-up and reads tripped. A normal boot therefore stops charging for the ramp's duration, and then the comparator decides; nothing that software enables is on yet.
   - A brown-out of vcc3v3_sys within the comparator's supply range trips it the same way. If vcc3v3_sys fails entirely while VSYS is present, `THERM_TRIP` falls with it: the enables' drivers lose power too and their pull-downs turn the loads off, but CE goes low, so charging is then under the charger's own limits and `EN_CHG` only. That case is a failed always-on regulator, which also takes the SoC's I/O down.
   - When VSYS is gone, nothing dissipates.
   - The comparator's inputs stay at high impedance when it is unpowered (SLVSE13J p. 17).
7. **Testable.** `THERM_TRIP` is probed on a passive's pad (ADR 0028). Production forces it high and checks that CE rises and that `HAT5V_EN`, `HPA_LDO_EN`, `HPA_SE_EN`, `HPA_BAL_EN` and `THERM_TRIP_N` fall. Evaluation v5-15 heats the NTC on the prototype.
8. **Parts.**

   | Item | Part | Second source |
   |---|---|---|
   | Comparator | TI TLV7041DBVR (SOT-23-5) | Open: no second source is named until its datasheet has been read |
   | NTC | Murata NCP15WF104F03RC, 100 kΩ 1 %, B25/50 4250 K (0402, the land of the board's 10 kΩ NTC) | Values **UNVERIFIED**; the datasheet was not read |
   | Resistors | 0.1 % thin film in the YAGEO RT0402 family the board already uses | Their range **UNVERIFIED** until the maker's sheet is read |
   | FETs | DMG1012T (BOM line 35) | — |

   | DFM | Low scale (prototype) | High scale (production) |
   |---|---|---|
   | Assembly | 18 standard SMT parts: one SOT-23-5, five SOT-523, twelve 0402 or 0201 passives; one existing resistor changes value | Same; no special process |
   | Test | Heat the NTC (v5-15) | A flying-probe step on `THERM_TRIP` |
   | Area | About 4 × 4 mm for the comparator cluster; the FETs beside their targets | — |

## Consequences

- **The governor works within the backstop.** It holds the face 4 °C under TS1 (product ADR 0010, amended): hold point 2.99 W, board NTC threshold 39 °C, pack NTC 38 °C.
- **Placement.**
  - The NTC must read the board's mean: at least about 5 mm from the SoC, the RK809, the OPA1622s and the converters' inductors.
  - The FETs sit beside their targets.
  - They are placed incrementally, without re-placing the board.
- **Schematic.** The board's generator draws the block (`blk.thermal-backstop`, its parts in `generator/parts.py`). Its sheet hangs from the root's last sheet, so its references come last and no placed part's reference moves.
- **Prototype calibration.** The prototype measures the board node against the faces (v5-13). The window, the trip and the resistors are then set again from the measurements, using the sizing tool.
- **Draw.** The 100 kΩ NTC keeps the standby draw at 30 µA. A 10 kΩ NTC would draw about 240 µA.
- **Open:** the NTC's datasheet, the comparator's second source and the RT0402 range. Each is marked **UNVERIFIED** or open where it is used. The NTC's R25 and B25/50 tolerances (±1 % each) are **UNVERIFIED**; the chosen values still pass with a B25/50 tolerance up to ±3 % (margin 0.00 °C there, +0.40 °C at ±2 %; the sizing tool's sensitivity table).
