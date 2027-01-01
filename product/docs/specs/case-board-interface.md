# Case and main board interface

- **Status:** Draft v0.2 (2026-12-31). What the case must provide for the main board in the body of [ADR 0006](../adr/0006-body-at-the-maximum-width.md). The values come from the board's placement ([board placement v1](../../../board/docs/specs/placement.md), its tool's report `pcb/placement-result.json`) and the [PCB design constraints](../../../board/docs/specs/pcb-design-constraints.md) (rows PCB-M and PCB-Z); the board side is mirrored there. Nothing here is built or measured yet.
- **Version:** 0.2
- **Requirements:** T1-014 to T1-016, T1-021, T1-031, T1-040; BRD-038, BRD-049.
- **Decisions:** [ADR 0006](../adr/0006-body-at-the-maximum-width.md) (body), [board ADR 0025](../../../board/docs/adr/0025-height-zones-in-the-wider-body.md) (height zones, walls, speaker shelf, reliefs), [board ADR 0016](../../../board/docs/adr/0016-front-side-height-under-the-display.md) (thickness stack, superseded by 0025 for the outline only), [board ADR 0020](../../../board/docs/adr/0020-battery-connected-through-contacts.md) (battery contacts).

Coordinates are in the T1 system (T1-021: origin at the device centre, x across the width, y along the length towards the top wall, +z towards the faceplate), in millimetres; general tolerances ISO 2768-m. The case's own design (shapes, materials, fixing) is case scope; this spec lists only what the board needs from it.

## 1. What the case must do

| ID | The case must | Value | Status | Board row |
|---|---|---|---|---|
| CB-01 | Enclose the body at the T1-031 maximum | 62.5 × 95.0 × 25.0 mm | Defined | PCB-M-01 |
| CB-02 | Keep its walls at 1.2 mm on all four sides | Cavity 60.1 × 92.6 mm | Defined (stiffness, drop and the antenna windows of board ADR 0018 are checked on the case) | PCB-M-02 |
| CB-03 | Hold the board with 0.5 mm clearance per side | Board outline 59.1 × 91.6 mm, centred, corners R3.3 concentric with the cavity's R3.8 (case corner radius 5.0, provisional); ISO 2768-m ±0.3 mm on the case plus ±0.1 mm on the outline; in plane the board is located by two 1.0 mm dowel pins in the case near the bottom bosses, into a round hole and a slot on the board (CB-09) | Clearance **UNVERIFIED** | PCB-M-02, M-03 |
| CB-04 | Keep the battery pocket where it is | Pocket footprint on the board x −25.65 to 25.65, y −28.55 to 38.55; back bands 17.75 mm (bottom) and 7.75 mm (top) from the inner wall | Defined | PCB-Z-01, Z-02 |
| CB-05 | Carry the speaker box (board ADR 0035, case ADR 0004) under the 3.5 mm and 4.4 mm jacks, ported through the bottom wall, and leave its contacts their two board pads | Box main body x −27.55 to 1.25, y −46.0 to −28.75, z −10.55 to −3.7 with the module board as its lid; its back chamber along the bottom wall, x 1.25 to 15.80, y −46.0 to −39.42, z to −3.0 (board height zone PCB-Z-10); its ear to x 19.60 (CASE-012 frame). One M1.6 screw from the back and two 1.0 mm dowels into the core's lugs; port slit x −24.15 to −8.15, z −9.55 to −9.0 through the bottom wall, with a membrane land of 1 mm or more; the module board's two spring pins over pads TP5501 (−4.30, −35.60) and TP5502 (−1.80, −35.60), 1.2 × 1.2 mm, its top at z −3.7 | Adhesives, stake heads, gasket compression and the critical tolerances **UNVERIFIED** until the prototype (case speaker-box checks.md) | PCB-M-05 |
| CB-06 | Relieve the pocket floor and the pack at the 4.4 mm jack J4001 | Volume x −16.64 to −6.45, y −28.55 to −23.75 (4.79 mm into the pocket footprint), 6.5 mm above the board's back; the jack's mouth at the bottom wall | Defined (no catalog 4.4 mm jack fits 1.5 mm) | PCB-Z-06 |
| CB-07 | Relieve the pocket floor at the microSD socket J6201 (DM3AT push-push) | Volume x 5.62 to 21.38, y 27.53 to 38.55 (11.02 mm into the pocket footprint), 1.68 mm above the board's back (0.18 mm over PCB-Z-01); the card enters along +y through the top wall and travels with the push-push mechanism | Defined | PCB-Z-07 |
| CB-08 | Keep a side strip along the pocket's long edges at the side buttons | Left x −29.59 to −25.70 over y 21.50 to 39.72 (Action, Vol+, Vol−; board placement v1.9, all four on the PTS815 land), right x 25.70 to 29.59 over y 26.50 to 32.50 (Main); 2.7 mm (PTS815, 2.5 ± 0.2 mm) high; the courtyards end 0.15 mm outside the pocket footprint; the Action button's deeper travel (T1-022) is the cap's free travel before the switch, so the strip carries the case tolerance; actuators face the side walls | Positions **UNVERIFIED** (controls spec §1.4) | PCB-Z-08 |
| CB-09 | Provide four mounting bosses at the board's holes | 2.2 mm holes at H1 (−26.05, 41.57), H2 (26.05, 41.3), H3 (−26.05, −27.0) and H4 (26.8, −27.0); M2 × 3 pan-head screws from the back, through the bosses and the board into the faceplate's threaded standoffs; bosses Ø5.0 (provisional), bores 2.2 mm (ISO 273 fine), the screw head's seat sunk 1.06 mm in a 4.2 mm counterbore (touch faceplate ADR 0003), the board's back face on the boss tops (z 3.754). In-plane datum: two ISO 2338 1.0 mm h6 dowels in pillars of the case at (−25.80, −24.55) and (27.60, −24.55), the board's DH1 and DH2, into a 1.1 mm round NPTH and a 1.1 × 1.8 mm slot along the line between them; worst case 0.29 mm at the speaker pads (case checks.md) | Boss diameter, dowel sites and the board's holes provisional; fab hole tolerances **UNVERIFIED** | PCB-M-08, PCB-H |
| CB-10 | Respect the board's height zones | Back under the pocket 1.5 mm (PCB-Z-01); back bands 14.2 mm (Z-02); front under the display 1.0 mm with a 1.3 mm gap (Z-03); front outside the display 6.8 mm where the faceplate frame leaves room (Z-04, **UNVERIFIED**) | Defined (Z-04 open) | PCB-Z-01 to Z-04 |

### 1.1 Body and thickness stack

The body's envelope, walls and thickness stack are the record [`product/records/envelope.toml`](../../records/envelope.toml) (`opendap.envelope/v1`), which the case, the board and the tools that fit parts into the body read; the table below is rendered from it. The layers add up to the body's 25.0 mm.

<!-- BEGIN GENERATED product/records/records.py product/records/envelope.toml:stack -->

| Layer, front to back | Thickness (mm) | Source |
|---|---|---|
| Lens and OCA | 0.9 | board ADR 0025 item 2 |
| Display module | 5.5 | board ADR 0025 item 2 |
| Display-to-board gap | 1.3 | board ADR 0025 item 2 (PCB-Z-03: parts up to 1.0 mm) |
| Main board | 1.2 | board ADR 0025 item 2 (PCB-S-01: at most 1.2 mm) |
| Back components under the pocket | 1.5 | board ADR 0025 item 2 (PCB-Z-01) |
| Pocket floor | 0.4 | board ADR 0025 item 2 |
| Battery layer | 12.3 | board ADR 0025 item 2; board ADR 0014 pack |
| Back cover | 1.5 | board ADR 0025 item 2 |
| HAT case features | 0.4 | board ADR 0025 item 2 |
| **Body** | **25** | T1-031; ADR 0006 item 1 |

<!-- END GENERATED -->

## 2. Checks

- **CHK (3D):** the case STEP against the board's STEP export: every board part inside its height zone or inside a relief of §1. The case publishes no export yet (`case/export/` is empty).
- **REV:** the speaker box's contacts and port (CB-05), the side strips' tolerance (CB-08), the boss positions (CB-09).

## 3. Open items

1. The speaker box's port membrane and the acoustic effect of its 1.2 cm³ back volume against the speaker's 1 cm³ rating box (CB-05, case ADR 0004).
2. Corner radii of the board outline (CRAFT-35) and the boss positions (CB-09).
3. The antenna windows on a 1.2 mm wall (board ADR 0018, PCB-R-07).
