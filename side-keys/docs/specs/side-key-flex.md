# Side-key flex

- **Status:** Draft. Nothing here is built or measured. The geometry is **PROVISIONAL** until the case core is rebuilt with the strips' ribs and lock slots.
- **Version:** 0
- **Requirements:** T1-022 (the Action button's deeper travel and clearer click); T1-010 (available parts); T1-055 (repair with common tools); BRD-049 (margin below every rating).
- **Inputs:**
  - the [case side-buttons study](../../../case/studies/side-buttons/README.md): the press stack, the set by force at the stop, the screw lock, the slots; the [case side-key-link study](../../../case/studies/side-key-link/README.md): why the tail mates a connector on the board's back and how the strips are reached with the board in;
  - the [board datum study](../../../case/studies/board-datum/README.md): why the switches leave the board;
  - the [touch faceplate flex spec](../../../faceplates/touch/docs/specs/faceplate-flex.md): the FH35C tail, the stack-up, the stiffener and bend rules (`FFX-nn`), reused here unchanged so both flexes are made to one rule set by one fab;
  - Panasonic ANCTB21E 202507 (the EVQ-P7);
  - Hirose FH35C catalogue (the connector and its FPC).
- **Conventions:** **UNVERIFIED** = no primary source checked. Frame CASE-012 (device frame, +z toward the faceplate), mm.

## Summary

The four side buttons' switches leave the main board for two flex strips, one per side edge, each located by the case wall and set at assembly:

- **Left strip:** Action (EVQP7A01P, 2.2 N), Vol+ and Vol− (EVQP7J01P, 1.6 N), at y 33.87, 27.75 and 21.65.
- **Right strip:** Main (EVQP7J01P) at y 29.5.
- **Tail:** each strip's tail mates a Hirose **FH35C-9S-0.3SHW** on the board's back. It is the family of the board's faceplate connector J5301, so one FPC rule set serves both: 0.3 mm pitch, 0.9 mm high, 9 contacts, 0.2 A, −55 to 85 °C (FH35C catalogue pp. 1–2).
  - The board loses the four switch lands and gains two connectors.
  - Sourcing check (T1-010): passed, lifecycle not stated, 2027-01-01.
- **Stack-up:** the faceplate flex's two-layer polyimide stack-up (0.156 mm), with a stainless steel stiffener under the switches and the lock nuts and the FH35C tail's PI stiffener.
- **Why off the board:** on the board, the switches' position follows the board's datum. The case's caps need a gap known to hundredths of a millimetre, and no board datum gives that (board datum study). On a strip set at assembly, the knob's ±0.2 tolerance, the switch's placement and the core's tolerances are taken out (side-buttons study).

## 1. Scope and topology

```text
board FH35C-9S (left)  ── tail (PI stiffener) ── S-bend ── strip (steel stiffener) ── SW6904 Action, SW6902 Vol+, SW6903 Vol−
board FH35C-9S (right) ── tail (PI stiffener) ── S-bend ── strip (steel stiffener) ── SW6901 Main
```

- **Where the strips sit.** In the band between the battery pocket's edge (x ±25.65, CB-04) and the side wall (x ±30.05), under the board's back face.
  - The strip's stiffener rests on a rib face of the core, parallel to the board, at z 1.742.
  - Each switch stands on the strip's board-facing side, its top at z 3.548, 0.2 mm under the board's back face (z 3.748).
  - The knob faces the wall. Body centres at x ±28.10, so the knob's face is at x ±29.55 and its tip at ±30.2, in the cap's opening.
- **Not in scope:** the board side of the FH35C (router's placement, §9), the caps and the core (case), the switches' nets on the board (board schematic).

## 2. Tail at the FH35C-9S

Every value is Hirose's unless stated; the rules are the faceplate flex's.

| Item | Value | Source |
|---|---|---|
| Thickness at the mating area | 0.2 ± 0.03 mm, gold contacts, PI stiffener, no copper on the back of the mating area | FFX-02, FFX-07, FFX-08, FFX-25; catalogue p. 2, p. 6 |
| Outline width F (9 contacts) | **3.0 ± 0.05 mm**; spans B 1.8 and C 2.4 | catalogue, recommended FPC dimensions |
| Contact pads | Two staggered rows, 5 and 4, 0.6 mm pitch in a row, offset 0.3 mm; pad geometry as FFX-04 and FFX-05 | catalogue p. 5 |
| Stiffener | PI 50 µm on the back of the mating area, 2.85 ± 0.3 mm from the tip, coverlay overlap ≥ 0.5 mm | FFX-06, FFX-25 |
| Mating cycles | 10 (a service operation) | FFX-09 |

**Contacts.** The ground contacts are together, 1 to 6, and the switch lines are together, 7 to 9. The FH35C-9S alternates its rows across the tail's width (contact 1 at one edge, 9 at the other), so a switch line between two ground contacts would leave every ground finger boxed in on L1. FFX-08 keeps vias off the mating area, and the 3.0 mm tail has no room for them beside the lines. Side by side, the six ground stubs join in one L1 bar past the stubs and reach the L2 plane through vias. Switch lines carry a logic level at a few mA (the EVQ-P7 is rated 10 µA at 2 V to 50 mA at 12 V DC; ANCTB21E p. 1), far below the contact's 0.2 A, so they need no guard contacts.

| Contact (libs footprint numbering, as FFX's F1) | Left strip | Right strip |
|---|---|---|
| 1 to 6 | GND | GND |
| 7 | Vol− (SW6903) | not connected |
| 8 | Vol+ (SW6902) | not connected |
| 9 | Action (SW6904) | Main (SW6901) |

The board's nets keep their schematic names. Both sides use the same FH35C-9S footprint and contact map. The strips are not swappable: they differ in outline and length (§7), and each tail reaches only its own side's connector.

## 3. Stack-up

The faceplate flex's stack-up: the prototype fab's standard two-layer FPC, 0.156 mm, L1 the switch lines, L2 a ground plane under them (shielding the lines from the display and the radio). No impedance-controlled line. The tail's thickness budget is the faceplate flex's §2.2, line for line.

## 4. Stiffeners

| Where | Stiffener | Reason |
|---|---|---|
| Strip: under every switch and the locks | Stainless steel 0.3 mm (the fab offers 0.1 to 0.5 mm, libs `pcbway-flex` [P13]), on the strip's back (rib) face; the lock nuts sit on flex pads over it | The strip is clamped to its rib by screws from the back and carries the press: the switches need a rigid, flat base (FFX-27, FFX-36: every courtyard inside one stiffener) |
| Tail: mating area | PI 50 µm | FFX-25 |

Stiffener edges keep ≥ 1.0 mm from the bend (FFX-28). The flat tail between the steel's edge, at |x| 26.40 (the EVQ-P7's courtyard), and the PI stiffener therefore takes 1.0 + 2.967 (the S-bend developed, §5) + 1.0 = 4.967 mm, which the run from the steel's edge to the mouth gives with the mouth line at |x| ≤ 21.8 (§7). On the right strip the tail's band, clear of the back parts (y above 31.9 or below 22.0), overlaps a lock nut's 2.6 mm envelope, so the steel carries the nut and its edge is at |x| 26.20: the mouth there is at |x| ≤ 21.6. Both mouths are set at |x| 21.0 ± 0.5, inside both limits.

## 5. Bend

The tail rises from the strip's plane to the connector's entry: **1.2 mm** in z, about z 2.1 to 3.3, as an S-bend. Two arcs of the 1.7 mm design radius (FFX-30) at 50° each make 1.2 mm of rise over 2.6 mm of run. The bend is static, folded at assembly (FFX-31), with no vias, pads or stiffener edges in it (FFX-32).

## 6. Mounting and set

From the side-buttons study:

- **Locks:** the strip nut ([case/strip-nut](../../../case/strip-nut/README.md); case ADR 0009 item 6): a brass plate 2.6 mm square and 1.0 mm thick, tapped M1.6 × 0.35 6H through, tin over nickel, reflowed with the switches on a 2.6 mm square land over the stiffener at each lock, at x ±27.5, centred on a 1.8 mm hole (ISO 273 medium clearance) through the flex and the steel: two on each strip, one past each end switch, so the pair holds the strip against turning. The land is an unplated hole with front copper up to its edge; the paste keeps 0.2 mm back from the hole so no solder reaches the thread (an M1.6 screw runs in by hand after the reflow). Each land keeps 0.3 mm from the EVQ-P7's lands and stays outside its courtyard, 4.1 mm from the end switch's axis (libs v0.3.43 footprint; case wall-band study). On the right, the lower lock sits below the diode D4101, whose underside clears the strip's flex but not a nut. No catalogue SMT nut fits the 2.6 mm envelope (case side-key-nut study).
- **Slots in the rib:** each 2.6 mm long along the press axis (x) and 1.7 mm wide, for an ISO 7045 M1.6 × 3 PH0 screw driven from the back into the nut; the rib is 1.5 mm deep under each lock (case side-key-link study).
- **Assembly order:** the tails are mated to the board on the bench; board and strips go into the core together, each strip onto its rib; each strip is set and locked from the back, through the pocket floor's notches, once the board is screwed and before the speaker box and the pack.
- **Set by force at the stop:**
  - at assembly, each cap is held on its inward stop;
  - the strip is pushed along x until the bottomed switches push back with twice their operating force (4.4 N Action, 3.2 N the others);
  - then the screws, started loosely from the back and used as the setting handle, are tightened.

  On the left strip, the setting tool pushes at each switch in turn; the strip is set to the stiffest result. **UNVERIFIED:** one set for three switches; the prototype checks whether the left strip needs one slot pair per switch.
- **Adhesive:** a pressure-sensitive adhesive on the stiffener holds the strip on its rib until it is screwed. It is not a structural part.
- **Rework:** loosen from the back, re-set, tighten. The flex is not peeled.

## 7. Geometry (PROVISIONAL)

| Item | Left | Right |
|---|---|---|
| Strip outline, x | −29.85 to −25.90 | 25.90 to 29.85 |
| Strip outline, y | 15.75 to 39.77 | 18.8 to 35.4 |
| Locks (nut centres) | (−27.5, 17.55), (−27.5, 37.97) | (27.5, 20.6), (27.5, 33.6) |
| Switch body centres | (−28.10, 33.87), (−28.10, 27.75), (−28.10, 21.65), knob toward −x | (28.10, 29.5), knob toward +x |
| Stiffener face on the rib | z 1.742 | z 1.742 |
| Connector on the board's back, mouth toward the wall | mouth line at x −21.0 ± 0.5, within the strip's y span | mouth line at x 21.0 ± 0.5, within the strip's y span |

The strip's outline keeps 0.2 mm from the wall and the pocket's edge. The left and right outlines differ in length (24.02 mm and 16.6 mm), so they cannot be swapped. The left switches sit 2.55 mm below the board's first side-button sites, so the upper lock clears the H1 boss and its rib. The case's wall-band study checks both outlines against every body under the board; the core's sheet is notched and one ledge shortened for them.

## 8. Fab notes

- **Rules, finish and outline:** as the faceplate flex's §8. The FH35C tail's outline, 3.0 ± 0.05 mm, is a stated requirement on the fab drawing.
- **Assembly:** the switches and the strip nuts (consigned: the case has them made to their drawing), in one reflow pass; after it, an M1.6 screw runs into each nut by hand. EVQ-P7 reflow per its catalogue's recommended reflow conditions (ANCTB21E).
- **Manufacturability, at prototype and production scale:**

  | Item | Prototype | Production |
  |---|---|---|
  | Flex | The faceplate flex's fab and rules; the two strips on one panel | Same, panelised with the faceplate flex |
  | Switch assembly | Reflow on the stiffened strip | Same |
  | Set and lock | From the back: a force gauge (or a calibrated spring plunger) on a hand setting tool, a hand PH0 screwdriver | A fixture with a force-controlled pusher and an automatic screwdriver, from the back |
  | Mating | On the bench, board out of the case: the FH35C's back-flip actuator by hand, as J5301 | Same, by fixture |
  | Test | The fab's flying-probe net test of the bare flex, then continuity and switch actuation through the FH35C after the set (product ADR 0008 option C) | Same, on the fixture |

## 9. Changes others need

| # | Owner | Item |
|---|---|---|
| K1 | Board (router) | Remove SW6901 to SW6904 and their lands. Place two FH35C-9S-0.3SHW on the back, mouth toward the wall, mouth line at \|x\| 21.0 ± 0.5 within each strip's y span (§4: FFX-28 needs \|x\| ≤ 21.8 on the left, ≤ 21.6 on the right); the tail's y clear of the back parts over its rise (on the right, U1201, C1206 and D4101 span y 22.1 to 31.7); the switch nets to contacts per §2; the tail's insertion and actuator access clear of back parts, reached on the bench with the board out of the case. After the DDR commit C |
| K2 | Case (core rebuild) | The strips' rib faces at z 1.742, the four lock slots with the rib 1.5 mm deep under each, the caps' openings, counterbores and inward stops (side-buttons study), and the ledges cut against the strips instead of the switch reliefs |
| K3 | Fab DFM review | As the faceplate flex's F6, for this outline |
| K4 | Side keys | The KiCad projects of the strips (`side-keys/hardware/side-key-flex/`), generated with the faceplate flex's toolchain; the tail's position and length follow K1 |

## 10. Sources

- Panasonic, "Tactile Switches 3.5 mm × 2.9 mm Side-operational SMD", ANCTB21E 202507, pp. 1–3.
- Hirose, FH35C series catalogue: ratings, connector and recommended FPC dimension tables.
- The touch faceplate flex spec, §2 to §8, and the fab sources it cites.
