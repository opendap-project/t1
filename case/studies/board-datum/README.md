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
- **Anchors and corners.** Today's datum leaves the anchors' error at 0.22 to 0.71 mm against the screws' 0.169 mm of float, and the corners at up to 0.74 mm against the 0.5 mm gap. At the worst case the M2 screws at H1 and H2 bind, or pull the board against its dowels, and the board's top corners can meet the walls.
  - This belongs to the datum as it stands, not to the buttons. It is reported for board ADR 0036's owner.

**Run.** `python3 run.py [--check]`; tests: `python3 -m unittest discover -s tests`.
