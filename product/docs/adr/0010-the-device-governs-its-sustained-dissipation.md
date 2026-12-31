# ADR 0010: The device governs its sustained dissipation

- **Status:** Accepted (2026-12-31).
- **Date:** 2026-12-31
- **Basis:** T1-083, T1-040, T1-086, T1-091, BRD-049 and [SYS-040](https://github.com/opendap-project/blackbird/blob/main/docs/requirements/README.md); the [device thermal model](../../../board/studies/thermal/device/README.md) at tools v0.5.64, with the aluminium pocket floor of [case ADR 0007](../../../case/docs/adr/0007-the-pocket-floor-is-an-aluminium-sheet.md); the board's sensors and the parts' own thermal limits, listed below.

**Sources.**

- Board NTC: BOM line 48, pressed against the pocket floor, to the BQ28Z610-R1 TS1. Pack NTC: on the BQ25798 TS pin (BOM line 39, board ADR 0020 item 2).
- RK3566 TSADC: two sensors, −20 to 120 °C, 5 °C resolution (RK3566 datasheet V1.1, p. 18).
- RK809: hot-die warning at 85/95/105/115 °C, thermal shutdown at 140/160 °C (RK809 datasheet V1.01, p. 94).
- BQ25798 (SLUSDV2C):
  - charge suspended at T5, 60 °C with a 103AT NTC (p. 14);
  - junction regulation TREG at 60/80/100/120 °C, 120 °C by default (pp. 13, 81);
  - the warm-range (T3–T5) settings, which the charger watchdog resets to their defaults: T3 45 °C, VREG − 400 mV, ICHG unchanged (pp. 82, 83).

## Context

- **T1-083's worst case is 7.95 W into the body:** 15 W charging, full-scale headphone output, a HAT at its full budget, Wi-Fi transmitting and the screen on. The closed body sustains at most 3.17 W with its hottest accessible face at TS1 (48 °C) less a 3 °C margin. That figure is the worst over both poses and the model's sweep of **UNVERIFIED** inputs; it was 2.62 W with the earlier PC floor. With perfect spreading the bound is 4.35 W. No internal design meets the worst case passively.
- **What the board's sensors read** when the hottest face reaches 45 °C under the worst case's sources scaled down together (from the model, lowest to highest over the poses and the sweep):

  | Sensor | Reads at the limit |
  |---|---|
  | Board NTC (on the pocket floor) | 40.3–45.8 °C |
  | Pack NTC | 39.4–45.8 °C |
  | RK3566 TSADC (at or above the board) | 53.9–60.1 °C |

- **With nothing governing** (the worst case held in still air), the model puts the front face at 66.5 °C, the board at 88.7 °C and the air at the RK809 at 73.7 °C.

## Decision

1. **T1-083 stays as written. The device meets it by governing its sustained dissipation as it warms** (owner decision, 2026-12-31). The governor holds the sustained total so that the hottest accessible face stays within TS1 less the margin.
2. **Order.** As the device warms, it lowers, in this order:
   1. the charging current;
   2. the HAT power budget;
   3. last, the headphone stage's output limit.

   It restores them in the reverse order as the device cools. The listening experience is the last thing limited (T1-040).
3. **Inputs.**
   - The governing input is the board NTC. It reads the pocket floor, which the aluminium sheet spreads, and of the three sensors it follows the accessible faces most closely.
   - The pack NTC and the RK3566's TSADC also feed it.
   - The RK809's hot-die warning is an input. Its thermal shutdown remains a last stop.
4. **Thresholds, from the model.**
   - Hold point: 3.17 W sustained.
   - The governor starts limiting when the board NTC reaches 40 °C or the pack NTC 39 °C. These are the lowest readings at the limit, so the face is still within it wherever the inputs fall in the sweep.
   - The thresholds and the hold point are data for each hardware (SYS-040), not constants. The prototype's measurements replace them (evaluation v5-13).
5. **Visible.**
   - While a limit is active, the device shows it: which limit, its current value, and the reason (the device's temperature).
   - The limits and their basis are documented with the other safety limits (BRD-049).
   - A limit is never hidden and never presented as a fault.
6. **Behaviour, not implementation.** This ADR fixes what the device does and the data it uses. The software that does it is specified when that topic opens.

## Consequences

- T1-091 records the governor as a **must**.
- Evaluation v5-13 measures the faces at the governed steady state. v5-14 measures the case with the governor not running, for the hazard analysis.
- **T1-086 is an open item for the hazard analysis.** The governor is software. Without it, the hardware limits are the charger's (charge suspended at 60 °C at the pack, its junction regulation), the RK3566's TSADC shutdown and the RK809's thermal shutdown. They protect the cells and the silicon, not TS1: they do not limit the headphone stage or the HAT supply, and the model's ungoverned front face is 66.5 °C.
  - The hazard analysis shows whether TS1 under normal operation may rest on a software control, and under what conditions in IEC 62368-1. That standard was not read: **UNVERIFIED**.
  - If it may not, a hardware limit on the board NTC that also lowers the HAT supply and the headphone stage is needed. That is a board change, and it goes to the maintainers with the analysis.
- The charger's warm-range settings should not be relied on: the watchdog resets them. The fixed T5 suspend is what holds without software.
- The model's values (sources, materials) are **UNVERIFIED** until the prototype measures them.
