# T1 side-key strips project

The KiCad 10 projects of the T1 side-key strips: the two 2-layer flex strips that carry the side buttons' switches and mate an FH35C-9S on the board's back ([spec](../../docs/specs/side-key-flex.md)). Both are generated from one data file, `strips.toml`; edit the data or the generators and run them again, never a generated file by hand. Prototype 1 targets quality level Q1 ([RFC 0010](https://github.com/opendap-project/rfcs/blob/main/text/0010-quality-levels.md)).

- **Schematics:** tools' schematic engine (`odw sch generate left/schematic.toml`, and `right/`) runs `generator/strip.py`, which draws the tail (contact map: spec §2) and the strip's EVQ-P7 switches, each line to ground. The switches keep the board's references and nets. `--check` fails on any stale output.
- **Boards:** `python3 pcb/build.py [left|right]` computes each strip in plain Python (`pcb/layout.py`) from `strips.toml` and the case data. The tail's stubs, the GND bar that joins contacts 1 to 6 and the switch lines (along the tail, then 45 degrees into a lane beside the signal lands) are drawn there; the router places only the GND plane's vias. It takes references, symbol paths and net names from the schematic's netlist, writes the board with KiCad's Python (`pcb/kicad_write.py`), applies the route data (`--route`: tools' `odw route`, `route/profile.toml`) and clips the footprints' silk (tools' `odw pcb silk`). `--check` fails on a stale board, `--drc` runs KiCad's DRC with the composed rules.
- **Fab package:** `python3 pcb/fab.py left|right` runs tools' `odw pcb fab` with the stack-up, the fab notes and the strip's title; the package includes the IPC-D-356 netlist and the flex outputs (stiffener layers, bend lines, drawing). It goes in `<side>/fab/`, which is never committed. The strips come in the fab's own flex array, both strips together (fab notes Q6): tools' `odw pcb panel` does not draw flex arrays yet, and the fab publishes no flex array rules to check one against.
- **Budget:** `python3 pcb/build.py --budget` prints the tail's budget against the bend rule (FFX-28) and each lock's clearance to the switch lands, for both strips, as an evaluation matrix; it exits 1 while a row fails.

## Status

**PROVISIONAL, not for fabrication.** Both boards are built, routed and checked (Checks below). What is still open:

- **OPEN** until K1 places the board's connectors: the tail's position (`tail_y`) and the mouth line (`mouth_x`, |x| 21.0 ± 0.5), which give the tail's length. The budget takes the worst mouth, 21.5.
- **UNVERIFIED:** the FH35C's insertion depth, taken as the tail's stiffened length.

The lock nut is the case's strip nut (`case/strip-nut`, a tapped plate): `pcb/layout.py` draws its land (an unplated 1.8 mm hole with front copper over the 2.6 mm envelope, paste kept 0.2 mm back from the hole), and the generator writes it to `lib/footprints/Side_Key_Flex.pretty/` with the case's STEP as its model.

The strips' geometry (outlines, switch and lock positions, the lands, the lock hole and the nut's envelope) comes from the case's wall-band data (`case/studies/wall-band/inputs.toml`, which the case core is built from). `pcb/layout.py` reads it there, so the strips and the core cannot drift apart, and a test holds the mouth line to spec §7.

## Layout

| Path | What it is |
|---|---|
| `strips.toml` | The flex's own data: footprints, stiffeners, the bend, the mouth line, the tail contact map, each strip's switches (references, nets) and the tail's position. It points at the case data for the geometry. Each value cites the spec. By hand |
| `generator/` | The schematic plugin (`strip.py`) and its catalog (`parts.py`) |
| `lib/footprints/Side_Key_Flex.pretty/` | The strip nut's land (`StripNut_Land`), written by the generator from `pcb/layout.py` |
| `left/`, `right/` | One KiCad project per strip: `schematic.toml`, the generated project, root sheet, `tail.kicad_sch` and `switches.kicad_sch`, library tables; the rule sources (`side-key-<side>.dru.toml`) and the composed rules; the craft check configuration |
| `pcb/` | `layout.py` (outline, parts, the strip nut's land, tail, bend, stiffeners, the budget), `kicad_write.py` (KiCad's Python), `build.py`, `fab.py` (the fab package), `export.py` (the component's `export/`: each strip's STEP), `env.py`; tests: `python3 -m unittest discover -s pcb/tests` |
| `probe.toml` | The bare strips' flying-probe access (`odw pcb probe`), as the touch faceplate flex's |
| `consign.toml` | The consigned lines (the EVQ-P7 switches and the strip nut): `pcb/fab.py <side> --boards N` adds the consignment list with the pieces to supply |
| `route/profile.toml` | The route profile for both strips (the GND plane on L2) |
| `stackup.toml` | The touch faceplate flex's stack-up v1, unchanged (spec §3; a test keeps them equal) |
| `fab-notes.toml` | The fab notes and the questions for the fab, for both strips; `pcb/build.py` writes them on each board's `User.Comments` layer |

Product rules: [`../rules/side-key-flex.kicad_dru`](../rules/side-key-flex.kicad_dru); net classes: [`../rules/side-key-flex-netclasses.toml`](../rules/side-key-flex-netclasses.toml).

## Checks

| Check | Result |
|---|---|
| ERC (`odw sch generate`, kicad-cli), both strips | 0 violations |
| DRC (`pcb/build.py --drc`, the composed rules), both strips | 0 errors, 0 unconnected, 0 parity; warnings: the router's 90-degree corners (CRAFT-41, a Q3 row) and KiCad's library comparison |
| `pcb/build.py --budget` | every row passes: the tail against FFX-28 at the worst mouth (21.5), the locks against the lands and the outline |
| `pcb/tests` (layout, lines, bars, budget, stack-up, probe) | pass |
| Flying-probe access (`odw pcb probe`, `probe.toml`) | every net reached: left 4, right 2 |
| Stencil (`odw pcb stencil`, area-ratio floor 0.66; `pcb/tests/test_stencil.py` at the notes' thickness) | every aperture passes at 0.08, 0.10 and 0.12 mm: left 12, right 4; the fab notes take 0.08 mm |
| `pcb/build.py --check` | the committed boards are current |
