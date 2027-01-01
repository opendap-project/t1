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

**Result** ([`results.md`](results.md)).

- **Retention passes.** Ledges 0.8 mm wide and 0.6 mm deep in z run along both walls. The sheet bears 0.6 mm wide on them. At the hooks' 273 N bound the bearing stress is 5.6 MPa, against a limit of 20.7. The ledges stay 1.05 mm under the board. The liner's face does not move, so the T1-031 stack is unchanged. Five seat notches let the sheet pass. Every screw stays reachable from the back.
- **Stiffness fails, whatever holds the sheet.** The 0.3 mm sheet spanning 58.7 mm closes its 0.2 mm to the board's back parts at 0.07 to 0.11 N of net load. ADR 0006 sets the preload patch above six times the contacts' force, so at least five times that force reaches the sheet. The sheet would pass it to the back parts above the contact window. The nearest are the inductors L601 and L4401, 1.5 mm tall. The preload's path has to be decided before the floor is rebuilt.

**Run.** `python3 run.py [--check]`; tests: `python3 -m unittest discover -s tests`.
