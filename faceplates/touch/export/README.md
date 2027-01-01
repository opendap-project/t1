# Export

What this component publishes for other components and for the product integration (`t1`), following the [component export contract](https://github.com/opendap-project/tools/blob/main/core/docs/specs/component-export.md). Consumers read only this folder, never the sources.

| File | What it is |
|---|---|
| `component.yaml` | The export's description: name, the t1 release tag it is committed with, the interface the faceplate implements (the faceplate interface, at its `interface.toml` revision), the files and the frame's mass and centre of gravity (`case/frame/cad/props.json`, at its provisional density) |
| `t1-touch-faceplate-flex.step` | The faceplate flex as assembled, flat, as fabricated: the flex and every placed part with a model, by kicad-cli (`--subst-models --no-unspecified`). Every part is in it, in full; the assembly figures lighten the mesh themselves. The display, the lens and the sleeves have no STEP yet; the stiffeners are not drawn |
| `t1-touch-faceplate-frame.step` | The frame, in place in the device frame (CASE-012, z from the sleeves' rings at 5.0 to the front at 12.5), built by `case/frame/cad/build.py` from `case/frame/frame.toml`; **PROVISIONAL** |
| `t1-touch-faceplate-display-envelope.step` | The display module's envelope, in place: its largest outline (the E35GH's size plus its ±0.3 general tolerance) pushed into the frame's datum corner, from the seat (z 6.1) through the display's 5.5 layer. The module is not modelled; this box stands for it in interference checks and figures. Built by `case/frame/cad/build.py` |
| `t1-touch-faceplate-frame-drawing.svg` | The frame's fab drawing, written by `case/frame/cad/drawing.py`; its PDF is in `outputs/` (`odw render update faceplates/touch`) |
| `t1-touch-faceplate.step.json` | What the STEP was taken from: the board file and its sha256, and the parts exported |

## Frame

x and y are the device frame (origin at the main board's centre, +x across, +y towards the top wall, millimetres): the flex is drawn in the main board's page frame, KiCad's (100, 100) mm as the device origin, and the STEP is exported from there. In z, kicad-cli draws the flex flat with z = 0 at its back face (L2). The flex's geometry is the spec's **PROVISIONAL** flat one, with no fold yet, its tail on the main board's J5301 as placed there ([faceplate flex spec](../docs/specs/faceplate-flex.md)). Every part is on L1 and the foot lies at the seat: place the STEP at z 6.15 (its back face; L1 at 6.318 in the anchor stack). The foot's 0.2 mm FR-4 stiffener, which the STEP does not carry, hangs below it into the board-to-seat gap (spec §9 item 3, `pcb/zbudget.py`).

## Generation

```sh
python3 faceplates/touch/hardware/faceplate-flex/pcb/export.py            # the STEP, the record and component.yaml
python3 faceplates/touch/hardware/faceplate-flex/pcb/export.py --check    # exit 1 when the record or component.yaml is stale
```

kicad-cli's STEP is not byte-stable from one run to the next, so the pre-commit hook compares the record and `component.yaml`: a change to the flex's board or to the faceplate interface's revision makes it fail until `export.py` runs again.
