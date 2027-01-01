# T1 side-key strips project

The KiCad 10 projects of the T1 side-key strips: the two 2-layer flex strips that carry the side buttons' switches and mate an FH35C-9S on the board's back ([spec](../../../board/docs/specs/side-key-flex.md)). Both are generated from one data file, `strips.toml`; edit the data or the generators and run them again, never a generated file by hand. Prototype 1 targets quality level Q1 ([RFC 0010](https://github.com/opendap-project/rfcs/blob/main/text/0010-quality-levels.md)).

- **Schematics:** tools' schematic engine (`odw sch generate left/schematic.toml`, and `right/`) runs `generator/strip.py`, which draws the tail (contact map: spec §2) and the strip's EVQ-P7 switches, each line to ground. The switches keep the board's references and nets. `--check` fails on any stale output.
- **Boards:** `python3 pcb/build.py [left|right]` computes each strip in plain Python (`pcb/layout.py`) from `strips.toml`, takes references, symbol paths and net names from the schematic's netlist, writes the board with KiCad's Python (`pcb/kicad_write.py`), applies the route data (`--route`: tools' `odw route`, `route/profile.toml`) and clips the footprints' silk (tools' `odw pcb silk`). `--check` fails on a stale board, `--drc` runs KiCad's DRC with the composed rules.
- **Budget:** `python3 pcb/build.py --budget` prints the tail's budget against the bend rule (FFX-28) and each lock's clearance to the switch lands, for both strips, as an evaluation matrix; it exits 1 while a row fails.

## Status

**Not buildable yet: no board file is committed.** The budget matrix fails on two points of the spec, both open:

| Row | Value | Limit | What it needs |
|---|---|---|---|
| Flat tail between the steel's edge and the PI stiffener's start | 3.76 mm | 4.97 mm (the S-bend's 2.97 mm developed length plus 1.0 mm each side, FFX-28) | The connector's mouth at \|x\| ≤ 21.8 instead of 23.0 ± 0.5 (K1), or another bend |
| Lock holes and the locating slot to the nearest switch land | −0.29 to −0.45 mm (overlap) | 0.3 mm (the fab's hole to copper) | The locks moved out of the 1.1 mm gaps between the switches' land rows (spec §6, §7) |

**OPEN** in the data until K1 places the board's connectors: the tail's position (`tail_y`) and the mouth line (`mouth_x`), from which the tail's length is computed; the FH35C's insertion depth (**UNVERIFIED**, taken as the tail's stiffened length). The lock nut's land has no part (spec §6): an `OPEN_NUT_LAND` keep-out marks where it goes.

## Layout

| Path | What it is |
|---|---|
| `strips.toml` | The strips' design data: outlines, switches, locks, stiffeners, the bend, the tail contact map. Each value cites the spec. By hand |
| `generator/` | The schematic plugin (`strip.py`) and its catalog (`parts.py`) |
| `left/`, `right/` | One KiCad project per strip: `schematic.toml`, the generated project, root sheet, `tail.kicad_sch` and `switches.kicad_sch`, library tables; the rule sources (`side-key-<side>.dru.toml`) and the composed rules; the craft check configuration |
| `pcb/` | `layout.py` (outline, lock holes, parts, tail, bend, stiffeners, the budget), `kicad_write.py` (KiCad's Python), `build.py`, `env.py`; tests: `python3 -m unittest discover -s pcb/tests` |
| `route/profile.toml` | The route profile for both strips (the GND plane on L2) |
| `stackup.toml` | The touch faceplate flex's stack-up v1, unchanged (spec §3; a test keeps them equal) |
| `fab-notes.toml` | The fab notes and the questions for the fab, for both strips; `pcb/build.py` writes them on each board's `User.Comments` layer |

Product rules: [`../rules/side-key-flex.kicad_dru`](../rules/side-key-flex.kicad_dru); net classes: [`../rules/side-key-flex-netclasses.toml`](../rules/side-key-flex-netclasses.toml).

## Checks

| Check | Result |
|---|---|
| ERC (`odw sch generate`, kicad-cli), both strips | 0 violations |
| `pcb/tests` | pass |
| `pcb/build.py --budget` | fails: the two rows above |
