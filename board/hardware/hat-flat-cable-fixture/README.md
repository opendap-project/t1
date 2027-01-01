# HAT flat cable fixture board

The fixture board of the T1 HAT flat cable's coupons C2 and C3 ([spec](../../docs/specs/hat-flat-cable.md) §14). It is a rigid 4-layer board with one DF40C-50DS-0.4V(51) receptacle wired with the T1 HAT mount's contact map. Each pair conductor runs to its own edge-mount SMA jack on a 50 Ω leg, and the power lines run to four-wire pads. The cable mates it as it mates the T1, so one board serves either end. The 2×-thru that de-embeds it is [`../hat-flat-cable-2xthru/`](../hat-flat-cable-2xthru/README.md).

The board is generated from data. `fixture.toml` and the HAT mount ([`interfaces/hat-mount/`](../../../interfaces/hat-mount/)) give the parts and the legs. `pcb/layout.py` plans the legs: one length (meanders), every corner at 45°. KiCad's Python writes the board.

| Path | What |
|---|---|
| `fixture.toml` | Board size, receptacle, jacks, legs, pads and holes. By hand |
| `stackup.toml` | The fab's 4-layers Regular 1.6 mm stack-up and the 50 Ω leg class (`odw stackup check`). By hand |
| `schematic.toml`, `generator/fixture.py` | The schematic project and its plugin: `odw sch generate board/hardware/hat-flat-cable-fixture/schematic.toml` writes the `.kicad_sch`, `.kicad_pro`, the library tables and the stock lands it takes with normalised silk (`../lib/footprints/T1_HAT_Cable_Fixture.pretty/`, with the main board's `pcb/silklands.py`) |
| `pcb/layout.py`, `pcb/kicad_write.py`, `pcb/build.py` | The board: `python3 board/hardware/hat-flat-cable-fixture/pcb/build.py [--drc\|--check]` |
| `pcb/tests/` | The plan's tests: nets from the HAT mount, one leg length, 45° corners, widths, clearances, jacks on the edge, the four-wire sense pads, the cable band |
| `hat-flat-cable-fixture.dru.toml`, `.kicad_dru` | PCBWay multilayer (1 oz), the craft rules and `../rules/hat-flat-cable-fixture.kicad_dru`, composed by `odw dru compose` |
| `hat-flat-cable-fixture.craft.toml` | Craft configuration (target Q1) |
| `fab-notes.toml` | Fab notes and questions; the package: `python3 board/hardware/hat-flat-cable/pcb/fab.py --project board/hardware/hat-flat-cable-fixture` |
| `probe.toml`, `consign.toml` | The bare board's flying-probe coverage (`odw pcb probe`: every land) and the consigned lines (the cable's `pcb/fab.py --boards N` adds the consignment list); checked with the stencil at the notes' thickness by the cable's `pcb/tests/test_readiness.py` |

Checks: ERC 0; DRC under the composed rules 0 violations, 0 unconnected, parity clean; `odw craft check` at Q1 (above it: the SMA land's silk beyond the board edge, CRAFT-08; no stack-up table, CRAFT-61; no OpenDAP mark, CRAFT-22).
