# RK3566 BGA escape and core-plane study

A KiCad study of how the RK3566 (FCCSP565L, 0.4 mm ring and 0.65 mm core) escapes on the T1 main board and how its power and ground planes connect under it, on the six-layer [stackup v3](../../../docs/specs/stackup.md) (stack `v3`), with the composed T1 rules (KiCad 10.0.7). The SoC sits on the back (L6, ADR 0016) and its decoupling on the front under it (PCB-P-10). A grid router places and routes every used ball of `hardware/pinout/pinout.csv`; the script places a ground microvia stack for every decoupling capacitor, draws one plane zone per rail on its plane layer, lets KiCad fill them, repairs cut-off ground, joins split rails, and KiCad's DRC is the judge.

| File | What it is |
|---|---|
| `escape.py` | Builds the study board for one stack (`ESCAPE_STACK`: `v3` stackup v3, the default; `v4` stackup v4, eight layers; `z8` the superseded stackup v2; `v1-10l` stackup v1). Run with KiCad's Python |
| `escape_study/` | The study as a package: `config.py` (inputs, stacks, rules, rails, decoupling list), `stacks.py` (extra stacks from a file, `ESCAPE_STACKS`; fixture tests in `tests/`), `grid.py` (routing grid and A*), `shapes.py` (geometry without KiCad, tested in `tests/`), `study.py` (the `Study` class: board, router state, the escape run), and its steps as mixins: `route.py`, `supply.py` (the placed board: its pads as obstacles, the power balls joined to their rail), `vias.py`, `planes.py`, `connect.py`, `decap.py`, `output.py` |
| `check.py` | Checks a run's result against this README: the study closes (DRC 0 errors and 0 unconnected, no failed ball, no via in a land, no ground island, every rail one piece), item 1's counts and every rail row of the feed table are the result's. Any Python 3.11; fixture tests in `tests/` |
| `transplant.py` | Moves a run on the placed board (`ESCAPE_BOARD`) into route data for the board (routing stage S1): the study's copper at the SoC's position, each net renamed after the board's net on the same ball; L6, L5, L4 and L2 tracks, the through vias, the ground and stacked microvias, the rail planes on L2 and L1; not the study's ground planes or rule areas. Run with KiCad's Python, then the board's `pcb/route_stamp.py` (the placement scope the build checks); exits 1 when a study net has no board net or two |
| `ring.py` | The escape class of every used signal ball outside the LPDDR4X interface (core, outer, inner behind a gap, inner behind an outer pad), from the footprint's pad positions and the pinout CSV; `--check` compares the counts with pinout v1 §6. Any Python 3.11; fixture tests in `tests/` (`python3 -m unittest discover -s studies/layout/bga-escape/tests`) |

What it writes, generated and not committed (`.gitignore`): the board `bga-escape-<stack>.kicad_pcb` with its `.kicad_pro` and rule copy `.kicad_dru`, and `bga-escape-<stack>.result.json` (escaped balls per layer, via counts, decoupling ground stacks, ground clusters, joins, neck reliefs, DRC summary, and per rail its plane layers, vias, pieces and feed width at the package edge). Copper plots, when needed, are exported from the board (below) into `plots/`, also ignored.

## Run

```sh
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
$PY studies/layout/bga-escape/escape.py        # stack v3, about 80 s, then KiCad's DRC
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
$K pcb drc --format json --severity-all -o drc-v3.json studies/layout/bga-escape/bga-escape-v3.kicad_pcb
python3 studies/layout/bga-escape/check.py     # exit 1 unless the result matches What it establishes
$K pcb export svg --mode-multi --layers B.Cu,In4.Cu,In3.Cu,In1.Cu,F.Cu -o studies/layout/bga-escape/plots/ studies/layout/bga-escape/bga-escape-v3.kicad_pcb   # copper plots (L6, L5, L4, L2, L1)
```

The RK3566 footprint is read from libs through the workspace `repos.tsv` (or `ODAP_KICAD_LIB_DIR`). The script runs KiCad's DRC itself (`KICAD_CLI` overrides the path) and writes its summary to the result. `ESCAPE_OUT=<dir>` writes elsewhere. `ESCAPE_HOLE_CU_IN_MIL=<mil>` runs the router at another inner hole-to-copper value and adds, to the study's rule copy only, a rule at that value limited to `BGA_ESCAPE`; `ESCAPE_DECAP=0` runs without the decoupling model. `ESCAPE_PINOUT=<csv>` reads another ball map in the columns of `hardware/pinout/pinout.csv` (a variant that gives spare balls nets), without touching the board's. `ESCAPE_STACKS=<file.toml>` adds candidate stacks to compare on the same engine: `[stack.<name>]` tables with the keys of `STACKS` in `config.py` (`roles`, `signals`, `core`, `sys`, and the switches `front_joins`, `decap`, `front_feed`, `plane_joins`, `plane_join_set`), checked by `escape_study/stacks.py` (a known name, an unknown key or a layer whose role does not fit is refused); run one with `ESCAPE_STACK=<name>`. `ESCAPE_BOARD=<board>.kicad_pcb` runs on the placed board: the SoC takes the board's orientation, every pad of another part inside the routing window (the front decoupling, the shield frame) is an obstacle on its layer, drawn from its copper outline, except to the SoC net it carries (a via may land in a capacitor pad of its own rail: via in pad, filled and capped), the decoupling model is off (the board's capacitors replace it) and `ESCAPE_REF` (default `U1301`) names the SoC. A power ball left with no via site of its own then joins its rail on L6, to a through via of the rail or a ball already joined within 3 mm; else through stacked microvias and an L4 track to a through via of the rail within 4 mm; else it leaves the package on L4 like a signal, for the next routing stage to join.

## What the study models (stack v3, core zone)

Study roles from the SoC side: L6 signal (the SoC), L5 ground, L4 signal (stacked microvias, two laser levels), L3 ground, L2 the core and system rails, L1 front (decoupling, core-rail pours between the capacitors, joins). Microvias: L6–L5 0.10 / 0.25 mm, L5–L4 0.125 / 0.275 mm; front ground stacks L1–L2–L3 the same; through vias 0.20 / 0.46 mm, non-functional inner pads removed on signal and ground vias, kept on power vias.

- **Decoupling.** Every capacitor of Rockchip's list near the SoC (HDG 1.1 pp. 35–41: 36 capacitors on 15 rails) gets a front-side ground microvia stack (L1–L2–L3) within 1.0 mm of one of its rail's through vias; its body (0.30 mm wide, 0201) is an obstacle on L1. Ground through vias around the package join the front ground (PCB-S-19). A stack that lands on a ground island moves to a new site, kept only if it reaches the SoC's ground and splits no rail (its L2 clearance cuts the rail pours it lands in). The model has no footprints and one ground stack per capacitor: placement replaces it.
- **Joins.** A rail left in pieces is joined by a short track on L4, on L2 through the other rails' pours (never on a core rail's feed), or on L1. Where two joins of one rail meet on L2, the rail's fill is kept 0.15 mm off their corner (rule area `NECK_RELIEF`) so it leaves no PCB-W-01 neck.

## What it establishes (pinout v1, stackup v3, 9 mil inner hole-to-copper; run 2026-12-26, KiCad 10.0.7, libs v0.3.15)

1. **Every used signal ball escapes on two layers, L6 and L4**: 238 used signal balls, 136 on L6 and 102 on L4 through stacked microvias. None needs L1, and no ball needs a via in its land. The router counts every ball whose CSV row names a signal net: the 154 balls of pinout v1 §6 (`ring.py`), the 68 LPDDR4X balls (domain `DDR PHY`), which §6 leaves out, and 16 reserved or spare balls that the schematic leaves unconnected (A26, A37, B26, B36, B38, C37, AD1, AM1, AM2, 1B13, 1B20, 1C15, 1D19, 1N20, 1R2, 1T1), which §6 does not count and the router still escapes: 154 + 68 + 16 = 238.
2. **The decoupling fits**: one front ground stack for each of the 36 capacitors (two stacks moved, three sites tried, none left isolated, no rail split by a move).
3. **The planes close**: one ground cluster, no ground island; every rail is one piece after joins on L4, L2 and L1 (vcc3v3_sys from four pieces with three L4 joins; vcca_1v8, vdda_0v9, vcc_1v8 and vcca1v8_pmu need joins too). Before 2026-12-26 a relocated decoupling ground stack, moved after the joins, cut vcc3v3_sys's L2 pour in two again and the study did not look again; a site that splits a rail is now refused.
4. **DRC with the composed rules: 0 errors, 0 unconnected items** at the fab's normal 9 mil hole-to-inner-copper.
5. **Plane feed at the package edge** against IPC-2221 inner width at ΔT 10 °C on 18 µm for the rail's design current (power tree v0.6; the SoC's own draw per rail **UNVERIFIED**): with the L1 pours between the capacitors, every core rail has more copper than it needs. Three small rails (vcc0v6_ddr, vccio_sd, vdda_0v9; 0.1–0.4 A) do not reach the package edge on their plane with the width they need and are fed by a track at layout, at the width in the table.

| Rail | Plane | Design current | Balls | Through vias (PCB-P-09 needs) | Feed at the edge | IPC-2221 width |
|---|---|---|---|---|---|---|
| vdd_cpu | L2 + L1 | 3.0 A | 11 | 9 (6) | 15.28 mm | 6.91 mm |
| vdd_gpu | L2 + L1 | 2.5 A | 5 | 5 (5) | 15.08 mm | 5.38 mm |
| vdd_logic | L2 + L1 | 2.5 A | 9 | 8 (5) | 5.52 mm | 5.38 mm |
| vcc_ddr | L2 + L1 | 1.5 A | 8 | 8 (3) | 21.83 mm | 2.66 mm |
| vdd_npu | L2 + L1 | 1.5 A | 5 | 5 (3) | 15.85 mm | 2.66 mm |
| vcca_1v8 | L2 | 0.4 A | 11 | 9 (1) | 10.58 mm | 0.43 mm |
| vdda_0v9 | L2 | 0.4 A | 10 | 7 (1) | 0.12 mm (track) | 0.43 mm |
| vcc0v6_ddr | L2 + L1 | 0.3 A | 5 | 5 (1) | track | 0.29 mm |
| vcc3v3_sys | L2 | 0.3 A | 6 | 6 (1) | 9.14 mm | 0.29 mm |
| vcc_1v8 | L2 | 0.3 A | 2 | 2 (1) | 0.56 mm | 0.29 mm |
| other PMU and I/O rails | L2 | 0.1 A each | 1–2 | 1–2 (1) | 0.12–8.25 mm; vccio_sd track | 0.06 mm |

vdd_logic's balls sit in the middle of the core, surrounded by the other core rails; the script opens feed corridors for it on L2 between the other rails' areas.

## On stackup v4 (stack `v4`)

[Stackup v4](../../../docs/specs/stackup.md) (ADR 0038) keeps v3's core-zone roles and adds a stripline and a ground between L4 and the SoC side: L8 signal (the SoC), L7 ground, L6 signal (stacked microvias L8–L7–L6), L5 ground, L4 signal, L3 ground, L2 the core and system rails, L1 front. The microvia dielectrics are v3's (120 µm and 90 µm), so the escape keeps to L8 and L6 as v3's kept to L6 and L4. `transplant.py` picks the layer map by the study board's copper layer count (via names `l8-l7`, `l8-l6`).

Run on the placed board (2027-01-01, `ESCAPE_STACK=v4 ESCAPE_BOARD=<board>`, so without the decoupling model; KiCad 10.0.7, libs v0.3.40, 9 mil inner hole-to-copper):

1. **Escape.** The 238 used signal balls escape, 136 on L8 and 102 on L6 through stacked microvias, none failed.
2. **Vias.** 103 stacked microvias, 187 ground microvias and 62 through vias.
3. **Joins.** Every rail is one piece after joins: vcc3v3_sys, vcca1v8_pmu, vcca_1v8 and vdda_0v9, on L6 and L1.
4. **DRC.** 0 errors and 0 unconnected items, with no ground island.
5. **On the board.** The board's S1 route data (`hardware/main-board/route/route.json`) is this run transplanted. The board builds with it at 0 DRC errors.

The superseded stack `z8` (stackup v2) remains runnable without the decoupling model.
