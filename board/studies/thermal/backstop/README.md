# The hardware thermal backstop's sizing

**Question.** At what board temperature should the hardware backstop ([board ADR 0037](../../../docs/adr/0037-a-hardware-thermal-backstop.md)) trip, and which resistors set it? The trip must stay above the governor's operating range, so the backstop never acts while the governor works (product ADR 0010). It must stay below the point where an accessible face reaches IEC 62368-1 TS1, so the backstop acts before a burn if the governor fails. Both conditions must hold over every part tolerance.

**Circuit.** A TLV7041 open-drain comparator (SLVSE13J) on an NTC that reads the board's mean temperature. It runs from vcc3v3_sys, which is always on.

- NTC divider: Rtop from vcc3v3_sys to the NTC node (IN−); the NTC from that node to ground.
- Reference: R1 from vcc3v3_sys to IN+, R2 from IN+ to ground.
- Hysteresis: Rh from IN+ to OUT.
- Output: OUT has a 100 kΩ pull-up and is the net THERM_TRIP.
- Cool: the NTC node sits above the reference and OUT sinks.
- Warming: the node falls below the reference, which Rh lowers while OUT is low, and OUT releases. That is the trip.
- Once tripped, OUT high lifts the reference, so the backstop clears only after the board cools by the hysteresis.
- The circuit is ratiometric: the rail's own tolerance cancels out.

**Method.** [`run.py`](run.py) reads [`backstop.toml`](backstop.toml) and the [device thermal model](../device/README.md).

- **Window.** The model gives the board node's temperature when the hottest face sits at the governor's limit (TS1 less its margin) in the hottest pose. That is the window's floor. It gives the board node's temperature when the face reaches TS1 in the coolest pose. That is the window's ceiling.
- **Search.** The tool tries every E96 Rtop, R1, R2 and Rh. A candidate passes when every corner keeps the trip inside the window. The corners are 2⁸ combinations: the NTC's R25 and B, each resistor, the comparator's offset (±8 mV) and its internal hysteresis (2–17 mV), each at its extremes.
- **Chosen values.** `[chosen]` holds the values the board builds, and the tool evaluates them.
- **Sensor.** The board node is the only one of the model's sensor nodes whose window opens across both poses. The pocket floor reads 44.5 °C on a table with the face at 44 °C, but 43.4 °C held with the face at 48 °C.

**Limits.**

- The window comes from the model's nominal inputs, and those inputs are **UNVERIFIED** until measured. Over the model's sweep the board node's spread exceeds the window: the prototype measures the window (evaluation v5-15) and the values are set again from it.
- The NTC's values are **UNVERIFIED** until its datasheet is read.
- The NTC must sit where the board reads its mean temperature: away from the hot parts. Placement checks it, and the prototype measures it.

**Run.** `python3 run.py [--json]` prints the matrix for each governor margin; tests: `python3 -m unittest discover -s tests`.

## Results (2026-12-31)

| Governor's margin under TS1 | Window (board node) | Best candidate's margin | Verdict |
|---|---|---|---|
| 3 °C | 57.81–59.87 °C | −0.07 °C | no candidate passes |
| 4 °C | 56.11–59.87 °C | +0.79 °C | passes |

**Chosen** (governor at TS1 less 4 °C):

| Value | Result |
|---|---|
| Rtop | 31.6 kΩ |
| R1 | 365 kΩ |
| R2 | 301 kΩ |
| Rh | 4.22 MΩ |
| Trip | 57.8 °C nominal; 56.9–59.1 °C over the corners |
| Release | 54.0 °C nominal; 52.9–54.9 °C over the corners |
| Margin to the window | +0.79 °C |
| Draw at 25 °C | 30 µA, from the always-on rail |

**The NTC's tolerance.** The NTC's R25 ±1 % and B25/50 ±1 % are **UNVERIFIED**: its datasheet was not read. The tool therefore reruns the chosen values with a wider B25/50 tolerance:

| NTC B25/50 tolerance | Trip over the corners | Margin | Verdict |
|---|---|---|---|
| ±1 % | 56.90–59.08 °C | +0.79 °C | passes |
| ±1.5 % | 56.72–59.27 °C | +0.60 °C | passes |
| ±2 % | 56.55–59.47 °C | +0.40 °C | passes |
| ±3 % | 56.21–59.87 °C | 0.00 °C | passes, at the window's edge |
| ±4 % | 55.88–60.27 °C | −0.40 °C | fails |

The chosen values cover a B25/50 tolerance up to ±3 %. A part with a wider one needs the values sized again.

**What follows.** The governor holds the face 4 °C under TS1, and the [device model](../device/README.md) takes that margin. A 3 °C margin leaves no room for the backstop's tolerance.
