# The board's slot datum and the side buttons

**Question.** The side buttons' caps act on the EVQ-P7 knobs at the board's edges. The board is located in plane by two dowels: DH1, a round hole, and DH2, a slot, both at y −24.55 ([board ADR 0036](../../../board/docs/adr/0036-two-datum-holes-locate-the-board.md)). The knobs sit about 55 mm above them, where the rotation the slot allows moves the board along x. Can DH2 move somewhere that brings the error at the knobs down to about 0.3 mm, without costing the other points the datum serves?

**Method.** [`run.py`](run.py) uses the case core's datum model (`case/core/cad/datums.py`):

- the pins option's worst-case locator errors;
- the error at a point, e1 + (e1 + e2) h / L;
- the pins' site rules (the pillar clear of back parts, the hole's rings clear of every part, 1 mm from the edge, over the pocket floor).

It keeps DH1 and tries every DH2 site on a 0.5 mm grid, reporting the worst error at each kind of point today and at the best site:

- the four knobs;
- the speaker pads (limit 0.40 mm, ADR 0036);
- the faceplate connector J5301;
- the four anchors (limit 0.169 mm, an M2's radial float in the board's hole and the case's bore);
- the board's corners (limit 0.50 mm, the gap to the side walls).

The best site is the one that keeps the pads, the connector and the anchors within today's error and then has the smallest knob error. If no site keeps them, the best site is the one with the smallest knob error. [`inputs.toml`](inputs.toml) holds the points and the limits.

**Result** ([`results.md`](results.md)).

- **Today.** The knobs' error is 0.57 to 0.67 mm. It is a spread (±), not a shift, and it exceeds the 0.5 mm gap to the walls: at those extremes the board's edge would meet a wall first.
- **Best site.** At its best site (1.95, 36.70), the slot brings the knobs to 0.35 to 0.38 mm. That is still above 0.3, and the speaker pads (0.29 to 0.36), the connector (0.27 to 0.38) and H4 (0.22 to 0.50) get worse. No site keeps them. Moving the slot does not solve the buttons.
- **Anchors and edges** ([`anchors.py`](anchors.py), the same results). Can the located board still take its four M2 screws and stay off the walls? Every point is off its mate by the round datum's clearance, plus the rotation the datums allow times the point's lever, plus the point's and its mate's own position errors. The figures are the makers' published ones ([`inputs.toml`](inputs.toml): the board fab's hole, slot and outline tolerances; the prototype core machined, printed or moulded).
  - **Today, with the published figures:** the anchors are 0.31 to 1.28 mm off against 0.131 mm of float, and the board's edge reaches 0.66 to 1.47 mm toward the 0.5 mm wall gap. Each hole's position alone (board ±0.075, machined core ±0.127 without a drawing) exceeds the float, wherever the datum is. The screws would bind and the edge would meet the walls.
  - **Opening the anchors alone** (2.6 mm board holes) or tightening the core alone does not pass. The datum's rotation over a 53 mm span, levered to the top anchors 66 mm away, dominates.
  - **Passes at worst case** (`diagonal-open-anchors`):
    - the slot moves to the top band on the diagonal, at the site the pins' rules and the anchors' rings leave (87 mm span);
    - every anchor opens to 2.6 mm in the board and the case;
    - the board's holes go to the fab's ±0.05 position class, the slot to ±0.05 and the outline to ±0.1;
    - the core is machined to a drawing (±0.05);
    - the walls are relieved 0.1 mm in the board's band.

    Anchors 0.19 to 0.53 against 0.569; edges 0.23 to 0.51 against 0.6; speaker pads 0.28 to 0.29 against 0.40; the faceplate connector 0.30, better than today's.
  - **What still fails:** a slot at the published ±0.2 routed tolerance fails the anchors, and a moulded core at the published generic tolerance fails everything. Production needs a tuned tool (its measured positions), and the slot needs its tolerance from the fab (UNVERIFIED).

**Run.** `python3 run.py [--check]`; tests: `python3 -m unittest discover -s tests`.
