# Faceplate flex

- **Status:** Draft. Nothing here is built or measured; the impedance, loss, coupling and conductor figures are computed (`odw stackup`) and are confirmed only by the coupons (§11).
- **Version:** 0
- **Requirements:** FPT-002 to FPT-005, FPT-014, FPT-016, FPT-017, FPT-023 to FPT-025; T1-019 (faceplate not swapped regularly); board BRD-027 (microphone privacy indicator), BRD-049 (margin below every rating).
- **Inputs:** t1 [faceplate interface v3.0](../../../../product/docs/specs/faceplate-interface.md) (pinout v2, product [ADR 0009](../../../../product/docs/adr/0009-faceplate-pinout-v2-dsi-pairs-on-one-row.md)) §1, §2, §8 and [ADR 0005](../../../../product/docs/adr/0005-faceplate-supply-classes-and-protection.md) (rail classes); [ADR 0001](../adr/0001-focus-lcds-e35gh-display.md) (display); board [BOM v1](../../../../board/docs/specs/bom.md) lines 34, 60, 71, 79–85, 96; board [ADR 0016](../../../../board/docs/adr/0016-front-side-height-under-the-display.md) (1.3 mm gap); Hirose FH35C catalog (edition 2013.11, Aug. 1, 2019 stamp) pp. 1–6 and FH12 catalog (Jan. 1, 2021); the libs part record ([`parts/manifest.toml`](https://github.com/opendap-project/libs/blob/main/parts/manifest.toml)) of the FH35C-51S-0.3SHW, FH12-20S-0.5SH, FH12-6S-0.5SH and E35GH-I-MW800-CB (official files, revisions and sha256); the prototype fab's published flexible-PCB capabilities [P5] and libs `kicad/` [`pcbway-flex`](https://github.com/opendap-project/libs/tree/main/kicad/design-rules/pcbway-flex); the fab's published 2-layer FPC stack-up (fetched 2026-10-24).
- **Computation:** impedance, loss, coupling, the EMI-film comparison and the conductor sizing with tools' `odw stackup` (2D finite-element field solver, [method](https://github.com/opendap-project/tools/blob/main/electronics/pcb/stackup/docs/stackup-method.md)) on [`hardware/faceplate-flex/stackup.toml`](../../hardware/faceplate-flex/stackup.toml).
- **Conventions:** **UNVERIFIED** = no primary source checked. *Input from the mechanics* = a value this repository's faceplate mechanics or the case sets. Rule IDs `FFX-nn` carry their RFC 0010 quality level; an untagged item is Q1. Contact numbers are the faceplate interface's (FH35C contact numbers).

## Summary

The faceplate flex connects the touch faceplate to the body. It is one 2-layer polyimide circuit:

- a **tail** that mates the board's FH35C-51S: 0.2 ± 0.03 mm thick at the mating area with a PI stiffener, 15.6 ± 0.05 mm wide, contacts on one face, no copper on the other (Hirose catalog pp. 2, 5, 6);
- a **component area** on a stainless-steel stiffener, in the board-to-seat gap (touch ADR 0005), that carries the two FH12 connectors for the display module's own tails (FH12-20S for the TFT, FH12-6S for the touch panel), the reset translator and the faceplate's parts (identity controller, ambient light sensor, RGB status LED, microphone, privacy LED), or arms to the ones that sit elsewhere on the front;
- **DSI** clock and lane 0 as 89 / 150 µm (drawn) microstrip on L1 over the L2 ground plane, under the pressed coverlay: 100.0 Ω differential (computed);
- **supply conductors** sized for each rail class of t1 ADR 0005, every one rated far above its fault ceiling; widths set by the voltage drop.

Stack-up: the prototype fab's standard 2-layer FPC, 0.156 mm. The touch faceplate uses 33 of the 51 contacts. The FH12 connectors cannot sit in the 1.3 mm display-to-board gap (§1). Pinout v2 puts each DSI pair on one of the FH35C's two contact rows (§2.3).

## 1. Scope and topology

```text
board FH35C-51S ── tail (PI stiffener) ── flex ── component area (steel stiffener) ── FH12-20S ── display TFT tail (20)
                                                     │                             └ FH12-6S  ── display CTP tail (6)
                                                     ├ SN74AXC1T45 (LCD reset, 3.3 V → 1.8 V)
                                                     ├ identity controller (HID over I2C, 0x2C; part open)
                                                     └ arms or traces to: VEML6030 and RGB LED (above the display),
                                                       microphone and privacy LED (below the display)
```

- **Where things can sit.** Board ADR 0016 leaves a 1.3 mm gap between the display module and the board, and "nothing of the faceplate enters it except the tail and its stiffener at the connector" (interface §8). The FH12 is 2 mm high (FH12 catalog p. 4) before its stiffener and the flex, so **the component area and both FH12 sit outside the display footprint**, in front zone PCB-Z-04 or on the faceplate frame (FFX-01 [Q0]). The Focus drawing shows both module tails bent behind the module ("Bend and Ship", spec p. 3), which would bring their contact ends into the gap. Whether the tails reach the component area unbent, and how long they are, needs the master drawing from Focus LCDs (the outline drawing, spec p. 3, is marked "do not scale" and gives the CTP tail's contact end but not the tail lengths: **UNVERIFIED**) and the faceplate mechanics.
- **Front layout.** FPT-023 puts the ambient light sensor and the status LED above the display, FPT-024 the microphone below it. Whether they sit on arms of this flex, on a second small flex, or on the faceplate frame with their own wiring is input from the mechanics; their nets are in §4 either way.
- **Not in scope:** the board side of the FH35C (board PCB constraints), the display module and its tails (Focus LCDs), the faceplate mechanics (this repository's `case/`).

## 2. Tail at the FH35C

### 2.1 Dimensions

From the FH35C catalog; every value is Hirose's.

| ID | Item | Value | Source |
|---|---|---|---|
| FFX-02 [Q0] | Thickness at the mating area | **0.2 ± 0.03 mm**, gold-plated contacts | p. 2 |
| FFX-03 [Q0] | Outline width F (51 contacts) | **15.6 ± 0.05 mm**; corner radius ≤ 0.2 mm | p. 5 |
| FFX-04 [Q0] | Contact pads | Two staggered rows, 26 ((n+1)/2) and 25 ((n−1)/2), 0.6 mm pitch within a row, offset 0.3 mm; pad width 0.3 +0.04 / −0.03 mm; position tolerance 0.02 mm to datum Z; first pad centres 0.3 ± 0.07 mm and 0.6 ± 0.07 mm from the outline (C = F − 0.6; with 0.3 mm pads, the outer pad edges sit 0.15 mm from the side, the front row 0.2 ± 0.1 mm from the tip); spans B 14.4 and C 15 mm | p. 5 |
| FFX-05 [Q0] | Pad lengths from the tip | As drawn on p. 5: 0.2 ± 0.1, 0.75 ± 0.1, 0.85 ± 0.1, 1.75 ± 0.3, 2.1 ± 0.1 and 2.25 ± 0.1 mm, the 26-pad row nearest the tip and the 25-pad row behind it with their traces between the front pads | p. 5 (figure) |
| FFX-06 [Q0] | Stiffener | Stiffener film on the back of the mating area, 2.85 ± 0.3 mm from the tip; overlap N between the coverlay and the stiffener ≥ 0.5 mm | p. 5, note 6 |
| FFX-07 [Q0] | Back-side copper | None in the mating area (on a double-sided FPC it can unlock the connector) | p. 6 |
| FFX-08 [Q1] | Contact finish | Gold over nickel; Hirose's reference composition: nickel 1–5 µm, gold 0.2 µm. At the prototype fab: hard gold, or ENIG with the gold thickness specified (the fab's flex finishes include both [P5]; the gold thickness reachable on flex is **UNVERIFIED**) | p. 6; [P5] |
| FFX-09 [Q1] | Mating cycles | 10 (a service operation, T1-019) | p. 2 |

### 2.2 Thickness budget at the mating area

The tail reuses the flex's own layers; the top coverlay is open over the pads, L2 is removed (FFX-07), and a PI stiffener brings the total to 0.2 mm.

| Layer | Thickness | Source |
|---|---|---|
| L1 copper, finished | 24 µm | Fab 2-layer stack-up |
| Contact finish | ≈ 3 µm | Hirose reference (Ni 1–5 µm + Au 0.2 µm) |
| Adhesive 20 / PI 25 / adhesive 20 | 65 µm | Fab 2-layer stack-up |
| L2 copper | removed | FFX-07 |
| Bottom coverlay (adhesive 15 + PI 12.5) | 27.5 µm | Fab 2-layer stack-up |
| Stiffener adhesive | ≈ 25–30 µm (**UNVERIFIED**; Hirose's reference uses 25 µm thermoset) | — |
| PI stiffener | 50 µm (the fab offers PI 0.05–0.25 mm [P13]) | — |
| **Total** | **≈ 195–200 µm**, against 200 ± 30 µm | Arithmetic |

The fab's ±1.2 mil (±0.03 mm) for a two-layer flex up to 12 mil [P5] alone spans Hirose's whole tolerance, and no tolerance is published with a PI stiffener: the fab drawing states 0.200 ± 0.03 mm at the mating area as a requirement, the fab confirms it in its DFM review, and the first articles are measured (interface FI-M01).

### 2.3 Contact numbering and the DSI rows

- **Rows.** The FH35C's contacts alternate between its two rows; the libs footprint numbers odd contacts on the 26-land row and even contacts on the 25-land row. Hirose's catalog does not give contact 1 or the rows (**UNVERIFIED**: they are on its drawing for approval, catalog p. 4; interface §1.1), and `interfaces/interfaces.py` stops if the footprint's assignment changes. The tail's pad order is drawn from that numbering and from the face the tail is inserted with (the FH35C is a dual-sided connector, catalog p. 1); the pinout's contact numbers never change for it, only the drawing (FFX-10 [Q0]).
- **Pairs on one row.** Hirose asks for each differential pair on "identical contacts" (p. 1, feature 3), and interface §8 requires each DSI pair on contacts of the same row. Pinout v2 pairs same-row contacts: (3, 5), (6, 8), (9, 11), (12, 14), (15, 17), each with ground on its row on either side and a ground of the other row between its members (product ADR 0009). The touch faceplate uses lane 0 on (12, 14), on the 25-land row, and the clock on (15, 17), on the 26-land row.
- **Reference at the tail.** With no L2 copper in the mating area, the DSI pads lose their ground plane over about 2.9 mm; they are referenced to the ground contacts beside them on their row (G-S-S-G: 10, 12, 14, 16 and 13, 15, 17, 19), and the L2 plane ends no closer to the tip than the stiffener end (FFX-11 [Q1]).

## 3. Stack-up and impedance

The prototype fab's standard 2-layer FPC, 0.156 mm (base copper; about 0.168 mm finished):

| Layer | Material | Thickness | Use |
|---|---|---|---|
| Coverlay | PI 12.5 µm + adhesive 15 µm | 27.5 µm | Open over the FH35C pads and the SMT lands |
| **L1** | Copper 18 µm base, 24 µm finished | 18 (24) µm | DSI, low-speed, supplies, pads |
| Dielectric | Adhesive 20 / PI 25 / adhesive 20 | 65 µm | — |
| **L2** | Copper 18 µm base, 24 µm finished | 18 (24) µm | `GND` plane; short crossovers away from DSI |
| Coverlay | Adhesive 15 µm + PI 12.5 µm | 27.5 µm | — |

The thinner 0.116 mm stack (25 µm adhesiveless PI) would need DSI traces near 30 µm, below the fab's 0.06 mm floor; the 65 µm dielectric gives traces of about 90 µm.

| ID | Item | Value | Computed |
|---|---|---|---|
| FFX-12 [Q1] | DSI pairs, `MIPI_100D` | **89 µm traces (drawn), 150 µm gap**, L1 over the L2 plane, pressed coverlay on top | **100.0 Ω** differential, 30.4 Ω common (target 100 Ω ± 10 %, interface §2.1); dielectric −10 / +10 %: −4.3 / +3.8 Ω; DK −5 / +5 %: +2.4 / −2.2 Ω; width −10 / +10 µm: +5.9 / −5.4 Ω; copper ±15 %: +2.0 / −1.9 Ω; worst case 86.2–114.1 Ω, RSS ±7.9 Ω; effective DK 2.95, 5.73 ps/mm. Loss per 100 mm: conductor 0.23 dB at 0.17 GHz, 0.62 dB at 1.25 GHz; dielectric at 1.25 GHz 0.10 dB (tan δ 0.005) to 0.39 dB (0.02) |
| FFX-13 [Q1] | Spacing | ≥ 0.45 mm from a DSI pair to the other pair and to any other line | Backward coupling Kb 0.78 % (−42.2 dB) at 0.45 mm; 1.62 % (−35.8 dB) at 0.30 mm, 0.46 % (−46.7 dB) at 0.60 mm (computed, edge to edge on L1) |
| FFX-14 [Q1] | Matching on the flex | Within each pair ≤ 0.1 mm; clock to lane 0 ≤ 0.3 mm | Interface §2.1 (length-matched pairs); the board's PCB-I-04 holds 0.91 mm data to clock on its side |
| FFX-15 [Q1] | Plane under DSI | L2 solid under both pairs from the tail's stiffener end to the FH12-20S; no L2 crossover under a pair | — |
| FFX-16 [Q2] | Impedance check | TDR on a coupon of the production panel | Interface FI-E11 |

- Assumptions (in the stack-up file): adhesive DK 3.5, a 6 µm etch reduction on the 24 µm outer copper, the coverlay pressed onto L1 (its adhesive fills the gaps between the traces) with the mean DK 3.41 of its polyimide and adhesive. The coverlay is modelled pressed onto L1, not as a conformal mask, which gives the 89 µm width. 89 µm stays above the fab rule set's 3 mil (76.2 µm) track with margin for the etch.
- The prototype fab controls flex impedance to ±7 % above 50 Ω [P5] by adjusting the width; the arithmetic worst case is outside ±10 %, which `odw stackup` reports as a warning that the fab's compensation and the coupon (FFX-16) absorb.
- The panel uses one lane at about 337 Mb/s (BOM line 81). The flex is drawn to the interface's class so a later faceplate revision with more lanes can reuse the method; the touch flex routes only clock and lane 0.
- **No EMI film over the DSI pairs** (FFX-17 [Q1]): on this stack an 18 µm film on the top coverlay takes the pair from 100 to 54.7 Ω (computed; an independent finite-difference solver gives 54.6–56.0 Ω for an 85 µm pair on the same stack) and the finished flex to 0.186 mm. If a film is ever needed it is designed in with its own geometry.

## 4. Conductor map

Every ground contact is connected (interface §3); reserved contacts get a pad and nothing else (interface §2.7); unused contacts get a pad and no conductor.

| Contact | Line | Touch faceplate | Destination on the faceplate | Conductor |
|---|---|---|---|---|
| 1 | GND | used | L2 plane | via |
| 2 | I2C_SCL | used | FH12-6S contact 4 (SCL); identity controller; VEML6030 | low-speed |
| 3, 5 | DSI_D3± | not used | — | pad only |
| 4 | GND | used | L2 plane | via |
| 6, 8 | DSI_D2± | not used | — | pad only |
| 7 | GND | used | L2 plane | via |
| 9, 11 | DSI_D1± | not used | — | pad only |
| 10 | GND | used | L2 plane | via |
| 12 | DSI_D0+ | used | FH12-20S contact 17 (MIPI_D0P) | `MIPI_100D` |
| 14 | DSI_D0− | used | FH12-20S contact 18 (MIPI_D0N) | `MIPI_100D` |
| 13 | GND | used | L2 plane | via |
| 15 | DSI_CLK+ | used | FH12-20S contact 14 (MIPI_CLP) | `MIPI_100D` |
| 17 | DSI_CLK− | used | FH12-20S contact 15 (MIPI_CLN) | `MIPI_100D` |
| 16 | GND | used | L2 plane | via |
| 18 | I2C_SDA | used | FH12-6S contact 3 (SDA); identity controller; VEML6030 | low-speed |
| 19 | GND | used | L2 plane | via |
| 20–24 | SPI_SCLK, SPI_MOSI, SPI_MISO, SPI_CS#, DBI_D/C | not used | — | pad only |
| 25 | TP_INT | used | FH12-6S contact 2 (INT) | low-speed |
| 26 | TP_RST# | used | FH12-6S contact 1 (RST) | low-speed |
| 27 | LCD_RST# | used | SN74AXC1T45 A input (3.3 V side); its B output (1.8 V side) to FH12-20S contact 9 (RESET) | low-speed |
| 28 | LCD_TE | not used | — (the panel tail has no TE pin, BOM line 81) | pad only |
| 29 | HID_INT# | used | Identity controller interrupt, open drain | low-speed |
| 30 | ALS_INT# | used | VEML6030 INT, open drain | low-speed |
| 31–33 | LED_R, LED_G, LED_B | used | RGB LED anodes (Everlight 19-337/R6GHBHC-A01/2T, BOM line 79); cathodes to faceplate `GND` | low-speed, ≥ 0.2 mm |
| 34 | PDM_CLK | used | Microphone clock (ST MP34DT06J, top port; touch faceplate ADR 0004) | low-speed, 1.8 V |
| 35 | PDM_DATA | used | Microphone data | low-speed, 1.8 V |
| 36 | FP_DET# | used | Faceplate `GND`, ≤ 100 Ω (interface §2.1) | short to the plane |
| 37 | GPIO0 | not used | — | pad only |
| 38 | PRIV_IND | used | FP_3V3 through 1 kΩ (interface v3.0 §2.1): this faceplate has a privacy indicator, so it enables the body's ambient microphone (BRD-027) | low-speed |
| 39 | GND | used | L2 plane | via |
| 40 | MIC_1V8 | used | VIN of the microphone interlock switch (TPS22916C); its output, MIC_VDD, feeds the microphone and the gate of the privacy LED's DMG1012T switch (BOM line 80), so the microphone has no power while the LED's supply, FP_3V3, is off (BRD-027) | supply |
| 41 | FP_1V8 | used | FH12-20S contact 7 (IOVCC); SN74AXC1T45 VCCB | supply |
| 42, 43 | FP_3V3 | used | FH12-6S contact 6 (CTP VDD, GT911); identity controller; VEML6030; SN74AXC1T45 VCCA; privacy LED anode through 680 Ω; ON of the microphone interlock switch; PRIV_IND through 1 kΩ | supply, both contacts joined on the flex |
| 44 | FP_VCI | used | FH12-20S contact 6 (VCI) | supply |
| 45 | BL_LEDK | used | FH12-20S contact 2 (LEDK) | backlight |
| 46 | BL_LEDA | used | FH12-20S contact 4 (LEDA) | backlight |
| 47–51 | Reserved | — | — | pad only; contact 47 stays reserved |

Count: 33 contacts used, as interface §7.5 lists for the touch faceplate (DSI lane 0 and clock 4, ground 8, I2C 2, touch 2, LCD_RST# 1, interrupts 2, LED 3, PDM 2, FP_DET# 1, PRIV_IND 1, supplies 7); 18 pads without a conductor.

- **FH12-20S, other contacts** (display spec p. 5): `GND` 10, 13, 16, 19, 20 to the L2 plane; NC 1, 3, 5, 8, 11, 12 left unconnected.
- **FH12-6S contact 5** (`GND`) to the L2 plane.
- **Reset translator.** One SN74AXC1T45 (BOM line 96), for `LCD_RST#`; the panel tail has no TE pin (BOM line 81), so contact 27 stays unconnected. DIR to VCCA (FP_3V3): A (`LCD_RST#`, 3.3 V side) drives B (FP_1V8 side) to FH12-20S contact 9 (SN74AXC1T45 Table 7-1).
- **Ambient light sensor.** VEML6030 ADDR to `GND`: I2C address 0x10 (VEML6030 datasheet 84366 p. 9); 100 nF at VDD.
- **Microphone.** MP34DT06J (ST MP34DT06JTR, top port, on L1 under the lens's port; touch faceplate ADR 0004), LR to `GND`: its data is valid while the clock is low and high impedance while it is high (DS12698 Rev 3 Table 6), the same channel as the board's ambient microphone. 100 nF and 1 µF as near pin 1 as possible (DS12698 Rev 3 p. 6). Its VDD is MIC_VDD, the output of the interlock switch below.
- **Privacy LED.** A red LED cannot light from 1.8 V (19-217/R6C VF 1.70 to 2.20 V at 5 mA, DSE-0014128 Rev. 3 p. 3), so its anode comes from FP_3V3 through 680 Ω (about 2 mA) and a DMG1012T switches its cathode, gate on MIC_VDD (BOM line 80).
- **PRIV_IND.** This faceplate has a privacy indicator, so contact 38 is tied to the indicator's supply, FP_3V3 at the 680 Ω's top, through 1 kΩ (RC0402FR-071KL; interface v3.0 §2.1): only then does the body power its ambient microphone (BRD-027).
- **Microphone interlock** (BRD-027). FP_3V3 and MIC_1V8 come from separate switches on the board (`FP_IO_EN`, `MIC_EN`), so the LED's anode supply could be off while the microphone is on. A TPS22916C (BOM line 50) between MIC_1V8 and the microphone, its ON on FP_3V3 (VIH 1 to 5.5 V whatever VIN is, SLVSDO5F §6.3, §8.3.1), closes that case: the microphone has power only while MIC_1V8 and FP_3V3 are both on, so never while the indicator's supply is off. The interlock follows the supply, not the LED's current: an open LED is not covered. RON ≤ 150 mΩ at 1.8 V (§6.5); its quick output discharge empties MIC_VDD when it opens. 1 µF at its VIN (§10).
- **Decoupling** stays within interface §2.2: FP_3V3 300 nF in all (≤ 10 µF), FP_1V8 200 nF, FP_VCI 1.1 µF, MIC_1V8 2.1 µF with MIC_VDD (each ≤ 4.7 µF).
- **Identity controller:** part not chosen yet (interface BC7); its pins are placeholders: VDD from FP_3V3, I2C, HID_INT#, `GND`, and its programming pads.
- **FH12 orientation.** Both FH12 are bottom-contact: the module tail's conductors face the faceplate flex (FH12 catalog p. 3). Contact 1's position on each connector and the tail's insertion side are checked on the Hirose drawing and the Focus master drawing (**UNVERIFIED**).

### 4.1 Routing at the connectors

- **DSI polarity twist** ([ADR 0002](../adr/0002-dsi-polarity-twist-on-the-faceplate-flex.md)). The tail meets the board's FH35C contact for contact (§2.3), so along the tail the pairs run CLK− CLK+ D0− D0+ from west to east (device frame, seen from the display), while the FH12-20S takes them as CLK+ CLK− D0+ D0− (display spec p. 5): every placement of the FH12-20S that inserts its tail from the display leaves one crossing per pair. Each pair crosses once, inside rule area `FFX_DSI_TWIST`: N drops to L2 between two 0.15 / 0.35 mm vias for 0.85 mm, P crosses over it on L1, both at 45°. That hop is the only DSI copper on L2 (FFX-12, FFX-15: the product rules allow DSI on L2 only whole inside the area, and nothing else on L2 there but the ground plane) and is counted in the pair's length match (FFX-14: two via barrels of 89 µm).
- **Coupled runs.** Each pair is drawn as a centre line offset by half its pitch on either side, mitred at every 45° corner, so the 150 µm gap holds through the turns; matching within a pair is a 45° trapezoid bump on the shorter member, away from its partner, and clock to lane 0 a coupled bump on the shorter pair.
- **Ground between the pairs.** Contacts 13 and 16 sit between the members of their pairs on the tail; each reaches L2 through a via between the members just past the tail's stiffener end, where P steps 0.075 mm away from N so the via's hole keeps 0.20 mm to both traces (`pcbway-flex` hole to copper).
- **Tail escape.** Every other used contact leaves the mating area as a 0.1 mm trace: a front-row contact's trace runs between two back-row contacts, 0.1 mm from them, as the FH35C drawing has it (FFX-05; product rule in `FFX_TAIL`). BL_LEDA keeps 0.2 mm from every other conductor (FFX-24) except there, where the connector's own pitch sets 0.1 mm. The supplies (contacts 40 to 46) fan out westward one after the other, so that two narrow traces at 45° keep their clearance, then widen together to their rule widths (FFX-18 to FFX-22) before they leave the connector area; the two FP_3V3 contacts join there.
- **FH12 escapes.** Each used FH12 contact runs toward the display under the connector's body at its rule width, up to 0.3 mm (0.5 mm pitch). FH12-20S ground contacts 13, 16, 19 and 20, next to the DSI contacts, join a ground track south of the contact row that reaches L2 east of the pairs; contact 10 and FH12-6S contact 5 drop to L2 through a via beside their land.
- **I2C_SCL and the pairs.** Pinout v2 (§4) puts I2C_SCL, contact 2, east of the DSI contacts, and every I2C device of the faceplate (FH12-6S, the identity controller, the ambient light sensor) is west of them, so SCL must cross the pairs. It crosses under the FH12-20S's pin row, never under a pair trace. The FH12-20S sits east of the tail, so the pairs leave the tail south, turn east as a coupled run under the neck (D0 north, CLK 0.9 mm south of it) and turn south again to the connector; SCL stays on L1 north of that run, under the neck's top edge, comes down beside the connector's east end and drops to L2 under its pin row. Rule areas `FFX_DSI_PLANE` follow the pairs (down from the tail, along the run, down to the twist and on to the connector) and keep every L2 track and via out of them, so the plane stays whole under the pairs (FFX-15).
- **Supplies on L2.** The tail gives the supplies west to east as BL_LEDA, BL_LEDK, FP_VCI, FP_3V3, FP_1V8, MIC_1V8, at its west end, while the FH12-20S sits south-east of them and every other line of the tail goes west. The FH12-20S's four (BL_LEDK, BL_LEDA, FP_VCI, FP_1V8: pins 2, 4, 6, 7) therefore drop to L2 just past the fan-out and run as one bundle of 0.3 mm lanes under the west-going lines, south-east and then east, south of the pairs' run and the foot bus's column lines, and down to vias at the connector's stubs (`pcb/supplies.py`). BL_LEDK runs a little further on L1 and drops south-west of BL_LEDA, so the backlight pair arrives swapped, in the connector's order; BL_LEDA keeps 0.2 mm from everything (FFX-24). MIC_1V8 stays on L1 and leaves west, south of the drops.
- **Head bus.** The six low-speed lines to the head (LED_R, LED_G, LED_B, ALS_INT_N, I2C_SDA, I2C_SCL) do not fit on L1 through the foot's band between its parts and the display's bottom edge, nor beside the 3V3 supply in the 1.7 mm arm. They run on L2 as one bus, drawn by `pcb/headbus.py`: from a row of vias at the neck's west end (I2C_SCL from the FH12-6S's SCL stub via, where the foot bus's SCL joins it, and I2C_SDA from its branch to the FH12-6S) west under the foot's parts, up the arm and round the faceplate's anchor H1, 0.09 mm lines at 0.19 mm pitch (a 0.1 mm gap) and 0.35 mm from the outline, ending at vias just inside the head, from where the router takes them on L1 to the light sensor and the status LED; L1 in the arm carries the 3V3 supply and the head's L2 east of the vias stays whole. I2C_SDA's lane starts at a via west of the FH12-6S's stubs, the two lanes south of it stepping away, and an L1 run between the connector's west shell tab and its stubs' vias takes it to the SDA stub via, where the foot bus brings SDA from the tail. The bus runs 0.35 mm under the band over the foot's top edge (below), so the foot bus has room for four lines along the foot's bottom edge. The bus's via row sits at the neck's west end, so L2 east of it stays free for the lines from the tail down to the microphone (MIC_1V8, PRIV_IND, the PDM pair). West of the neck a band of bare flex 0.6 mm over the foot's top edge, under the display's bottom edge like the neck, carries FP_3V3 on L1 from the foot to the arm at 0.2 mm, a branch inside rule area `FFX_BRANCH` (§5): the FH12-6S's shell and the parts below it leave no room for it lower down, and the neck bus's vias under the band leave no room for 0.5 mm. It runs up the arm 0.6 mm from its inner edge, round H1 in 11.25° pieces as the head bus, and east along the head into the light sensor's cap (C401), drawn by hand so that the head's lines route round it. The arm's L2 carries the head bus from edge to edge, so the head's plane reaches the foot's only through a **ground return** on L1 (`head_ground`): 0.1 mm, from a via in the plane north of the FH12-6S along the band below FP_3V3, up the arm outside it, round H1 and east along the head above it to a via in the head's plane. The plane fills L2 on either side. These are low-speed lines (I2C, an interrupt, LED drive); the solid plane FFX-15 requires is the one under the DSI pairs, which the bus never reaches.
- **Foot bus.** The touch controller's reset and interrupt (TP_RST_N, TP_INT), the LCD reset (LCD_RST_N) and I2C_SDA leave the tail east of the low-speed lines that go west to the head bus, so on L1 they would cross them. They drop to L2 just past the tail's stubs, north-east of the supplies' bundle, and run south in one column between the FH12-20S's pins 7 and 9, then west under its pin row (`pcb/footbus.py`). SDA comes down beside the pairs on L1 and south-west over the supplies' bundle to a via west of the pin row. Under the pin row on L2, north to south: SDA, LCD_RST_N, TP_INT, TP_RST_N, the LCD reset's 1.8 V side (LCD_RST_1V8, from pin 9's via to the translator's B output) and I2C_SCL, which comes round the FH12-20S's east end on L1 and drops east of the pairs. LCD_RST_N rises to the translator's A input through a via at its lane's end; SDA, the touch lines and SCL step west of the translator to the foot's bottom edge, run along the foot's bottom edge, SCL outermost, and turn north: SDA and the touch lines to the FH12-6S's stubs, SCL past the connector's west end to the head bus's SCL lane. 0.1 mm lines 0.1 mm apart and 0.35 mm from the outline, as the head bus.
- **Neck bus** (`pcb/neckbus.py`). MIC_1V8, PRIV_IND, the PDM pair and the head's LED_B, LED_G, LED_R and ALS_INT_N leave the tail between the supplies' drops and the foot bus, through a pocket that the supplies' drop vias and FP_3V3's crossing close around them: with one clearance for everything the router fits five of them, drawn at 0.1 mm lines and gaps the eight fit. They close up, turn west with concentric 45° corners and run along the neck on L1. The microphone's four step down a staircase of vias to L2 and cross under the head's lines and FP_3V3's run: MIC_1V8, past a via up into the interlock's input capacitor (C402, between FP_3V3's trunk and C304), to a via west of the trunk and on L1 into the interlock's VIN; PRIV_IND west over the interlock and the privacy LED, south past Q401 to a via beside its resistor (R402); the PDM pair to vias west of the trunk, from where the router takes them to the microphone. The head's four drop at a second staircase west of the trunk, where the head bus starts; LED_R's line on L2 passes north of LED_G's via to start west of it, in the bus's order.
- **Microphone interlock** (`pcb/interlock.py`). The interlock (U402), the privacy LED (D402), its switch (Q401) and resistor (R401) sit west of the microphone, its caps (C403, C404) beside its Vdd pad, the translator (U301) and its caps between them. The hand-drawn part is the interlock's own: its enable from FP_3V3's trunk, MIC_VDD from VOUT to a via and on L2 to Q401's gate, Q401's source and the LED's anode line into R401. MIC_VDD to C403, C404 and the microphone, and the microphone's PDM lines and ground, are left to the router, with the L2 plane under them: the microphone and its caps sit on L1 over the whole-foot FR-4 stiffener, with no window.
- **Decoupling and the translator's corner** (`pcb/decoupling.py`). The FH12-20S's caps sit in one column west of it, the only room off the display footprint and out of the connector's courtyard: C302 and C303 on FP_VCI, C306 on FP_1V8; the router wires them, and FP_1V8 to the translator's (U301, rotation 270) B-side supply and its cap C301. FP_3V3 crosses under the low-speed lines on L2, then runs straight south on L1 over the bundle at 0.5 mm (FFX-18), so the lines from the tail to the head's vias and to the microphone cross the bundle west of it, reaches the translator's A-side supply, goes on under its body to its DIR pin, and runs west past its cap C304 to a trunk that turns south 1.8 mm west of C304, west of the interlock's input capacitor, and runs west into the interlock's ON pin from below, narrowing to 0.2 mm only inside the interlock's chip-scale land (rule area `FFX_CONNECTOR`). From the trunk's corner a 0.2 mm branch runs down between the privacy LED's resistor (R401) and C404 into R401 and on south-west into PRIV_IND's resistor (R402) (§5, rule area `FFX_BRANCH`). From the FH12-6S's contact 6 FP_3V3 necks to 0.3 mm for 0.5 mm, clear of contact 5, and runs at 0.5 mm to its cap C305; a 0.5 mm drop east of the FH12-6S's shell ties that run to FP_3V3's run along the band.
- **The rest** is routed by tools' `odw route` (Freerouting) from `hardware/faceplate-flex/route/profile.toml`: the classes' widths and clearances (FFX-13: 0.45 mm from the pairs), L2 as the ground plane with short crossovers, and the hand-drawn copper above as protected wiring; its route data, `route/route.json`, is applied to the board by `pcb/build.py`.

## 5. Supply conductors

Rail classes from t1 ADR 0005; every conductor is rated (IPC-2221B, external layer, 24 µm, 10 °C rise) far above its fault ceiling, so the flex is never the weak element; the widths are set by the voltage drop.

| ID | Rail | Contacts | Budget | Fault ceiling | Width on L1 | Rating at 10 °C | Drop at the budget, 80 mm |
|---|---|---|---|---|---|---|---|
| FFX-18 [Q0] | FP_3V3 | 42, 43 | 200 mA | ≤ 0.4 A | **0.5 mm** | ≈ 1.1 A | 23 mV |
| FFX-19 [Q0] | FP_1V8 | 41 | 100 mA | ≤ 0.2 A | **0.3 mm** | ≈ 0.76 A | 19 mV |
| FFX-20 [Q0] | MIC_1V8 | 40 | 20 mA | ≤ 0.2 A | **0.2 mm** | ≈ 0.57 A | 6 mV |
| FFX-21 [Q0] | FP_VCI | 44 | 100 mA | ≤ 0.2 A | **0.3 mm** | ≈ 0.76 A | 19 mV |
| FFX-22 [Q0] | BL_LEDA, BL_LEDK | 46, 45 | 60 mA (set by the body) | ≤ 0.2 A | **0.3 mm** each | ≈ 0.76 A | 12 mV |
| FFX-23 [Q0] | `GND` | 8 contacts | all returns | — | L2 plane | — | — |

- The minimum width for 0.4 A at 10 °C is 0.124 mm on the 24 µm finished copper, 0.17 mm on the 18 µm base copper (`odw stackup conductor`, which sizes on the base). FP_3V3's branches to small loads are 0.2 mm inside rule area `FFX_BRANCH`: above that 0.17 mm, so only the drop is relaxed. One runs to the privacy LED's resistor (about 2 mA), about 3 mm long; the other is the run along the band to the arm and the head (§4.1), which feeds the FH12-6S's drop over its first 9.1 mm and then the head's light sensor, 130 mm in all: 0.62 Ω, 6.2 mV per 10 mA. The head's ground return on L1 is 0.2 mm, rated for the same 0.4 A, since a short from FP_3V3 to ground in the head returns through it: 102 mm, 0.49 Ω (`stackup.toml`, `[[conductor]]`, both at 7.3 °C at 0.4 A). At their fault ceilings the drawn widths rise 0.8–1.6 °C (`stackup.toml`, `[[conductor]]`). 80 mm is an assumed upper length (input from the mechanics). The FH35C adds ≤ 100 mΩ per contact, conductor included (catalog p. 2): 10 mV on FP_3V3 at 200 mA over its two contacts.
- **Backlight lines (FFX-24 [Q0]):** BL_LEDA and BL_LEDK run side by side from contacts 45, 46 to FH12-20S contacts 2 and 4, keeping the string's current loop small. BL_LEDA is a 30 V class line (interface §2.3): ≥ 0.2 mm from every other conductor (a design choice above the 3 mil fab rule). BL_LEDK never touches `GND`: it is the driver's feedback, and grounding it drives the string to the over-voltage threshold (interface §2.7).
- **Decoupling on the faceplate** stays within interface §2.2's capacitance limits: FP_3V3 ≤ 10 µF, FP_1V8, MIC_1V8 and FP_VCI ≤ 4.7 µF each, placed at the FH12 and at each part.
- **No back-powering** (interface §2.7): no faceplate output drives a contact while its rail is off; the translator's A side is on FP_3V3 and its B side on FP_1V8, both from the body.

## 6. Stiffeners

| ID | Where | Stiffener | Source or reason |
|---|---|---|---|
| FFX-25 [Q0] | FH35C mating area | PI, 50 µm (with its adhesive the tail reaches 0.2 mm, §2.2), 2.85 ± 0.3 mm from the tip, overlap N ≥ 0.5 mm | FH35C catalog p. 5; fab PI 0.05–0.25 mm [P13] |
| FFX-26 [Q1] | Component area with both FH12 | Stainless steel 0.1 mm (fab 0.1–0.5 mm [P13]): the foot lies in the board-to-seat gap (touch ADR 0005) | The FH12 is a flip-lock connector worked by hand at assembly; it needs a rigid base. Hirose's FH12 catalog sets a stiffener thickness (0.188 mm minimum) only for the FPC it mates, none for the board side; whether 0.1 mm steel on the frame's face carries the actuator's force is **UNVERIFIED** until the first assembly |
| FFX-27 [Q1] | Other parts on arms (LED, sensor, microphone) | FR-4 or PI under each part, as the mechanics fix them | Solder joints on a bending area |
| FFX-28 [Q1] | All | Stiffener edges ≥ 1.0 mm from any bend; bonded with a reflow-capable adhesive where parts are soldered after bonding | — |
| FFX-36 [Q1] | Every part (the tail excepted) | Its courtyard inside one stiffener shape, on either face (CRAFT-203): on the back, stainless steel 0.1 mm over the whole foot (FFX-26) and FR-4 0.2 mm (the fab's thinnest, [P13]) over the head, flush with the outline, the head's notched back from its south edge over the board's R1004 and C1001 (`head_stiffener_notches`); the microphone's port faces the front (top port), so no stiffener opens for it. The steel under both FH12 covers their whole courtyard (body and fitting nails) and carries the mating force; Hirose's FH12 catalog gives no retention area for the board side (**UNVERIFIED**). No stiffener in the neck, the band or the arm (they pass under the display's edge and by the anchors), nor within an anchor's keep-out. The generator draws them from the placement (`pcb/regions.py`), `pcb/tests/test_stiffeners.py` checks them on the board | FFX-26, FFX-27, CRAFT-203; solder joints on bare polyimide crack |

## 7. Bend

| ID | Item | Value | Source |
|---|---|---|---|
| FFX-29 [Q0] | Minimum inside bend radius | **1.2 mm absolute** (7 × 0.168 mm) | fab, two layers 7–10 × thickness [P5] |
| FFX-30 [Q1] | Design inside bend radius | **≥ 1.7 mm** (10 ×) | Same, upper end |
| FFX-31 [Q1] | Bend type | Static, folded at assembly; the faceplate is serviced, not swapped regularly (T1-019) | — |
| FFX-32 [Q1] | Bend zones | No vias, pads, stiffener edges or plane edges within a bend and 1.0 mm either side; the DSI pairs cross the bend axis at right angles, both members together; the L2 plane stays solid through the bend under the DSI | libs `kicad/` `pcbway-flex` README |
| FFX-33 [Q0] | Never bent | The FH35C mating area and every stiffened area | — |

## 8. Fab notes

- **Rules:** libs `kicad/` `pcbway-flex` v2 (libs v0.3.21: 3 mil track and gap, 0.15 / 0.35 mm vias, and the values the fab does not publish taken provisionally from the second fab until the prototype fab's DFM review: 0.30 mm copper to outline, a 0.5 mm coverlay bridge, 0.1 mm coverlay expansion). The FH35C tail's fingers sit closer to the outline than 0.30 mm by the connector's own geometry (FFX-04): a rule area `FFX_TAIL` over the tail's mating area takes 0.15 mm there, a product rule. The DSI class at 89 µm is above the 3 mil default with margin for the etch; nothing needs the 2 mil floor.
- **FH35C pads:** the coverlay opens over the whole mating area; the 0.3 mm pads at 0.6 mm pitch per row keep a 0.3 mm gap, so no coverlay bridge is needed there (no coverlay between them).
- **FH12 lands:** 0.3 ± 0.03 mm at 0.5 mm pitch (FH12 catalog p. 10) leave a 0.2 mm gap, below the 0.5 mm bridge: one coverlay opening per row, or LPI mask in that area.
- **Outline:** laser routed, ±2 mil (±0.05 mm) [P5], the same as Hirose's F tolerance: the tail outline is a stated requirement on the fab drawing.
- **Finish:** gold per FFX-08 on the FH35C pads; ENIG on the SMT lands (selective finishes, or the gold finish everywhere: DFM).
- **Assembly:** two FH12, the translator, the identity controller, the sensor, LEDs, microphone and passives on stiffened areas; the fab's flex assembly is "contact us" [P8] (**UNVERIFIED**, DFM).

Manufacturability of the outline in the case and of the lines it squeezes, at prototype scale (this fab's published rules) and at production scale:

| Item | Prototype | Production |
|---|---|---|
| Outline 0.2 mm off the cavity and the anchor standoffs | Laser routed ±0.05 mm [P5]: 0.15 mm left at the worst tolerance | Die cutting at volume: its tolerance is the fab's answer (**UNVERIFIED**, F6); the 0.2 mm clearance holds for any process within ±0.2 mm |
| Arm 1.7 mm wide, about 84 mm long, notched R2.1 round H1 | A free strip within the fab's outline rules; handled by hand at assembly | Panel nesting and handling of the long strip (**UNVERIFIED**, F6); the notch is a radius, not a sharp inside corner, so it does not start a tear |
| Head bus 0.09 mm lines, 0.1 mm gaps on L2 | Above the 3 mil (0.076 mm) track and gap rule by 14 µm and 24 µm; the 0.09 mm is off the craft width series (CRAFT-43, Q2) | Etch margin at volume is the fab's answer (**UNVERIFIED**, F6); relief if needed: wider lines and gaps where the mechanics can widen the arm (F5) |
| Copper 0.30 mm from the outline everywhere but the tail | pcbway-flex v2, provisional until the fab's DFM review (above) | Same rule |
| Fab package | `pcb/fab.py --check` passes its ERC, DRC and flex fab gate (RFC 0023) | The same package; panelisation is the fab's |

## 9. Inputs needed from the mechanics and the case

1. **Tail:** the FH35C's position and orientation on the board (contact 1's side), the face the tail is inserted with, the tail's exit direction, and room to work the back-flip actuator with the tail inserted (interface §8).
2. **Route** from the FH35C to the component area within the 1.3 mm gap (the tail, the neck and the foot enter it, item 3), the folds and the radius each has (≥ 1.7 mm wanted, 1.2 mm absolute). At the anchors the flex's level is set: outside the display footprint, in a channel in the frame's underside just above the seat, passing each threaded steel sleeve 0.2 mm off, bare within 3.0 mm of each anchor ([`anchor-stack.toml`](../../hardware/anchor-stack.toml), faceplate ADR 0003 items 3 and 6; checked by `pcb/tests/test_anchor_stack.py`).
3. **Component area:** where it sits outside the display footprint, and its level. Every part sits on L1. The display module's back rests on the seat and covers the neck and the foot's top edge, so the foot and the neck lie flat in the board-to-seat gap (touch ADR 0005; interface §8, amended 2027-01-01): the foot taped to a frame face 0.11 mm under the seat, L1 at z 5.94 and L2 at 5.772 nominal, a 0.1 mm stainless stiffener under the foot (underside 5.6345 nominal, 5.422 worst case); the neck continues at that level, its L1 at least 0.05 mm under the display's back at the worst case; the arm rises to the seat outside the display, over an S-bend of 1.56 mm (R 1.7, a rise of 0.378) by y −36.0, and the arm and the head stay at the seat in the frame's channel. `pcb/zbudget.py` stacks the tolerances from the board's front face to each region's underside (`flex.toml` `[z]`) and checks every board part under the region, from the main board's export facts, against a height listed by MPN: it fails on an unlisted MPN, on a negative worst case, and, under the foot and the neck, on a part over the board's 0.55 mm cap. At the cap the worst case leaves 0.022 mm; chip resistors (terminations on top) keep 0.172 mm to the steel. The tape, stiffener adhesive, steel and solder tolerances are **UNVERIFIED**, and the board's bow is not budgeted (no figure exists; the prototype measures it). The FH12 (2.0 mm) + flex stay within the front zone outside the display (6.8 mm from the board's front face, PCB-Z-04, **UNVERIFIED**).
4. **Display tails:** whether they reach the FH12 unbent, from the Focus master drawing (tail lengths, TFT tail pitch).
5. **Front parts:** positions of the ambient light sensor and status LED (FPT-023) on the front, and whether they sit on arms of this flex. The microphone port is at (0, −42.4), the lens's port (`case/frame/frame.toml` `[lens.port]`; touch ADR 0004).
6. **Length** of each segment (80 mm assumed as the upper bound for the drops of §5).
7. **Fixing** of the flex in the faceplate, and the ground bond to the frame for ESD (interface §2.4, §8).

Until these arrive the KiCad project (§13) uses a **PROVISIONAL** flat geometry, `hardware/faceplate-flex/flex.toml` `[pcb]`, so the routing, rules and fab package can be built and checked: no fold; the tail on the main board's J5301 as placed there, its tip 1.6 mm past the connector's origin (insertion depth **UNVERIFIED**); a neck from the tail to a component area below the display, with a band of bare flex along the component area's top edge west of the neck (both FH12, the translator, the top-port microphone on L1 under the lens's port (touch ADR 0004), the interlock and the privacy LED beside the microphone); and an arm up the left edge to a head above the display with the ambient light sensor centred and the status LED to its right (FPT-023). The outline stays inside the case's cavity (±30.05 × ±46.3 mm, inner corners R3.8) and clear of the faceplate's anchor standoffs (`interfaces/faceplate/interface.toml`) by 0.2 mm (`envelope_clearance`), the outer corners rounded R3.6 and the arm notched round H1 with a radius concentric with it; `pcb/envelope.py` checks it on every test run, arcs measured on their circle (`test_the_flex_fits_the_envelope`), so DRC and the case clearance gate together. The arm is 1.7 mm wide, the head bus's six lines and their edges (`../../hardware/studies/flex-anchors/` sizes the band and compares the anchor options). Every part sits outside the display footprint (`interfaces.display_rect()`, interface §8), FH12-20S's courtyard included; only bare flex runs under the display's bottom edge. The FH12-20S sits under the tail, its DSI pins 1 mm east of the tail's DSI contacts, so the pairs run almost straight and no line crosses under them (FFX-15, §4.1).

## 10. Open items and changes others need

| # | Owner | Item |
|---|---|---|
| F1 | t1 (faceplate interface), board (pinout §8) | Closed by pinout v2 (product ADR 0009): each DSI pair on one row as the libs footprint numbers the rows. Open only for Hirose's drawing for approval, asked with the board's order: if it numbers the contacts differently, `interfaces.py` stops and the pinout is revised |
| F4 | Board (ADR 0016, PCB-Z-03 connection area) | The 10 × 54 mm connection area holds the FH35C (16.9 × 3.2 mm), its ESD parts and the tail's insertion with actuator access; confirm with the tail position (§9 item 1) |
| F5 | Faceplate mechanics (this repository) | All inputs of §9 |
| F6 | Fab DFM review | Mating-area thickness 0.200 ± 0.03 mm with the PI stiffener; gold thickness on flex; flex assembly; stiffener adhesive |
| F7 | Focus LCDs | Master drawing: tail lengths, TFT tail pitch, contact side |
| F8 | Faceplate-touch | Replace the assumed DK and etch in `stackup.toml` with the fab's answer and rerun `odw stackup check` |
| F9 | Faceplate-touch | Identity controller part (interface BC7) and microphone pins |
| F10 | Faceplate-touch | The KiCad board exists with the PROVISIONAL geometry of §9 (§13), its outline inside the case's cavity and clear of the anchor standoffs at 3.8 mm with H3 and H4 at x ±26.05 (the faceplate interface's anchors, changed with the main board). Open: the folds and the part positions from the mechanics (F5), then a rebuild and the review of FFX-01 and FFX-32 against them |

## 11. Test and coupons

What each prototype flex and its panel are tested with before a faceplate is assembled on it. Compliance tests (the IPC-6013 performance class and acceptance, ESD at the faceplate per interface FI-S02, the emission budget of the DSI flex) are release items, not part of this set: a prototype may run ahead of them, a release may not ([RFC 0023](https://github.com/opendap-project/rfcs/blob/main/text/0023-flex-circuits-in-the-hardware-harness.md) §7).

| ID | Item | Value | Source |
|---|---|---|---|
| FFX-34 [Q1] | Bare-flex electrical test | Opens and shorts on every net of every flex, by flying probe at the fab, 100 % (fab notes Q9); then, at incoming inspection, every flex mated to the K4 fixture boards, formed to its design radius (FFX-30) and checked for continuity and isolation of every net. How the flex is held for the probe and the probe force on unsupported polyimide are the fab's DFM question (**UNVERIFIED**) | Product ADR 0008; board ADR 0027 |
| FFX-35 [Q1] | Test access | Every net reaches a pad the probe can land on: the FH35C tail contacts, the SMT lands and test pads on stiffened areas only; no test pad inside a bend zone or its margin (FFX-32) | FFX-32, FFX-33 |

Coupons, on the production panel or built from it:

| Member | What | Measured | Proposed pass | Level |
|---|---|---|---|---|
| K1 | Fab impedance coupon, `MIPI_100D` (89 / 150 µm on L1 over L2, coverlay on top), on the fab's array (fab notes Q1) | TDR | 100 Ω ± 10 % (FFX-16, interface FI-E11) | Q2 |
| K2 | The tail's mating area of one flex per panel | Thickness with the PI stiffener, at three points along the tail | 0.2 ± 0.03 mm (§2.2; catalog p. 5) | Q0 |
| K3 | One flex folded at the design radius (≥ 1.7 mm, FFX-30) and held as in the faceplate | TDR across the fold on both DSI pairs | Change within the ± 10 % band of K1 | Q1 |
| K4 | One flex mated to an FH35C-51S on a fixture board, through the catalog's 10 mating cycles | Four-wire resistance of every used contact after mating 1 and 10 | ≤ 100 mΩ per contact (catalog p. 2) | Q1 |
| K5 | One flex with an EMI film on the coverlay, only if Q2 pre-compliance asks for one (FFX-17) | TDR | The film variant's own computed target, from its own geometry | Q2 |

## 12. Constraint categories and enforcement

The FFX rows by constraint category (the board's letters plus the flex letters F, K, C and X, [RFC 0023](https://github.com/opendap-project/rfcs/blob/main/text/0023-flex-circuits-in-the-hardware-harness.md)) and by what enforces them. `Footprint` = the tail generated from the FH35C catalogue in the libs `fpc-tail` library (from libs v0.3.9); `DRC` = the composed rule file `hardware/faceplate-flex/faceplate-flex.kicad_dru` (`pcbway-flex` and `opendap-craft` from libs v0.3.13, the release `component.toml` pins; the product rules `hardware/rules/faceplate-flex.kicad_dru`, checked by their test board); `NC` = net class; `CHK` = `odw craft check` with `process = "flex"` (the craft standard's §14 rules); `SIM` = `odw stackup`; `Fab notes` = the notes and flex table of the fab package; `REV` = an item a reviewer checks by hand.

| Category | Rows | Enforced by |
|---|---|---|
| M: where parts sit | FFX-01 | Tests (`pcb/tests/test_layout.py`: parts off `interfaces.display_rect()`); REV (courtyards against the display footprint) |
| X: tail and contact fingers | FFX-03, FFX-04, FFX-05, FFX-10 | Footprint; DRC (in `FFX_TAIL`: copper to outline 0.15 mm, FFX-04; trace to finger 0.1 mm, FFX-05); REV (pad order against Hirose's drawing, FFX-10) |
| X: tail thickness and stiffener | FFX-02, FFX-06 | Footprint (stiffener shape, `Stiffener_t`); CHK (CRAFT-202); Fab notes (CRAFT-212); REV (first article: tail thickness) |
| X: back copper at the tail | FFX-07 | Footprint (`TAIL-NO-BACK-COPPER` keep-out); DRC |
| X: finish and mating | FFX-08, FFX-09 | Fab notes; REV |
| S / I: stack-up and DSI impedance | FFX-11 to FFX-15, FFX-17 | NC; DRC (product rules; DSI on L2 only inside `FFX_DSI_TWIST`, and no other net on L2 there); tests (`pcb/tests/test_layout.py`: length match, the ground vias; `pcb/tests/test_twist.py`: the crossing in every connector orientation, one twist per pair); REV (plane under the pairs) |
| I: impedance check | FFX-16 | SIM |
| P: supply conductors | FFX-18 to FFX-24 | NC; DRC (BL_LEDA 0.1 mm inside `FFX_TAIL`, the connector's pitch; FP_3V3 under 0.5 mm only inside `FFX_CONNECTOR` and `FFX_BRANCH`); tests (the tail's fan-out widths and gaps); REV |
| K: stiffeners and supported areas | FFX-25 to FFX-28, FFX-36 | CHK (CRAFT-201 to CRAFT-203); tests (`pcb/tests/test_stiffeners.py`); Fab notes (stiffener table) |
| F: bend radius and type | FFX-29 to FFX-31 | CHK (CRAFT-204, CRAFT-206) |
| F: bend zones | FFX-32 | DRC (CRAFT-205 inside the zone); CHK (CRAFT-205 margin and width changes, CRAFT-207, CRAFT-211); REV (plane edges) |
| F / K: never bent | FFX-33 | CHK (CRAFT-205: no stiffener edge in a bend zone or its margin) |
| C: coverlay | §8 fab notes | CHK (CRAFT-208: web and the fab's expansion); Fab notes |
| T: test | FFX-34, FFX-35 | REV; Fab notes (flying-probe test) |

## 13. KiCad project

`hardware/faceplate-flex/` holds the KiCad project, all of it generated: the schematic from `schematic.toml` (`odw sch generate`), the board `faceplate-flex.kicad_pcb` from `flex.toml` by `pcb/build.py` (`pcb/layout.py` and `pcb/escape.py` plan it, `pcb/kicad_write.py` writes it with KiCad's Python, `route/route.json` adds the routed lines), the stack-up file (`stackup.toml`), the rule manifest with its composed rules (`faceplate-flex.dru.toml`, `faceplate-flex.kicad_dru`), the craft configuration (`faceplate-flex.craft.toml`, `process = "flex"`) and the fab notes (`fab-notes.toml`, for `pcb/fab.py`, tools' `odw pcb fab`). The product rules, net classes and test board are in `hardware/rules/`. Pre-commit checks that the schematic and the board are current and runs `pcb/tests`. The board's geometry is PROVISIONAL (§9); what remains is item F10 of §10.

## 14. Sources

- Hirose Electric, FH35C Series catalog, edition 2013.11 (Aug. 1, 2019 stamp): pp. 1, 2 (contact resistance, 10 mating cycles), 4, 5, 6; FH12 Series catalog, Jan. 1, 2021: pp. 2–4, 10; files, revisions and sha256 in the libs part record.
- Focus LCDs, E35GH-I-MW800-CB specification Rev 1.0: pp. 3, 5, 6.
- The prototype fab's published 2-layer FPC stack-up, fetched 2026-10-24; [P5] its published flexible-PCB capabilities, [P8] its published assembly capabilities and [P13] its FPC stiffener and copper options, as cited by the libs `kicad/` `pcbway-flex` rule set.
- Board [ADR 0027](../../../../board/docs/adr/0027-flying-probe-test-for-prototypes-and-first-runs.md): flying-probe test for prototypes and first runs.
- Product [ADR 0008](../../../../product/docs/adr/0008-flex-test-for-prototypes-and-first-runs.md): flex test for prototypes and first runs (fab flying probe, then a bend and continuity check).
- IPC-2221B, conductor current-carrying design equation.
- `odw stackup` (tools `7352750`: `check`, `loss`, `coupling`, `conductor`) on `hardware/faceplate-flex/stackup.toml`, run 2026-12-24; the FFX-17 film case with tools `ee555de` (the coverlay under the film modelled as dielectric), run 2026-12-26. The independent finite-difference figures of §3 come from the board's 2D finite-difference study, run 2026-10-24, whose cases are tools' stackup test fixtures.
