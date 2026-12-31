# Export

What this component publishes for other components and for the product integration (`t1`), following the [component export contract](https://github.com/opendap-project/tools/blob/main/core/docs/specs/component-export.md). Consumers read only this folder, never the sources.

| File | What it is |
|---|---|
| `component.yaml` | The export's description: name, the t1 release tag it is committed with, the interfaces the board implements (the faceplate connector and the HAT mount's receptacle, at their `interface.toml` revisions) and the files |
| `t1-main-board.step` | The assembled PCB: the board and every part's 3D model, by kicad-cli (`--subst-models`; parts without a model are left out). Origin at the board centre (KiCad's (100, 100) mm) |
| `t1-main-board.facts.json` | The board facts (`opendap.board-facts/v1`): outline and its corner radius (`corner_radius_mm`, the smallest Edge.Cuts arc; 0 for square corners), thickness, mounting holes, and every part's reference, part number, side, position, rotation, placed courtyard box, height with its source and z range, and the board edges it reaches (`edge_parts`). The board file's sha256 names the state it was taken from |

## Frame

The device frame of PCB-M-04: origin at the board centre, +x across, +y towards the top wall, millimetres. z = 0 on the front face (F.Cu, towards the display), +z towards the display; the board lies between z = −thickness and 0, and a back part hangs below −thickness. A part's box is its placed courtyard, not its body; the STEP carries the bodies. A part reaches an edge when its box comes within `edge_near_mm` of the outline there; a negative distance is an overhang. The thickness is the stack-up's nominal value; `thickness_range` adds the fab's ±0.10 mm (PCB-S-01, stack-up §1). For an edge part whose body overhangs the outline, the courtyard box can stop short of the body: take the body at the edge from the STEP. `rotation` is KiCad's orientation as drawn, for back parts too (not mirrored to the front view).

The STEP and the facts share x and y. In z, kicad-cli draws the board body as the dielectric and inner copper only, z = 0 at its back; the facts' `step` block gives where the board's faces and the models' seats lie in the STEP's z (kicad-cli 10.0.7 seats every model 0.030 mm beyond the outer copper and mask), so a consumer places the STEP by its back seat (`step.seat_z.back`) on its own datum.

## Generation

All three files come from the board file, never by hand:

```sh
python3 board/hardware/main-board/pcb/export.py            # the facts and component.yaml
python3 board/hardware/main-board/pcb/export.py --step     # also the STEP (kicad-cli: heavy, one run at a time)
python3 board/hardware/main-board/pcb/export.py --check    # exit 1 when the facts are not what the board file gives
```

The facts follow every commit of the board file: a pre-commit hook runs `export.py --check`, and a board commit regenerates them (`export.py`). The STEP is regenerated only at tagged board states, so between tags it can lag the facts. The facts' `step.board_sha256` names the board file the STEP was exported from (written by `--step`, carried by facts-only runs); when it differs from the facts' `source.sha256` the STEP is older than the board, and a consumer refuses it (the case core's interference check does). The facts are byte-stable; the STEP is not (kicad-cli orders its colour entities differently from one run to the next, with the same geometry), which is why `--check` compares the facts. `--version` sets the release tag in `component.yaml`; without it the committed tag is kept.
