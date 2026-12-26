# T1 main board floorplan study

A KiCad study board for [floorplan v1](../../../docs/specs/floorplan.md): the outline, the zones and corridors as named rule areas (`ZONE_<NAME>`, `ZONE_CORRIDOR`), the height and battery areas, the mounting holes and every part whose position the product fixes, placed from libs footprints, checked with the composed T1 rules (KiCad 10.0.7).

| File | What it is |
|---|---|
| `floorplan.toml` | The floorplan as data: outline, zones, corridors, rule areas, height areas, fixed parts, holes and the area budget's items, each with its source. `odw pcb floorplan` (tools electronics) builds the study board and the area budget from it |
| `check.py` | Checks a run against floorplan v1: §2.1's table is the result's, and KiCad's DRC reports 0 errors on the study board; `--table` prints §2.1's rows from a run. Any Python 3.11; fixture tests in `tests/` (`python3 -m unittest discover -s studies/layout/floorplan/tests`) |

What it writes, generated and not committed (`.gitignore`): the board `floorplan-v1.kicad_pcb` with its `.kicad_pro` and `.kicad_dru` (no wiring, only placed parts and rule areas), and `floorplan-v1.result.json`, the area budget per zone and side (courtyards from libs or estimates, the placement factor, the band, back and front use). Floorplan v1 §2.1 states the budget.

## Run

```sh
odw pcb floorplan studies/layout/floorplan/floorplan.toml   # six layers (stackup v3), KiCad's Python
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
$K pcb drc --format json --severity-all -o drc.json studies/layout/floorplan/floorplan-v1.kicad_pcb
python3 studies/layout/floorplan/check.py                # exit 1 unless floorplan v1 §2.1 and DRC 0 errors hold
```

`odw pcb floorplan --out <dir>` writes elsewhere (then `FLOORPLAN_OUT=<dir>` for `check.py`); `copper_layers` in `floorplan.toml` sets the copper layer count. libs is the release `board/component.toml` pins (`ODAP_LIBS_DIR`, or the workspace's libs checkout at that tag); `ODAP_KICAD_LIB_DIR` names a `kicad/` folder instead.

## What it establishes

DRC with the composed rules: 0 errors. The warnings are PCB-L-01 for the SoC, the PMIC and the TPS62903 under the pocket (floorplan v1 §6 item 3), silkscreen at the board edge from the edge connectors' footprints, and the libraries the study project does not list.
