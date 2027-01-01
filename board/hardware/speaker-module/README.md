# Speaker module board

The module board of the T1 speaker box ([board ADR 0035](../../docs/adr/0035-the-speaker-in-its-own-box-under-the-jacks.md)). It is a rigid 2-layer FR-4 board, 0.6 mm thick, with an ENIG finish. Its back face faces the speaker and carries two bare gold lands, TP201 (SPK_P) and TP202 (SPK_N), where the CMS-20143-158S's springs press. Its front face faces the main board and carries two Mill-Max 0919-0 spring pins, J301 and J302. They press on the main board's TP5501 and TP5502. Each net runs on one trace and one via. Two unplated holes locate the board on the box's pegs. It has no other part.

The board is generated from data. `module.toml` gives every position in the T1 device frame, taken from the case core's speaker box (`case/core/core.toml` `[speaker]`), the main board's pads and the speaker's data sheet. `pcb/layout.py` turns those positions into the board's own frame. KiCad's Python writes the board. The build is shared with the HAT cable's fixture boards (`../hat-flat-cable-fixture/pcb/build.py --project`).

| Path | What |
|---|---|
| `module.toml` | Outline, speaker lands, spring pins, route and holes, with their sources. By hand |
| `stackup.toml` | The 2-layer 0.6 mm stack-up (`odw stackup check`). By hand |
| `schematic.toml`, `generator/module.py` | The schematic project and its plugin. `odw sch generate board/hardware/speaker-module/schematic.toml` writes the `.kicad_sch`, the `.kicad_pro`, the library tables and the board's own lands (`../lib/footprints/T1_Speaker_Module.pretty/`) |
| `pcb/layout.py` | The board's plan. Build it with `python3 board/hardware/hat-flat-cable-fixture/pcb/build.py --project board/hardware/speaker-module [--drc\|--check]` |
| `pcb/tests/` | The plan's tests: board inside the box, pins over the main board's pads, spring tips on their lands, polarity, nets, clearances, copper to edge |
| `speaker-module.dru.toml`, `.kicad_dru` | PCBWay multilayer rules (1 oz; a 2-layer board meets their outer-layer figures), the craft rules and `../rules/speaker-module.kicad_dru`, composed by `odw dru compose` |
| `speaker-module.craft.toml` | Craft configuration (target Q1) |
| `fab-notes.toml` | Fab notes and questions. Build the package with `python3 board/hardware/hat-flat-cable/pcb/fab.py --project board/hardware/speaker-module` |
| `probe.toml`, `consign.toml` | The bare board's flying-probe coverage (`odw pcb probe`: every land) and the consigned lines (the cable's `pcb/fab.py --boards N` adds the consignment list); checked with the stencil at the notes' thickness by the cable's `pcb/tests/test_readiness.py` |
| `panel.toml`, `speaker-module.facts.json`, `speaker-module-panel.results.md`, `.tabs.json` | The production panel (`odw pcb panel`: 3 x 2 boards between 5 mm rails, two tabs on each short edge, 73.4 x 55.45 mm) and the board facts it reads (`pcb/facts.py`: the outline and each part's courtyard box, from the board file); the package draws the panel with KiKit (`pcb/fab.py` passes `--panel`). `panel.toml` by hand, the rest generated |

Checks:

- ERC: 0 violations.
- DRC under the composed rules: 0 violations, 0 unconnected, parity clean.
- Panel (`odw pcb panel`): every tab on a free span and on a rail or the facing board, 40.47 mm of outline at most between tabs (60 mm recommended); the KiKit build writes the panel's Gerbers.
- `odw craft check`: Q1 reached.

UNVERIFIED:

- The lands' outer edge is read from the data sheet drawing's scale, at about 0.45 mm beyond the speaker's edge.
- The pins' 2.0 mm land is not yet Mill-Max's recommended land.
