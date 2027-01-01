# HAT flat cable coupon C3

Coupon C3 of the T1 HAT flat cable ([spec](../../docs/specs/hat-flat-cable.md) §14): the production cable at 40 mm, the shortest the spec allows (HFC-27), measured flat as C2 to separate the connector regions from the body's loss. It is ordered on the same panel as the cable.

Everything is the cable's generator ([`../hat-flat-cable/`](../hat-flat-cable/README.md)) on this folder's `cable.toml`, which extends the cable's and changes only the length and the fold (none: C3 is never folded; C4 holds C2 folded). The ends, the mating and the rules are the cable's.

| Path | What |
|---|---|
| `cable.toml` | What differs from the cable: length 40 mm, no fold, the project's title. By hand |
| `schematic.toml` | The schematic project; its plugin is the cable's `generator/cable.py`. `odw sch generate board/hardware/hat-flat-cable-c3/schematic.toml` writes the `.kicad_sch`, `.kicad_pro` and library tables |
| `hat-flat-cable-c3.kicad_pcb` | The board: `python3 board/hardware/hat-flat-cable/pcb/build.py --project board/hardware/hat-flat-cable-c3 [--drc\|--check]` |
| `hat-flat-cable-c3.dru.toml`, `.kicad_dru` | The cable's rule sources, composed by `odw dru compose` |
| `hat-flat-cable-c3.craft.toml` | The cable's craft configuration (flex, target Q1) |
| `fab-notes.toml` | The cable's notes for this build; the package: `python3 board/hardware/hat-flat-cable/pcb/fab.py --project board/hardware/hat-flat-cable-c3` (the cable's stack-up) |
| `probe.toml`, `consign.toml` | The bare board's flying-probe coverage (`odw pcb probe`: every land, over a stiffener, clear of the bend) and the consigned lines (the cable's `pcb/fab.py --boards N` adds the consignment list); checked with the stencil at the notes' thickness by the cable's `pcb/tests/test_readiness.py` |

Checks: ERC 0; DRC under the composed rules 0 errors, 0 unconnected, parity clean (warnings: the DF40's coverlay opening per row, and CRAFT-45 until the craft rules take the flex via); `odw craft check` at Q1; the cable's tests (`pcb/tests/test_coupon.py`).
