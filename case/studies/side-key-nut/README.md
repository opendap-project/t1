<!--
SPDX-FileCopyrightText: 2027 The OpenDAP Project
SPDX-License-Identifier: CC-BY-SA-4.0
-->

# The side-key strips' nut

Each side-key strip is locked by two M1.6 screws driven from the back into a nut on the strip ([ADR 0009](../../docs/adr/0009-the-side-buttons-are-side-key-flex-strips-set-at-assembly.md) item 6). The strips' band has one nut envelope: 2.6 mm square on a 2.6 mm land ([wall-band study](../wall-band/)). No catalogue SMT M1.6 nut is that small. The nearest one is the Würth Elektronik WA-SMSI 9774010633R: M1.6, 1.0 ±0.1 mm high, a 3.3 mm body on a 4.0 mm land with a 2.1 mm hole, reflow to J-STD-020 (260 °C class), MSL 1, tape and reel; a 1.9 × 0.7 mm spigot below its body enters the hole (datasheet rev 001.000). `run.py` tries each way of carrying a nut, in order of preference, and keeps the first that passes.

`run.py` reads [`inputs.toml`](inputs.toml) and places each option's part on the strips by the wall-band study's rules:

- The lock sits across the strip, either where the [side-key-link study](../side-key-link/) put it (|x| 27.5) or centred.
- Each lock moves out along the strip until its land keeps the hole-to-copper gap from the end switch's lands. A lock never moves in.
- Each strip's end lies past its outermost lock by the land's half plus copper to edge.

It then runs the wall-band study's checks on that placement: every body in the band, the lands, and the ledges' bearing. It also runs the side-key-link study's driver columns. A widened option gets extra checks: at each lock the strip grows inboard far enough to carry the land, and each such ear is checked against every body that does not yield to the strips. It writes [`results.md`](results.md). `python3 run.py --check` fails if the results are stale; the pre-commit hook runs it with the tests.

## Options, in the order tried

1. **The SMT nut on its datasheet land, the strip widened at each lock.** This is the preferred option: a reflowed catalogue part, with good DFM at both scales.
2. **The same nut without widening.** The lock is centred across the strip, its land is cut across to the strip's copper width (the body still stands wholly on copper), and each lock moves clear of the switches' lands.
3. **A tapped plate made to a drawing**, 2.6 mm square and 1.0 mm thick, on the strips' present land.

## Results

- **Widened: fails.** The strips run beside the battery pocket (|x| 25.65 from y −28.55 to 38.55). Every lock lies inside that span, and the stiffener passes 0.044 mm above the pack's face, so no ear can reach inboard. The band from the pocket's clearance to the wall is 4.0 mm wide; the land needs 4.6. The body also meets the H1 boss (upper left), the diode D4101 (lower right) and the pack's stop (upper right).
- **Both Würth options also need the rib changed:** its 1.9 × 0.7 mm spigot below the body stands 0.244 mm past the strip's steel (0.456 mm of flex and steel), into a rib slot only 1.7 mm wide. Each lock would need the slot widened or a 0.25 mm relief. `run.py` does not model this; each option fails on the band first.
- **Within the strip: fails.** The land cut to the strip's 3.35 mm of copper carries the body. But the 4.0 mm land pushes each end lock 0.7 mm farther from its switch. The upper left lock then meets the H1 boss, and the upper right strip end meets the pack's stop, its driver's column a back-cover seat. Moving those locks farther out only closes on the same boss and stop. The lower right lock meets D4101.
- **Kept: the tapped plate.** It fits the present envelope and land, so the strips, the ribs and the core do not change. It is made to a drawing in [`case/strip-nut`](../../strip-nut/): brass, tin over nickel, reflowed with the switches.

## Open

- The Würth datasheet values are as read for the strips' component. The plate's plating thicknesses are not chosen (UNVERIFIED).

**Run.** `python3 run.py [--check]`; tests: `python3 -m unittest discover -s tests`.
