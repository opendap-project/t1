# ADR 0035: The speaker in its own box under the jacks, sprung to the board

- **Status:** Accepted (2026-12-31).
- **Amends:** [ADR 0025](0025-height-zones-in-the-wider-body.md) item 3 (the speaker on a case shelf, PCB-Z-09).
- **Amended by:** [ADR 0036](0036-two-datum-holes-locate-the-board.md) (the board located by two datum holes, not by its screws); [case ADR 0004](../../../case/docs/adr/0004-the-speaker-box-closed-by-its-module-board.md) (the box: closed by the module board, screwed into the core, its front gasket)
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
  - CMS-20143-158S: 20 × 14 × 4.0 mm, its own spring contacts on its back face, 9.8 dB over the CMS-151125 at the amplifier's full scale.

## Decision

1. **The speaker is a Same Sky CMS-20143-158S (the spring-contact variant) in the T1 speaker box**, a separate case part clipped into the case core at the bottom-left corner, under the jacks (BOM line 33 changes).
   - The speaker lies flat with its front down, over a 0.5 mm front gap ducted to a slit through the bottom wall.
   - The speaker occupies x −26.25 to −6.05, y −46.0 to −31.8, z −9.0 to −4.3 (CASE-012 frame), front gap included.
   - The box envelope is x −27.55 to 1.25, y −46.0 to −28.75, z −10.55 to −3.0. Its back chamber runs right under the USB-C and gives **1.31 cm³** against the data sheet's 1 cm³ rating box, less the module board's own volume (below).
   - The box has its own floor and walls: no back cover or HAT case closes or seals it.
2. **Contacts: springs, no cable, no solder at case assembly.** The box carries a small rigid module board (ENIG):
   - The speaker's two springs, along one long edge and 1.6 mm in from it, land on gold pads on the module board's underside, the data sheet's recommended layout (each 2.3 mm along the edge, up to 3.95 mm across), trimmed at the board's edge.
   - The module board holds those pads 4.1 to 4.25 mm from the speaker's front seat: the springs' working position, 4.1 +0.15/−0 mm. The springs' free position is 5.2 ± 0.3 mm, so their travel is 0.65 mm at least.
   - Two SMT spring pins are reflowed on the module board, at the box's right end. The tower holds them, and their gold tips land on two board pads:
   - TP5501 and TP5502, moved to 1.2 × 1.2 mm at (−4.30, −35.60) and (−1.80, −35.60), outside AUDIO_ANALOG;
   - the pads' courtyards clear J4601 and D701;
   - the MAX98357A's outputs run to them as a coupled pair of about 17 mm on the back, inside the power zone.
   The contact chain has two interfaces in series, each gold on both mating faces: the speaker's springs on the module board, and the spring pins on the board. A single interface is not possible here. The speaker's springs are 18 mm apart along its long edge, so one of them would land inside AUDIO_ANALOG.
   - The spring pins are Mill-Max 0919-0-15-20-89-14-11-0: SMT, 9.63 mm extended, 6.63 mm compressed, 3.0 mm stroke, 100 g at mid-stroke, 0.5 µm gold over nickel (Mill-Max catalogue p. 23.1). The module board is 0.6 mm thick, its underside at z −4.3, so its top is at −3.7 and the pins work at 7.45 mm nominal, 7.05 to 7.85 mm with the stack-up below. That compresses them 1.78 to 2.58 mm, 0.27 mm short of bottoming at worst case with their ± 0.15 mm length. The pins' force there is about 1.1 to 1.5 N each by a linear model (**UNVERIFIED**), on the board beside the pads. As a beam the board's width between H3 and H4, the board bends 0.02 mm (clamped) to 0.09 mm (simply supported) under both pins, at 190 microstrain at most (FR-4 at 20 GPa, **UNVERIFIED**; case checks.md): no support is added on the board's front, and the pins keep contact over that change. The prototype measures it. Moving the contacts next to H3 is not an option: that area is inside AUDIO_ANALOG.
   - SMT pins reflowed on the module board make it one machine-assembled part at both scales. Pins pressed or moulded into the plastic box would need custom tooling at high scale and a fragile press-fit into a printed box at low scale.
   - The module board is its own project, `board/hardware/speaker-module/`, generated from its data (module.toml) with the same harness as the HAT cable's fixture boards: schematic, DRC under the composed fab and craft rules, and fab package.
   - The speaker springs' force and plating are not on the data sheet: **UNVERIFIED** until the maker's application data is obtained.
3. **Stack-up to the 1.2 mm pads (provisional):**
   - The speaker's springs: the module board within 4.1 to 4.25 mm of the speaker's front seat, a 0.15 mm window held inside the box (seat and board ledge in one part).
   - Along z, to the board:
     - board back face 3.748 mm: the board seats by it, so its thickness tolerance moves only its front face (board ADR 0038);
     - board seat on the bosses ± 0.10;
     - box seat in the core ± 0.10;
     - box tower ± 0.10;
     - total ± 0.30 worst case, ± 0.17 RSS. The spring pins' working range covers at least ± 0.40 about nominal.
   - In plane:
     - the board on two 1.0 mm dowel pins in the case, a round hole and a slot (CB-09): 0.29 mm at the pads at worst case, every clearance and position tolerance included (case checks.md, board datum). Screws as locators give 0.58 mm, because each floats in two clearances;
     - the box in the core ± 0.10;
     - the pin in the box ± 0.10;
     - total 0.49 mm worst case against the pads' 0.6 mm half-width, leaving 0.11 mm for the spring pin's plunger play (**UNVERIFIED** until Mill-Max states it).
4. **The amplifier's gain strap goes from 3 dB to 6 dB**, so the MAX98357A reaches 2.48 Vrms at full scale (0.77 W into 8 Ω at 1 % THD from 3.7 V).
5. **Fallback:** the CMS-181325-078L100B-67 in the same box, with leads to a machine-placed JST BM02B-SRSS-TB header beside the pads. Plugging it is a manual step at both scales.
6. **PCB-Z-09 is withdrawn.** The bottom band keeps the 14.2 mm of PCB-Z-02. The speaker takes no board area beyond its two pads, and the shelf's 1.5 mm limit ends.

## Consequences

- **Design for manufacturing:**

  | Item | Low scale (prototype, small batches) | High scale (production) |
  |---|---|---|
  | Speaker box | Machined body (the 0.15 mm spring window needs ± 0.05 mm per feature; a printed body is a yield risk); module board with reflowed spring pins | Moulded body; the same module board, machine assembled |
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
  - the speaker springs' force and plating (not on the data sheet);
  - the 0919-0's packaging: tape for machine placement at high scale is not on the catalogue page (at low scale the module board is hand-loaded or loaded from a tray);
  - Mill-Max's recommended land for the 0919-0 (the module board uses 2.0 mm, its 1.83 mm flange plus a margin) and its plunger's radial play;
  - its clips into the core;
  - its front gasket.
  The case core builds the slit now and holds the box's envelope free.
