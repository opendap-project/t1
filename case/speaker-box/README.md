# Speaker box

The T1 speaker box (board ADR 0035, [case ADR 0004](../docs/adr/0004-the-speaker-box-closed-by-its-module-board.md)): a body that holds the Same Sky CMS-20143-158S face down over its front volume and ducts it to the core's slit, closed by the speaker module board, fixed into the case core by one screw and located by two dowels. It is generated from data with [FreeCAD](https://www.freecad.org) 1.1, run headless, like the case core.

## Layout

- `box.toml`: the values the box decides, each with its status and source.
- `cad/plan.py`: the body's features, the parts it holds, its back chamber and the core's lugs, as data (plain Python). The extension's length is searched: the shortest that gives the target back volume.
- `cad/check.py`: the springs' window and the spring pins' height, the box's in-plane fit at the pins, its clearances, the duct against the core's slit, the back volume and the module board's hole webs (plain Python).
- `cad/freecad_write.py`: builds the body and measures the back chamber (run by freecadcmd).
- `cad/build.py`: runs them, writes `case/export/t1-speaker-box.step` and `cad/checks.md`, and runs `odw mech interfere` against the board's and the core's STEPs; `--check` compares `cad/checks.md` with the data without FreeCAD.
- `drawing.toml` and `cad/drawing.py`: the speaker box's fab drawing (engine: `case/cad/sheet.py`). The data names the datums and the critical features with their tolerances and sources; the tool reads every nominal from the plan and writes `drawing.md` and the sheet, `case/export/t1-speaker-box-drawing.svg`, printed to PDF by `odw render update case` (`case/outputs.toml`); `--check` fails on a missing feature, a tolerance that no longer equals the data it cites, or a stale output.
- `cad/tests/`: `python3 -m unittest discover -s case/speaker-box/cad/tests`.

The case core builds the lugs, dowel holes and the insert's boss and hole from this plan (`case/core/cad/plan.py`, `speaker_mount`).
