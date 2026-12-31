# ADR 0035: The speaker in its own box under the jacks, sprung to the board

- **Status:** Accepted (2026-12-31).
- **Amends:** [ADR 0025](0025-height-zones-in-the-wider-body.md) item 3 (the speaker on a case shelf, PCB-Z-09).
- **Date:** 2026-12-31
- **Basis:** T1-016 as amended on 2026-12-31 (the speaker audible and unobstructed, ported through the bottom, top or left wall); T1-040 (the audiophile experience first); the [HAT flat cable spec](../specs/hat-flat-cable.md) §15 and HFC-24, HFC-25, HFC-28; the case core's HAT route and candidate matrices and its speaker-home matrix ([case core spec](../../../case/docs/specs/core.md) §4, `case/core/cad/checks.md`, `hatposes.py`, `speakerhomes.py`); the board floorplan's AUDIO_ANALOG rule area; the data sheets of the Same Sky CMS-20143-158 and CMS-181325-078L100B-67 speakers and of the Analog Devices MAX98357A.

## Context

- The HAT flat cable is 22.7 mm wide (HFC-28). With the speaker on the shelf of ADR 0025 item 3, no route from J4701 to the device-side piece exists: the case core tested every receptacle pose on the back face, every exit and every cable shape. With the shelf gone, the nearest legal receptacle centre is x 16.95, y −31.30 (device frame) with two 4.2 mm bends (HFC-25); its fold takes the shelf's place at the bottom right.
- The speaker module was therefore free to move. The homes allowed are:
  - the bottom, top and left walls;
  - the faceplate's top centre, only if all the walls fail.
- The speaker-home matrix covered every pose of the speaker in a module with its own sealed walls, in two mounts per wall: front to the wall, and flat with a side-firing duct to the wall. Each pose was checked against the case, the battery and its contacts, the edge connectors and switches, and the HAT cable at both J4701 positions. Each was scored on:
  - the moved parts and the back volume;
  - the distances to the microphones, the radio and the amplifier;
  - the connection and the port's use;
  - design for manufacturing at both scales and the ingress target.
- Results:
  - **Bottom wall, side-firing under the 3.5 mm and 4.4 mm jacks:** about 2 cm³ of back volume, no part moved, port on the bottom edge. The only home without a real cost.
  - Left wall: the port sits under the grip.
  - Bottom right, standing on its edge: 0.49 cm³ and two parts moved.
  - Top wall: inside the radio area, against the antenna wall.
- The speaker's contacts and the class-D output stay out of the AUDIO_ANALOG rule area (x < −6.2, y < −14), so no speaker current runs beside the headphone path (T1-040). Bare back-side board outside it lies within reach of the box, beside the USB-C.
- Speakers that fit the home with a rating in a 1 cm³ box:
  - CMS-181325-078L100B-67: 18 × 13 × 2.5 mm, leads to a 2-pin JST SH plug, 2.0 dB over the shelf's CMS-151125.
  - CMS-20143-158: 20 × 14 × 3.7 mm, its own spring contacts, 9.8 dB over the CMS-151125 at the amplifier's full scale.

## Decision

1. **The speaker is a Same Sky CMS-20143-158 in the T1 speaker box**, a separate case part clipped into the case core at the bottom-left corner, under the jacks (BOM line 33 changes).
   - The speaker lies flat with its front down, over a 0.5 mm front gap ducted to a slit through the bottom wall.
   - The speaker occupies x −26.25 to −6.05, y −46.0 to −31.8, z −9.0 to −4.6 (CASE-012 frame), front gap included.
   - The box envelope is x −27.55 to 1.25, y −46.0 to −28.75, z −10.55 to −3.05. Its back chamber runs right under the USB-C and gives **1.38 cm³** against the data sheet's 1 cm³ rating box.
   - The box has its own floor and walls: no back cover or HAT case closes or seals it.
2. **Contacts: springs, no cable.** The speaker's own springs press on two contacts in the box. A tower at the box's right end carries those contacts up as springs to two board pads:
   - TP5501 and TP5502, moved to 1.2 × 1.2 mm at (−4.30, −35.60) and (−1.80, −35.60), outside AUDIO_ANALOG;
   - the pads' courtyards clear J4601 and D701;
   - the MAX98357A's outputs run to them as a coupled pair of about 17 mm on the back, inside the power zone.
   The contact chain has two interfaces in series, each gold on both mating faces. The box design states each contact's material, plating, force at minimum and maximum travel, and the stack-up below. A single interface (the speaker's springs reaching the board) is taken if a later layout allows it.
3. **Stack-up to the 1.2 mm pads (provisional):**
   - Along z:
     - board back face 3.754 ± 0.10 mm (board thickness range);
     - board seat on the bosses ± 0.10;
     - box seat in the core ± 0.10;
     - box tower ± 0.10;
     - total ± 0.40 worst case, ± 0.20 RSS. The board contacts' working range covers at least ± 0.40 about nominal.
   - In plane:
     - the board on its screws ± 0.30 (2.2 mm holes on M2 in 2.4 mm bores);
     - the box in the core ± 0.10;
     - the contact in the box ± 0.10;
     - total ± 0.50 worst case, ± 0.33 RSS. With a 0.6 mm pad half-width, the case's datums locate the board more tightly than its screws do, so that a contact tip of 0.4 mm stays on the pad at worst case.
4. **The amplifier's gain strap goes from 3 dB to 6 dB**, so the MAX98357A reaches 2.48 Vrms at full scale (0.77 W into 8 Ω at 1 % THD from 3.7 V).
5. **Fallback:** the CMS-181325-078L100B-67 in the same box, with leads to a machine-placed JST BM02B-SRSS-TB header beside the pads. Plugging it is a manual step at both scales.
6. **PCB-Z-09 is withdrawn.** The bottom band keeps the 14.2 mm of PCB-Z-02. The speaker takes no board area beyond its two pads, and the shelf's 1.5 mm limit ends.

## Consequences

- **Design for manufacturing:**

  | Item | Low scale (prototype, small batches) | High scale (production) |
  |---|---|---|
  | Speaker box | Printed or machined body; off-the-shelf spring contacts pressed in | Moulded body with insert-moulded stamped contacts |
  | Bottom-wall slit | Machined or printed with the core | One side action in the core's mould |
  | Assembly | Speaker dropped into the box, box clipped into the core; front gasket placed by hand | Same steps by fixture; die-cut gasket and membrane |
  | Yield risk | Spring contact on the 1.2 mm pads (stack-up above); front gasket compression | Same; the contacts' plating and force checked at incoming inspection |
  | Rework and repair | Back cover off: the box unclips without touching the board | Same |

- **Ingress:** IP65 is aimed at from day zero and is never a blocker. The slit (16.0 × 0.5 mm) leaves a land of at least 1 mm on the wall's inner face for an IP-rated acoustic membrane, with the box's front gasket over it. The membrane's acoustic loss is **UNVERIFIED** until it is measured.
- **Distances:**
  - the faceplate's main microphone: 17 mm;
  - the ambient microphone: 55 mm;
  - the radio area: about 59 mm;
  - the IMU: about 53 mm.
- **The HAT receptacle** moves to x 16.95, y −31.30 in the board placement. That move, and the pre-rail parts its fold displaces (C2817, C2818, C2819, C806, L2802), are the board placement's work.
- **Open until the box is designed:**
  - the CMS-20143-158's spring positions, travel and force (data sheet);
  - the box's contact part;
  - its clips into the core;
  - its front gasket.
  The case core builds the slit now and holds the box's envelope free.
