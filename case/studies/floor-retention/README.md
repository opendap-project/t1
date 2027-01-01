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
  - At a seating ratio of 1.5, it needs 1.25 × 10⁵ N mm², or 2.5 × 10⁴ if the sheet's own 0.2 mm clearance counts too.
  - The pack specification states this stiffness over the 50.3 mm span. Once rigid stops take the excess, the ratio can drop to what seating needs.
  - Still UNVERIFIED, all items of the pack specification: the foam's solid height, the stops' and pads' tolerances, the pack's flatness and rigidity, and the pack's least thickness (which sets the foam's least force).

**Run.** `python3 run.py [--check]`; tests: `python3 -m unittest discover -s tests`.
