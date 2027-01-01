# Studies

Each study answers one question about the board and stays runnable for the next iteration (RFC 0018). A study lives in `studies/<domain>/<study>/` with its inputs, a `README.md` (the question, how to run it, what it establishes) and, where its results are checked, `checks.toml` (the format of tools `sim/`, run with `odw sim`). Generated output goes to the study's `results/`, ignored by git. Folder rules: tools `sim/docs/specs/study-format.md`, Study folder.

| Study | Question | Runs with |
|---|---|---|
| [`spice/maskrom/`](spice/maskrom/README.md) | MaskROM entry and normal boot over corners (VSYS buck and MaskROM simulations) | ngspice, `odw sim` |
| [`spice/mclk-divider/`](spice/mclk-divider/README.md) | Master clock levels, duty and edges from the divider into the CS43198 ([ADR 0019](../docs/adr/0019-master-clock-divided-from-twice-the-frequency.md)) | `odw sim batch`, `odw sim` |
| [`spice/output-stage/`](spice/output-stage/README.md) | Headphone output stage and its rails | ngspice, `odw sim` |
| [`spice/vsys-bucks/`](spice/vsys-bucks/README.md) | VSYS bucks: load steps and loop gain (VSYS buck and MaskROM simulations) | `odw sim batch`, `odw sim` |
| [`thermal/device/`](thermal/device/README.md) | The whole device in steady state: the accessible faces and the internal air in each scenario, the dissipation the closed body holds within IEC 62368-1 TS1 (T1-083), and the internal air temperature the board-level checks take | Python (tools `sim/thermal.py`), `odw sim` |
| [`thermal/backstop/`](thermal/backstop/README.md) | The hardware thermal backstop's trip window (from the device model) and its comparator divider and hysteresis, sized over every part tolerance (board ADR 0037) | Python (`run.py`, the device model) |
| [`thermal/rk809-ep/`](thermal/rk809-ep/README.md) | RK809 exposed pad: the junction temperature at 2 W through the board, and the land's conduction to L5 | Python, `odw sim` |
| [`layout/bga-escape/`](layout/bga-escape/README.md) | RK3566 BGA escape, decoupling and core planes | KiCad's Python |
| [`layout/ddr-ballmap/`](layout/ddr-ballmap/README.md) | Does the SoC-to-LPDDR4X connection follow the RK3566 reference (no DQ or CA swap)? | Python |
| [`layout/ddr-route/`](layout/ddr-route/README.md) | Does the LPDDR4X route from the escape to U2101, and which lever closes it: the flow capacity (λ) per placement, rule and stack-up option, and the router (stage S2) | Python (numpy, scipy), KiCad's Python |
| [`layout/floorplan/`](layout/floorplan/README.md) | Zones and area budget per zone and side ([floorplan](../docs/specs/floorplan.md)) | `odw pcb floorplan` |
| [`selection/compaction/`](selection/compaction/README.md) | Smaller parts where the design's stresses allow them | Python |
| [`selection/speaker/`](selection/speaker/README.md) | Which speaker and connection fit each home the case offers (BOM line 33) | Python |
| [`si/stackup-8l/`](si/stackup-8l/README.md) | The 8-layer candidate stack-ups for PCB-S-22; candidate 8-P became stackup v4 (ADR 0038): thickness, widths, coupling, the constraints and fab rows it changes | Python, `odw stackup` |
| [`si/stackup/`](si/stackup/) | Layer-count inputs: stackup v1 and v2, the zoned exploration and the dual-stripline case; the board's stack-up is `hardware/stackup/stackup-v4.toml` since ADR 0038, with v3 beside it ([stackup](../docs/specs/stackup.md)) | `odw stackup` |
| [`rf/antenna-metal/`](rf/antenna-metal/README.md) | How much a small metal part (an anchor screw and its nut) near the antenna detunes it, and from which distance that is negligible ([ADR 0018](../docs/adr/0018-antennas-and-certification-route.md)) | Python, NEC-2 (PyNEC, `uv run`) |
| [`rf/antenna-placement/`](rf/antenna-placement/README.md) | Where on the top wall the antenna keeps its bandwidth and efficiency next to the board ground, the display frame and the battery, and how far the board's copper must stay from it ([ADR 0018](../docs/adr/0018-antennas-and-certification-route.md)) | Python, NEC-2 (PyNEC, `uv run`) |

Tools: Python 3, ngspice and PyNEC (pinned in the study's `uv.lock`); vendor models are fetched (`odw sim fetch`), never committed.
