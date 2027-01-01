# The T1's whole-device thermal model

**Question.** How hot do the T1's accessible faces and its internal air get in steady state? What dissipation does the closed body hold within the IEC 62368-1 TS1 touch limits (T1-083)? And what internal air temperature should board-level checks take in place of an assumed one?

**Method.** [`network.py`](network.py) builds a steady-state thermal network from the [envelope record](../../../../product/records/envelope.toml), the [case core's data](../../../../case/core/core.toml) and [`model.toml`](model.toml). tools' engine (`sim/thermal.py`, at the release `board/component.toml` pins) solves it.

- **Nodes.** These are face and part averages:
  - the board;
  - the display stack's back face, and the lens's outer face ("front");
  - the pocket floor;
  - the battery pack;
  - the back cover;
  - the core's walls ("shell");
  - the ambient air at 25 °C (evaluation v5-08).
- **Paths.**
  - Board to display: the 1.3 mm display-to-board air gap.
  - Board to pocket floor: the 1.648 mm back-component air gap, plus the four PC bosses. The floor is an aluminium sheet, 0.3 mm thick ([case ADR 0007](../../../../case/docs/adr/0007-the-pocket-floor-is-an-aluminium-sheet.md)), and spreads heat along its plane to the walls.
  - Board to walls: the 0.5 mm edge gap.
  - Display to lens: through the 6.4 mm display stack.
  - Pocket floor to pack: an air film.
  - Pack to back cover: the foam preload pad (board ADR 0020 item 2).
  - Pack to walls: the air beside the pack.
  - Outer faces to the ambient: natural convection and radiation.
- **Air gaps.** They are still air, with conduction and radiation between their faces. These gaps are a few millimetres thick, so the Rayleigh number stays below the onset of convection.
- **Poses.** "Held" has every face vertical in still air. "Table" lies on its back cover on an insulating surface, with the front facing up. In that pose the back cover's outer face neither convects nor radiates.
- **Scenarios** (`model.toml`, with the basis of every term):
  - playback with the screen off, from the power tree's §4.9 upper estimate;
  - playback with the screen on, on the balanced output;
  - T1-083's worst case: 15 W charging, full-scale headphone output, a HAT at its full budget, Wi-Fi transmitting, and the screen on. Only the losses inside the body count; the power the HAT and the headphones take leaves it. That is 7.95 W into the body: the charger at 96 % efficiency (BQ25798, SLUSDV2C Figure 6-4, typical) 0.60 W, 3.5 W in the headphone stage, Wi-Fi 1.49 W, the SoC 0.8 W, the HAT path 0.69 W, the power path 0.28 W, the pre-regulator 0.11 W, audio support 0.18 W and the screen 0.30 W.
- **Air at the RK809.** This is the mean temperature of the board and the pocket floor: the back-component gap, where U1101 sits, has a linear profile.
- **Budget.** The factor on the worst case's heat sources that brings the hottest accessible face to TS1 less the 4 °C margin: the sustained dissipation the body holds. It assumes the governor scales every source by the same factor. The model reports the air at the RK809 at that point.
- **Sweep.** The budget is recomputed with each UNVERIFIED input at the ends of its range: the display stack's conductivity, the foam's conductivity and thickness, the PC's and the floor sheet's conductivity, the pack-to-floor film and the emissivity.
- **Governor.** Each on-board sensor's node (board NTC: the pocket floor; pack NTC: the battery; the SoC's TSADC: the board, a lower bound) at the budget, over both poses and the sweep: the lowest reading is the threshold at which the governor holds the dissipation.
- **Bound.** Every outer face at one temperature (perfect spreading, held). No internal design does better.

**Limits.**

- TS1 is 48 °C for metal and plastic touched for more than 1 min. The source is UL Japan's technical brief on touch temperature, which abridges Table 42 of IEC 62368-1. The standard itself was not read; later editions' rows for parts held for hours are **UNVERIFIED** and may be lower.
- The nodes are averages, so a hot spot sits above its face's node: that is why the margin is at least 3 °C. It is 4 °C so the hardware backstop's worst-case trip fits between the governed limit and TS1 ([board ADR 0037](../../../docs/adr/0037-a-hardware-thermal-backstop.md), [backstop sizing](../backstop/README.md)).
- The heat sources are estimates from the power tree (**UNVERIFIED** until measured), and so are the material values (`model.toml`).
- The basic back cover is modelled. A HAT case changes the back face.

**Pass.** The `odw sim` checks in [`checks.toml`](checks.toml):

- `device-playback-ts1`: playback with the screen on stays within TS1 less the margin, in both poses.
- `device-ts1-budget`: the budget, at its worst over the poses and the sweep, covers that playback.
- `device-governed-air`: at the budget, the air at the RK809 stays within the 60 °C the [RK809 study](../rk809-ep) takes.

**Run.** `python3 run.py [--json]`; tests: `python3 -m unittest discover -s tests`.

## Results (stack-up v3, case core and envelope as of 2026-12-31, aluminium pocket floor)

| Scenario | Pose | Into the body | Hottest face | Air at the RK809 | Board |
|---|---|---|---|---|---|
| Playback, screen off | held / table | 1.36 W | 33.8 / 33.6 °C (front) | 35.3 / 36.2 °C | 38.3 / 38.9 °C |
| Playback, screen on, balanced | held / table | 2.07 W | 38.6 / 38.0 °C (front) | 39.5 / 40.6 °C | 43.9 / 44.5 °C |
| T1-083 worst case | held / table | 7.95 W | 66.5 / 64.0 °C (front) | 73.7 / 76.9 °C | 88.7 / 90.2 °C |

- **Budget** (TS1 less margin, limited at the front face): 3.18 W held and 3.37 W on a table. Over the sweep it can fall to 2.99 W and 3.20 W (emissivity 0.8). At the budget the air at the RK809 is 46.9 °C held and 49.8 °C on a table, up to 48.9 °C and 51.5 °C over the sweep (display stack at half its conductivity).
- **Bound:** with perfect spreading, the worst case's 7.95 W puts every face at 58.4 °C. TS1 less margin allows 4.10 W.
- **Governor thresholds** ([product ADR 0010](../../../../product/docs/adr/0010-the-device-governs-its-sustained-dissipation.md)): at TS1 less the margin, at the 2.99 W hold point, the board NTC reads at least 39.5 °C (up to 44.8), the pack NTC 38.7 °C (up to 44.8) and the SoC node 52.4 °C (up to 58.3), over both poses and the sweep.
- **Floor material:** with a 0.4 mm PC floor the budget is 2.80 W held and 2.60 W on a table ([pocket floor study](../../../../case/studies/pocket-floor/README.md)).

**What follows.**

1. T1-083's worst case is about 2.7 times what the closed body holds within TS1. The bound shows that no internal design reaches it. TS1 is met only if the device governs its dissipation (the owner's decision, product ADR 0010): it lowers what it can (charging current, the HAT budget, the headphone stage's limit) as its temperature rises, and keeps the sustained total within the budget.
2. With the dissipation governed, the internal air stays within the RK809 study's 60 °C: 51.5 °C at worst.
3. Playback with the screen on uses 2.07 W of a budget of at least 2.99 W. Sustained work above about 3 W (Wi-Fi streaming with the screen on, a HAT drawing power) reaches the governor.
