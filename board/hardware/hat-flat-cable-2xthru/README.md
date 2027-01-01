# HAT flat cable 2×-thru

The 2×-thru board of the T1 HAT flat cable's fixture ([spec](../../docs/specs/hat-flat-cable.md) §14, C2). Two of the [fixture board](../hat-flat-cable-fixture/README.md)'s SMA transitions are joined by one 50 Ω microstrip as long as two of its legs, on its stack-up, so its measurement de-embeds the fixture from C2's (IEEE 370 2×-thru). Build it on the same panel as the fixture board.

`pcb/layout.py` reads the line from the fixture's plan, never from typed numbers. The length is twice a leg (every leg is one length). The centre neck is twice the legs' mean neck at the neck width. The board's width is rounded to the placement grid. The fixture's builder and writer build it.

| Path | What |
|---|---|
| `thru.toml` | Board height, grid, holes, and the fixture's stack-up and data it is built on. By hand |
| `schematic.toml`, `generator/thru.py` | The schematic project and its plugin: `odw sch generate board/hardware/hat-flat-cable-2xthru/schematic.toml` |
| `pcb/layout.py`, `pcb/tests/` | The plan and its tests (two legs' length, the neck, the fixture's SMA transition at each end, the grid) |
| `hat-flat-cable-2xthru.kicad_pcb` | The board: `python3 board/hardware/hat-flat-cable-fixture/pcb/build.py --project board/hardware/hat-flat-cable-2xthru [--drc\|--check]` |
| `hat-flat-cable-2xthru.dru.toml`, `.kicad_dru` | The fixture's rule sources, composed by `odw dru compose` |
| `hat-flat-cable-2xthru.craft.toml` | Craft configuration (target Q1) |
| `fab-notes.toml` | Fab notes and questions; the package: `python3 board/hardware/hat-flat-cable/pcb/fab.py --project board/hardware/hat-flat-cable-2xthru` (the fixture's stack-up, named in `thru.toml`) |
| `probe.toml`, `consign.toml` | The bare board's flying-probe coverage (`odw pcb probe`: every land) and the consigned lines (the cable's `pcb/fab.py --boards N` adds the consignment list); checked with the stencil at the notes' thickness by the cable's `pcb/tests/test_readiness.py` |

Checks: ERC 0; DRC under the composed rules 0 violations, 0 unconnected, parity clean; `odw craft check` at Q1 (above it: CRAFT-08, CRAFT-61 and CRAFT-22, as the fixture board).
