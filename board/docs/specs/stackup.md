# Stackup of the T1 main board

- **Status:** Draft v4 (2027-01-01). **The layer count was decided by the maintainers on 2027-01-01** (PCB-S-22, [ADR 0038](../adr/0038-eight-layers-for-the-lpddr4x-channel.md)), after the six-layer stack v3 did not route the LPDDR4X channel. v4 is candidate 8-P of the [eight-layer candidate study](../../studies/si/stackup-8l/README.md). It keeps v3's outer levels, RF geometry and core-rail plane pair, and adds a second stripline between two grounds. v3's trades 1 to 6 carry over (§0.1). The maintainers' rule for the layer count: *fewer layers is better; the layers that are needed in the end are fine* (PCB-S-03). **The stack is to be confirmed by the fab's DFM review.**
- **Version:** 4
- **Machine-readable copy:** [`../../hardware/stackup/stackup-v4.toml`](../../hardware/stackup/stackup-v4.toml), computed and checked with `odw stackup design`, `check` and `coupling` ([tools/electronics](https://github.com/opendap-project/tools/tree/main/electronics), [stackup method](https://github.com/opendap-project/tools/blob/main/electronics/pcb/stackup/docs/stackup-method.md)). A change edits the TOML, reruns the check, then updates this page. Stackup v3 stays in [`../../hardware/stackup/stackup-v3.toml`](../../hardware/stackup/stackup-v3.toml) for reference.
- **Inputs:**
  - [floorplan v1](floorplan.md): zones;
  - [PCB design constraints](pcb-design-constraints.md) v0.27;
  - the [BGA escape study](../../studies/layout/bga-escape/README.md);
  - the [LPDDR4X route study](../../studies/layout/ddr-route/README.md);
  - the fab's published stack-up, material and capability data ([Sources](#sources)).

## 0. Summary

1. **Eight layers, HDI 2+4+2, 1.052 mm nominal**: 0.952–1.152 mm with the fab's ±0.10 mm, at most 1.157 mm with ±10 %, inside PCB-S-01's 1.0–1.2 mm.
   - **Dielectrics**, top to bottom: 2116 / 3313 / core 0.13 mm / 2116 / core 0.15 mm / 3313 / 2116.
   - **Routing layers** for impedance classes: L1, L4, L6, L8.
   - **Full-layer grounds**: L5 and L7.
   - **Zone-local grounds**: L2 (every zone but the core) and L3 (every zone but the power zone).
2. **The LPDDR4X routes on three layers**, against two on v3 (L6 and L4):
   - L8, the SoC side;
   - L6, reached by the stacked microvias L8–L7–L6;
   - L4, reached by the buried via L3–L6.

   The SoC escape keeps to L8 and L6, as v3's kept to L6 and L4 ([BGA escape study](../../studies/layout/bga-escape/README.md)).
3. **Against v3**: two more copper layers (a stripline and a full ground), one more press and a buried drill. The laser levels and outer dielectrics stay the same, so the outer widths, the RF line and the microvia aspect ratios do not change.

### 0.1 Trades, from stackup v3 (ADR 0030) to v4 (ADR 0038)

| # | Trade (v3) | In v4 |
|---|---|---|
| 1 | In the core zone the SoC core rails and the system rails share one plane layer (L2); the core rails also pour on L1 between the decoupling capacitors | Kept (§4.3; PCB-S-20, S-12) |
| 2 | The two interleaved analog rails (vcca_1v8, vdda_0v9) are joined by short tracks | Kept; the joins are on L6 (the escape's stripline), L2 or L1 (PCB-S-21) |
| 3 | The I/O zone has no inner power layer: HAT `VBUS` and USB-C `VBUS` run as outer pours | Kept (§4.3; PCB-P-22) |
| 4 | The power zone has two inner pour layers (L3, L4) for the battery path and VSYS | Kept (§4.3; PCB-P-23) |
| 5 | The audio rails run as tracks; there is no audio power layer | Kept (§4.6; PCB-A-20) |
| 6 | Outer impedance traces are wider (SE50 188 µm, from the 120 µm 2116 outer prepreg) | Kept (§5) |
| 7 | Edge crosstalk on L4 is higher: LPDDR4X keeps 3 × W from every other net on L4 | 3 × W on both striplines, L4 and L6 (§4.4; PCB-S-24) |
| 8 | The core zone has no spare routing layer | Settled: the LPDDR4X routes on L8, L6 and L4 (§4.7; PCB-S-22) |
| 9 | Fewer copper planes spread the SoC's heat | Two more ground layers (PCB-S-23; checked at Q2, §7) |

## 1. Build

| Item | Value | Source |
|---|---|---|
| Layers | 8 | PCB-S-03 (v0.27), ADR 0038 |
| Build | HDI 2+4+2, three presses:<br>1. an L3–L6 inner sub-laminate (core 0.13 mm / 2116 / core 0.15 mm);<br>2. the L2/L7 build-up;<br>3. the L1/L8 build-up | The fab 1+N+1 to 6+N+6 [P3]; the fab's HDI page gives an 8-layer, 1.0 ± 0.1 mm board as its example [P3] |
| Microvias | Every laser level 0.125 mm, 0.275 mm land (PCB-G-03, ADR 0032):<br>- L1–L2 and L8–L7 in 120 µm of 2116, aspect 0.96;<br>- L2–L3 and L7–L6 in 90 µm of 3313, aspect 0.72.<br>Both are under the fab's published blind-via aspect ratio of 1:1. Stacked and copper-filled | Laser 4 mil standard, 8 mil maximum, dielectric ≤ 0.15 mm [P3]; copper-filled stacking [P2, P16] |
| Buried vias | L3–L6, drilled in the inner sub-laminate (0.40 mm of dielectric), resin-filled and capped. They take the LPDDR4X from L6 to L4. Drill and pad are taken as the through via's. **UNVERIFIED**, in the DFM review: the buried drill, and whether a microvia may land on a capped buried via or is staggered from it | ADR 0038; fab question Q16 |
| Through vias | 0.20 mm drill, 0.46 mm pad: PCB-G-04's 0.45 mm raised to keep the fab's 5 mil ring [P1]. Aspect ratio 1.052 / 0.20 = 5.3 | [P1] |
| Non-functional pads | Removed on inner layers for signal and ground through vias under the SoC (KiCad padstack "remove unconnected layers", start and end kept); power vias keep theirs | BGA escape study; the fab's handling **UNVERIFIED** (DFM review) |
| Via in pad | Not needed by the escape. A decoupling capacitor on L1 reaches L2 through one copper-filled microvia, which the build already makes (no extra process) | BGA escape study |
| Material, finish | FR-4 Tg 170 (S1000-2M offered), ENIG | As v3 |
| Thickness | 1.052 mm nominal, ±0.10 mm | PCB-S-01 |

## 2. Layer table

Top is the front (faceplate side). The SoC, LPDDR4X and eMMC sit on the back (L8, ADR 0016). The role given here is the layer's role where impedance classes route; §3 gives the role per zone.

| Layer | KiCad | Role | Copper | Dielectric below | Dk |
|---|---|---|---|---|---|
| L1 | `F.Cu` | Signal: front parts, microstrip over L2, RF option over L3; in the core zone the SoC decoupling and core-rail pours | 35 µm (18 plated) | 120 µm prepreg 2116 (laser) | 4.45 |
| L2 | `In1.Cu` | Ground (the core and system rails' plane in the core zone) | 25 µm (12 plated) | 90 µm prepreg 3313 (laser) | 4.45 |
| L3 | `In2.Cu` | Ground (pours in the power zone); L4's upper reference; RF ground under an L1 line | 18 µm | 130 µm core | 4.6 |
| L4 | `In3.Cu` | Stripline between L3 and L5: LPDDR4X, MCLK, fast I/O; pours in the power zone | 18 µm | 120 µm prepreg 2116 | 4.45 |
| L5 | `In4.Cu` | Ground, full layer | 18 µm | 150 µm core | 4.6 |
| L6 | `In5.Cu` | Stripline between L5 and L7: SoC escape, LPDDR4X, eMMC, fast I/O; RF ground under an L8 line | 18 µm | 90 µm prepreg 3313 (laser) | 4.45 |
| L7 | `In6.Cu` | Ground, full layer | 25 µm (12 plated) | 120 µm prepreg 2116 (laser) | 4.45 |
| L8 | `B.Cu` | Signal: RK3566, LPDDR4X, eMMC, microstrip over L7; RF option over L6 | 35 µm (18 plated) | — | — |

Laminate 1.012 mm; finished 1.052 mm, assuming 20 µm of mask per side. The cores are read as dielectric thickness, as in v3 (**UNVERIFIED** until the DFM review).

## 3. Layer roles per zone

Zones as in [floorplan v1](floorplan.md) §2. F: fast routing, with every neighbour ground. G: ground. P: power plane or pour.

| Zone | L1 | L2 | L3 | L4 | L5 | L6 | L7 | L8 |
|---|---|---|---|---|---|---|---|---|
| Core | P: SoC decoupling, core-rail pours between the capacitors; low-speed routing | P: SoC core and system rails (with L3 across 90 µm) | G | F: LPDDR4X, eMMC, microSD, SDIO | G | F: escape, LPDDR4X, eMMC | G | F: SoC, LPDDR4X, eMMC |
| Audio | F | G | G | F: MCLK, I2S, audio analog; audio rails as tracks | G | F: as L4 | G | F |
| Power | F: switch nodes over the L2 ground | G | P: battery path, VSYS | P: battery path, VSYS | G | F | G | F |
| Radio | F: RF line option (over L3, L2 cut out) | G | G | P or F | G | G under an L8 RF line, else F | G (cut out under an L8 RF line) | F: module, RF line |
| I/O | F: HAT and USB-C `VBUS` pours | G | G | F: USB 2, USB 3, DSI | G | F: USB 2, USB 3, DSI | G | F |
| Faceplate (front only) | F: FH35C | G | — | — | — | — | — | — |
| Corridors | F | G | G | F | G | F | G | F |

**Grounds.**

- **Full-layer:** L5 and L7 are ground under every zone.
- **Zone-local:** L2 under every zone but the core, L3 under every zone but the power zone, and L6 under an L8 RF line. Each is stitched to L5 and L7 (§4.2).
- **DRC** refuses copper of any other net on L5 and L7, on L2 outside the core zone and on L3 outside the power zone (PCB-S-25).

**Why these maps.** These are v3's maps, with one more stripline and one more ground added between L4 and the SoC side.

- **L8 and the escape.** The SoC side (L8) needs ground under it, and L7 provides it. The escape's inner layer, two laser levels in, is now L6, between the L5 and L7 grounds.
- **L4**, between L3 and L5, becomes the third LPDDR4X layer, reached by the buried via. It keeps v3's other L4 roles: MCLK in the audio zone (PCB-I-09), the I/O pairs, and the power zone's pours with L3 (PCB-P-01).
- **L1 and L2** stay the core's power, as in v3.
- **Radio zone.** L6 is ground under an L8 RF line, 235 µm under it (PCB-R-03); otherwise the line runs on L1 over L3.

## 4. Rules

### 4.1 Reference planes

1. **Impedance classes route only on L1, L4, L6 and L8** (PCB-S-14), and only where the layer's references are ground in its zone. DRC checks it by zone. That excludes:
   - L1 in the core zone, where L2 is the rail plane;
   - L4 in the power zone (pours) and in the radio zone (power or ground);
   - L6 under an L8 RF line, which the rule area `RF_CUTOUT` keeps as ground (PCB-R-03).
2. **Edge margins.** A fast pair runs at least 1.02 mm from the edge of its reference area, a DDR line at least 0.30 mm (Rockchip HSPCB pp. 11, 28). This holds at a cut-out, at the board edge and at the edge of a zone-local ground.
3. **Corridors.** A crossing between zones happens inside a declared corridor. There, L2, L3, L5 and L7 are ground (PCB-S-18, DRC), so the crossing changes no reference.
4. **Pad voids (PCB-I-10).** The two sides mirror each other:
   - **L1:** under an SMD pad of a fast class, the void is on L2 only, so the pad references L3, 235 µm below.
   - **L8:** the void is on L7 only, and L6 under the pad is a ground fill with no route through it, so the pad references L6, 235 µm above (120 + 25 + 90 µm).

### 4.2 Return vias and stitching

1. **L8↔L6**, through stacked microvias L8–L7–L6. L6's references are L5 and L7, and L7 is also L8's. So a ground via within 0.76 mm of the signal via (0.64 mm for `DDR_*`) joins L7 and L5, symmetric for pairs (PCB-S-10).
2. **L6↔L4**, through the buried via L3–L6. L4's references are L3 and L5. So a ground through via within the same distance joins L3, L5 and L7 (PCB-S-10).
3. **L1↔L4, L1↔L6 and L1↔L8**, through a through via. L1's reference, L2, is ground only outside the core zone and in the corridors, so such a change happens there, with one ground through via within 0.76 mm (PCB-S-10).
4. **One ground.** L5 and L7 are continuous. Every zone-local ground (L2, L3, L6 under an RF line) is stitched to them by ground vias on the PCB-S-13 grid and along every edge of its area (PCB-S-19). No split anywhere (PCB-A-01).
5. **Delay** differs per layer: 5.84–6.18 ps/mm outer, 7.08–7.09 ps/mm on L4 and L6 (§5). A matched group that changes layers is matched in delay, not in length (PCB-S-15).

### 4.3 Power

1. **Core zone (trades 1 and 2)**, as in v3:
   - **L2** carries the SoC core and LPDDR4X rails (vdd_cpu, vdd_logic, vdd_gpu, vdd_npu, vcc_ddr, vcc0v6_ddr) and the system rails (vcca_1v8, vdda_0v9, vcc3v3_sys, vcc_1v8, and the PMU and I/O rails). It pairs with the L3 ground across 90 µm of 3313 (PCB-S-12): 43.8 pF/cm² (ε0·4.45 / 90 µm).
   - **L1** carries the core rails' pours, fed between the decoupling capacitors from their regulators on the front (PCB-S-20).
   - **Joins.** vcca_1v8 and vdda_0v9 interleave under the package. Short tracks join them, on L6, on L2 through the other rails' pours, or on L1 (PCB-S-21, PCB-W-01).
2. **Power zone (trade 4).**
   - L3 and L4 carry the battery path (5 A; PCB-P-01 asks for a pour on two or more inner layers, and two meet it) and the VSYS trunk (PCB-P-02), with L1 and L8 copper where the width needs it.
   - L2, L5 and L7 stay ground under the switch nodes (PCB-P-08) (PCB-P-23).
3. **I/O zone (trade 3).** No inner layer carries power: L2, L3, L5 and L7 are ground, and L4 and L6 are the fast layers. DRC refuses the power nets below on an inner layer in the I/O zone (PCB-P-22). They run as outer pours on L1, and on L8 where the battery-contact window leaves room:
   - the HAT `VBUS` (`HAT_5V`, 4.5 A fault ceiling, PCB-P-20): at least 2.4 mm wide;
   - the USB-C `VBUS` (PCB-P-03): at least 1.4 mm;
   - the 5.1 V source (PCB-P-04): at least 1.1 mm.
4. **Audio zone (trade 5):** no audio power layer (§4.6).
5. **Power next to power** (L3–L4 in the power zone) is allowed. No impedance class or clock routes next to a power layer.

### 4.4 Crosstalk on the striplines (trade 7)

Near-end coefficient Kb of two SE50 traces, from `odw stackup coupling` on the TOML's `[[coupling]]` cases:

| Layer (SE50 width) | 1 × W | 2 × W | 3 × W |
|---|---|---|---|
| L4 (90.5 µm) | 7.98 % | 2.70 % | 0.93 % |
| L6 (79.5 µm) | 8.56 % | 3.10 % | 1.16 % |

**LPDDR4X spacing.** At PCB-I-05's 2 × W, both striplines couple more than the outer layers do (2.32 % at 2 × W). So LPDDR4X (`DDR_50SE`, `DDR_100D`) on L4 and L6 keeps at least 3 × W from every other net, except the other half of its own DQS or CK pair (PCB-S-24, DRC):

- on L4, 3 × 90.5 = 271.5 µm;
- on L6, 3 × 79.5 = 238.5 µm.

**Other nets.** MCLK keeps 0.31 mm, which meets 3 × W on either stripline (PCB-I-09, DRC). On the outer layers PCB-I-05's 2 × W (3 × W around DQS and CK) still applies.

### 4.5 RF ground (PCB-R-03)

1. **The line** is microstrip, with 235 µm from line to ground (230–240 µm required). Two placements:
   - on L8, over the radio zone's L6 ground, with L7 cut out under the line;
   - on L1, over L3, with L2 cut out.
2. **The cut-out** is 1.6 mm wide, centred on the line, along its whole length and 0.6 mm past each end. It is the rule area `RF_CUTOUT` on two layers of the line's side: `In6.Cu` and `In5.Cu` for an L8 line, `In1.Cu` and `In2.Cu` for an L1 line. Geometry, same-layer ground at ≥ 0.6 mm and the U.FL keep-out as v1 §4.4.

### 4.6 Audio area (PCB-A-01, A-07, A-20; trade 5)

Under `AUDIO_ANALOG`:

- L2, L3, L5 and L7 are ground (PCB-S-25).
- L4 and L6 carry only the zone's analog, reference, MCLK and DAC serial-port nets, and the audio rails.
- The audio rails (`PWR_AMP`, `PWR_AUDIO`) run as tracks at PCB-P-06's 0.3 mm on L1, L4, L6 or L8.
- No inner layer carries a pour of any net but ground (PCB-A-20, DRC).

The partition itself does not change: one ground, and no foreign track under the analog area.

### 4.7 Core-zone routing (trade 8)

- The LPDDR4X routes on L8, L6 and L4. The eMMC, microSD and SDIO use the same layers.
- Low-speed nets run on L1 between the decoupling capacitors.
- The SoC reaches L6 through the stacked microvias and L4 through the buried via; the LPDDR4X reaches its balls the same way.
- The routing capacity on three layers is in the [LPDDR4X route study](../../studies/layout/ddr-route/README.md)'s lever matrix. The route itself is the proof (stage S2).

## 5. Trace geometry per class

Computed with `odw stackup design` and checked with `check` (2D quasi-static field solver; etch and fab corners assumed as in v3). Widths as drawn; gaps edge to edge.

| Geometry | Net classes | Layer (reference) | Target | Width | Gap | Z (solver) | ε_eff | Delay ps/mm |
|---|---|---|---|---|---|---|---|---|
| SE50 outer | `DDR_50SE`, `EMMC_SD_50SE`, `I2S_50SE` | L1 (L2), L8 (L7) | 50 Ω | 188.0 µm | — | 50.00 Ω | 3.43 | 6.18 |
| D90 outer | `USB2_90D`, `USB3_90D` | L1 (L2), L8 (L7) | 90 Ω | 126.0 µm | 100 µm | 90.00 Ω | 3.06 | 5.84 |
| D100 outer | `MIPI_100D`, `DDR_100D` | L1 (L2), L8 (L7) | 100 Ω | 135.5 µm | 175 µm | 100.02 Ω | 3.10 | 5.87 |
| SE50 L4 | `DDR_50SE`, `EMMC_SD_50SE`, `I2S_50SE`, `MCLK_50SE` | L4 (L3/L5) | 50 Ω | 90.5 µm | — | 50.01 Ω | 4.52 | 7.09 |
| D90 L4 | `USB2_90D`, `USB3_90D` | L4 (L3/L5) | 90 Ω | 95.5 µm | 150 µm | 90.06 Ω | 4.52 | 7.09 |
| D100 L4 | `MIPI_100D`, `DDR_100D` | L4 (L3/L5) | 100 Ω | 85.5 µm | 250 µm | 99.92 Ω | 4.52 | 7.09 |
| SE50 L6 | `DDR_50SE`, `EMMC_SD_50SE`, `I2S_50SE`, `MCLK_50SE` | L6 (L5/L7) | 50 Ω | 79.5 µm | — | 49.97 Ω | 4.51 | 7.08 |
| D90 L6 | `USB2_90D`, `USB3_90D` | L6 (L5/L7) | 90 Ω | 86.0 µm | 150 µm | 89.98 Ω | 4.51 | 7.08 |
| D100 L6 | `MIPI_100D`, `DDR_100D` | L6 (L5/L7) | 100 Ω | 77.5 µm | 300 µm | 99.89 Ω | 4.51 | 7.08 |
| RF50 | `RF_50SE` | L1 (L3, L2 cut out), L8 (L6, L7 cut out) | 50 Ω | 391 µm | ground ≥ 600 µm | 50.01 Ω | 3.35 | 6.11 |

**Narrowest track.** The narrowest impedance track is the D100 pair on L6, at 77.5 µm. The −5 % DRC band's minimum is held at the 0.075 mm option of the fab's HDI order, the 3/3 mil class of PCB-G-02. The inner dielectrics were chosen to keep every impedance track at 77.5 µm or more (candidate study).

### 5.1 Tolerance sensitivity

Each parameter was moved alone to the end of an assumed fab range: dielectric ±10 %, Dk ±5 %, width ±10 µm, copper ±15 %. The table gives the change in Z at the low and high end, in Ω.

| Geometry | Dielectric | Dk | Width | Copper | RSS | Arithmetic worst case | ±10 % window |
|---|---|---|---|---|---|---|---|
| SE50 outer | −2.9 / +2.7 | +1.2 / −1.1 | +1.4 / −1.3 | +0.4 / −0.4 | 3.5 | 44.3–55.7 | 45–55 |
| D90 outer | −2.4 / +2.0 | +2.0 / −1.8 | +5.1 / −5.0 | +1.9 / −1.8 | 6.3 | 79.0–101.0 | 81–99 |
| D100 outer | −3.7 / +3.2 | +2.2 / −2.1 | +4.1 / −3.9 | +1.6 / −1.5 | 6.2 | 88.9–111.1 | 90–110 |
| SE50 L4 | −2.6 / +2.4 | +1.3 / −1.2 | +2.5 / −2.2 | +0.7 / −0.6 | 3.9 | 43.3–56.9 | 45–55 |
| D90 L4 | −3.4 / +2.9 | +2.3 / −2.2 | +5.0 / −4.6 | +1.5 / −1.4 | 6.7 | 78.5–101.8 | 81–99 |
| D100 L4 | −4.5 / +3.9 | +2.6 / −2.4 | +5.3 / −4.8 | +1.5 / −1.4 | 7.6 | 86.8–113.3 | 90–110 |
| SE50 L6 | −2.6 / +2.4 | +1.3 / −1.2 | +2.8 / −2.5 | +0.7 / −0.7 | 4.1 | 43.0–57.2 | 45–55 |
| D90 L6 | −3.5 / +3.0 | +2.3 / −2.2 | +5.4 / −4.9 | +1.6 / −1.5 | 7.1 | 77.9–102.3 | 81–99 |
| D100 L6 | −4.8 / +4.3 | +2.6 / −2.4 | +5.8 / −5.1 | +1.5 / −1.4 | 8.1 | 86.1–114.1 | 90–110 |
| RF50 | −2.6 / +2.4 | +1.2 / −1.1 | +0.7 / −0.7 | −0.2 / +0.2 | 2.9 | 45.5–54.4 | 45–55 |

- **Against the window.** The RSS fits every window. The arithmetic worst case fits only RF50, as in v3, so the fab order requests impedance control with coupons for every class (PCB-S-05).
- **Width.** The narrower stripline tracks make the width term larger than in v3, so a width error counts for more.
- **DRC bands.** The DRC width bands are ±5 %.

## 6. Changes from v3

| Where | v3 | v4 |
|---|---|---|
| Layers, build, thickness | 6, 2+2+2, 1.046 mm | 8, 2+4+2, 1.052 mm |
| Dielectrics | 2116 / 3313 / core 430 / 3313 / 2116 | 2116 / 3313 / core 130 / 2116 / core 150 / 3313 / 2116 |
| Presses, drills | 2; laser, through | 3; laser, buried L3–L6, through |
| Grounds | L5 full; L2, L3 (and L4 under an L6 RF line) zone-local | L5 and L7 full; L2, L3 (and L6 under an L8 RF line) zone-local |
| Routing layers for impedance classes | L1, L4, L6 | L1, L4, L6, L8 |
| LPDDR4X layers | L6, L4 | L8, L6, L4 |
| Escape layers (KiCad) | `B.Cu`, `In3.Cu` (microvias `B.Cu`–`In4.Cu`–`In3.Cu`) | `B.Cu`, `In5.Cu` (microvias `B.Cu`–`In6.Cu`–`In5.Cu`) |
| RF cut-out and pour, back side | `In4.Cu`, `In3.Cu` | `In6.Cu`, `In5.Cu` |
| Outer widths | 188.0, 126.0, 135.5 µm | unchanged |
| Stripline widths (SE50, D90, D100) | L4: 102.5, 97.0, 89.0 µm | L4: 90.5, 95.5, 85.5 µm; L6: 79.5, 86.0, 77.5 µm |
| LPDDR4X spacing on the striplines | 3 × W on L4 (307.5 µm) | 3 × W on L4 (271.5 µm) and on L6 (238.5 µm) |
| Inner hole to copper (PCB-G-11) | the fab's six-layer row | the fab's eight-layer row, 9 mil |
| Applied in | — | `hardware/rules/netclasses.toml`, `hardware/rules/t1-main-board.kicad_dru`, `hardware/main-board/route/profile.toml`, the generator (`pcb/`), constraints v0.27 |

## 7. Debt by level (RFC 0010)

| Item | Level | Closes it |
|---|---|---|
| The fab confirms:<br>- the stack, with the cores read as dielectric thickness;<br>- Dk at frequency;<br>- the 25 µm copper on L2/L7;<br>- the 0.125 mm laser through 120 µm of 2116 (aspect 0.96);<br>- the buried L3–L6 drill, and whether a microvia may land on it;<br>- the thickness tolerance at 1.052 mm;<br>- the removal of non-functional pads | Q0 | DFM review |
| Core-rail PDN impedance against Rockchip's targets, with the 90 µm pairing, the shared L2 plane, the L1 feeds and the front decoupling. Screened on the placed decoupling (placement v1.9) under v3; the L2/L3 pair is unchanged in v4 | Q1 | PDN simulation at layout, with the package |
| Coupons for every class in §5, measured | Q1 | First fab order |
| Loss budget of USB 3 at these widths | Q1 | Layout |
| LPDDR4X routing on L8, L6 and L4 at the v4 widths and 3 × W spacing | Q1 | Route (stage S2) |
| Stitching and fence pitch of the zone-local grounds (PCB-S-13, S-19), measured on the pre-compliance scan | Q2 | Pre-compliance |
| Heat spreading under the SoC with eight copper layers (PCB-S-23) | Q2 | Thermal check, V4-03 |
| Board flex at 1.052 mm under the SoC (screw torque, drop); warp with three presses | Q2 | First articles |

## Sources

| Key | Source | Read |
|---|---|---|
| [PW-ST] | The fab, *Multi-layer laminated structure* (298 standard stack-ups with prepreg and core Dk and pressed thicknesses), <https://www.pcbway.com/multi-layer-laminated-structure.html> | 2026-10-24 |
| [PW-PP] | The fab, *Cores, Foil & Prepreg for PCBs* (prepregs offered: 1080 0.080–0.086 mm, 2116 0.109–0.115 mm, 7628; cores; copper foils 12/18/36 µm; outer plating 20–30 µm), <https://www.pcbway.com/pcb_prototype/Cost_cores_Foil___Prepreg_for_PCBs.html> | 2026-10-24 |
| [P1], [P2], [P3], [P12], [P16] | The prototype fab's published capability pages, as cited in libs' `kicad/` `pcbway-*` rule sets (thickness tolerance, impedance ±10 %, minimum dielectric 50 µm, laser drill 4 mil standard and 8 mil maximum with dielectric ≤ 0.15 mm, HDI builds and examples, materials including Shengyi S1000-2M) | 2026-10-22 |
