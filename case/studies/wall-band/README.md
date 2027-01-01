# The wall band under the board

**Question.** Several bodies now share the band between the battery pocket's edge (x ±25.65) and the side walls, under the board. Do they all clear one another, and where must the core yield? The bodies:

- the side-key strips ([case ADR 0009](../../docs/adr/0009-the-side-buttons-are-side-key-flex-strips-set-at-assembly.md)), with their stiffener, flex, switches and lock hardware, on their ribs;
- the pocket floor's sheet and the ledges in front of it, and the pack's stops ([case ADR 0008](../../docs/adr/0008-the-pocket-floor-rests-on-ledges-in-front-and-the-pack-bottoms-on-rigid-stops.md), the [floor-retention study](../floor-retention/README.md));
- the anchor bosses and their ribs;
- the diagonal datum's pillar ([board-datum study](../board-datum/README.md));
- the pack's envelope;
- the board's back parts.

**Method** ([`run.py`](run.py), [`inputs.toml`](inputs.toml)).

- **Sources.** Each body is a set of boxes and cylinders in the case frame:
  - the core's plan gives the bosses, ribs, both datum pillars and the caps' stop lugs;
  - the floor-retention study gives the ledges, the stops and the pack's face;
  - the board export gives the back parts, without the four top-actuated switches the board delta removes;
  - the strips are stated in `inputs.toml`; the core builds their ribs, locks and pin from them (`case/core/interior.toml`).
- **The check.** For every pair of bodies that involves a strip or the datum pillar, the tool takes the least clearance between any two of their solids. It compares that against 0.2 mm, or against the designed contact or gap where two bodies are meant to touch (the sheet on its ledges, the pack on its stops, a strip on its rib, the pillar on the board).
- **The core yields to the strips.** Before the check:
  - each ledge piece is trimmed in y to keep 0.2 mm from every strip solid it would meet;
  - the sheet is notched to the pocket's side of each strip over its span;
  - the floor-retention study's bearing check is rerun on the trimmed ledges.
- **Not covered:** the caps and their openings in the walls, the switches' knobs inside the openings, the wall relief in the board's band (z 3.748 to 4.8, above every strip solid), and tool access during assembly.

**Results** ([`results.md`](results.md)).

- **Every pair clears.** The switches' tops keep 0.2 mm under the board. The strips stay 0.25 mm off the pack's envelope and 0.56 mm off the H1 boss. The diagonal pillar is more than 3 mm from everything but the board it stands on.
- **The core yields in two places:**
  - the sheet is notched at both strips (x ±25.70 to ±29.95 over each strip's span, plus 0.2 mm);
  - the right wall's upper ledge starts 0.26 mm later, at y 34.10.

  The sheet keeps 81.0 mm of ledge length and bears 5.62 MPa against 20.67.
- **The right strip carries one lock, at y 32.4, and a locating pin's slot at y 26.6.** The diode D4101 stands 0.45 mm above the strip's flex there, too low for the lock hardware. The strip runs from y 25.8 to 33.9 so that its lock lies on it.

**Run.** `python3 run.py [--check]`; tests: `python3 -m unittest discover -s tests`.
