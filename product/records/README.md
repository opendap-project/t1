# Product records

The facts of the product specs that other components read, kept as data ([RFC 0024](https://github.com/opendap-project/rfcs/blob/main/text/0024-experience-budgets-and-status-led-as-records.md)). The specs keep their prose; their tables are rendered from the records here and checked against them.

| Record | Schema | Specification | Read by |
|---|---|---|---|
| `experience-budgets.toml` | `opendap.experience-budgets/v1` | [Experience budgets](../docs/specs/experience-budgets.md) (T1-048) | The verification tools that run TK-016 and TK-017, by metric id |
| `controls-and-status-led.toml` | `opendap.controls-and-status-led/v1` | [Controls and status LED](../docs/specs/controls-and-status-led.md) (T1-043, T1-044) | Blackbird OS, through the T1's device description (sections `presses` and `status_led`) |
| `envelope.toml` | `opendap.envelope/v1` | [Case and main board interface](../docs/specs/case-board-interface.md) §1.1 (T1-031, ADR 0006, board ADR 0025) | The case, the board and any tool that fits parts into the body: the body's dimensions, the case walls and the thickness stack by layer id |

The schemas are in `schemas/`, with good and bad fixtures in `tests/fixtures/`. Every key is described in the generated [reference](../docs/reference/records.md). Ids are never renumbered.

Other repositories read the records from the product's export, [`../export/`](../export/), at a tagged t1 release: never from this folder.

## Tool

```sh
python3 product/records/records.py render    # rewrite the generated tables and the reference
python3 product/records/records.py check     # exit 1 when a record, a spec or the reference disagrees
python3 -m unittest discover -s product/records/tests
```

Run from the t1 root with Python 3.11 or later and `jsonschema`. `check` validates each record against its schema, then checks what a schema cannot: unique ids, metrics grouped by declared section, each radio course and each number (measures, press thresholds, the double-press window, pattern timings, battery thresholds) against the text it repeats, priorities 1 to n in order, and that the envelope's layers add up to the body's thickness and its dimensions appear in the spec.

## License

Data and documentation: **CC BY-SA 4.0** (`CC-BY-SA-4.0`); the schemas: **Mozilla Public License 2.0** (`MPL-2.0`); the tool and its tests: **GNU GPL v3.0 or later** (`GPL-3.0-or-later`).
