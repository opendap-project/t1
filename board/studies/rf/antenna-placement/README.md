# Antenna placement on the top wall

**Question:** where on the top wall does the T1's antenna keep enough bandwidth and efficiency, given the large metal around it? The metal in question is the board's ground planes, the display module's frame and the battery. The study also asks how far the board's copper must stay from the antenna.

Board [ADR 0018](../../../docs/adr/0018-antennas-and-certification-route.md) places the Molex 146153-0050, a flexible dipole of 34.9 × 9.0 mm, on the inside of the top wall, in the 14.2 mm wall area behind the board. Item 5 keeps a provisional 5 mm from metal. The large metal around that area:

- the board's copper reaches y 45.8, 0.5 mm from the wall's plane, just above the area (z 3.75 to 4.8);
- the display module's frame reaches y 42.97, above the board (z 6.1);
- the battery's pouch ends about 7.6 mm from the wall, facing the area over most of its height (z −10.6 to 1.7).

## Model

NEC-2 method of moments (PyNEC 2.4.1, pinned in `uv.lock`), with the stand-in antennas and bands of [`../antenna-metal/`](../antenna-metal/README.md):

- **Stand-in antennas:** a resonant strip dipole per band, and for 2.4 GHz a meander dipole in the Molex outline. Each lies flat on the wall (y 46.2) with its long axis along x. At each position, the study retunes it to resonate at the band's centre, which is what the in-case tuning does.
- **The metal, as wire-grid plates** (wire radius from the equal-area rule):
  - the board ground, full size, at mid-thickness; its top edge is pulled back from y 45.8 by the swept amount;
  - the display frame, at the module's back face;
  - the battery, as a closed box.
  - Each carries its conductivity. The display frame's material and the battery's width are **UNVERIFIED** (`inputs.toml` cites every value).
- **Results at each position:**
  - the radiation resistance;
  - the Q, from the reactance slope;
  - the metal's ohmic loss;
  - whether the antenna still covers its band at VSWR 2 once retuned, which holds when its Q in place is at most the band's highest Q: 20.7 at 2.4 GHz, 5.6 at 5 GHz. VSWR 3 is shown for reference (33.8 and 9.1).
- **Convergence.** At one position (the meander, z −3.5, no pullback), refining the board grid from 4 to 3 to 2.5 mm moves the Q from 133 to 130 to 127, so the Q has converged. The loss moves from 0.71 to 0.31 to 0.26 dB, so the loss figures are upper estimates. The verdicts rest on the Q.

## Run

```sh
nice uv run --project board/studies/rf/antenna-placement python board/studies/rf/antenna-placement/placement.py
uv run --project board/studies/rf/antenna-placement python -m unittest discover -s board/studies/rf/antenna-placement/tests
```

It runs single-threaded for about 12 minutes and writes `results/matrix.md`, which git ignores.

## Result (2026-12-31; rerun 2027-01-01 at stack-up v4)

The board at stack-up v4 (1.052 mm thick, its front still at 4.8) moves the board-ground plate from z 4.28 to 4.274. Rerun on 2027-01-01 with it, every verdict is unchanged, and the Q values of the table below move by 0.3 % at most (dipole worst 75.9 → 76.1, meander worst 205 → 206, meander best 76.2 → 76.3; the rest equal).

**No swept position covers either band at VSWR 2.** Retuned in place, the metal raises the stand-ins' Q by 3 to 24 times:

| Stand-in (free-space Q) | Best swept position: antenna at the bottom of the wall (z −6.1), copper pulled back 6 mm | Worst: antenna under the board (z −1.0), no pullback | Band's highest Q (VSWR 2 / 3) |
|---|---|---|---|
| 2.4 GHz dipole (4.1) | Q 38.7 (×9.4) | Q 75.9 (×18) | 20.7 / 33.8 |
| 2.4 GHz meander (8.6) | Q 76.2 (×8.8) | Q 205 (×24) | 20.7 / 33.8 |
| 5 GHz dipole (2.8) | Q 8.7 (×3.1) | Q 19.0 (×6.7) | 5.6 / 9.1 |

- **All three pieces of metal matter, and about equally.** At z −3.5 with no pullback, the meander's Q in place is 133. With each piece alone it is 53 (board ground), 33 (display frame) and 58 (battery). The antenna sits in a niche with metal on three sides: the board and the display above it, the battery in front of it.
- **What helps:**
  - lowering the antenna on the wall, away from the board, halves the Q;
  - pulling the board's copper back from the top edge lowers it by a further 7–50 % (most at the top of the wall).
  - Neither brings the 2.4 GHz band within VSWR 2. The 5 GHz band reaches the VSWR-3 reference at the best position.
- **The ohmic loss stays small** (upper estimates of 0.03 to 2.4 dB, most under 1 dB). The cost of the metal is bandwidth: after retuning, the band's edges fall out of the match. Without matching, the stand-ins' radiation resistance drops from 33–75 Ω to 1–32 Ω in place.

## What it means

- **Placement rule within the top wall:** the antenna as low on the wall as the area allows (its edge against the back cover's inner face). The board's copper is pulled back from the top edge over the antenna's length as far as the top band's parts allow. These are the best of the sweep, not a pass.
- **The 5 mm of ADR 0018 item 5 does not describe this case.** At the best position the board ground's edge is 9.0–11.4 mm from the antenna and the battery 7.6 mm, both beyond 5 mm, yet the Q still rises nine-fold at 2.4 GHz. A distance alone is not the rule: what matters is how much metal surrounds the antenna, and on how many sides.
- **Before the prototype order, measure the real antenna in a mock-up of the top end.** The mock-up is the 146153-0050 on a wall, with a ground plate in the board's place, a battery dummy and a display frame. The measurements are return loss over both bands and efficiency. The stand-ins are not the Molex antenna: its real Q, and how much it depends on the metal, are **UNVERIFIED**.
- **If the measurement confirms the model**, the routes lie outside this study. They are owner-level, because they touch the antenna type and its certification (ADR 0018 item 3):
  - an antenna that uses the board ground as its counterpart instead of fighting it: the case-antenna branch the board already holds (PCB-R-08 to R-13) or a board-edge antenna, either a new antenna type under Murata's certification;
  - more clearance from the battery, which costs battery capacity (T1-009).

## Limits

- **Stand-in antennas**, not the Molex antenna's geometry, and the antenna is fed at its centre, with no cable.
- **The plastic is not modelled.** The case's dielectric lowers the resonance and usually raises the Q further.
- **The metal's connections are not modelled.** The board ground and the battery are separate floating bodies, whereas in the product they connect through the battery's leads.
- **The display frame's material and extent, and the battery's width, are UNVERIFIED.**
- **The sweep covers the wall's centre in x** and three heights. The 34.9 mm antenna cannot leave the metal's x span.
