<!--
SPDX-FileCopyrightText: 2027 The OpenDAP Project
SPDX-License-Identifier: CC-BY-SA-4.0
-->

# How the side-key strips connect to the board

The side buttons' switches sit on two flex strips on the core's wall ribs, under the board ([ADR 0009](../../docs/adr/0009-the-side-buttons-are-side-key-flex-strips-set-at-assembly.md)). Once the board is in, nothing between the strips and the board's back can be reached from the front. `run.py` puts four ways of connecting the strips, and of setting and locking them, on one matrix, and keeps the one that fits and can be assembled.

`run.py` reads [`inputs.toml`](inputs.toml), the case core's plan, the board export (its back parts and the display footprint) and the [wall-band study](../wall-band/)'s strips, and writes [`results.md`](results.md). `python3 run.py --check` fails if the results are stale; the pre-commit hook runs it with the tests.

## Options

- **The FH35C-9S on the board's back, the tails mated on the bench.** Board and strips go into the core together, each strip onto its rib. Each strip is then set and locked from the back through the pocket floor's notches, once the board is screwed and before the speaker box and the pack: an M1.6 screw from under the rib, through a slot in the rib, into the strip's nut, a tapped plate reflowed on the strip ([side-key-nut study](../side-key-nut/)). `run.py` checks the driver's column from the back cover's plane to each rib, and the screw's stack (tip under the board, thread in the nut).
- **The FH35C on the board's front, the tail up through a board slot.** The tail turns twice at the flex's least radius outside the display footprint: `run.py` checks that turn against the board's edge band.
- **AVX 9258 spring contacts on the board's back, gold pads on the strips.** The low type (deflected height 1.00 to 1.80 mm) spans the 1.55 mm gap; `run.py` looks for a column of lands along each strip's band clear of every back part, stop and lock.
- **Smaller spring contacts or pogo pins.** No dimensions were read for a smaller family, so this row stays open.

## Results

- **Kept: the FH35C on the board's back, the tails mated on the bench, the strips set and locked from the back.** The locks move inboard to x ±27.5, clear of the back cover's seats at the wall; the rib is deepened to 1.5 mm under each lock, so a 3 mm screw's tip stays 0.25 mm under the board at the longest tolerance, with 0.80 mm of thread in the nut at the shortest. The board changes only by K1.
- **The front connector does not fit.** The tail's turn needs x 30.64 from the display footprint's edge; the board ends at 29.55.
- **Spring contacts do not fit.** A 7.0 mm land fits two contacts on the left, where four are needed, and none on the right: the band is crowded with back parts and the wall-band study's locks.

## Open

- The screw's length tolerance: ISO 4759-1 not read (UNVERIFIED).
- A smaller spring family could reopen the spring option; none was read.
