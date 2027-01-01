# Pocket floor

The T1's pocket floor ([case ADR 0007](../docs/adr/0007-the-pocket-floor-is-an-aluminium-sheet.md)) sits between the board's back and the battery: an aluminium 5052-H32 sheet, 0.3 mm thick, with a 0.05 mm polyimide liner on its board face. It is generated from data with [FreeCAD](https://www.freecad.org) 1.1, run headless, like the case core.

- `floor.toml`: the sheet, the liner, the clearances and what the case core builds for the sheet, each value with its status.
- `cad/plan.py`: `split`, called by the case core's plan. It removes the core's PC floor, adds the datum pillars' ribs (each to its nearest wall), and returns the sheet with a hole for every core cut and solid through it. Holes that would leave a web under 0.6 mm at the sheet's edge merge into one notch. The core's plan then adds the notches the studies decide (`case/core/interior.toml`): at each side-key strip and behind the back cover's seats. The ledges the sheet bears on stand in front of it ([case ADR 0008](../docs/adr/0008-the-pocket-floor-rests-on-ledges-in-front-and-the-pack-bottoms-on-rigid-stops.md)) and are part of the core's interior.
- `cad/build.py`: writes `case/export/t1-pocket-floor.step` and `cad/checks.md`, and runs `odw mech interfere` against the board's and the core's STEPs. `--check` compares `cad/checks.md` with the data, without FreeCAD.
- `cad/tests/`: `python3 -m unittest discover -s case/pocket-floor/cad/tests`.

The material choice is the [pocket floor study](../studies/pocket-floor/README.md)'s.
