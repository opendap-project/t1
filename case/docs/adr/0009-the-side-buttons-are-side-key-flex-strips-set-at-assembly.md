# ADR 0009: The side buttons are side-key flex strips, set at assembly

- **Status:** Accepted (2027-01-01).
- **Amends:** [case ADR 0008](0008-the-pocket-floor-rests-on-ledges-in-front-and-the-pack-bottoms-on-rigid-stops.md) item 1 (the ledges' 1.0 mm margin at each button opening).
- **Date:** 2027-01-01
- **Basis:** the [side-buttons study](../../studies/side-buttons/README.md) (setting strategies, the press stack, the locks, the slots); the [board datum study](../../studies/board-datum/README.md) (the knobs' in-plane error on the board); the [side-key-link study](../../studies/side-key-link/README.md) (the connection options and reaching the locks with the board in); the [side-key-nut study](../../studies/side-key-nut/README.md) (the strips' nut); the board's [side-key flex spec](../../../side-keys/docs/specs/side-key-flex.md); T1-022 (the Action button's deeper travel and clearer click), T1-010 (available parts), T1-055 (repair with common tools); Panasonic ANCTB21E 202507 (EVQ-P7); Würth Elektronik WA-SMSI 9774010633R datasheet; Omron A162-E1-03 (B3U).

## Context

- The board carried four C&K PTS815 switches at its edges. The PTS815 is actuated from its top, so a cap pushed through the side wall cannot reach it.
- The switch matrix compared side-actuated SMT switches: technical gates from the makers' data sheets, availability from the parts matrix.

  | Part | Actuation | Mount | Height | Result |
  |---|---|---|---|---|
  | Panasonic EVQ-P7 (J01P 1.6 N, A01P 2.2 N) | side | surface | 1.35 mm | chosen: both forces on one land |
  | Omron B3U-3000P | side | surface | about 1.2 mm | alternate: one force (1.59 ± 0.49 N), its own 4.2 × 2.6 mm land |
  | Alps Alpine SKSL, SKSC | side | half-mount | — | conditional: a notch in the board's edge |
  | E-Switch TL1014, TL3340 | side | surface | — | conditional: drawings not read |
  | E-Switch TL1015 | top | surface | — | fail |
  | C&K PTS845 | side | surface | 3.3 mm | fail: height |

- **On the board, the gap between cap and knob cannot be held.** With today's datum, the knobs see 0.57 to 0.67 mm of in-plane error. No site for the slot datum brings that below 0.35 mm without costing the speaker pads and the faceplate connector. The knob's own 3.55 mm dimension carries the catalogue's general ±0.2.
- **No compliant pad can take that up.** A pad soft enough not to press a 1.6 N switch through 1 mm of tolerance adds about 2 mm of soft travel.

## Decision

1. **Switches:** Panasonic **EVQP7A01P** (2.2 N) for Action and **EVQP7J01P** (1.6 N) for Main, Vol+ and Vol−. All have a 0.2 mm travel, 30 N push strength for 1 minute and 100,000 cycles (ANCTB21E pp. 1–2).
   - No requirement fixes the Action button's force: 2.2 N is the catalogue's heavier variant, for T1-022's clearer click.
   - **Second source:** none on the EVQ-P7's land. The Omron B3U-3000P is the qualified alternate on a strip drawn for its own 4.2 × 2.6 mm land, with one force for every button.
   - The libs entry is `panasonic:SW_Panasonic_EVQ-P7` (libs v0.3.43).
2. **Side-key flex strips.** The switches leave the board for two flex strips located by the side walls:
   - left: Action, Vol+ and Vol− at y 33.87, 27.75 and 21.65, 2.55 mm below the board's first side-button sites so the upper lock clears the H1 boss (item 6);
   - right: Main at y 29.5.

   Each strip's stainless steel stiffener lies on a core rib face parallel to the board, and each tail mates a Hirose FH35C-9S-0.3SHW on the board's back. The strip's design is the board's side-key flex spec.
   - **Assembly order.** The tails are mated on the bench, with the board out of the case. Board and strips then go into the core together, each strip onto its rib. Each strip is set and locked from the back (items 4 and 6), through the pocket floor's notches, once the board is screwed and before the speaker box and the pack.
   - **Rejected alternatives** (side-key-link study): the FH35C on the board's front with the tail through a board slot (the tail's turn needs x 30.64 outside the display footprint, and the board ends at 29.55), and AVX 9258 spring contacts on the board's back (a 7.0 mm land fits two contacts where the left strip needs four, and none on the right).
3. **Caps.** Each cap slides in its wall opening. Its flange sits in a counterbore of the wall's inner face, leaving a 0.6 mm skin outside. Its free travel runs from the flange on the counterbore's floor, at rest, to an inward stop of the core:
   - **0.6 mm** for Action (T1-022, deeper);
   - **0.35 mm** for the others;
   - each ±0.1 (the flange and the stop at ±0.05 each, a toleranced drawing).
4. **Set by force at the stop.** At assembly each cap is held on its inward stop. The strip is pushed along the press axis until the bottomed switch pushes back with twice its operating force: 4.4 N for Action, 3.2 N for the others.
   - **At rest:** no button is preloaded. The dead travel is 0.30 to 0.50 mm for Action and 0.05 to 0.25 mm for the others.
   - **Tolerances:** the knob's ±0.2, the switch's placement and the core's tolerances are taken out by the set. Only the cap's free-travel tolerance remains.
   - **Rejected alternatives:**
     - a shim at rest: the stop's window is narrower than its tolerance, so a hard press would go through the switch;
     - setting to the switch's closing point: it is not stated, so the set could crush a bottomed switch.
5. **The load path.** Every press ends on the cap's inward stop, with at most the set force on the switch, far below its 30 N. An over-press goes into the core, never through the strip.
6. **The lock:** ISO 7045 M1.6 × 3 PH0 screws, A2-70, driven from the back through slots 2.6 mm long along the press axis in the rib, into M1.6 nuts fixed on the strips. Each screw clamps the rib between its head and the stiffener: two on each strip, one past each end switch, so the pair holds the strip against turning (a pin in a slot along the press axis would not). Each nut keeps 0.3 mm from the EVQ-P7's lands and stays outside its courtyard (case wall-band study); on the right the lower lock sits below the diode D4101.
   - The locks sit at x ±27.5, inboard of the band's centre, so the driver's column from the back clears the back cover's seats at the wall. The rib is 1.5 mm deep under each lock, so the screw's tip stays under the board at the longest length tolerance (z 3.482 against 3.748), with 0.80 mm of thread in the nut at the shortest.
   - The left pair's clamp holds 31.2 N along the axis against 7.6 N (Action and a volume key on their stops at once); the right pair holds 31.2 N against 3.2 N.
   - The screw is the speaker box's M1.6 with its **PH0** drive, the bit that already opens the device (touch faceplate ADR 0003 item 5): no second bit.
   - **The nut:** a tapped brass plate made to a drawing ([`case/strip-nut`](../../strip-nut/README.md)): 2.6 mm square, 1.0 mm thick, M1.6 × 0.35 6H through, tin over nickel. It is reflowed on the strip's 2.6 mm lock land in the switches' pass. The screw's tension presses it onto the flex and the steel, so the solder only holds it in place. The [side-key-nut study](../../studies/side-key-nut/README.md) tried three options, in this order, and kept the first that passes:

     | Option | Result | Why |
     |---|---|---|
     | The nearest catalogue SMT nut, Würth Elektronik WA-SMSI 9774010633R (3.3 mm body, 4.0 mm land, 2.1 mm hole), the strip widened at each lock | fail | Every lock lies beside the battery pocket, where the stiffener passes 0.044 mm over the pack's face. The band there is 4.0 mm wide; the land needs 4.6. |
     | The same nut within the strip: the lock centred, the land cut to the strip's copper, the locks moved clear of the switches' lands | fail | The 4.0 mm land pushes each end lock 0.7 mm out. The upper left then meets the H1 boss; the upper right meets the pack's stop and a back-cover seat in the driver's column; the lower right meets D4101. |
     | A tapped plate made to a drawing, on the present land | pass | The present envelope and land: the strips, ribs and core do not change. |

     The plate's alternates are the same plate in stainless, bonded on before the switches, then an SMT stud with a nut from the back. A tapped stiffener (1.4 threads at the fab's 0.5 mm), an extruded collar, a clinch or weld nut and an insert in the rib are rejected (side-buttons study).
   - A thread-forming screw into a core boss from the strip's side holds as much, but its head sits under the board and cannot be reached once the board is in.
   - The strip's pressure-sensitive adhesive holds it only until the screws go in. A heat stake or a UV tack carries no cited capacity along a slot.
   - **Rework:** loosen from the back, re-set, tighten. The flex is never peeled.
7. **Manufacturing, at prototype and small-batch scale and at production scale:**

   | Item | Low scale (prototype, small batches) | High scale (production) |
   |---|---|---|
   | Strips | The faceplate flex's fab and rules, two strips per panel | Panelised with the faceplate flex |
   | Caps | Machined or printed PC, the flange's thickness and the stop's depth toleranced | Moulded PC; the same two dimensions held on the tool |
   | Set and lock | From the back: a force gauge or a calibrated spring plunger on a hand setting tool, the loosely started screw as the handle; a hand PH0 screwdriver | A fixture with a force-controlled pusher and an automatic screwdriver, from the back |
   | Test | Switch actuation through the FH35C after the set (product ADR 0008 option C) | Same, on the fixture |
   | Repair | Open the back, unscrew the strip, lift the board with the strips, unlatch the FH35C; every part replaceable with common tools (T1-055) | Same |

## Consequences

- **Board:** SW6901 to SW6904 and their lands leave the board. Two FH35C-9S-0.3SHW go on the back, mouth toward the wall (side-key flex spec, K1), after the DDR commit C.
- **Case core rebuild:**
  - the strips' rib faces at z 1.742, their four lock slots at x ±27.5 with the rib 1.5 mm deep under each;
  - the sheet notched at both strips and the right wall's upper ledge starting at y 34.10 (case wall-band study);
  - the caps' openings, counterbores and inward stops;
  - the ledges in front of the pocket floor cut against the strips and the caps' flanges instead of the switch reliefs (ADR 0008's 1.0 mm margin is replaced by the real envelope).
- **Parts export and mechanical BOM:** the four caps (two free travels), the two strips with their four strip nuts (case/strip-nut, a made part with its drawing), two FH35C-9S, four M1.6 × 3 PH0 screws, and the setting tool in the assembly sequence.
- **UNVERIFIED:**
  - where the EVQ-P7 closes within its travel;
  - the screws' clamp factors and PC's relaxation under the clamp;
  - the strip nut's plating thicknesses (not chosen);
  - the caps' and the core's drawing tolerances;
  - the switches' placement on the strip;
  - whether one set is enough for the left strip's three switches.

  The prototype measures the set force, the slip under repeated presses at the stop and each button's dead travel.
