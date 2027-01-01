# The pocket floor's material

**Question.** Should the pocket floor be 0.4 mm of polycarbonate moulded with the core, or a thin metal sheet? Board [ADR 0020](../../../board/docs/adr/0020-battery-connected-through-contacts.md) speaks of a metal floor with an insulated window edge. The case core builds a PC plate.

**Method.** [`run.py`](run.py) evaluates every option in [`options.toml`](options.toml) and prints one row per option:

| Column | How it is computed |
|---|---|
| Thermal budget | The [device thermal model](../../../board/studies/thermal/device/README.md) run with the floor's conductivity and thickness: the sustained dissipation within IEC 62368-1 TS1 less the governor's 4 °C margin (product ADR 0010), held and on a table |
| Air at the RK809 | At the table-pose budget |
| Pack protection | The sheet's tensile strength times its thickness: its resistance to puncture and tearing per unit width, from a board part's edge or a drop |
| Stiffness | The plate's bending stiffness, E·t³, relative to PC |
| RF | The metal's nearest edge to the top wall, where the radiator sits, against PCB-R-07's 5 mm |
| Thickness stack | What the floor and its liner leave to the pack inside the 0.4 mm layer. The floor's front face stays at z 2.1 or just under it (2.098 with the 1.052 mm board), 0.150 mm from the tallest back parts |
| Mass | Over the pocket |
| Insulated edges | Whether the contact window and the cover-detect hole need an insulated edge |

The material values are typical ones (**UNVERIFIED** until the sheet's certified values replace them).

**Run.** `python3 run.py [--json]`; tests: `python3 -m unittest discover -s tests`.

## Matrix (2026-12-31, TS1 less 4 °C)

| Option | Budget held / table | Air at the RK809 (table) | Puncture | Stiffness | RF (edge to top wall) | Left to the pack | Mass | Insulated edges |
|---|---|---|---|---|---|---|---|---|
| PC 0.4 mm, moulded with the core | 2.80 / 2.60 W | 53.4 °C | 24 N/mm | ×1.0 | — | +0.00 mm | 1.6 g | no |
| Aluminium 5052-H32 0.3 mm + liner | **3.18 / 3.37 W** | **49.8 °C** | 68 N/mm | **×12.8** | 7.75 mm, pass | +0.05 mm | 2.8 g | yes |
| Stainless 304 0.2 mm + liner | 3.03 / 3.07 W | 51.2 °C | **103 N/mm** | ×10.5 | 7.75 mm, pass | **+0.15 mm** | 5.5 g | yes |

| Option | DFM, low scale (prototype, small batches) | DFM, high scale (production) |
|---|---|---|
| PC 0.4 mm | Machined or printed with the core: no extra part | Moulded with the core: no extra part |
| Metal sheet | A laser-cut or etched sheet, the liner laminated, bonded on ledges of the walls. The bosses and datum pillars that stood on the floor stand on ribs to the walls, through holes in the sheet | A stamped sheet with its liner, insert-moulded into the core. The bosses and pillars overmould through holes in the sheet and lock to it |

- **RF.** The metal ends at the pocket's top edge, y 38.55, 7.75 mm from the top wall. The board's own ground planes reach y 45.8, nearer the radiator than the floor. The radiator's exact position is **UNVERIFIED** until the antenna is placed.
- **Contact window and cover-detect hole.** A metal floor needs the liner wrapped over the contact window's edge, as ADR 0020 asks. It also needs a clearance of at least 0.5 mm from the contacts and the pack's pads, so that a pad cannot short to the floor. PC needs neither.

## Decision

**Aluminium 5052-H32, 0.3 mm, with a 0.05 mm polyimide liner on its board face, wrapped over the contact window's edge.** Against PC:

- **Thermal budget:** +0.38 W held and +0.77 W on a table, and the air at the RK809 is 3.6 °C cooler.
- **Pack protection:** 2.9 times better.
- **Stiffness:** about 13 times higher.
- **RF:** passes.
- **Stack:** fits the layer with 0.05 mm to spare.

It beats stainless on the thermal budget (+0.15 W held, +0.30 W on a table) and on mass. Stainless gives more puncture resistance and 0.10 mm more for the pack. Aluminium's 68 N/mm is already about three times PC's, so its thermal budget, which is what feeds the sustained headphone output before the governor acts, weighs more.

The cost is one more part, the liner, and the overmoulded or bonded joint. ADR 0020 stays as it is; the case changes (case ADR 0007).
