# HAT flat cable

- **Status:** Draft. Nothing here is built or measured; every impedance, loss and temperature figure is computed and is confirmed only by the test coupon (§14).
- **Version:** 1
- **Decisions:** [RFC 0014](https://github.com/opendap-project/rfcs/blob/main/text/0014-hat-interface-v2-usb-only.md), [RFC 0015](https://github.com/opendap-project/rfcs/blob/main/text/0015-hat-connector-pogo-field-and-usb-c-port-hat.md): HATs are USB only (hats `standard/` [interface v2](https://github.com/opendap-project/hats/blob/main/standard/docs/specs/interface-v2.md)) and the HAT connector is the pogo field on the device-side piece. The cable carries one USB port, with a DF40C-50 at each end.
- **Requirements:** BRD-013 (this repository owns the flat cable), BRD-042 (nothing in the high-speed paths limits the link), BRD-049 (margin below every rating), BRD-055 (prototype fab processes), BRD-060 (constraints with limits); hats `standard/` HCS-004, HCS-023, HCS-027, HCS-028.
- **Inputs:** hats `standard/` interface v2 §4 and §5.1; the T1 HAT mount ([`interfaces/hat-mount/`](../../../interfaces/hat-mount/): contact map, the T1's power on the port; [RFC 0025](https://github.com/opendap-project/rfcs/blob/main/text/0025-the-t1-hat-mount-as-a-t1-interface.md)); [ADR 0004](https://github.com/opendap-project/hats/blob/main/standard/docs/adr/0004-pogo-part-and-field-geometry.md) (coupon); [ADR 0002](../adr/0002-hat-signals-leave-the-board-over-a-flat-cable.md); [BOM v1](bom.md) lines 65–69, 102; [PCB design constraints](pcb-design-constraints.md) PCB-I-01, PCB-I-02, PCB-I-14, PCB-R-06, PCB-P-20, PCB-P-21; libs `kicad/` [`pcbway-flex`](https://github.com/opendap-project/libs/tree/main/kicad/design-rules/pcbway-flex); libs generator data `kicad/generator/parts/hirose/DF40C-50DS-0.4V(51).toml`; the Hirose DF40 catalog; the fab's *Stack-up for FPC* page (fetched 2026-10-24).
- **Computation:** impedance, loss, coupling, the EMI-film comparison and the power sizing with tools' `odw stackup` (2D finite-element field solver, [method](https://github.com/opendap-project/tools/blob/main/electronics/pcb/stackup/docs/stackup-method.md)) on [`hardware/hat-flat-cable/stackup.toml`](../../hardware/hat-flat-cable/stackup.toml) (`check`, `loss`, `coupling`, `conductor`; 2026-12-22 and 2026-12-24); the film comparison on libs' standard 0.204 mm stack-up (`kicad/stackups/pcbway-flex-4l-0.204.toml`).
- **Conventions:** **UNVERIFIED** = no primary source checked. *Input from the case* = a value the case repository sets; this spec assumes a range and says so. Rule IDs `HFC-nn` carry their RFC 0010 quality level; an untagged item is Q1. Positions are DF40 contact numbers as in the T1 HAT mount's contact map ([`interfaces/hat-mount/`](../../../interfaces/hat-mount/), RFC 0025).

## Summary

The flat cable carries the HAT USB port, signals and power, from the board to the device-side piece that holds the pogo field. It is a fabricated 4-layer polyimide circuit:

- **Stack-up:** the fab's standard 4-layer FPC with a 20 µm adhesive under L1 instead of 13 µm, 0.275 mm, adhesive-based cores, 12 µm inner and 18 µm (24 µm finished) outer copper (§4).
- **Connectors:** one Hirose DF40C-50 at each end. The cable carries two **DF40C-50DP-0.4V(51) headers**; the board and the device-side piece carry the **DF40C-50DS-0.4V(51) receptacles** (Hirose recommends the header on the FPC). 42 of 46 usable positions (§2, §3).
- **Pairs:** `SSTX±`, `SSRX±` and `D±` on L2 as striplines, ground on L1 above (58 µm) and L4 below (114 µm, L3 voided under the pairs): **85 / 140 µm drawn for 90.0 Ω** differential. Pairs ≥ 0.35 mm apart (backward coupling −67 dB, computed). No guard traces; the ground is the two planes and the via fences (§6, §8).
- **Power:** `VBUS` **≥ 18.2 mm** on L3 (18.5 mm used), return on the L1 and L4 planes, sized by IPC-2221B for a 10 °C rise at the 4.5 A fault ceiling and about 4 °C at the 3.0 A continuous rating. Drop for a 100 mm cable with both DF40 pairs at their maximum contact resistance: 102 mV (2.0 %) at 3.0 A (§9).
- **Shielding:** none added (§10). **Stiffeners:** 0.2 mm stainless steel under each DF40 (§11). **Bend:** static only, inside radius ≥ 4.2 mm, never below 2.8 mm (§12).
- **Length and width:** input from the case. This spec assumes 40–100 mm; the cross-section needs **22.7 mm** (§5).
- **Coupon:** seven cable members join the hats `standard/` ADR 0004 coupon (§14).

## 1. Scope and topology

```text
board DF40C-50DS ── FPC DF40C-50DP ══ flat cable (4-layer FPC) ══ FPC DF40C-50DP ── device-side piece DF40C-50DS ── pogo field (2 × 10)
                    └ steel stiffener                               └ steel stiffener
```

This spec covers the cable: conductors, stack-up, geometry, stiffeners, bend, fab notes and its coupon members. It does not cover the board-side routing (PCB design constraints), the device-side piece and its pogo field (hats `standard/`), or the case (case repository); §15 lists what the cable needs from the case. The ESD protection of the port sits on the device-side piece at the field (BOM lines 65, 68, 69); the cable carries none.

## 2. Connectors

| Item | Value | Source |
|---|---|---|
| Part on the cable, both ends | Hirose **DF40C-50DP-0.4V(51)** header, 50 positions, 0.4 mm pitch, 11.52 × 2.97 mm, 1.14 mm high | Catalog Jan. 2025 p. 14; Hirose recommends the header on the FPC: with a receptacle on a less rigid FPC "there is a risk that contact will fall out" (catalog p. 24) |
| Mating part on the board and on the device-side piece | DF40C-50DS-0.4V(51) receptacle, 12.6 × 3.38 mm, 1.45 ± 0.15 mm high | BOM line 66; catalog Jan. 2025 p. 8 |
| Stack height | 1.5 mm (DS + DP) | Catalog Jan. 2025 p. 4 |
| Usable positions | 46: the four corner contacts are metal fittings | Catalog p. 10 note 3 |
| Rating | 0.3 A per contact, 30 V; contact resistance ≤ 90 mΩ; 30 mating cycles | Catalog p. 2 |
| Lock | Yes: the 10- to 50-position parts have the locking feature | Catalog p. 1, p. 10 note 2 |
| Polarization | None; a 180° mating would put `VBUS` on the pair positions | Catalog p. 10 note 5 |
| Header land pattern (on the cable) | 0.23 ± 0.02 mm lands at 0.4 mm; outer edge to edge 3.37 mm, inner 2.05 mm; span 9.6 mm; fitting lands 0.35 mm | Catalog p. 10 |
| Flatness under the connector | ≤ 0.02 mm at the connector's centre against its two ends | Catalog p. 16, item 4 |
| Data rate | Not published by Hirose for the standard type (**UNVERIFIED**) | — |

**Contact numbering.** The numbers are the libs land patterns': contacts 1, 3, 5 … on row A and 2, 4, 6 … on row B, 1 and 2 at the same end, the same corner in both parts' own top views. Hirose's catalog and reference drawings number no contacts (catalog pp. 4, 10; drawing EDC3-311351-00), and the part is not polarized, so the copper follows the lands' geometry, not a printed number. A header and a receptacle meet face to face, each seeing the other mirrored: with that numbering, header contact *n* never meets receptacle contact *n* (only the middle column, 25 and 26, can). Which contact it meets depends on the row of each part the cable leaves over (§3). Whether Hirose's drawing for approval numbers the parts the same way changes labels only, as the board, the cable and the device-side piece all use the libs land patterns (**UNVERIFIED**, §16 item 1).

## 3. Conductor map, end to end

The cable joins land *n* of the board-end header to land *n* of the device-side header, for every *n*: the two headers sit at the same rotation, so every conductor runs straight and none crosses another outside the stiffened areas. A fold changes which face a connector is on, never the map.

Each land carries the line of the receptacle contact it meets (§2, contact numbering), computed from the land geometry (`interfaces/df40.py`) and checked against the main board's PCB and through the fold. The orientation of each end is the T1 HAT mount's data (`interfaces/hat-mount/interface.toml` `[mating]`, rendered here); the body end's exit toward the board's bottom edge is an **ASSUMPTION** (§15), and the device-side end's is required of the device-side piece, so that its contact *n* carries the HAT mount's line *n*:

<!-- generated:hat-mount-mating:start -->

| End | The cable leaves the receptacle over | Header contact *n* meets receptacle contact |
|---|---|---|
| Body (J4701) | Row A | *n* + 1 for odd *n*, *n* − 1 for even *n* (the other row) |
| Device-side piece | Row B | *n* + 1 for odd *n*, *n* − 1 for even *n* (the other row) |

<!-- generated:hat-mount-mating:end -->

So land 4 carries `VBUS`, land 3 `GND` and land 33 `CC` (HAT mount contacts 3, 4 and 34). The other exit from the board's receptacle, toward the board's centre, would have the lands meet contacts mirrored end for end; the generator refuses it until the cable is drawn for it. Placed the other way round, the device-side receptacle would put `VBUS` on the pair contacts (§2, polarization).

Classes: **P** `VBUS` pour, **G** ground (L1 and L4 planes), **D90** 90 Ω pair, **LS** low-speed, **—** spare (pad only, no conductor), **MF** metal fitting.

<!-- generated:hat-mount-contacts:start -->

| Row A | Net | Class, cable layer | Row B | Net | Class, cable layer |
|---|---|---|---|---|---|
| 1 | metal fitting | MF | 2 | metal fitting | MF |
| 3–31 (odd) | VBUS ×15 | P, L3 | 4–32 (even) | GND ×15 | G |
| 33 | GND | G | 34 | CC | LS, L2 |
| 35 | SSTX+ | D90, L2 | 36 | spare | — |
| 37 | SSTX− | D90, L2 | 38 | spare | — |
| 39 | GND | G | 40 | spare | — |
| 41 | SSRX+ | D90, L2 | 42 | GND | G |
| 43 | SSRX− | D90, L2 | 44 | D+ | D90, L2 |
| 45 | GND | G | 46 | D− | D90, L2 |
| 47 | spare | — | 48 | GND | G |
| 49 | metal fitting | MF | 50 | metal fitting | MF |

Count, from the interface data: 42 conductors (`VBUS` 15, `GND` 15 + 5 pair grounds, 3 pairs, `CC`), 4 spare positions, 4 metal fittings.

<!-- generated:hat-mount-contacts:end -->

Spare positions get pads and no conductor; a later interface revision that uses them comes with a new cable revision.

## 4. Stack-up

The fab's standard 4-layer FPC (0.268 mm) with the adhesive between L1 and the first polyimide core 20 µm instead of 13 µm: 0.275 mm (nominal, base copper; 0.287 mm finished, `odw stackup stack`). Every layer thickness is a figure the fab publishes; the 20 µm adhesive is the one of its standard 2-layer 0.156 mm stack, so in this 4-layer build it is a custom request (**UNVERIFIED** with the fab, §16).

| Layer | Material | Thickness | Use |
|---|---|---|---|
| Coverlay | PI 12.5 µm + adhesive 15 µm | 27.5 µm | — |
| **L1** | Copper 18 µm base, 24 µm finished | 18 (24) µm | `GND` plane; DF40 lands at both ends |
| Dielectric | Adhesive 20 / PI 25 / bonding sheet 13 | 58 µm | — |
| **L2** | Copper 12 µm | 12 µm | Pairs, `CC` |
| Dielectric | Adhesive 13 / PI 25 / adhesive 13 | 51 µm | — |
| **L3** | Copper 12 µm | 12 µm | `VBUS` pour; **void under the pair band** |
| Dielectric | Bonding sheet 13 / PI 25 / adhesive 13 | 51 µm | — |
| **L4** | Copper 18 µm base, 24 µm finished | 18 (24) µm | `GND` plane |
| Coverlay | Adhesive 15 µm + PI 12.5 µm | 27.5 µm | — |

- Dielectric constant: PI 3.3 adhesiveless, 3.5 with adhesive (the fab); the adhesive and bonding-sheet DK is not published, so 3.5 is assumed and 3.3–3.6 is the computed sensitivity. Loss tangent not published (**UNVERIFIED**).
- Why the 20 µm adhesive: on the standard 0.268 mm stack, the fab's thickest standard 4-layer dielectrics (51 µm), a 90 Ω pair on L2 is at most about 81 µm wide at any gap, little above the fab rule set's 3 mil (76.2 µm) track minimum. The pairs are drawn wider than that minimum with margin for the etch tolerance, not at the fab's floor, which carries a tighter tolerance and a higher class; the 7 µm of extra adhesive above L2 lets them be 85 µm. The 0.204 mm stack would need pair traces below the fab's 0.06 mm floor.
- Thickness tolerance: ±1.2 mil (±0.03 mm) for a multilayer flex up to 12 mil [P5].

## 5. Layer use and cross-section

Across the cable body, from the edge on the `VBUS` side (the bands of the layout, §19):

| Band | Width | L1 | L2 | L3 | L4 |
|---|---|---|---|---|---|
| Edge, via fence | 0.6 mm | GND | — | — | GND |
| Power | 18.5 mm | GND | `CC` (0.10 mm), ≥ 0.4 mm from the pair band | `VBUS` | GND |
| Pair band | 3.0 mm | GND | `SSTX±`, `SSRX±`, `D±` | **void** | GND |
| Edge, via fence | 0.6 mm | GND | — | — | GND |
| **Total** | **22.7 mm** | | | | |

Pair band detail (L2): 0.65 mm margin to the `VBUS` pour edge (room for the band's via fence), SSTX, SSRX, `D±` (0.31 mm each), 0.35 mm between pairs, 0.65 mm to the band edge. The L3 pour edge stays ≥ 0.65 mm from the nearest pair trace so it does not change their impedance.

As drawn (§19): the edge fences' vias sit 0.5 mm in from each edge (0.30 mm copper to outline plus the via's radius, on the 0.05 mm grid) and the pair band's fence at 19.4 mm; the `VBUS` pour runs from 0.775 mm (the fence via plus 0.1 mm) to the pair band at 19.1 mm, **18.33 mm** wide.

**Fan-out zone.** At the connector the power positions 3–32 sit at one end and the pairs at positions 35–46 at the other, the same order as the body. Inside the stiffened area the `VBUS` pour widens from the connector's ≈ 6 mm to its body width and the pairs move on L2 to the pair band; `CC` (position 34) runs on L2 over the power band. No line crosses a pair outside the stiffened areas. As drawn, each pair land reaches L2 through a via on the header's centre line, between the land rows; the project's README describes the fan-out.

## 6. Impedance geometry

Computed with `odw stackup design` and `check` on `hardware/hat-flat-cable/stackup.toml` (2026-12-22). Pairs are edge-coupled striplines on L2: L1 58 µm above the trace, L4 114 µm below it (L3 voided). Widths are drawn widths with an assumed 4 µm etch reduction on the 12 µm inner copper. Corners move one parameter at a time: dielectric thickness ±10 %, DK ±5 %, width ±10 µm, copper ±15 % (assumed ranges, as the main board's stack-up).

| ID | Class (net classes on the cable) | Signals | Target | Trace / gap, drawn | Computed | Worst case, corners |
|---|---|---|---|---|---|---|
| HFC-02 [Q1] | D90 (`USB3_90D`, `USB2_90D`) | `SSTX±`, `SSRX±`, `D±` | 90 Ω ± 10 % differential (interface v2 §4, PCB-I-01, PCB-I-02) | 85 / 140 µm | 90.0 Ω diff, 24.0 Ω common | 76.9–103.6 Ω (check: pass, warning) |
| HFC-04 [Q1] | LS | `CC` | Not controlled (PCB-I-14 on the board) | ≥ 0.10 mm, ≥ 0.4 mm from the pairs | — | — |

IDs HFC-01 and HFC-03 are retired and not reused.

- The width term dominates; the arithmetic worst case lies outside ±10 %, which `odw stackup` reports as a warning: the fab's width compensation (±7 % above 50 Ω, [P5]) and the coupon (C1) hold it, as the stack-up method sets out. One parameter at a time: DK ±5 % gives 87.9–92.4 Ω, width ±10 µm 84.5–96.2 Ω, dielectric thickness ±10 % 85.5–94.1 Ω. The order names L2 as the signal layer and L1 and L4 as its references, with L3 void under the pair band (a custom impedance request, **UNVERIFIED** as a standard fab case).
- 85 µm drawn, and the product rule's −5 % minimum of 80.8 µm, stay above the `pcbway-flex` 3 mil (76.2 µm) track minimum: the composed rules pass the pairs with no product override of the fab's minimum (§13).
- Propagation: effective DK 3.42, 6.17 ps/mm (`odw stackup check`).
- Matching on the cable: within each pair ≤ 0.1 mm (HFC-05 [Q1]), met by construction (straight, parallel). ID HFC-06 is retired and not reused.
- Both members of a pair take the same number of vias, side by side, at each end (HFC-07 [Q1], as PCB-I-10).

## 7. Loss and length

Estimates for the assumed maximum length, 100 mm; the coupon measures the real channel (§14).

| Item | D90 | Method |
|---|---|---|
| Conductor loss at 2.5 GHz (Nyquist of 5 Gb/s), smooth copper | 1.19 dB | Wheeler incremental inductance, field solver (`odw stackup loss`) |
| Dielectric loss at 2.5 GHz, loss tangent 0.005–0.02 (**UNVERIFIED**, assumed range) | 0.21–0.84 dB | 42.1 × tan δ dB per 100 mm at effective DK 3.42 |
| Cable total at 2.5 GHz | 1.4–2.0 dB | Sum; roughness and the DF40 transitions not included |
| Conductor loss at 1.25 GHz | 0.84 dB | Same |

- Loss scales with length: a 40 mm cable has 0.6–0.8 dB at 2.5 GHz.
- The USB 3 Gen 1 channel budget through the whole path (board traces, two DF40 pairs, cable, pogo field, HAT pads) is not set here: neither the DF40 nor the pogo field has a published loss figure. The measured channel decides (§14). Until then the cable is held at ≤ 100 mm (HFC-08 [Q1]); a longer route from the case needs this section redone.

## 8. Grounds around the pairs

- **No guard traces between pairs** on L2 (HFC-09 [Q1]): an unstitched guard across a bend would be a resonant stub (the board allows a guard only when stitched along its length, PCB-I-09). Isolation comes from spacing between two planes: two 85 µm lines 0.30 / 0.35 / 0.40 mm apart couple at about −60 / −67 / −74 dB backward (`odw stackup coupling`). Pairs keep ≥ 0.35 mm from each other and `CC` ≥ 0.4 mm from any pair.
- **Planes:** L1 and L4 are solid ground over the whole body (HFC-10 [Q1]); PCB-R-06's "ground on both sides of the flex" is met by them.
- **Via fences:** through vias tie L1 to L4 along both cable edges and along the pair band's edge on the power side, at ≤ 2.0 mm pitch (about λ/10 at 7.5 GHz in effective DK 3.42), everywhere except in bend zones (HFC-11 [Q1]).
- **At each connector:** every `GND` position (the 15 power returns and the 5 pair grounds) has its own via to L1 and L4 inside the stiffened area (HFC-12 [Q1]).

## 9. Power conductors

Sizing rule (BRD-049, as the interface's contacts): each conductor is rated at a 10 °C rise, the rating is at least the fault ceiling (100 %), and the continuous current is at most 70 % of it. Method: IPC-2221B design equation, I = k · ΔT^0.44 · A^0.725 (A in mil², k = 0.024 for an inner layer, 0.048 for an outer one), conservative for a thin polyimide circuit; the coupon measures the real rise. Computed with `odw stackup conductor` on the stack-up file's `[[conductor]]` cases: `VBUS` needs 18.14 mm at 4.5 A (9.7 °C at 18.5 mm, 3.9 °C at 3.0 A, 7.8 mΩ over 100 mm); one outer plane alone would need 4.65 mm for the return.

| ID | Rail | Continuous (interface v2) | Fault ceiling | Conductor | Minimum width | Rise at continuous |
|---|---|---|---|---|---|---|
| HFC-13 [Q0] | `VBUS`, both directions | 3.0 A (67 % of the ceiling) | 4.5 A | L3 pour, 12 µm | **18.15 mm** (18.33 mm drawn, §5) | ≈ 4 °C |
| HFC-15 [Q0] | `GND` return | 3.0 A | 4.5 A | L1 + L4 planes, 18 µm base | 4.65 mm on one outer layer; the planes give about 42 mm | < 1 °C |

ID HFC-14 is retired and not reused.

- **At the connectors:** each power pad carries ≤ 0.3 A at the fault ceiling (the DF40 rating; 0.20 A, 67 %, at 3.0 A) and has at least one via to its pour, two where they fit (HFC-16 [Q0]). A 0.15 mm via with 15 µm plating (plating **UNVERIFIED** for the fab flex) rates about 0.75 A at 10 °C by the same equation.
- **The T1's own limits** stay inside the ceiling: eFuse #A 1.981 A maximum out (44 %), TPS2121 IN2 2.95 A maximum in (66 %) (§9.1).
- **Neck-downs:** none along the body; a narrower route from the case changes the width (the fab's 18 µm inner-copper option [P13] would take `VBUS` to about 12 mm, at a new impedance computation).

**Voltage drop** (round trip, `VBUS` and `GND` conductors plus both DF40 pairs at the catalog's 90 mΩ maximum per contact, 15 contacts per rail; copper at 20 °C):

| Length | Case | `VBUS` loop | Of which DF40 contacts |
|---|---|---|---|
| 40 mm | Continuous, 3.0 A | 84 mV (1.7 %) | 72 mV |
| 40 mm | Fault ceiling, 4.5 A | 126 mV (2.5 %) | 108 mV |
| 100 mm | Continuous, 3.0 A | 102 mV (2.0 %) | 72 mV |
| 100 mm | Fault ceiling, 4.5 A | 153 mV (3.1 %) | 108 mV |

At the T1's 1.5 A offer the drop is half the continuous figure: 51 mV at 100 mm, so a sink HAT sees about 4.97 V from the T1's nominal 5.02 V at the board (5.1 V less the drops of eFuses #D and #A, [power tree](power-tree.md)), inside vSafe5V.

### 9.1 The T1's power on the port

The T1's capabilities on the HAT port and the parts that set them, from the HAT mount's [`power.toml`](../../../interfaces/hat-mount/power.toml) (RFC 0025).

<!-- generated:hat-mount-power:start -->

- **Source:** 5 V at Default and 1.5 A. 1.5 A while its main USB-C is not sourcing power: the two share one 5 V budget (board power tree §4.6). It does not source 3.0 A or voltages above 5 V.
- **Sink:** vSafe5V only, up to 3.0 A. Its sink capabilities on the HAT port list vSafe5V alone. A source HAT offering higher PD voltages still charges the T1 at 5 V, up to 3.0 A within the T1's input limit.

Why 5 V only: the HAT `VBUS` input path is rated for 5 V.

| Part of the input path | Part | Limit | Datasheet |
|---|---|---|---|
| `VBUS` TVS, on the device-side piece | `texas-instruments/TVS0500DRVR` | 5 V stand-off, 7.5 V minimum breakdown | `texas-instruments/tvs0500drvr/datasheet` |
| HAT port controller, `CC` pins | `onsemi/FUSB302B01MPX` | 6.0 V absolute maximum | `onsemi/fusb302bmpx/datasheet` |
| Input mux, HAT input | `texas-instruments/TPS2121RUXR` | turns the HAT input off above 5.60–6.31 V | `texas-instruments/tps2121ruxr/datasheet` |

Contact margin (BRD-049): DF40 0.3 A per contact (Hirose DF40 catalog Jan. 2025, p. 5, `hirose/df40c-50ds-dp-0-4v/datasheet`), 15 contacts per power rail.

| Case | Current | Per contact | Of the rating | Limit |
|---|---|---|---|---|
| Interface rating, continuous | 3.0 A | 0.200 A | 67 % | ≤ 70 % |
| Interface fault ceiling | 4.5 A | 0.300 A | 100 % | ≤ 100 % |
| eFuse #A, `VBUS` out | 1.981 A | 0.132 A | 44 % | ≤ 70 % |
| Input mux IN2, `VBUS` in | 2.95 A | 0.197 A | 66 % | ≤ 70 % |

<!-- generated:hat-mount-power:end -->

## 10. Shielding

- **No EMI shielding film in the baseline** (HFC-17 [Q2]). The pairs are striplines between the L1 and L4 planes: a film on either coverlay sits outside a solid plane and does not change their impedance.
- **Why not microstrip with a film:** on the 0.204 mm stack a 70 / 150 µm microstrip pair on L1 under its pressed coverlay is 90.5 Ω bare and 57.9 Ω with an 18 µm film on the coverlay (−36 %, computed; an independent finite-difference solver gives 90.0 and 58.4 Ω on the same cross-section).
- **If pre-compliance (Q2) asks for more:** the fab offers HCF-6000G or PC800 film [P13]; over the L1 and L4 planes it adds thickness (recheck the bend radius) and nothing else. Coupon member C6.

## 11. Stiffeners

| ID | Item | Value | Source or reason |
|---|---|---|---|
| HFC-18 [Q0] | Material and thickness | Stainless steel 0.2 mm, under each DF40 header, on the opposite face | The fab offers 0.1–0.5 mm steel [P13]; FR-4 0.4 mm is the alternative where the case gives more height |
| HFC-19 [Q0] | Extent | The header's land pattern and the fan-out zone (§5), plus ≥ 1.0 mm on every side (the layout sets it); where the outline is nearer, the stiffener stops 0.2 mm inside it (edge distance **UNVERIFIED**, fab DFM) | Hirose: flatness ≤ 0.02 mm under the connector (p. 16) and enough FPC rigidity (p. 19) |
| HFC-20 [Q0] | Bond | Heat-cured adhesive rated for the DF40 reflow (peak 250 °C, two cycles, catalog p. 21); not the tapes the fab marks "not for reflow" | The fab [P13]; which adhesive the fab uses is **UNVERIFIED** (DFM) |
| HFC-21 [Q1] | Edges | Stiffener edges ≥ 1.0 mm from any bend zone; coverlay overlaps the stiffener edge | Strain relief |
| HFC-22 [Q1] | Mating surface | The stiffener is the surface the case presses to keep the DF40 mated, on top of its lock (§15) | Catalog p. 16: hold the connector with the case if impact or the FPC's counterforce can unmate it |

## 12. Bend, length and routing

| ID | Item | Value | Source |
|---|---|---|---|
| HFC-23 [Q0] | Bend type | Static: folded once at assembly, held in place; never flexed in use | A 4-layer circuit with solid planes is not a dynamic flex |
| HFC-24 [Q0] | Minimum inside bend radius | **2.8 mm absolute** (10 × 0.275 mm, rounded up) | The fab: multilayer 10–15 × thickness [P5] |
| HFC-25 [Q1] | Design inside bend radius | **≥ 4.2 mm** (15 ×, rounded up) | Same, upper end |
| HFC-26 [Q1] | Bend zones | No vias, pads, stiffener edges, plane or pour edges, or changes of trace width within a bend zone and 1.0 mm either side; traces cross the bend axis at right angles; both members of a pair bend together | libs `kicad/` `pcbway-flex` README (bend keep-outs) |
| HFC-27 [Q1] | Length | Assumed 40–100 mm (input from the case); ≤ 100 mm unless §7 is redone | §7 |
| HFC-28 [Q1] | Width | ≥ 22.7 mm body (input from the case) | §5 |
| HFC-29 [Q2] | Placement in the case | Away from the antennas and their feeds; distance **UNVERIFIED** (PCB-R-06) | PCB-R-06 |

The board sits behind the display and the device-side piece on the back of the body, with the battery layer between them (board ADR 0016); the cable rises past the battery's edge plus the lateral run to the pogo field, which gives the assumed 40–100 mm. The real route is the case's.

## 13. Fab notes

- **Rules:** libs `kicad/` `pcbway-flex` v2 (libs v0.3.21: 3 mil track and gap, 0.15 / 0.35 mm vias; 0.30 mm copper to outline and the other values the fab does not publish, provisional until its DFM review), with the cable's product rules on top: the D90 pairs 85 µm ± 5 % (above the set's 3 mil minimum); `VBUS` ≥ 18.15 mm; HFC-26 keep-outs as rule areas.
- **Coverlay at the DF40:** the header lands are 0.23 mm at 0.4 mm pitch, a 0.17 mm gap, below the coverlay bridge (8 mil [P5]; 0.5 mm provisional in `pcbway-flex` v2): one coverlay opening per land row, or LPI solder mask in that area.
- **Finish:** ENIG (soldered lands only). **Outline:** laser routed, ±2 mil [P5]; keying features (§15) in the outline if the case uses them.
- **Assembly:** DF40 headers placed on the steel-stiffened areas; flex assembly is "contact us" at the fab [P8] (**UNVERIFIED**, DFM). No other part on the cable.
- **Impedance coupon** on the production panel (§14 member C1).

## 14. Test coupon

Hat-standard ADR 0004 requires a coupon (pogo field, DF40 flat cable, HAT pads: TDR, S-parameters to 10 GHz, crosstalk, a real USB 3 link, mating cycles and contact resistance) before the pad map freezes. The cable contributes these members:

| Member | What | Measured | Proposed pass | Level |
|---|---|---|---|---|
| C1 | Fab impedance coupon on the cable panel, D90 | TDR | Within HFC-02 (± 10 %) | Q1 |
| C2 | The production cable at 100 mm with both DF40 headers, mated to fixture boards carrying DF40C-50DS receptacles and coaxial launches, plus a 2×-thru fixture for de-embedding (IEEE P370 style) | TDR mated; SDD21, SDD11, NEXT and FEXT to 10 GHz between the three pairs | TDR within ± 15 % across the connector region and ± 10 % on the cable; SDD21 against §7; crosstalk recorded against the USB 3 Gen 1 budget (**UNVERIFIED** until derived) | Q1 |
| C3 | The same at 40 mm | As C2 | As C2 | Q1 |
| C4 | C2 folded at the 4.2 mm and 2.8 mm radii, held as in the case, on the mandrel jig below | TDR across the fold; SDD21 | Change within the ± 10 % band | Q1 |
| C5 | C2 under current: `VBUS` and `GND` at 4.5 A, then 3.0 A, in still air at 25 °C | Temperature rise of the body and at each DF40 (thermocouple or IR), four-wire drop | ≤ 10 °C at 4.5 A on the body; drop ≤ §9 figures | Q0 |
| C6 | C2 with EMI film on both coverlays (only if Q2 pre-compliance asks for it) | As C2 | Impedance unchanged within ± 3 % | Q2 |
| C7 | DF40 mating cycles on C2: 30 cycles (the catalog rating), contact resistance every 5 cycles | Four-wire per power position | ≤ 90 mΩ per contact (catalog p. 5) | Q1 |

C4's jig is dimensioned data, [`board/verification/hat-flat-cable/c4-jig.toml`](../../verification/hat-flat-cable/c4-jig.toml), checked against the cable's plan by its tests. There is one setup per radius. Each setup is a block as thick as the mandrel's diameter, with a full-radius end. The cable wraps that end with L4 against it, so each leg lies flat on one face, and both headers face outward to mate with the C2 fixture boards.

| Radius | Inside arc | Block (thickness × length × width) | Clamps, from the J201 end | Stiffener relief |
|---|---|---|---|---|
| 4.2 mm (HFC-25) | 13.19 mm | 8.4 × 53.0 × 30.0 mm | 31.4–41.4 mm and 58.6–68.6 mm | 0.3 mm deep, 12.0 mm from each end |
| 2.8 mm (HFC-24) | 8.80 mm | 5.6 × 54.0 × 30.0 mm | 33.6–43.6 mm and 56.4–66.4 mm | 0.3 mm deep, 12.0 mm from each end |

The arc is centred on the bend line at 50 mm and lies inside the bend zone. The clamps press only the plain body, at least 1.0 mm clear of the bend zone, the stiffeners and the header areas (HFC-26). The headers facing outward follow the §15 assumption.

The C2 and C3 fixture board, [`hardware/hat-flat-cable-fixture/`](../../hardware/hat-flat-cable-fixture/README.md), is a rigid 4-layer board, 60 × 72 mm, on the fab's 4-layers Regular 1.6 mm stack-up (`stackup.toml`). It carries one DF40C-50DS-0.4V(51) receptacle, J201, wired with the HAT mount's contact map, so the cable mates it as it mates the T1 (§3), and six Samtec SMA-J-P-H-ST-EM1 edge-mount jacks, one per pair conductor (`SSTX±`, `SSRX±`, `D±`). The differential figures of C2 come from the single-ended ports by mixed-mode conversion.

- **Legs.** Each leg is a 50 Ω microstrip on L1 over the L2 ground, 293 µm wide (`odw stackup`: 50.0 Ω nominal, 44.4 to 55.6 Ω worst case). All six are 56.90 mm long, equal within 0.01 mm (meanders), and leave the receptacle's lands through a 0.15 mm neck 1.1 to 5.6 mm long.
- **Power.** `VBUS` and `GND` are fed on force pads on the pours. Sense pads tap the receptacle's end lands (contacts 3 and 4) on their own tracks, clear of every pour: the four-wire points of C5 and C7. `CC` goes to its own pad.
- **2×-thru.** [`hardware/hat-flat-cable-2xthru/`](../../hardware/hat-flat-cable-2xthru/README.md), 120.8 × 20 mm on the same stack-up and built on the same panel, joins two of the fixture's SMA transitions by one line as long as two legs. The line is 113.79 mm drawn, 0.014 mm short of two legs because the board's width is on the placement grid. Its centre neck is 5.96 mm, twice the legs' mean, so de-embedding leaves each leg's neck minus the mean (−1.85 to +2.60 mm of 0.15 mm track) in the C2 result.
- **Jack rating.** Samtec's product page gives SMA operating frequencies to 18 GHz; the print and the product specification give no figure for this edge-mount part. That C2's 10 GHz range is within the part's rating is **UNVERIFIED** until Samtec's test report for the part is read.

Every cable is also tested as [product ADR 0008](../../../product/docs/adr/0008-flex-test-for-prototypes-and-first-runs.md) decides: the fab's flying-probe net test of every net, then at incoming inspection a continuity and isolation check of every net, mated to the C2 fixture boards and folded at the design radius.

C2 and C3 also go into the end-to-end channel of hats `standard/` ADR 0004 (pogo field and HAT pads), where a real USB 3 Gen 1 and USB 2.0 link runs.

## 15. Inputs needed from the case

1. **Route:** the path from the board DF40 to the device-side piece's DF40, the folds (count, position, axis) and the inside radius each fold has room for (≥ 4.2 mm wanted, 2.8 mm absolute).
2. **Length** of that route (assumed 40–100 mm).
3. **Width** available along the route (≥ 22.7 mm needed).
4. **Position and orientation** of the device-side piece's DF40 relative to the board's, which sets the face each cable end mates on. The cable as drawn leaves the board's DF40 toward the board's bottom edge, and needs the device-side DF40 turned so the cable leaves it over row B (§3).
5. **Height above each mated DF40:** stack 1.5 mm + cable 0.28 mm + steel 0.2 mm + adhesive, about 2.0 mm, plus the retention part.
6. **Retention:** a pad or bracket pressing each stiffener so the DF40 stays mated under drop and the cable's counterforce (catalog p. 21), on top of its lock; force from Hirose's data (**UNVERIFIED**).
7. **Keying** at both ends against a 180° mating.
8. **Fixing** of the cable body so the folds stay static, clear of sharp edges, the battery and its contacts.
9. **Keep-out** from the antennas and their feeds (PCB-R-06).
10. **Assembly and service sequence:** when the cable is mated and how it is reached (the device-side piece is a user-fitted accessory, HCS-023).
11. **Grounding** of the stiffeners or the cable's planes to the frame, if the case wants that path for ESD or EMC.

## 16. Open items

1. DF40 contact numbering: whether Hirose's drawing for approval numbers the contacts as the libs land patterns do (labels only, §2; the HAT mount's `numbering`, RFC 0025).
2. Hirose's FPC-rigidity data for the header on an FPC (catalog p. 24); stiffener thickness and the retention force follow it.
3. Fab DFM review: the L2 impedance with L3 voided as a custom request; the 20 µm adhesive under L1 in the 4-layer build (§4); DK and post-lamination thickness of the bonding sheet; loss tangent; reflow-capable stiffener adhesive; flex assembly of a 0.4 mm DF40 on a steel stiffener; coverlay openings; plating thickness in flex vias.
4. The USB 3 Gen 1 channel budget through the full path, with the DF40 and the pogo field measured (C2, C3).
5. Route, length and width from the case (§15).
6. Replace the assumed DK, etch and corner ranges in `stackup.toml` with the fab's answer and rerun `odw stackup check` before the net classes freeze.

## 17. Board side

[BOM v1](bom.md) (RFC 0015): line 66 DF40C-50DS receptacles on the board and the device-side piece; line 102 this cable with DF40C-50DP headers; lines 65, 68, 69 ESD on the device-side piece. PCB-Z-05 takes the DF40C-50DS height (1.45 ± 0.15 mm). The cable adds no net class to the board: it is its own KiCad project with `pcbway-flex` and the D90 product rule of §13.

## 18. Constraint categories and enforcement

The HFC rows by constraint category (the board's letters plus the flex letters F, K, C and X, [RFC 0023](https://github.com/opendap-project/rfcs/blob/main/text/0023-flex-circuits-in-the-hardware-harness.md)) and by what enforces them. `DRC` = the composed rule file (`pcbway-flex`, `opendap-craft` from libs v0.3.11, product rules); `NC` = net class; `CHK` = `odw craft check` with `process = "flex"` (the craft standard's §14 rules); `SIM` = `odw stackup`; `Fab notes` = the notes and flex table of the fab package; `REV` = an item a reviewer checks by hand. The DF40 headers are libs parts; the cable has no FPC tail.

| Category | Rows | Enforced by |
|---|---|---|
| I: pair impedance and geometry | HFC-02, HFC-04, HFC-05, HFC-07 | NC; DRC (product rules); SIM (HFC-02); REV (via count per pair) |
| S: planes, guards and ground stitching | HFC-09 to HFC-12 | REV |
| I: loss and length | HFC-08, HFC-27 | SIM; REV (length from the case) |
| P: power conductors | HFC-13, HFC-15, HFC-16 | NC; DRC; REV |
| EMC: shielding film | HFC-17 | REV |
| K: stiffeners | HFC-18, HFC-19 | CHK (CRAFT-201 to CRAFT-203); Fab notes (stiffener table) |
| K: bond and mating surface | HFC-20, HFC-22 | Fab notes (CRAFT-212); REV |
| K / F: stiffener edges clear of bends | HFC-21 | CHK (CRAFT-205) |
| F: bend type and radius | HFC-23 to HFC-25 | CHK (CRAFT-204, CRAFT-206) |
| F: bend zones | HFC-26 | DRC (CRAFT-205 inside the zone); CHK (CRAFT-205 margin and width changes, CRAFT-207, CRAFT-211); REV (plane and pour edges) |
| C: coverlay | §13 fab notes | CHK (CRAFT-208: web and the fab's expansion); Fab notes |
| M: width and placement in the case | HFC-28, HFC-29 | REV |
| T: test coupon | §14 | REV; Fab notes |

## 19. KiCad project

`hardware/hat-flat-cable/` holds the KiCad project, generated from data ([its README](../../hardware/hat-flat-cable/README.md)): the stack-up of §4 (`stackup.toml`), the D90, `LS` and `VBUS` classes, the DF40C-50DP footprint at both ends on the L1 face, the conductor map of §3 as the netlist (from the HAT mount's contact map), the routed fan-outs and body of §5, the planes, pour and via fences of §8 and §9, the stiffeners and the bend zone on the flex role layers, the coverlay figures of §13 and the fab notes, with the test method of product ADR 0008.

It is drawn on the §15 assumptions until the case gives them: 100 mm long (the HFC-27 maximum, the worst case for §7), one static 180° fold at its middle at the 4.2 mm design radius, and both headers mating on the same face. A different length, fold or face is a change of `cable.toml`.

The coupon members, as drawn:

| Member | Project | State |
|---|---|---|
| C1 | The fab's coupon on the panel (fab notes Q2) | Requested |
| C2 cable | `hardware/hat-flat-cable/`, the production cable | Drawn |
| C3 | `hardware/hat-flat-cable-c3/`: the cable's generator on a `cable.toml` that extends the cable's, 40 mm, no fold (measured flat) | Drawn |
| C2, C3 fixture board | `hardware/hat-flat-cable-fixture/`: one DF40C-50DS and six SMA jacks (§14) | Drawn |
| 2×-thru | `hardware/hat-flat-cable-2xthru/`: two fixture SMA transitions joined by two legs' length (§14) | Drawn |
| C4 | C2 held on mandrels of 4.2 mm and 2.8 mm radius: a jig, not a board (§14) | Dimensioned: `board/verification/hat-flat-cable/c4-jig.toml`; no 3D model yet |

## 20. Sources

- Hirose Electric, DF40 Series catalog, edition of Jan. 2025 (libs parts manifest, `hirose/df40c-50ds-dp-0-4v/datasheet`): pp. 2, 3, 5, 8, 14, 21, 24. Earlier revisions of this spec cited the 2019 and 2020 editions; the values cited here are unchanged in the 2025 edition.
- The fab, *Stack-up for FPC*, <https://www.pcbway.com/pcb_prototype/Stack_up_for_FPC.html>, fetched 2026-10-24; [P5], [P8], [P13] as cited in libs' `kicad/` `pcbway-*` rule sets (fetched 2026-10-22).
- IPC-2221B, *Generic Standard on Printed Board Design*, conductor current-carrying design equation.
- Samtec, SMA-J-P-X-ST-EM1-MKT print, Rev G, with its recommended layout for a 1.57 mm board (libs parts manifest, `samtec/sma-j-p-h-st-em1/datasheet`); Samtec's SMA product page, read 2026-12-31 (operating frequency).
- The fab, *Multi-layer laminated structure*, <https://www.pcbway.com/multi-layer-laminated-structure.html>, read 2026-12-31: the 4-layers Regular 1.6 mm stack-up of the fixture board; `odw stackup check` on `hardware/hat-flat-cable-fixture/stackup.toml`, run 2026-12-31.
- Hat-standard interface v2, ADR 0004 and its amendment; RFC 0014, RFC 0015.
- `odw stackup` (tools `electronics/pcb/stackup`) on `hardware/hat-flat-cable/stackup.toml`, run 2026-12-22 (impedance, loss, coupling) and 2026-12-24 (tools `7352750`: the power conductors, `[[conductor]]`); the film comparison run on 2026-12-26 with tools `ee555de`, which models the coverlay under the film as dielectric. The independent finite-difference figures of §10 come from a 2D finite-difference study run 2026-10-25, whose two cases are tools' stackup test fixtures `flex-4l` and `flex-2l` (stripline 89.96 against 89.9 Ω, pressed-coverlay microstrip 100.2 against 99.9 Ω).
