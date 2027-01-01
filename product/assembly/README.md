# Assembly

The complete OpenDAP T1 in [FreeCAD](https://www.freecad.org) 1.1, built only from the `export/` folders of its components, each imported as a single body.

The device's mechanical BOM and assembly sequence are generated here from the components' exports and `interfaces/`:

| File | What it is |
|---|---|
| `assembly.toml` | The parts the case's export does not list (the board, the speaker module, the faceplate, the anchor screws, the pack) and the order every part goes together in, each step with its reason and source |
| `assembly.py` | Reads `assembly.toml`, the case's parts export (`case/export/t1-case-parts.toml`) and `interfaces/`, checks every recorded value against the file it cites and that each part is fitted once, and writes the two files below (`--check` in pre-commit). It reads only `export/` folders and `interfaces/` |
| `t1-mech-bom.md` | Every mechanical part per device: quantity, kind, specification, status, source and the step that fits it, then the parts not settled yet |
| `t1-assembly-sequence.md` | The steps in order: parts, action, tool, torque or force, the check after the step, why it comes there and its source; then the tools |
| `instructions.toml` | What each step's page of the prototype's assembly instructions needs beyond the sequence: its fixture |
| `instructions.py` | Writes the instructions as A4 sheets in `instructions/`: a cover (scope, how to read a page, the steps, the tools by step, the BOM in figures), then one page per step with the parts it adds (their BOM lines, quantities, kinds and status), the tools, torques, forces and consumables, the fixture, the action, the check to pass before the next step, why the step sits there and its source. Whatever the data marks UNVERIFIED, and every part whose status is UNVERIFIED or open, carries the UNVERIFIED mark. `--check` in pre-commit, with its tests |
| `instructions/page-NN.svg` | The sheets; `odw render update product` prints them as one PDF, `product/outputs/t1-assembly-instructions/t1-assembly-instructions.pdf` (`product/outputs.toml`) |
