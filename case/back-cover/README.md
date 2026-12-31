# Back cover

The T1's basic back cover (CASE-025, [case ADR 0005](../docs/adr/0005-the-back-cover-snaps-into-recesses-in-the-core-walls.md)): a plate inset in the core's back opening, held by snap hooks whose noses enter recesses in the walls' inner faces, seated on ledges beside them. It is generated from data with [FreeCAD](https://www.freecad.org) 1.1, run headless, like the case core.

## Layout

- `cover.toml`: the values the cover decides, each with its status and source.
- `cad/plan.py`: the plate, the hooks, and the core's recesses, seat ledges and pry scallop, as data (plain Python); the hooks' strain and forces by the cantilever snap-fit equations.
- `cad/check.py`: the hooks' strain and forces, their sites on straight stretches of the walls, and their clearance to the battery, the HAT cable's volumes, the speaker box and its mount, and the core's openings.
- `cad/build.py`: builds the solid with the case core's FreeCAD writer, writes `case/export/t1-back-cover.step` and `cad/checks.md`, and runs `odw mech interfere` against the core's and the speaker box's STEPs; `--check` compares `cad/checks.md` with the data without FreeCAD.
- `cad/tests/`: `python3 -m unittest discover -s case/back-cover/cad/tests`.

The case core builds the recesses, seats and pry scallop from this plan (`case/core/cad/plan.py`, `back_cover_catches`).
