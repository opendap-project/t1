# The faceplate's location in plane

**Question.** What locates the faceplate in x, y and rotation? The faceplate interface leaves its alignment features to the case (§8). The four M2 screws only clamp: each floats in the board's and the case's 2.7 mm bores. The answer sets two things the user sees: the gap between the faceplate's edge and the core's walls, and where the picture sits in the body.

**Options.**

- **(a)** The faceplate's edge is located by the core's front opening, a sliding fit all round.
- **(b)** Two steel pins go from the core through the board into the frame.
- **(c)** The H3 and H4 sleeves get spigots into the board's anchor holes.
- **(d)** Two posts are moulded on the core, each on a shelf from the top or bottom wall at the seat, into a hole and a slot in the frame's ring.
- **(e)** Three grooves in the core's walls, open to the front, take three tabs on the frame's edge: the top and bottom ones set x and the rotation, the right one sets y.

**Method.** [`run.py`](run.py) stacks each option's errors as a rigid body located by a round locator and a second one that takes the rotation (or, for the grooves, two that take the direction across their line and a third that takes the direction along it). Across the line, each locator's error is interpolated along it; along the line, the locator that sets that direction applies, plus the rotation times the distance from it. It also checks the board's insertion: the board enters from the front after the core is prepared, so a locator standing over its outline needs a notch in the board. To that it adds the frame's feature from the locator to the edge and the wall's own place.

It computes two things, worst case and root-sum-square:

- the visible gap's spread at the faceplate's edge near each corner and mid-wall;
- the active area's centre against the body's centre, in all and from the location alone.

Both scales are stacked: the prototype (core and frame machined to a drawing) and production (moulded, at a moulding service's published ±0.08 + 0.002 mm/mm). The display's own terms come from the Focus LCDs E35GH-I-MW800-CB drawing (rev 1.0, p. 3): the module ±0.2, and the active area 2.75 from each side and 2.20 from the edge opposite the FPC. It also finds, per option, the feature tolerance with which it passes, and chooses among the buildable ones the option with the fewest new parts and no board change.

The criteria are design choices, since no requirement states a faceplate gap; the industrial design confirms them on the first parts:

- the edge never rests on a wall;
- the gap's spread stays within ±0.15 (RSS);
- the location moves the picture by at most ±0.15 (RSS).

**Result** ([`results.md`](results.md)).

- **(a)** The edge rests on a wall by construction: one side has no gap and the other the whole clearance.
- **(c)** The sleeves carry the board's own error at H3 and H4 (0.19 and 0.43 worst, board-datum study) into the faceplate, levered over a 53 mm span. It fails at any feature tolerance.
- **(d)** The posts and their shelves stand over the board's outline (it reaches y ±45.8, 0.5 mm off the walls), and the board goes in from the front after them: they need a notch in the board at each.
- **(b), (d) and (e)** pass when their critical dimensions hold a tolerance a drawing can give: (d) and (e) need ±0.045 on their features, (b) ±0.065. None passes at the published moulding figure (±0.08 + 0.002 mm/mm), so their features become critical dimensions. An option is buildable when it needs no less than ±0.03 (**UNVERIFIED**, a design assumption the machinist's and the moulder's quotes confirm).
- **Chosen: (e), the wall grooves.** It needs no new part and changes nothing in the board: the grooves are recesses, so the board passes them. It puts the faceplate's datum in the walls that frame it.
  - **Sites.** The top and bottom grooves are at x 18.0, east of the faceplate flex's head and foot. The right one is at y 0; the flex's arm runs along the left wall. Above z 5.4 the walls carry no other feature there.
  - **Geometry** (derived in `run.py` from the worst shift of a tab normal to its wall, ±0.26). Each groove is 1.6 mm wide and 0.72 deep, from the front rim down to z 6.3, leaving 0.48 of the 1.2 mm wall over its 1.6 mm width. Each tab is 1.5 mm wide, at z 6.4 to 7.6, and reaches 0.79 past the frame's edge: the 0.43 gap and 0.36 into the groove. So a tab never leaves its groove and never bottoms in it. The thin section behind a groove is short; whether the moulder fills it cleanly is **UNVERIFIED** (the first shots).
  - **Tolerance.** The grooves, the walls near them and the frame's tabs and edges are critical dimensions at ±0.045 (machined to the drawing; moulded with the tool tuned on the first shots, **UNVERIFIED** until then).
  - **Result at that tolerance.** The gap spreads ±0.145 (RSS), ±0.38 worst, about a nominal 0.43 mm. The location moves the picture ±0.13 (RSS).
  - **Fallback.** If that tolerance cannot be held, (b) is the fallback: ±0.065, with two pins, two board holes and two pillars.
- **The picture against a printed window** on the faceplate's lens depends on the display's own terms, not on the location: its active area (±0.3, the drawing's general tolerance, **UNVERIFIED** that it applies) and its float in the frame's pocket. The active area's centre sits 2.55 mm above the module's, at y 4.05 in the body, since the FPC's margin is the wider.

**Files.** [`inputs.toml`](inputs.toml) holds the geometry, the processes, the criteria and the options. [`run.py`](run.py) writes [`results.md`](results.md) (`--check` in pre-commit). [`tests/`](tests/) checks the rigid-body stack, the edge option's contact, the board's insertion, the choice, and that the results are current.
