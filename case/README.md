# Case

The physical case of the OpenDAP T1: the core with its basic back cover, the device-side HAT case mechanics, and the mount that faceplates attach to. Product requirements live in [`t1`](../product); each faceplate keeps its own mechanics in its repository.

## Layout

- `core/` — main enclosure, including the basic back cover. A HAT replaces the back cover with a HAT case, following the OpenDAP HAT Standard.
- `pocket-floor/` — the pocket floor: an aluminium sheet with a polyimide liner, between the board and the battery.
- `studies/` — the case's studies: `pocket-floor/`, the floor material's matrix; `speaker-screw/`, the speaker box screw's length and torque; `floor-retention/`, how the pocket floor is held and what it carries; `board-datum/`, the board's datum against the side buttons, the anchors and the walls; `faceplate-location/`, what locates the faceplate in plane; `wall-band/`, the clearances of every body in the band under the board; `side-buttons/`, the side buttons' press stack, how the strips are set and locked; `side-key-link/`, how the strips connect to the board and are reached with the board in.
- `back-cover/` — the basic back cover: a plate held by snap hooks in recesses of the core's walls.
- `speaker-box/` — the speaker box: the speaker, its module board as the lid, screwed into the core.
- `hat-mount/` — the HAT's device-side piece, fixed to the core.
- `envelopes/` — envelope models of the screws and the battery pack, placed on their seats, for the assembly instructions' figures.
- `parts/` — the case's parts and the operations that fit them, as data (`parts.toml`); `parts.py` checks every value against the case's data and writes `export/t1-case-parts.toml`.
- `export/`
- `component.toml` — the releases the case consumes, pinned to a tag: tools, for the builds' interference check (`odw mech interfere`) and the export's validation.
- `docs/` — requirements and ADRs

## License

This folder follows the [REUSE](https://reuse.software) layout: license texts live in the root's `LICENSES/` and the root's `REUSE.toml` maps each path to its license.

- Default: **CERN Open Hardware Licence v2 – Strongly Reciprocal** (`CERN-OHL-S-2.0`)
- Markdown files: **Creative Commons Attribution-ShareAlike 4.0** (`CC-BY-SA-4.0`)
- `renders/`: **Creative Commons Attribution-ShareAlike 4.0** (`CC-BY-SA-4.0`)
- `export/`: **CERN Open Hardware Licence v2 – Weakly Reciprocal** (`CERN-OHL-W-2.0`)
- `docs/`: **Creative Commons Attribution-ShareAlike 4.0** (`CC-BY-SA-4.0`)

Copyright © 2026 The OpenDAP Project.
