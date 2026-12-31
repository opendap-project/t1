# Product rules

The touch faceplate flex's product rules, from the [faceplate flex specification](../../docs/specs/faceplate-flex.md) (FFX rows; its §12 maps each row to what enforces it):

- `faceplate-flex.kicad_dru`: the rules, named `T1-FFX FFX-12 [Q1]: …`, with the main board's severity convention (a Q0 or Q1 rule with a sourced value is an error, an **UNVERIFIED** value a warning).
- `faceplate-flex-netclasses.toml`: the classes `MIPI_100D` (89 µm / 150 µm on L1, from [`../faceplate-flex/stackup.toml`](../faceplate-flex/stackup.toml)), `PWR_FP_3V3`, `PWR_0V3`, `PWR_BL_30V`, `PWR_MIC` and `LS`.
- `test/make_ffx_test_board.py` builds `test/faceplate-flex-rules-test.kicad_pcb` (two copper layers) on tools' `TestBoard` at the tools release `../../component.toml` pins (through `ODAP_TOOLS_DIR`), and copies the rules beside it; `odw dru test hardware/rules/test/faceplate-flex-rules-test.kicad_pcb` (tools v0.5.32 or later; it runs the DRC check of the tools release `../../component.toml` pins) on it: 9/9 rules fire once in the FAIL column, nothing in the PASS column.
- [`../faceplate-flex/faceplate-flex.dru.toml`](../faceplate-flex/faceplate-flex.dru.toml) composes libs `pcbway-flex`, `opendap-craft` (with the CRAFT-205 bend-zone rules) and these rules into `../faceplate-flex/faceplate-flex.kicad_dru`.

libs is the release the component pins in [`../../component.toml`](../../component.toml) (`[consumes] libs`), reached through `${ODAP_LIBS_DIR}`: the workspace's libs checkout, which must be at that tag. Tools' `odw dru`, the `kicad-erc` and `kicad-drc` hooks and the fab package set it; for the test board, set it with `python3 <tools>/electronics/pcb/consumes.py libs-dir .` from the component folder.

Layers: L1 = `F.Cu` the DSI pairs, low-speed lines, supplies and pads; L2 = `B.Cu` the `GND` plane. The rules rely on one convention: a rule area `FFX_CONNECTOR` over the FH35C tail and each FH12 with its escape, where lines reach pads at the connector's pitch (FFX-13, FFX-18 to FFX-20). A rule area `FFX_TAIL` covers only the FH35C tail's mating area (its fingers and the outline beside them): there copper to outline is 0.15 mm (FFX-04: the connector's catalog p. 5 puts the outer fingers 0.15 mm from the side and the front row 0.2 ± 0.1 mm from the tip), which takes precedence over the fab set's provisional 0.30 mm in the composed file; everywhere else the fab set's value holds. Bend zones are the craft standard's rule areas `BEND<n>_R<mm>_A<deg>_<S|D>`.

Not DRC: matching within a pair and clock to lane 0 (FFX-14), the L2 plane under the pairs (FFX-15), BL_LEDA and BL_LEDK side by side and BL_LEDK never on `GND` (FFX-24), and the tail's back copper (FFX-07, the `fpc-tail` footprint's keep-out): review items (spec §12).

Composed with the fab flex rules, no fab or craft rule fires on the DSI pairs (89 µm, above the 3 mil minimum with margin for the etch) or on supplies drawn at their rule widths.
