# ADR 0007: Experience budgets and controls as records

- **Status:** Accepted (2026-12-31).
- **Date:** 2026-12-31
- **Basis:** [RFC 0024](https://github.com/opendap-project/rfcs/blob/main/text/0024-experience-budgets-and-status-led-as-records.md) (accepted 2026-12-31); [RFC 0018](https://github.com/opendap-project/rfcs/blob/main/text/0018-digital-thread.md) §3 and §4; T1-043, T1-044, T1-048; SYS-040; TK-016, TK-017.

## Context

- The [experience budgets](../specs/experience-budgets.md) (T1-048) and the [controls and status LED](../specs/controls-and-status-led.md) (T1-043, T1-044) were Markdown tables. Blackbird OS restated their values by hand: the status LED's patterns, priorities and battery thresholds in its status LED app, and the long press, hold and double-press window in its input thresholds.
- RFC 0018 makes a fact that other components read a record with a published schema, owned by one component, with its Markdown generated from it and checked (§4 rules 1, 2 and 5).
- RFC 0024 applies that to these two specs.

## Decision

1. **Two records in `product/records/`**, each with a JSON Schema 2020-12 file in `product/records/schemas/` and good and bad fixtures: `experience-budgets.toml` (`opendap.experience-budgets/v1`) and `controls-and-status-led.toml` (`opendap.controls-and-status-led/v1`).
2. **The specs' tables are generated** between RFC 0018 markers by `product/records/records.py`, and checked before every commit; the rules, the physical control design and the open points stay prose. The reference of both schemas is generated into [`docs/reference/records.md`](../reference/records.md).
3. **Values move as the specs stated them**, including their Draft status and the **UNVERIFIED** PMIC forced power-off time. Where a limit or a timing is a plain number, the record repeats it as a number for programs, and the check requires the number to match its text.
4. **Ids are stable**: metrics `<section>.<name>`, combinations `<off|on>.<name>`, patterns and states by name. They are never renumbered.
5. **Consumers read the records, not copies.** The verification tools name budget metrics by id. Blackbird OS reads the controls and status LED from the T1's device description, whose `presses` and `status_led` sections are generated from this record (RFC 0024 §3).

## Consequences

- A timing confirmed on the first prototype (controls spec §3) is changed once, in the record; the specs follow on `render`, and a hand edit to a generated table fails the check.
- Blackbird OS still holds its copies until it adds the two device-description sections and switches to them (RFC 0024 §5, step 2); that work is Blackbird OS's.
- A schema change follows RFC 0018 §3: an optional key keeps `v1`, an incompatible change raises it.
