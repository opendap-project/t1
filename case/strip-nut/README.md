<!--
SPDX-FileCopyrightText: 2027 The OpenDAP Project
SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Strip nut

The thread each side-key strip's lock screw goes into ([case ADR 0009](../docs/adr/0009-the-side-buttons-are-side-key-flex-strips-set-at-assembly.md) item 6): a brass plate, 2.6 mm square and 1.0 mm thick, tapped M1.6 × 0.35 6H through, tin over nickel. It is reflowed on each strip's lock land with the switches; four per device, two on each strip. An M1.6 × 3 PH0 screw, driven from the back through the rib's slot, threads into it and clamps the rib between its head and the strip's stiffener. The screw's tension carries the load; the solder only holds the plate in place.

No catalogue SMT nut fits the strips' 2.6 mm envelope: the [side-key-nut study](../studies/side-key-nut/README.md) tried the nearest one, widened and not, before keeping this plate.

- `nut.toml`: the part's data. Its size and thickness are read from where they are decided: the wall-band study's land and the side-key-link study's thread.
- `cad/plan.py`: the features, in the part's own frame (origin on the thread's axis at the soldered face).
- `cad/build.py`: builds the STEP, `case/export/t1-strip-nut.step`, with the case core's FreeCAD writer, and writes `cad/checks.md`; `--check` compares `cad/checks.md` with the data without FreeCAD.
- `drawing.toml` and `cad/drawing.py`: the fab drawing (engine: `case/cad/sheet.py`). They write `drawing.md` and the sheet, `case/export/t1-strip-nut-drawing.svg`, which `odw render update case` prints to PDF (`case/outputs.toml`). `--check` also fails when the thread's position tolerance is no longer half the clearance the flex's lock hole leaves round the screw.
- `cad/tests/`: `python3 -m unittest discover -s case/strip-nut/cad/tests`.

**Manufacturing.** At low scale, cut from bar or plate, tapped and tin-plated in a batch, then placed by hand on the paste before the strips' reflow. At high scale, stamped or cut, tapped and barrel-plated, supplied on tape or in trays for pick-and-place.

**UNVERIFIED.** The plating's thicknesses are not chosen. The brass grade is not chosen.
