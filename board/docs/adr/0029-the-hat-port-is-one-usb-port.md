# ADR 0029: The HAT port is one USB port

- **Status:** Accepted (2026-10-25).
- **Date:** 2026-12-31 (decision taken 2026-10-25)
- **Basis:** hats `standard/` [ADR 0006](https://github.com/opendap-project/hats/blob/main/standard/docs/adr/0006-hats-are-usb-only.md) (HATs are USB only); [RFC 0014](https://github.com/opendap-project/rfcs/blob/main/text/0014-hat-interface-v2-usb-only.md) and [RFC 0015](https://github.com/opendap-project/rfcs/blob/main/text/0015-hat-connector-pogo-field-and-usb-c-port-hat.md), both accepted 2026-10-25; BRD-004, BRD-013, BRD-049; BRD-045 withdrawn (RFC 0014).
- **Amends:** [ADR 0002](0002-hat-signals-leave-the-board-over-a-flat-cable.md): what the flat cable carries; [ADR 0009](0009-bom-v1-decisions.md): the HAT flat-cable connector

## Context

- [ADR 0002](0002-hat-signals-leave-the-board-over-a-flat-cable.md) took everything the HAT interface needs off the board over a flat cable to the device-side piece. [ADR 0009](0009-bom-v1-decisions.md) left the flat-cable connector to the BOM cross-validation, which picked a Hirose DF40 100-pin and 30-pin pair for interface v1.1's native lines (PCIe or CSI-2, I2S, GPIO and the rest).
- On 2026-10-25 hats `standard/` ADR 0006 made HATs USB only: the HAT connector carries `SSTX±`, `SSRX±`, `D±`, `VBUS`, `GND` and `CC`, nothing else, with power under USB Power Delivery at 3.0 A on `VBUS` in either direction and the device always the USB host. RFC 0014 applied it to the board and withdrew BRD-045 (PCIe straight to the HAT).
- The same day RFC 0015 kept the pogo field on the device-side piece as the HAT connector and closed the board items that waited for it: DF40C-50 flat-cable connectors, the cable, ESD at the pogo field, a shared limiter on the 5.1 V source, and 5 V as the only voltage the T1 accepts from a HAT.
- Board ADR 0002 recorded this as an amendment in its own text, and ADR 0009 as a note; an accepted ADR keeps its decision text, so the decision is recorded here.

## Decision

1. **The board's HAT port is one USB port**: USB 3 Gen 1 with its USB 2.0 pair, `CC` and `VBUS`, as hats `standard/` [interface v2](https://github.com/opendap-project/hats/blob/main/standard/docs/specs/interface-v2.md) defines it. The board has no other HAT line: no PCIe, CSI-2, I2S, master clock, GPIO, SWD, reset, I2C, ID, presence or interrupt.
2. **The flat cable of ADR 0002 carries that port** to the pogo field on the device-side piece, with a Hirose DF40C-50DS-0.4V(51) receptacle at the board and at the piece and the headers on the cable; its contact allocation is interface v2 §9.2. The DF40 100-pin and 30-pin pair of ADR 0009 is not used.
3. **Power on the port follows USB Type-C and USB PD**, with a PD controller for the HAT port: the T1 sources or sinks `VBUS` as the two sides negotiate, stays USB host in every power role, and accepts 5 V only from a HAT (RFC 0015).
4. **Protection sits at the point of entry**: the `VBUS` TVS and the high-speed ESD are on the device-side piece at the pogo field, with no second ESD on the board side of the cable (RFC 0015).

## Consequences

- The board carries the parts this decision needs, as the [BOM](../specs/bom.md) lists them: the HAT port's PD controller, the HAT `VBUS` eFuse behind the shared 5.1 V limiter, the power mux input from a source HAT, the DF40C-50 receptacles, and on the device-side piece the pogo pins, the TVS and the ESD.
- The [HAT flat cable](../specs/hat-flat-cable.md) specification follows interface v2 §9.2; its 5 Gb/s rating stays **UNVERIFIED** until the test coupon.
