# Export

What this component publishes for other components and for the product integration (`t1`), following the [component export contract](https://github.com/opendap-project/tools/blob/main/core/docs/specs/component-export.md). Consumers read only this folder, never the sources.

| File | What it is |
|---|---|
| `component.yaml` | The export's description: name, the t1 release tag it is committed with, no interfaces, and the files |
| `t1-side-key-left.step`, `t1-side-key-right.step` | Each strip as assembled, flat, as fabricated: the flex and every placed part with a model (the EVQ-P7 switches and the strip nuts, the case's `t1-strip-nut.step`), by kicad-cli (`--subst-models --no-unspecified`). Small passives (references starting with R or C) are left out so the figures stay light; the strips carry none today. The stiffeners are not drawn |
| `t1-side-keys.step.json` | What the STEPs were taken from: each strip's board file and its sha256, the parts exported, and the sha256 of the models the boards read from this repository (the strip nut) |

## Frame

x and y are the device frame (origin at the main board's centre, +x across, +y towards the top wall, millimetres): the strips are drawn with KiCad's (100, 100) mm as the device origin, and the STEP is exported from there. In z, kicad-cli draws the flex with z = 0 at its back face (the rib side) and the parts above it; in the device the strip's stiffener rests on its rib face at z 1.742, parallel to the board ([side-key flex spec](../docs/specs/side-key-flex.md) §1, §7), so the flex's back face sits 0.3 mm (the steel) above that, at z 2.042. The tail is drawn flat; its S-bend is in the spec (§5).

## Generation

```sh
python3 side-keys/hardware/side-key-flex/pcb/export.py            # the STEPs, the record and component.yaml
python3 side-keys/hardware/side-key-flex/pcb/export.py --check    # exit 1 when the record or component.yaml is stale
```

kicad-cli's STEP is not byte-stable from one run to the next, so the pre-commit hook compares the record and `component.yaml`: a change to a strip's board or to the strip nut's STEP makes it fail until `export.py` runs again.
