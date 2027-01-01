# Case core

- **Status:** Draft. The first generated geometry of the case core; every value marked provisional is open for the maintainers' review (§5).
- **Version:** 0.8
- **Date:** 2026-12-31
- **Scope:** the case core's geometry, how it is generated and checked, what it publishes, and what it gives the board and the faceplates.
- **Requirements:** CASE-006, CASE-012, CASE-020, CASE-024, CASE-025, CASE-028 here; T1-031 in [`t1`](../../../product/docs/requirements/README.md). Interfaces: the [case and main board interface](../../../product/docs/specs/case-board-interface.md) (CB-01 to CB-10), the [faceplate interface](../../../product/docs/specs/faceplate-interface.md).

The case core is generated, not drawn: `case/core/cad/build.py` computes every feature from data, builds one solid with FreeCAD and checks it against the board's export. Its inputs are read at run time from their owners: the body and the thickness stack from the [envelope record](../../../product/records/envelope.toml), what the board needs from the CB rows, the board's geometry from the board export (`board/export/`), the display footprint from the faceplate interface. Only what the case itself decides lives in [`case/core/core.toml`](../../core/core.toml), each value with its status and source.

## 1. Frame and planes

CASE-012: origin at the device centre, +x across, +y towards the top wall, +z towards the faceplate, millimetres. The thickness stack sets the planes, front to back from z = +12.5:

| Plane | z (mm) | From |
|---|---|---|
| Front face (lens) | +12.5 | body 25.0 mm, ADR 0006 |
| Faceplate seat (the display's back face) | +6.1 | lens and OCA 0.9, display 5.5 |
| Board front face | +4.8 | display gap 1.3 |
| Board back face, on the boss tops | +3.748 | the board's nominal thickness, 1.052 mm (board export, stack-up v4) |
| Pocket floor | +2.1 to +1.7 | board layer 1.2 and back components 1.5, floor 0.4 |
| Back cover | −10.6 to −12.1 | battery layer 12.3, cover 1.5 |
| HAT features | to −12.5 | 0.4 |

The board seats by its back face, so the 0.148 mm between its nominal thickness and the stack's 1.2 mm adds to the back components' 1.5 mm.

## 2. Geometry

The plan is an ordered list of features (add or cut), built in that order by FreeCAD and read in that order by the checks:

1. **Shell and cavity.** A rounded rectangle 62.5 × 95.0 mm, corner radius 5.0 mm (provisional), walls 1.2 mm (CB-02), from the back cover's outer face to the front face. The radius is published in the [envelope record](../../../product/records/envelope.toml) (`[case] corner_radius_mm`, with its status), beside the board clearance (`board_clearance_mm`, CB-03). The board's corner radius follows from them: 5.0 − 1.2 − 0.5 = 3.3 mm, concentric with the cavity.
2. **Pocket floor.** An aluminium 5052-H32 sheet, 0.3 mm, with a 0.05 mm polyimide liner on its board face, over the pocket's y range (CB-04): its own part (`case/pocket-floor/`, [case ADR 0007](../adr/0007-the-pocket-floor-is-an-aluminium-sheet.md)). It bears on ledges in front of it along each side wall, held by one adhesive dot per ledge until the pack goes in, and the pack bottoms on four rigid stops that pass through it ([case ADR 0008](../adr/0008-the-pocket-floor-rests-on-ledges-in-front-and-the-pack-bottoms-on-rigid-stops.md), [case ADR 0010](../adr/0010-the-preload-patches-sit-over-the-stops-and-seat-the-pack-against-shock.md)). The bosses and datum pillars pass through holes or notches in it, and it is notched at each side-key strip and behind the back cover's seats; each pillar has a rib to its nearest wall. The ledges, stops, strip ribs and notches are what the floor-retention and wall-band studies decide, written into `core/interior.toml` by `cad/interior.py` and built as they stand there.
3. **Speaker port and the speaker box's mount** (board ADR 0035, case ADR 0004, CB-05). A slit through the bottom wall, x −24.15 to −8.15, z −9.55 to −9.0, facing the speaker box's duct, with a pocket 18.0 × 2.55 × 0.34 mm round it in the wall's inner face for the acoustic membrane (a 0.31 mm stack, UNVERIFIED), leaving 0.86 mm of wall, the 1 mm land on every side. The speaker box (`case/speaker-box/`) is a separate part at the bottom-left corner, along the bottom wall to x 19.6. The core carries its mount: a lug from the left wall over the box's fin and one from the bottom wall over its ear, their undersides the box's seats, each with a 1.0 mm dowel pressed into a blind hole from below. The right lug grows into a 6.25 mm boss toward the board, its top 0.2 mm under C901, holding a heat-set M1.6 insert (RAF M16X115H) for the box's one M1.6 × 5 screw ([speaker-screw study](../../studies/speaker-screw/README.md)). The S9 shelf is no longer built.
4. **Board bosses.** Ø5.0 mm (provisional) at the four holes (CB-09), from the floor's back face to the board's back face, each tied to its nearest walls by 1.2 mm ribs, with a 2.7 mm bore for the M2 screw, opened with the board's holes so the board located by its datum pins still takes its four screws (case board-datum study, board ADR 0036). In the board's band, from its back face to its front, the side and end walls are relieved 0.1 mm, so the gap to the board's outline is 0.6 mm there; the located board's edges come 0.23 to 0.54 mm toward the walls.
5. **Floor reliefs.** Every back part over the floor whose body reaches past the floor's front face gets a relief: its courtyard box grown by 0.3 mm. The board export gives the parts: the 4.4 mm jack (CB-06), the microSD socket (CB-07), and the six battery contacts in the contact window (PCB-L-05).
6. **Wall openings.** Each connector or switch the board export lists at an edge gets an opening: its box projected on its wall, grown by 0.3 mm (provisional). The four side switches on the board's back leave with the board's side-key delta and get none.
7. **Side keys** ([case ADR 0009](../adr/0009-the-side-buttons-are-side-key-flex-strips-set-at-assembly.md); `core.toml` `[side_keys]`). Each strip lies on a rib of the side wall, its face at z 1.742, deepened to 1.5 mm under each of its two locks (one past each end switch) with a 2.6 × 1.7 mm slot for the M1.6 screw. Each cap has an opening through the wall's 0.6 mm skin in the forms of the [industrial design spec](industrial-design.md) §3 (T1-059): Action a 4.2 mm disc; Volume + and − two 4.8 × 3.0 mm half-capsules, each its own opening with a rounded outer end and a flat inner edge, the wall 1.4 mm wide between them as the divider (0.6 mm left between their counterbores), so each cap is guided and stopped on its own and cannot rock onto the other's switch; Main a 7.0 × 3.0 mm capsule. Each cap has a counterbore 0.6 mm deep for its 0.4 mm flange and a stop lug at each end of the flange whose face sets the free travel: 0.6 mm for Action, 0.35 mm for the others. Neither the industrial design spec nor the concept art dimensions the caps: the sizes are provisional, the industrial design's to confirm.

## 3. Fastening

- **Board:** its back face on the four boss tops (datum A, z 3.748). In plane it is located by two 1.0 mm dowel pins (ISO 2338 h6), pressed into pillars, each carried by a rib to its nearest wall: an ISO 2338 dowel beside the bottom-left boss into the round DH1, and a diamond pin at (23.25, 43.50) into the round 1.60 mm DH2 at the diagonal ([board-datum study](../../studies/board-datum/README.md)). Screws do not locate it: each floats in two clearances, and the worst case at the speaker pads, 0.58 mm, is over their 0.40 mm budget. The pins give 0.29 mm (checks.md, board datum), in the board's DH1 and DH2. Dowels are pressed into reamed holes at low scale, and insert-moulded or pressed after moulding at high scale. The board drops onto them before its screws go in. DH1's site is the board placement's; DH2's is the board-datum study's.
- **Faceplate:** held through the board's four mounting holes. One M2 screw per hole from the back, through the boss and the board, into a nut the faceplate carries above its seat (CASE-024; touch faceplate ADR 0003). The faceplate's part at each anchor stays within Ø3.8 mm and the display gap's 1.3 mm; the anchors are data in the faceplate interface (`interfaces/faceplate/interface.toml`, `[mechanical] anchors`). PCB-H-01 keeps every courtyard 1.4 mm from the hole edge (Ø5.0 mm free), and every front courtyard clears the Ø4.6 mm envelope. One screw clamps the board between the boss and the faceplate. The faceplate is located in plane by six pads on the walls, not by the screws: 3.0 mm long, 0.2 off the wall, at z 6.6 to 8.0, two on each side wall at y ±30 and one on the top and bottom walls at x 19.0; the faceplate's edge is a sliding fit between opposite pads (faceplate interface `[mechanical] alignment`; [faceplate-location study](../../studies/faceplate-location/README.md)). The board passes them on its way in, and the walls keep their full thickness. The pads and the walls near them are critical dimensions, ±0.05, with lead-in chamfers.
- **Columns:** four corner columns through the board were evaluated first. Each started at its corner and slid along its end wall in 0.25 mm steps over 20 mm, testing the display footprint, the hole keep-outs, every board part and the cavity corner. Every position met a hole keep-out or a board part, so no column is built. The search is kept as a matrix in [checks.md](../../core/cad/checks.md).
- **Back cover:** snaps on (CASE-025, [case ADR 0005](../adr/0005-the-back-cover-snaps-into-recesses-in-the-core-walls.md); `case/back-cover/`). A plate inset in the back opening, nine snap hooks along the walls into recesses in their inner faces (0.4 mm deep, 0.8 mm of wall left), seated on a ledge beside each hook and lifted with a spudger at a pry scallop in the back rim. The hooks stay clear of the speaker box along the bottom wall. A foam patch on the plate preloads the pack's terminal end onto the battery contacts, and a post with a conductive pill closes the cover-detect contact through a hole in the pocket floor ([case ADR 0006](../adr/0006-the-back-cover-preloads-the-pack-and-closes-the-cover-detect-contact.md)). The recesses and seats are the core's catches for any back piece; a HAT case's retention is its own design.

## 4. Checks and results

`build.py` writes the evaluation matrices to [checks.md](../../core/cad/checks.md); `build.py --check` (a pre-commit hook) fails when they are not what the data gives. Four checks run:

1. **The plan against the board facts:**
   - material inside every part's courtyard box and height range, and inside the board;
   - the board outline against the cavity;
   - the faceplate standoffs against the front parts;
   - the screwdriver path from the back to each boss against the back parts;
   - the back parts that reach into the battery layer;
   - every opening against its part.
2. **The STEP interference** (`odw mech interfere`, tools v0.5.56 or later): the core's solid against the board's 1,743 solids, with a 0.2 mm clearance. The board's STEP is placed by its models' back seat (the board export's `step.seat_z.back`) on the boss tops.
3. **The HAT cable's route** (`cad/hatroute.py`, and `cad/hatposes.py` for the candidates, both under the header and as an S): the cable leaves the board's receptacle and reaches the device-side piece. Each route is tested against the case material, the board's back parts and the speaker (data sheet: 15 × 11 × 2.5 mm, ±0.2 mm). Three variants: one 180° fold, and two 90° bends at the HFC-25 radius or at the HFC-24 radius. A sweep also moves the receptacle along x. `hatposes.py` searches every receptacle centre on the back face (0.5 mm grid) and every exit, per cable shape. Hard collisions: the battery, the walls, the speaker with its shelf and contact pads, and the edge connectors and switches. The other board parts each candidate meets are its moved set, its cost.
4. **The speaker module's homes** (`cad/speakerhomes.py`, data in `core.toml` `[speaker_search]`). The speaker module may move to any home the maintainers allow: the bottom, top and left walls, with the faceplate's top centre only if those all fail. The search covers every pose of today's speaker at its maximum outline, in a module with its own sealed walls, on a 1 mm grid, in two mounts per wall: front to the wall, or flat with a side-firing duct to the wall. A pose is refused when it leaves the cavity or meets the case, the battery and its contacts, an edge connector or switch, or the HAT cable's volumes (J4701 today and at its nearest legal centre). Each pose is scored on:
   - the moved board parts;
   - the back volume (the largest sealed chamber the place allows, against the data sheet's 1 cm³ box);
   - the distances to the microphones, the radio (its parts, its area, the antenna wall), the IMU and the amplifier;
   - the connection: springs on a tower of the module to two pads on bare back-side board, outside the analog audio area (AUDIO_ANALOG, x < −6.2 and y < −14, so no class-D output runs beside the headphone path), clear of the cable, otherwise a flex or wires;
   - the port's use.
   Design for manufacturing (both scales) and the ingress target are tabulated per mount. Result: a side-firing module under the jacks, ported through the bottom wall, takes 2.1 cm³ and moves no part. Its springs reach the board's two 1.2 mm pads at (−4.30, −35.60) and (−1.80, −35.60), beside the USB-C (TP5501 and TP5502 moved there), from a tower that may rise to the board, so any spring length fits (`cad/checks.md`).
5. **Determinism:** the STEP is stamped with a fixed time and product names.

Results on the board export (board facts from t1 a269666):

| Result | Numbers | What it means |
|---|---|---|
| Board corners | The square corners reach 0.867 mm past the cavity's 3.8 mm inner radius (STEP: 3.079 mm³) | The case asks the board for a 3.3 mm corner radius, concentric with the cavity; no courtyard is in the area it removes |
| Back parts at the zone limit | The 1.5 mm parts under the pocket (the shield cans, L4401, L601) sit 0.150 mm from the floor's front face | Tight under the 0.2 mm clearance, by the stack: the board layer's 1.2 mm less the board's 1.052 mm leaves 0.148, and the pocket floor stands 0.002 mm under its layer's front face to keep 0.150 (pocket floor `floor.toml`). The board's front face stays at the board layer's top, so its nominal thickness takes from this gap; its fab tolerance moves the front face, into the display gap (board ADR 0038) |
| Board thickness range | 0.946 to 1.146 mm (board export, PCB-S-01) | Moves only the board's front face, z 4.70 to 4.90: the faceplate's part at each anchor spans 1.2 to 1.4 mm of display gap |
| Board outline in the cavity | 0.500 mm per side with the 3.3 mm radius | CB-03 met |
| Faceplate anchors | All four standoffs clear; all four screw paths free | §3 holds |
| HAT flat cable route (board hat-flat-cable §15) | With the speaker where CB-05 puts it, no 22.7 mm cable route exists from any receptacle position or exit on the back face, at any radius down to HFC-24's 2.8 mm. The only routes found narrow the body to 16.0 mm and bend at 2.8 mm, with the receptacle at x 23.45, y −36.8 to −38.3, the cable leaving +x and 8 or 9 parts moved. With the speaker movable (CB-05 changes), 127 one-fold routes exist, but none leaves the speaker (15 × 11 mm) a place in the bottom band: moving it there would take it out of the band, against T1-016. An S route (two bends the other way, the device-side piece beyond them) needs only a slot at the board's level; it passes at 2.8 mm only with the receptacle over the battery contacts J703 to J706 (PCB-L-05), so it is refused too. On the board side, the 16 mm route (c2) leaves L2802 and L901 no legal place, and (a) puts the pre-rail capacitors 19 to 28 mm from L2802 (bound 5 mm) | The device-side piece's position waits on a board or product decision; the candidate matrix is in checks.md |

The body thickness stays 25.0 mm (ADR 0006). No check fails at 25.0 mm on the case's side. The HAT cable's missing route is a matter of layout, not thickness: the stack leaves the fold 11.07 mm of height, which is more than enough.

## 5. Provisional values, for the owner's review

| Value | Set to | Why |
|---|---|---|
| Plan-view corner radius | 5.0 mm | The industrial design spec asks for "comfortable corner radii" and states no value |
| Front and back edge radius | 0.8 mm (not built yet) | Below the 1.2 mm wall |
| Boss diameter | 5.0 mm | PCB-H-01's free circle |
| Faceplate anchoring through the board holes | M2 from the back, Ø3.8 mm standoff in the display gap, into a nut the faceplate carries | Columns do not fit (§3); the OD lets the faceplate flex pass (touch faceplate ADR 0003) |
| Floor relief and opening clearance | 0.3 mm | ISO 2768-m on the case (CB-03) |
| Speaker port slit | 16.0 × 0.55 mm, 1 mm membrane land | Open area and membrane loss UNVERIFIED until measured; IP65 aimed at, never a blocker |
| Speaker box | Designed (case ADR 0004): closed by the module board, one screw and two dowels into the core's lugs; every check passes (`case/speaker-box/cad/checks.md`) | Adhesives, stake heads, gasket compression and the critical tolerances UNVERIFIED until the prototype |
| RADIO lid relief (candidate, not built) | 0.2 mm deep over [−24.1, 26.7, −9.8, 38.8] | Ready for the lid if the EMC scan needs it: 0.2 mm of floor left, 0.150 mm clearance to a 1.70 mm can |
| Density for the export's mass | 1.20 g/cm³ (**UNVERIFIED**) | CASE-020, the denser of PC and ABS; no grade chosen |
| Grip zones | Not set | Industrial design §6, open |
| Device-side receptacle height | 1.5 mm above the back cover's inner face | The same mated stack as on the board (§15 item 5) |

## 6. Export

`case/export/` (component export contract): `t1-case-core.step`, one solid, and `component.yaml` with the mass and centre of gravity in the CASE-012 frame. Beside it, `t1-case-core-drawing.svg` is the fab drawing for the prototype shop (its PDF is the committed visual output `case/outputs/t1-case-core-drawing/t1-case-core-drawing.pdf`, printed by `odw render` from `case/outputs.toml`): the STEP governs every dimension, and the drawing names the critical features, their datums and their tolerances against the general class ISO 2768-m. Datum A is the four boss tops, B DH1's bore, C DH2's bore. The critical features are the datum bores and pillars, the bosses' head seats, the speaker box's seat and insert hole, the caps' counterbores and stops, the strip ribs and lock bosses, the pack stops, the board anchors' 2.7 mm bores, the wall relief in the board's band, the membrane pocket and the board part reliefs. `cad/drawing.py` renders it from `core/drawing.toml` and the plan: every feature's nominal comes from the plan, every tolerance cites the data it equals or states its source, and `--check` fails when either drifts (`drawing.md` is the readable table). The board, the faceplates and the HAT cable read the datums the case sets through the interfaces that own them, never through this export.
