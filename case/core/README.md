# Mechanics

The case core is generated from data with [FreeCAD](https://www.freecad.org) 1.1, run headless; nothing in it is drawn by hand. The [case core spec](../docs/specs/core.md) describes it.

## Layout

- `core.toml`: the values the case decides, each with its status (decided or provisional) and its source. Everything else is read at run time from its owner (the envelope record, the board export, the faceplate interface).
- `cad/plan.py`: the features as data, in build order (plain Python).
- `cad/check.py`: the checks of the plan against the board facts (plain Python).
- `cad/interior.py`: writes `interior.toml`, what the floor-retention and wall-band studies decide inside the core (the ledges and their dots' pockets, the pack's stops, the side-key strips' ribs, locks and pin, the sheet's notches), and checks the back cover's preload patches against the stops; `--check` compares without writing. The plan builds `interior.toml` as it stands; the studies read the plan without it.
- `cad/hatroute.py`: the HAT flat cable's route through the case as an evaluation matrix (plain Python).
- `cad/freecad_write.py`: builds the solid from the plan (run by freecadcmd).
- `cad/build.py`: runs them, writes `case/export/` and `cad/checks.md`, and runs `odw mech interfere` against the board's STEP; `--check` compares `cad/checks.md` with the data without FreeCAD.
- `cad/tests/`: the planner's and the checks' tests (`python3 -m unittest discover tests` from `cad/`).
- `cad/checks.md`: the evaluation matrices (generated).
