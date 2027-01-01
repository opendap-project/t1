# How the pocket floor is held

**Question.** How is the pocket floor's sheet held so that the pack's preload presses it onto its supports instead of pulling it off them? [Case ADR 0007](../../docs/adr/0007-the-pocket-floor-is-an-aluminium-sheet.md) bonds the sheet onto ledges behind it. The back cover's foam ([ADR 0006](../../docs/adr/0006-the-back-cover-preloads-the-pack-and-closes-the-cover-detect-contact.md)) pushes the pack toward the board, so the bond is loaded in tension and peel.

**Method.** [`run.py`](run.py) reads the case core's plan and the board export, and lays ledges in front of the sheet, between its liner's face and the board, along each side wall. The sheet then goes in from the back. [`inputs.toml`](inputs.toml) gives every value and its source.

| Step | How |
|---|---|
| Ledges | A strip along each side wall's inner face, from the liner's face toward the board. It stops wherever a back part, grown by the 0.2 mm clearance, comes within 0.2 mm of its top, and at each side button's wall opening grown by its cap's flange margin. Pieces shorter than 2 mm are left out |
| Bearing | The sheet's least width on a ledge: the ledge's width, less the sheet's edge clearance and position tolerance. It counts only where the sheet lies over a ledge, so the sheet's own holes and notches, and the seat notches, are taken off |
| Stress | The back cover hooks' 273 N bound, taken entirely on that area, against the core resin's yield over a margin of 3 |
| Passage | Anything on the walls behind the sheet (the back cover's seats) gets a notch in the sheet's edge, 0.2 mm clear, so the sheet can go in from the back |
| Reach | The anchors' M2 heads and the speaker box's M1.6, from the back with the sheet in place |
| Stiffness | The sheet between its ledges, as a strip as wide as the preload patch: the net load that closes its 0.2 mm to the board's back parts |
| Rigid stops ([`stops.py`](stops.py)) | Stubs of the core from the side walls over the pocket's edge, as tall as the board-side gap allows, wherever no back part comes below their top; the pack bottoms on them, 0.05 mm short of the sheet. The checks: the net preload (the patch's push less the contacts') inside the stops' polygon with a 3 mm margin, the contacts' working height with every tolerance at its worst, the pack's face in its own layer, and the foam's room left to swell |

**Result** ([`results.md`](results.md)).

- **Retention passes.** Ledges 0.8 mm wide and 0.6 mm deep in z run along both walls. The sheet bears 0.6 mm wide on them. At the hooks' 273 N bound the bearing stress is 5.6 MPa, against a limit of 20.7. The ledges stay 1.05 mm under the board. The liner's face does not move, so the T1-031 stack is unchanged. Five seat notches let the sheet pass. Every screw stays reachable from the back.
- **The sheet alone cannot carry the preload.** The 0.3 mm sheet spanning 58.7 mm closes its 0.2 mm to the board's back parts at 0.07 to 0.11 N of net load. ADR 0006 puts at least five times the contacts' force onto it, and the nearest back parts above the contact window are the inductors L601 and L4401.
- **Rigid stops take it instead.** Four stubs fit: one at each bottom corner of the pocket, beside the bosses H3 and H4, inside the sheet's corner notches, and two on the right wall at y −10.0 and y 35.6, each needing a new notch. The back parts leave no other run of y at the stubs' height: U2502 and U2602 stand at the left wall. The net preload sits 3.97 mm inside their polygon, so the pack bottoms on the core and never on the sheet or the board.
  - Thin arms reaching to the window's edges were rejected: an arm thin enough to pass under the back parts bends by millimetres under one newton. A full-height stub bends 0.022 mm per newton, and the corner stubs join their boss ribs.
- **Contacts and foam.** With the pack on the stops, the contacts work at 2.00 to 2.50 mm (power pads) and 2.20 to 2.70 mm (signal pads), within the 1.6 to 2.8 mm range, whatever the board's thickness. The foam compresses to 0.498 mm at the thickest pack and keeps about 0.3 mm to swell.
- **A pack that bends needs a stated stiffness.** Between the two bottom-corner stubs the pack spans 50.3 mm, and the net preload acts 33.65 mm from the left stub. Along its left edge it runs 63.2 mm beyond the left stub with no stop, which is harmless while nothing pushes there.
  - At ADR 0006's ratio (the patch six times the contacts), the net push is 30 contact forces. To keep 0.05 mm off the sheet, the pack needs 1.25 × 10⁶ N mm² of stiffness across that span per newton of one contact's force. That equals a 50 mm wide steel plate about 1.1 mm thick at 1 N.
  - **Seating instead of a ratio.** A rigid stop bounds the pack's travel toward the board. The foam still has to hold the pack on its stops against its own inertia, because a pack lifting off its contacts cuts the power. The least net push is therefore the pack's mass times the design acceleration, times 1.5:
    - the design acceleration is ETSI EN 300 019-2-7 class 7M3 (portable), 1 000 m/s², 6 ms half sine, performance criterion A (the equipment functions during the test); no T1 or board requirement sets a shock level;
    - the contacts' force adds to the patch's total, not to the net that bends the pack;
    - per newton of net push, the pack needs 4.2 × 10⁴ N mm² (off the sheet) or 8.3 × 10³ (the sheet off the back parts).
  - **The result is a very stiff pack.** The pack's mass is not stated; for 40 to 100 g, the net push is 60 to 150 N. The pack would need the stiffness of a 50 mm wide aluminium plate 2.05 to 2.78 mm thick to stay off the sheet, or 1.20 to 1.62 mm thick counting the sheet's clearance. The patch's total, at 69 to 159 N, stays within the hooks' 273 N.
  - **Patches over the stops (case ADR 0010).** A preload patch over each of the four stops sends the net push straight through the pack into the stubs, with no span. The pack then carries only the six contacts' force (9 N at the placeholder 1.5 N each) between the bottom-corner stubs, within the contacts' 0.10 mm of headroom: 1.9 × 10⁵ N mm², an aluminium plate 0.86 mm thick and 50 mm wide. What it asks for instead is pressure:
    - the stubs bear on 8.0 mm² of the pack's face, 8.6 to 19.9 MPa for 40 to 100 g;
    - the foam needs 0.23 to 0.53 MPa at 0.5 mm of compression with patches 6 mm past each stub, 0.42 to 0.98 MPa at 4 mm and 1.02 to 2.35 MPa at 2 mm.
  - **A third stop cannot go at the terminal end in the core.** A stub at the pocket's bottom edge finds no clear x: the contacts (J702, J703), F701, Q701, the HAT connector J4701, J3401, J4001, C4603 and C804 block it (`stops.terminal_stubs`). The left wall is taken by U2502 and U2602 (above).
  - Still UNVERIFIED, all items of the pack specification: the pack face's bearing at the stubs, a foam that gives the patches' pressure, the pack's bending under its own mass during a shock, the foam's solid height, the stops' and pads' tolerances, the pack's flatness and rigidity, and the pack's least thickness (which sets the foam's least force).

**Run.** `python3 run.py [--check]`; tests: `python3 -m unittest discover -s tests`.
