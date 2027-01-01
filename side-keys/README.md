# Side keys

The side-key strips of the OpenDAP T1: two flex strips, one per side edge, that carry the side buttons' switches (Action, Vol+ and Vol− on the left, Main on the right) and mate an FH35C-9S connector on the board's back. Specification: [`side-key-flex.md`](../board/docs/specs/side-key-flex.md).

## Layout

- `hardware/side-key-flex/`: the two strips' KiCad projects, generated from one data file ([README](hardware/side-key-flex/README.md)).
- `hardware/rules/`: the strips' product rules and net classes.
- `export/`
- `component.toml`: the libs and tools releases the component consumes.

## License

This folder follows the [REUSE](https://reuse.software) layout: license texts live in the root's `LICENSES/` and the root's `REUSE.toml` maps each path to its license.

- Default: **Creative Commons Attribution-ShareAlike 4.0** (`CC-BY-SA-4.0`)
- `hardware/`: **CERN Open Hardware Licence v2 – Strongly Reciprocal** (`CERN-OHL-S-2.0`)
- `export/`: **CERN Open Hardware Licence v2 – Weakly Reciprocal** (`CERN-OHL-W-2.0`)

Copyright © 2027 The OpenDAP Project.
