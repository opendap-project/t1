# The speaker box's screw

**Question.** Which length, and which tightening torque, for the one ISO 7045 M1.6 pan-head screw that holds the speaker box in the core ([case ADR 0004](../../docs/adr/0004-the-speaker-box-closed-by-its-module-board.md) item 3)? The ADR fixes the screw's size and its thread (tapped M1.6 in the PC core at low scale, a threaded insert at high scale), not its length or torque.

**Method.** The touch faceplate's anchor-joint method ([faceplate ADR 0003](../../../faceplates/touch/docs/adr/0003-the-frame-is-glass-filled-polycarbonate.md)), applied by [`run.py`](run.py) to [`inputs.toml`](inputs.toml):

| Step | How |
|---|---|
| Length | For each ISO 7045 length, the tip's range from the head's seat on the ear (the ear's height and the length's js15, root-sum-square); the length is usable when its highest tip stays 0.1 mm under the blind hole's bottom, and its engagement counts only the hole's full threads (the depth less two pitches a bottoming tap leaves) |
| Strength | The forces at which the internal thread strips (shear at the major diameter, 0.6 × the material's strength), the screw's thread strips (at the minor diameter), the screw yields (Rp0.2 × its stress area) and the head's seat on the PC ear yields (the annulus between the head and the clearance hole) |
| Torque | T = K F d with K 0.2; the specified torque's upper end is the first failure's torque over the margin of 3 (ADR 0003), its lower end 75 % of it (a design choice: a driver's setting band) |
| Hold | The clamp at the lower end against the two spring pins' load, which pushes the box toward the back cover, with the same margin |

The material values are typical ones (**UNVERIFIED**), as in the anchor-joint study.

**Result** ([`results.md`](results.md)).

- **Low scale, tapped PC.** The 3 mm screw gives 0.794 mm of shortest engagement, and the 4 mm screw would bottom in the hole. The PC thread strips first, at 0.042 N m, so the specified torque is **0.009 to 0.013 N m**. Its clamp (28 N) holds the pins' 3 N nine times over.
  - A stripped PC thread is not a benign failure, unlike the anchors' seat. Whether a torque driver sets 0.01 N m, and how many re-tightenings the tapped PC takes, are **UNVERIFIED**.
- **Brass insert in the present lug: fails.** The lug is 2.0 mm thick and 3.8 mm wide. The shortest catalogue M1.6 heat-set insert found, RAF M16X115H, is 3.28 mm long, needs a 3.0 mm hole, and asks for a 6.25 mm boss.
- **Heat-set insert in a boss (the design at both scales).** The lug grows into a 6.25 mm round boss toward the board. Its top stays 0.2 mm under the lowest back part over it, and the core's build checks that.
  - The hole is 0.5 mm deeper than the insert. An M1.6 × 5 screw engages 2.755 mm at least.
  - The first failure moves to the head's seat on the PC ear, at 0.109 N m. That failure is benign: the head sinks and nothing strips. The specified torque becomes **0.026 to 0.036 N m**.
  - The insert's pull-out and torque-out in PC are not stated on its sheet (**UNVERIFIED**).
  - The insert goes in by a soldering-iron tip at low scale and by a heat-staking press at high scale.

**Run.** `python3 run.py [--check]`; tests: `python3 -m unittest discover -s tests`.
