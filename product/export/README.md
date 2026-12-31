# Export

What the T1 product publishes for other components and programs, following the [component export contract](https://github.com/opendap-project/tools/blob/main/core/docs/specs/component-export.md): its records and their schemas ([RFC 0024](https://github.com/opendap-project/rfcs/blob/main/text/0024-experience-budgets-and-status-led-as-records.md)), in the contract's `records` domain.

| File | Schema | Read by |
|---|---|---|
| `records/experience-budgets.toml` | `opendap.experience-budgets/v1` | The verification tools that run TK-016 and TK-017 |
| `records/controls-and-status-led.toml` | `opendap.controls-and-status-led/v1` | Blackbird OS: the virtual T1's device description (sections `presses` and `status_led`) is checked against it |
| `records/envelope.toml` | `opendap.envelope/v1` | The case, the board and the tools that fit parts into the body |

Every file except this README is generated from [`../records/`](../records/) by `python3 product/records/records.py render`, and `check` fails while it differs. `component.yaml`'s `version` is the t1 release tag the export is committed with: set it at the release, before tagging. Consumers pin that tag in their `component.toml` and find this folder with `odw component export t1 product`.
