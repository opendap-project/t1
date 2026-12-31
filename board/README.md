# Board

Main board of the OpenDAP T1: the SoC-based single board computer, its auxiliary MCUs and simulations.

## Layout

- `hardware/`: the electronics, in [KiCad](https://www.kicad.org) 10.
  - `<project>/`: one KiCad project per PCB, holding `<project>.kicad_pro`, `<project>.kicad_sch` and `<project>.kicad_pcb`. Generated outputs (Gerbers, drill files, BOM) go to `<project>/fab/`, which is not committed; generate them with `kicad-cli`.
  - `bom/`: the BOM as data: `lines.toml`, one entry per [BOM v1](docs/specs/bom.md) line (BOM v1 §2 is rendered from it) and one `[[datasheet]]` per document the BOM cites (BOM v1 §Datasheets, by libs part record id), and `bom.py`, which renders them and generates the per-variant BOMs in `docs/reference/` from the schematic (the pinned tools' `odw variant bom`, through `hardware/consumes.py`), and checks that every part the schematic places belongs to a line and that every datasheet id is in the libs part record (`datasheets.py`); `second-sources.toml`, the second source the BOM names per library part, which the generator writes into the placed parts (a BOM choice, so it is not in libs).
  - `lib/`: project-local symbol (`symbols/*.kicad_sym`) and footprint (`footprints/<name>.pretty/`) libraries shared by every project in this folder, referenced from each project's library tables as `${KIPRJMOD}/../lib/…`.
  - libs (the OpenDAP KiCad libraries and rule sets) is the release [`component.toml`](component.toml) pins (`[consumes] libs`). Reference it as `${ODAP_LIBS_DIR}/kicad/…` in library tables, rule manifests and `outputs.toml`, never through a copy or a submodule: tools' electronics wrappers set `ODAP_LIBS_DIR` to the workspace's libs checkout at that tag, and the board's own scripts find it through [`hardware/libsdir.py`](hardware/libsdir.py).
- `blocks/`: the block catalog as data: one feature block record per block (`opendap.block/v1`), the catalog the variant files (`hardware/variants/*.toml`) name and `odw variant` reads; `render.py` writes the [block catalog page](docs/reference/blocks.md) from it and checks it against the variants and the schematic sheets (`python3 -m unittest discover -s blocks/tests`). The rules are the [feature blocks spec](docs/specs/feature-blocks.md).
- `hardware/pinout/faceplate-host.toml`: the board's net and source on every FH35C-51S contact of the T1's faceplate interface (the repository's `interfaces/faceplate/`); the generator reads it, and [pinout v1](docs/specs/pinout.md) §8.2 is rendered from both.
- `interfaces/soc-balls/`: the SoC's ball-side interface data: `expander.toml`, the TCA6416A port map the generator reads; `tests/` checks it and the ball map (`hardware/pinout/pinout.csv`) against their schema and [pinout v1](docs/specs/pinout.md) §3.
- `power/`: the power tree as data: `rails.toml`, every rail the schematic draws, with the overview table's row and the RK809-5 output map; `tests/` checks it against the schematic and the [power tree](docs/specs/power-tree.md) (`python3 -m unittest discover -s board/power/tests`).
- `studies/`: the board's studies, one folder per study in `studies/<domain>/<study>/` with its `README.md` ([index](studies/README.md)): ngspice simulations in `spice/` (run with `odw sim`, sweeps through `odw sim batch`), the floorplan and BGA escape in `layout/` (the floorplan through `odw pcb floorplan`), the compaction matrices in `selection/`, and the layer-count inputs in `si/stackup/`.
- `verification/matrix.toml`: every must requirement with how it is verified and what covers it (`opendap.verification/v1`, rendered with `odw verify render` into [`matrix.md`](verification/matrix.md)).
- `bringup/checklist.toml`: every check the specs, ADRs and schematic notes leave to the first boards, with its source (rendered into [`checklist.md`](bringup/checklist.md)).
- `export/`
- `outputs/`: the [committed visual outputs](outputs/README.md) of the main board (RFC [0021](https://github.com/opendap-project/rfcs/blob/main/text/0021-committed-visual-outputs.md)): the schematic as PDF and one SVG per sheet, one SVG per board layer, 3D renders from four fixed views. Declared in `outputs.toml`; `odw render update .` regenerates them, never by hand
- `outputs.toml`
- `docs/`

## License

This folder follows the [REUSE](https://reuse.software) layout: license texts live in the root's `LICENSES/` and the root's `REUSE.toml` maps each path to its license.

- Default: **Creative Commons Attribution-ShareAlike 4.0** (`CC-BY-SA-4.0`)
- `blocks/`, `hardware/`, `interfaces/`, `power/`: **CERN Open Hardware Licence v2 – Strongly Reciprocal** (`CERN-OHL-S-2.0`); their Python tools and tests **GNU GPL v3.0 or later**
- `firmware/`: **MIT** (`MIT`)
- `studies/spice/`: **GNU GPL v3.0 or later** (`GPL-3.0-or-later`); `studies/layout/`, `studies/selection/`, `studies/si/`: **CERN Open Hardware Licence v2 – Strongly Reciprocal** (`CERN-OHL-S-2.0`), their Python tools and tests **GNU GPL v3.0 or later**
- `export/`: **CERN Open Hardware Licence v2 – Weakly Reciprocal** (`CERN-OHL-W-2.0`)
- `docs/`: **Creative Commons Attribution-ShareAlike 4.0** (`CC-BY-SA-4.0`)

Copyright © 2026 The OpenDAP Project.
