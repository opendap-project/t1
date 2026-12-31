# ADR 0009: BOM v1 decisions

- **Status:** Accepted
- **Date:** 2026-10-22
- **Amended by:** [ADR 0010](0010-audio-master-clock-source.md) (2026-10-22): the audio master clocks are a 3.3 V oscillator through a passive attenuator; [ADR 0012](0012-headphone-output-stage.md) (2026-10-22): the headphone amplifier rails are ±6 V through LT3045/LT3094, with six OPA1622; [ADR 0029](0029-the-hat-port-is-one-usb-port.md) (2026-10-25): the HAT port is one USB port, and the flat cable runs DF40C-50 to DF40C-50.
- **Notes:** (2026-10-22) The RK3566 reference design that uses the RK809-5 is the Orange Pi 3B; Quartz64 and Radxa ZERO 3 use the RK817. The HAT flat-cable connector chosen in the BOM cross-validation is the Hirose DF40, a 100-pin and a 30-pin pair on an impedance-controlled FPC, pending a 5 Gb/s test coupon. (2026-10-24) The HAT power pair is a 50-contact DF40 since [BOM v1](../specs/bom.md) v1.2 (line 66).

## Context

The complete BOM v1 draft (since superseded by [`../specs/bom-v1.md`](../specs/bom.md)) and power tree ([`../specs/power-tree-v0.md`](../specs/power-tree.md)) found errors in v0 and left choices open. The audiophile experience is never sacrificed (T1-040).

## Decision

- **Audio master clocks:** 22.5792 MHz and 24.576 MHz at 1.8 V, as the CS43198 requires (BRD-023 corrected). The parts must be low-jitter and available at 1.8 V; a 3.3 V oscillator behind a level translator is not acceptable, because it would degrade jitter.
- **Headphone amplifier rails:** ±5 V from a TPS65131 followed by low-noise TPS7A4901 / TPS7A3001 regulators, the minimum for 4 Vrms balanced output with 1 V of headroom.
- **MaskROM entry:** holding **Power + Volume −** at power-on forces MaskROM (BRD-035); the power button alone never does, so normal boots are not affected.
- **PMIC configuration:** follow the RK809-5 configuration of the reference designs (Quartz64, Radxa), which use the same PMIC.
- **HAT flat-cable connector:** chosen during the BOM cross-validation (high-speed rated, available).
