# The faceplate's location in plane

**Question.** What locates the faceplate in x, y and rotation? The faceplate interface leaves its alignment features to the case (§8). The four M2 screws only clamp: each floats in the board's and the case's 2.7 mm bores. The answer sets two things the user sees: the gap between the faceplate's edge and the core's walls, and where the picture sits in the body.

**Options.**

- **(a)** The faceplate's edge is located by the core's front opening, a sliding fit all round.
- **(b)** Two steel pins go from the core through the board into the frame.
- **(c)** The H3 and H4 sleeves get spigots into the board's anchor holes.
- **(d)** Two posts are moulded on the core, each on a shelf from the top or bottom wall at the seat, into a hole and a slot in the frame's ring.
- **(e)** Three grooves in the core's walls, open to the front, take three tabs on the frame's edge: the top and bottom ones set x and the rotation, the right one sets y.
- **(f)** Six pads on the core's walls below the lens; the frame's edge is a sliding fit between opposite pads.

**Method.** [`run.py`](run.py) stacks each option's errors as a rigid body located by a round locator and a second one that takes the rotation (or, for the grooves, two that take the direction across their line and a third that takes the direction along it). Across the line, each locator's error is interpolated along it; along the line, the locator that sets that direction applies, plus the rotation times the distance from it. For a fit, the frame floats half the fit's clearance and turns by the side pads' clearance over their span.

It computes two things, worst case and root-sum-square:

- the visible gap's spread at the faceplate's edge near each corner and mid-wall;
- the active area's centre against the body's centre, in all and from the location alone.

Both scales are stacked: the prototype (core and frame machined to a drawing) and production (moulded, at a moulding service's published ±0.08 + 0.002 mm/mm). The display's own terms come from the Focus LCDs E35GH-I-MW800-CB drawing (rev 1.0, p. 3): the module ±0.2, and the active area 2.75 from each side and 2.20 from the edge opposite the FPC. It also finds, per option, the feature tolerance with which it passes. Then it checks what each option takes to build, at production with that tolerance:

- **Insertion.** The board goes in from the front after the core is prepared, with 0.5 mm to the walls and its routed outline ±0.2. A locator standing over its outline needs a notch in the board.
- **Wall.** Nothing leaves less of the 1.2 mm wall than 0.6 mm, the thinnest skin the core is built with (the side keys' caps and the membrane pocket).
- **Rim.** Nothing opens the visible seam at the front rim.
- **Shock.** T1-093's 7M3, 1 000 m/s², on one locator. No faceplate mass is recorded, so the load is bounded by the faceplate's zone filled with glass: 89 N. The stress is held under the material's typical yield over 1.5 (**UNVERIFIED** yields).

Among the options that pass the stack at a holdable tolerance and every build check, it chooses the one with the fewest new parts and no board change.

The criteria are design choices, since no requirement states a faceplate gap; the industrial design confirms them on the first parts:

- the edge never rests on a wall;
- the gap's spread stays within ±0.15 (RSS);
- the location moves the picture by at most ±0.15 (RSS).

**Result** ([`results.md`](results.md)).

- **(a)** The edge rests on a wall by construction: one side has no gap and the other the whole clearance.
- **(c)** The sleeves carry the board's own error at H3 and H4 (0.19 and 0.43 worst, board-datum study) into the faceplate, levered over a 53 mm span. It fails at any feature tolerance.
- **(d)** The posts and their shelves stand over the board's outline (it reaches y ±45.8, 0.5 mm off the walls), so the board would need a notch at each. A Ø1.2 post also bends past the core's yield under the shock bound.
- **(e)** The grooves pass the stack at ±0.045 but fail to build. A tab's tip varies by its worst shift normal to the wall (±0.26) plus its reach's and the groove's depth tolerances. So a groove that keeps the tab engaged and off its floor is 0.85 deep and leaves 0.35 of the wall, under 0.6. Open to the front, each groove also widens the visible seam to 1.28 at the rim. And a 1.5 × 1.2 tab bends to 130 MPa under the shock bound.
- **(b)** Pins through the board pass at ±0.065, with two pins, two board holes and two pillars.
- **Chosen: (f), the fit pads.** They pass at ±0.05 on their features, with no new part and no change to the board. The wall stays whole and nothing shows at the rim, and the shock bears on a pad in compression: 21 MPa under the bound, against 41.
  - **Sites.** Six pads 3.0 mm long and 0.2 off the walls, at z 6.6 to 8.0, under the lens. Two are on each side wall at y ±30 (x and the rotation), and one on the top and bottom walls at x 19.0 (y), 0.8 clear of the faceplate flex's head and foot in plan. All are clear of the corners, where a drop lands. They stand 0.3 above the flex's bare arm at the seat.
  - **Insertion.** The board passes them with 0.05 at the worst.
  - **Fit.** The frame's edge, below the lens, carries lands that reach 0.22 past it to the pads: the 0.44 nominal gap, less the pad and half the 0.05 fit. The fit's clearance is 0.25 at the largest.
  - **The fit can close.** At ±0.05 on the cavity, both pads and the frame's width between its lands, the least clearance is −0.15 at the worst and −0.05 at −3σ (RSS): a press fit. Opening the nominal does not fit the budgets: at 0.1 the gap spreads ±0.18 (RSS). So each land is compliant: a cantilever 6.0 mm long and 0.5 thick along the frame's edge, with a 0.2 mm slot behind it. At the worst interference, taken on one land, it bends 0.15 with 0.11 N at a 0.31 % strain. Bottomed in its slot, in a shock, it strains 0.42 %, under a 0.5 % design limit, the low end of PC's typical crazing strain (**UNVERIFIED**: the grade's data sheet). Past the slot it bears in compression. So the faceplate seats by hand, the lands' spring under 0.2 N.
  - **Tolerance.** The pads, the walls near them and the frame's lands and edges are critical dimensions at ±0.05 (machined to the drawing; moulded with the tool tuned on the first shots, **UNVERIFIED** until then).
  - **Result at that tolerance.** The gap spreads ±0.144 (RSS), ±0.39 worst, about a nominal 0.44 mm. The location moves the picture ±0.10 (RSS).
  - **Fallback.** If that tolerance cannot be held, (b) is the fallback.
- **The picture against a printed window** on the faceplate's lens depends on the display's own terms, not on the location: its active area (±0.3, the drawing's general tolerance, **UNVERIFIED** that it applies) and its place in the frame's pocket. The frame's fingers push the module against the two walls its active area is dimensioned from (touch faceplate frame, `[display]`), so only those walls' ±0.05 counts: with the location, the frame moves the picture ±0.115 RSS, where a floating module would make it ±0.27. The active area's centre sits 2.55 mm above the module's, at y 4.05 in the body, since the FPC's margin is the wider.

**Files.** [`inputs.toml`](inputs.toml) holds the geometry, the processes, the criteria and the options. [`run.py`](run.py) writes [`results.md`](results.md) (`--check` in pre-commit). [`tests/`](tests/) checks the rigid-body and fit stacks, the edge option's contact, the build checks, the choice, and that the results are current.
