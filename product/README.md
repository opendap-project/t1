# T1

![OpenDAP T1 concept art: the T1 in graphite with its orange Action button and silver keys, playing "You Only Live Once" by The Strokes on Blackbird OS. Concept art, not a real device.](docs/concept-art/concept.png)

Product integration of the OpenDAP T1: product requirements, the complete assembly and system simulations, built from the exports of every component.

## Layout

- `component.toml`: the releases of other repositories the integration consumes, each pinned to a tag; the T1's own components (`board/`, `case/`, `faceplates/<name>/`) are read from their `export/` at the same commit
- `assembly/`: the device's mechanical BOM ([`t1-mech-bom.md`](assembly/t1-mech-bom.md)) and assembly sequence ([`t1-assembly-sequence.md`](assembly/t1-assembly-sequence.md)), generated from the exports by `assembly/assembly.py`
- `renders/`
- `integration/evaluation.toml`: the electronics evaluation rows, levels I0 to I6, of the [electronics integration and verification spec](docs/specs/electronics-integration-verification.md) (`opendap.verification/v1`, rendered with `odw verify render` into [`evaluation.md`](integration/evaluation.md)).
- `verification/matrix.toml`: every must requirement with how it is verified and what covers it (rendered into [`matrix.md`](verification/matrix.md)); `verification/tests/` checks that every must requirement of board, product and the touch faceplate has a case (`python3 -m unittest discover -s product/verification/tests`).
- `compliance/matrix.toml`: each compliance requirement (T1-071 to T1-086) with its quality level, the compliance constraints of the board, specs and evaluation rows that cover it (rendered into [`matrix.md`](compliance/matrix.md)).
- `records/`: the facts of the product specs that other components read, as data (RFC 0024): the experience budgets, the controls and status LED and the body envelope with its thickness stack, each with its schema; the specs' tables and the [records reference](docs/reference/records.md) are rendered from them (`python3 product/records/records.py render`).
- `export/`: what the product publishes (component export contract): the records and their schemas, generated from `records/`; other repositories read them there, at a tagged t1 release.
- `docs/`

## License

This folder follows the [REUSE](https://reuse.software) layout: license texts live in the root's `LICENSES/` and the root's `REUSE.toml` maps each path to its license.

- Default (docs, renders): **Creative Commons Attribution-ShareAlike 4.0** (`CC-BY-SA-4.0`)
- `assembly/`: **CERN Open Hardware Licence v2 – Strongly Reciprocal** (`CERN-OHL-S-2.0`)
- `sim/`: **GNU GPL v3.0 or later** (`GPL-3.0-or-later`)

Copyright © 2026 The OpenDAP Project.
