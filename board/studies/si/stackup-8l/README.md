# 8-layer candidate stack-ups (PCB-S-22)

**Question.** If the 6-layer route of the RK3566 to LPDDR4X channel does not close, which 8-layer stack-up takes its place? The study answers for each candidate:

- what it gives the channel;
- whether it fits the board's thickness and the fab's track floor;
- which constraints and fab-gate rows it changes.

PCB-S-22 sends a routing shortfall found at placement back to the maintainers as a stack-up question, under PCB-S-03. This study is the input for that decision. Nothing in it changes the board: its stack-up stays `hardware/stackup/stackup-v3.toml` until the maintainers decide.

## Run

```sh
python3 study.py                          # static checks -> results/matrix.md
python3 study.py --solve                  # also odw stackup check and coupling -> results/*.json
python3 -m unittest discover -s tests     # fixture tests
odw stackup design candidate-p.toml       # the widths stored in each [[class]]
```

| File | What it holds |
|---|---|
| `candidate-p.toml` | 8-P: the core-rail plane kept; striplines on L4 and L6 |
| `candidate-d.toml` | 8-D: three striplines, a dual pair L3/L4 between the L2 and L5 grounds, and L6 |
| `inputs.toml` | The Z budget, the fab floor and what each stack gives the channel |
| `study.py` | Reads the three stacks, checks thickness, floor, RF distances and plane pair; with `--solve`, runs the field solver |

## The candidates

Both candidates share these choices:

- **Build:** HDI 2+4+2. The stacked copper-filled laser vias are L1-L2-L3 and L8-L7-L6; through vias run L1-L8.
- **Outer levels:** the same as v3, 2116 (120 µm) outside and 3313 (90 µm) inside. The outer microstrip widths (188 µm, and 135.5/175 µm) and the RF line (391 µm) are therefore unchanged.
- **RF (PCB-R-03):** L1 to L3 and L8 to L6 both measure 235 µm.
- **Materials:** Dk, etch and tolerance corners as stack-up v3.

| Layer | v3 (6) | 8-P | 8-D |
|---|---|---|---|
| L1 | signal, decoupling, core pours | signal, decoupling, core pours | signal, decoupling, core pours |
| L2 | core and system rails' plane (core zone) | core and system rails' plane (core zone) | ground |
| L3 | ground | ground | **stripline** (dual, upper) |
| L4 | **stripline** | **stripline** (L3/L5) | **stripline** (dual, lower) |
| L5 | ground | ground | ground |
| L6 | signal (microstrip over L5) | **stripline** (L5/L7) | **stripline** (L5/L7) |
| L7 | — | ground | ground |
| L8 | — | signal (microstrip over L7) | signal (microstrip over L7) |
| Inner dielectrics (µm) | core 430 | core 130 / PP 120 / core 150 | core 130 / PP 90 / core 200 |

**Why these inner dielectrics.** The first splits tried (core 130 / PP 120 / core 130 for 8-P, core 200 / PP 90 / core 130 for 8-D) put the L6 stripline at 74.5 µm, which is under the 3 mil track floor. The splits above keep every impedance track at 77.5 µm or more, use the fab's standard core thicknesses, and stay inside the Z budget. 8-P also widens the L6 pair's gap to 300 µm, because at 250 µm its track is 75.5 µm.

## Results

From `python3 study.py --solve` (`odw stackup`, tools v0.5.67):

| | v3 | 8-P | 8-D |
|---|---|---|---|
| Finished thickness, nominal | 1.046 mm | 1.052 mm | 1.072 mm |
| Worst of +0.10 mm and +10 % (PCB-S-01 ≤ 1.2 mm, T1-031) | 1.151 mm | 1.157 mm | 1.179 mm |
| DDR routing layers, core zone | L4, L6 | L4, L6, L8 | L3, L4, L6, L8 |
| Of them striplines | 1 | 2 | 3 |
| SE50 stripline width (PCB-I-05) | L4 102.5 µm | L4 90.5, L6 79.5 µm | L3/L4 92.5, L6 88.0 µm |
| D100 stripline width / gap | L4 89.0 / 250 | L4 85.5 / 250, L6 77.5 / 300 | L3/L4 84.5 / 250, L6 81.5 / 250 |
| Worst-case impedance at the fab corners (SE50 stripline) | 43.7–56.4 Ω | 43.0–57.2 Ω | 43.3–56.9 Ω |
| Edge Kb, SE50 at 2W / 3W | L4 3.81 / 1.85 % | L4 2.70 / 0.93 %, L6 3.10 / 1.16 % | L3, L4 3.30 / 1.37 %, L6 3.18 / 1.26 % |
| Broadside Kb, L3 over L4 | — | — | 12.35 % aligned; 2.80 % at a 3W centre offset |
| Core-rail plane pair (PCB-S-12, S-20) | L2/L3 at 90 µm | L2/L3 at 90 µm | none |
| Lamination presses | 2 | 3 | 3 |
| Channel capacity λ | the reference | **PENDING** | **PENDING** |
| Cost class | base | one class above v3 | one class above v3 |

- **Impedance.** Every class is at its target at nominal. At the fab's corners every class, v3's included, runs past ±10 %: `odw stackup check` reports "pass warning", because the corners stack dielectric ±10 %, Dk ±5 %, width ±10 µm and copper ±15 %. The fab adjusts the widths on its own stack in DFM (fab gate F-23), as for v3.
- **Coupling.** At 2W, every stripline of both candidates couples less than v3's L4 does (3.81 %).
- **8-D's dual stripline.** The pair L3/L4 couples 12.35 % where one trace lies over the other. Routed orthogonally, or offset by 3W between the layers, it falls to 2.80 %, under the single layers' 2W figure. 8-D therefore needs a routing rule that v3 and 8-P do not: L3 and L4 carry DDR signals crossing at right angles, never in parallel over each other.
- **8-D without a plane pair.** 8-D has no plane for the SoC core and LPDDR4X rails, which then pour on L1 and L8 between the routing. So PCB-S-12 (the plane paired with ground at ≤ 90 µm) and S-20 (one plane layer with the core pours on L1) are not met, and the PDN has to be shown again (`odw stackup pdn`) before 8-D can be chosen. 8-P keeps both.
- **λ.** The channel capacity for three and four routing layers is not computed yet: the router's flow LP models the core zone's two routing layers. Until it is, the gain is only the layer count, which is not a capacity.

## What each candidate changes

**Constraints** (`docs/specs/pcb-design-constraints.md`):

| ID | 8-P | 8-D |
|---|---|---|
| PCB-S-01 | 1.052 mm nominal | 1.072 mm nominal |
| PCB-S-03 | 8 layers; the failing constraint named is PCB-S-22 | same |
| PCB-S-12 | kept (L2/L3) | **not met**: no plane pair |
| PCB-S-20 | kept | **not met**: core rails pour on L1 and L8 |
| PCB-S-22 | rewritten: the core zone routes on L4, L6 and L8, low-speed on L1 | rewritten: L3, L4, L6 and L8, with L3/L4 crossing at right angles |
| PCB-I-05 | new stripline widths (table above) | new stripline widths |
| PCB-R-03 | 235 µm on both sides (unchanged value; the bottom RF ground moves to L6) | same |

Stack-up v3's spec (`docs/specs/stackup.md`) would be replaced by a v4, with a new ADR superseding the approval of v3.

**Fab gate rows** (the prototype fab gate; PCBWay published capability):

| Row | v3 | 8-P and 8-D |
|---|---|---|
| F-01 build | 6 layers, 2+2+2 | 8 layers, 2+4+2; inside the published 1+N+1 to 6+N+6 builds |
| F-02 thickness | 1.046 mm | 1.052 / 1.072 mm |
| F-03 tolerance | at most 1.151 mm | at most 1.157 / 1.179 mm, still ≤ 1.2 mm |
| F-04 thinnest impedance dielectric | 90 µm | 90 µm (unchanged) |
| F-05 stack as built | the v3 stack | the new stack, asked again |
| F-06 laser via | 0.10 mm | unchanged |
| F-07 microvia dielectrics | 120 / 90 µm | unchanged |
| F-08 aspect ratio | 0.125 mm laser in 120 µm | unchanged |
| F-09 stacked, filled | L1-L2-L3, L6-L5-L4 | L1-L2-L3, L8-L7-L6 |
| F-23 impedance classes | 7 geometries | New stripline widths, asked again with coupons. This study solves the DDR and RF geometries (8-P 9, 8-D 11); the USB D90 pairs are solved on the chosen stack |
| O-08 stack-up drawing | from v3 | regenerated from the chosen stack |

The track floor rows (F-14, F-15) keep passing: the narrowest impedance track is 77.5 µm (8-P) and 81.5 µm (8-D), over 3 mil.

## DFM at both scales

| | Prototype (low scale) | Production (high scale) |
|---|---|---|
| Process class | The same HDI class as v3: two laser levels per side, stacked and filled; only the layer count grows | The same |
| Lamination | Three presses: the L3–L6 inner sub-laminate, then the L2/L7 and L1/L8 build-ups. v3 has two, its core being a single laminate | One more press and one more registration step per panel; the buried L3–L6 drill crosses 0.40 mm (8-P) or 0.42 mm (8-D) of dielectric, against v3's 0.43 mm L3–L4 core |
| Yield | A third press and two more layers add registration and lamination risk (UNVERIFIED: the fab publishes no yield figure); the fab's DFM review of the stack (F-05) is the check | Layer-to-layer registration across three presses is the yield driver; the fab's HDI page gives an 8-layer, 1.0 ± 0.1 mm board as its example (P3, PCB-S-01) |
| Symmetry | Both candidates are symmetric in materials about the centre; 8-D's inner cores differ (130 / 200 µm), 8-P's differ by 20 µm | Warp is checked on the first panels |
| Cost | One class above v3 (figures are not part of this study) | Same class |

## Not covered

- **λ for three and four routing layers.** See Results.
- **The PDN of 8-D** without a plane pair.
- **The impedance on the fab's own stack,** in its DFM answer (F-05, F-23).
- **Routing.** Neither candidate has been routed.
