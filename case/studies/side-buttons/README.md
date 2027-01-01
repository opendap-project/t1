# The side buttons' press stack

**Question.** Each edge's EVQ-P7 switches sit on a side-key flex strip located by the wall and set at assembly. How is the strip's position set so that no button rests preloaded, the Action button travels deeper (T1-022), and a hard press never reaches the switch beyond its 30 N push strength? And what holds the set position for 100,000 presses?

**Method.** [`run.py`](run.py) evaluates each setting strategy for the Action button and for the others. For each, it computes:

- the dead travel at rest;
- whether the switch closes before the cap reaches its inward stop;
- where a hard press goes.

It then sizes the lock against the load the strips carry, and the slots against the range the set position falls in. [`inputs.toml`](inputs.toml) gives every value and its source. The switch's closing point within its 0.2 mm travel is not stated, so every strategy is checked from half the travel to all of it.

**Result** ([`results.md`](results.md)).

- **Setting at rest with a shim fails.** The gap is exact (0.02 to 0.08 mm), but the cap's stop cannot be placed both after the switch closes and before it bottoms: the window is narrower than the stop's tolerance. With a rigid strip, a hard press then goes through the switch.
- **Setting to the switch's closing at the stop fails** while the closing point is unknown. Past it, the switch may already be bottomed, and the set would crush it.
- **Setting by force at the stop passes.** The cap is held on its inward stop. The strip is pushed until the bottomed switch pushes back with twice its operating force (4.4 N Action, 3.2 N the others), then locked.
  - At rest, the dead travel is 0.30 to 0.50 mm for Action and 0.05 to 0.25 mm for the others. Only the cap's free-travel tolerance remains in it: the knob's ±0.2, the switch's placement and the core's tolerances are taken out by the set.
  - Every press ends on the cap's stop with at most the set force on the switch.
- **Slots.** The set position falls within ±0.45 mm at worst case (RSS ±0.25), so the rib's slots are 2.6 mm long for the M1.6 screw.
- **The lock is an M1.6 PH0 screw driven from the back into a nut on the strip: two on each strip.** It clamps the rib between its head and the stiffener. The left pair's clamp holds 31.2 N along the press axis against 7.6 N (Action and a volume key on their stops at once); the right pair holds 31.2 N against 3.2 N.
  - A thread-forming screw into a core boss holds as much, but its head sits on the strip under the board and cannot be reached once the board is in ([side-key-link study](../side-key-link/)).
  - The strip's adhesive, a heat stake or a UV tack carry no cited capacity: the slot runs along the press axis, so a stake holds by friction only, and no adhesive product has been chosen.

  The screw also reworks cleanly: loosen from the back, re-set, tighten, with the flex untouched.
- **The screw threads into a tapped plate reflowed on the strip.** A 0.3 mm stiffener cannot hold M1.6 threads, and the 0.5 mm the fab allows holds 1.4 threads, under the 0.8 mm least engagement. The nearest catalogue SMT nut (Würth Elektronik WA-SMSI 9774010633R, 3.3 mm across on a 4.0 mm land) does not fit the strips, widened or not ([side-key-nut study](../side-key-nut/)). So the nut is a brass plate made to a drawing ([`case/strip-nut`](../../strip-nut/)): 2.6 mm square, 1.0 mm thick, tapped M1.6, tin over nickel, reflowed on the strip's present lock land with the switches. The screw's tension presses it onto the flex and the steel, so the solder only holds it in place.
  - Alternates: the same plate in stainless, bonded on before the switches, then an SMT stud with a nut from the back (a second tool).
  - Rejected: an extruded collar (the fab makes flat stiffeners only), a clinch or weld nut (too thin a sheet; heat into the laminated flex), a brass insert in the rib (its head sits under the board).
- **UNVERIFIED:**
  - the closing point;
  - the screw's clamp factors and PC's relaxation;
  - the strip nut's plating thicknesses (not chosen);
  - the cap's and the core's drawing tolerances;
  - the switch's placement on the strip.

  The prototype measures the set force, the slip under repeated presses at the stop, and the dead travel.

**Run.** `python3 run.py [--check]`; tests: `python3 -m unittest discover -s tests`.
