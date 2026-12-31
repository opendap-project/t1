# Export

What this component publishes for other components and for the product integration (`t1`), following the [component export contract](https://github.com/opendap-project/tools/blob/main/core/docs/specs/component-export.md). Consumers read only this folder, never the sources.

| File | What it is |
|---|---|
| `component.yaml` | The export's description: name, the t1 release tag it is committed with, the interfaces the board implements (the faceplate connector and the HAT mount's receptacle, at their `interface.toml` revisions) and the files |
| `t1-main-board.step` | The assembled PCB: the board and every part's 3D model, by kicad-cli (`--subst-models`; parts without a model are left out). Origin at the board centre (KiCad's (100, 100) mm) |
| `t1-main-board.facts.json` | The board facts (`opendap.board-facts/v1`): outline, thickness, mounting holes, and every part's reference, part number, side, position, rotation, placed courtyard box, height with its source and z range, and the board edges it reaches (`edge_parts`). The board file's sha256 names the state it was taken from |

## Frame

The device frame of PCB-M-04: origin at the board centre, +x across, +y towards the top wall, millimetres. z = 0 on the front face (F.Cu, towards the display), +z towards the display; the board lies between z = −thickness and 0, and a back part hangs below −thickness. A part's box is its placed courtyard, not its body; the STEP carries the bodies. A part reaches an edge when its box comes within `edge_near_mm` of the outline there; a negative distance is an overhang. The thickness is the stack-up's nominal value (PCB-S-01 allows 1.0 to 1.2 mm).

## Generation

All three files come from the board file, never by hand:

```sh
python3 board/hardware/main-board/pcb/export.py            # the facts and component.yaml
python3 board/hardware/main-board/pcb/export.py --step     # also the STEP (kicad-cli: heavy, one run at a time)
python3 board/hardware/main-board/pcb/export.py --check    # exit 1 when the facts are not what the board file gives
```

The export is regenerated at tagged board states, not on every routing commit. The facts are byte-stable; the STEP is not (kicad-cli orders its colour entities differently from one run to the next, with the same geometry), which is why `--check` compares the facts. `--version` sets the release tag in `component.yaml`; without it the committed tag is kept.
