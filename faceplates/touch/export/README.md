# Export

What this component publishes for other components and for the product integration (`t1`), following the [component export contract](https://github.com/opendap-project/tools/blob/main/core/docs/specs/component-export.md). Consumers read only this folder, never the sources.

| File | What it is |
|---|---|
| `component.yaml` | The export's description: name, the t1 release tag it is committed with, the interface the faceplate implements (the faceplate interface, at its `interface.toml` revision) and the files |
| `t1-touch-faceplate-flex.step` | The faceplate flex as assembled, flat, as fabricated: the flex and every placed part with a model, by kicad-cli (`--subst-models --no-unspecified`). Small passives (references starting with R or C) are left out so the figures stay light. The display, its cover glass and the frame have no STEP yet; the stiffeners are not drawn |
| `t1-touch-faceplate.step.json` | What the STEP was taken from: the board file and its sha256, and the parts exported |

## Frame

x and y are the device frame (origin at the main board's centre, +x across, +y towards the top wall, millimetres): the flex is drawn in the main board's page frame, KiCad's (100, 100) mm as the device origin, and the STEP is exported from there. In z, kicad-cli draws the flex flat with z = 0 at its back face (L2). The flex's geometry is the spec's **PROVISIONAL** flat one, with no fold yet, its tail on the main board's J5301 as placed there ([faceplate flex spec](../docs/specs/faceplate-flex.md)).

## Generation

```sh
python3 faceplates/touch/hardware/faceplate-flex/pcb/export.py            # the STEP, the record and component.yaml
python3 faceplates/touch/hardware/faceplate-flex/pcb/export.py --check    # exit 1 when the record or component.yaml is stale
```

kicad-cli's STEP is not byte-stable from one run to the next, so the pre-commit hook compares the record and `component.yaml`: a change to the flex's board or to the faceplate interface's revision makes it fail until `export.py` runs again.
