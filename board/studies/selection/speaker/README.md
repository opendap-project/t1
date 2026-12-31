# T1 speaker selection study

Which speaker, and which connection, fits each home the case offers for BOM line 33, and how it compares with the reference part. The tool scores every candidate against every home and writes an evaluation matrix. It produces facts for the BOM line and the case; the candidate data, transcribed from makers' data sheets, are kept with the study's results, not here.

| File | What it is |
|---|---|
| `speaker_select.py` | The matrix: `python3 board/studies/selection/speaker/speaker_select.py CANDIDATES.toml HOMES.toml [--out DIR]` |
| `tests/` | Fixture tests with synthetic parts and homes: `python3 -m unittest discover -s board/studies/selection/speaker/tests` |
| `tests/fixtures/` | The input formats: `candidates.toml` (amplifier limits, reference, `[[candidate]]`) and `homes.toml` (`[[home]]`) |

Output goes to `results/` (ignored by git): `matrix.md`, `matrix.csv` and `speaker.result.json`.

## Gates

Each gate is pass, conditional or fail; a candidate's verdict in a home is the worst of its gates.

| Gate | Rule | Source |
|---|---|---|
| Fit | The part, plus the front clearance its diaphragm needs, inside the home's envelope less its walls; an enclosed module brings its own box. Tried lying flat (front cavity ducted to the port) and front to the wall; a failure reports the shortfall per axis | The home's envelope; the maker's drawing |
| Back volume | The volume behind an open speaker, estimated from the home's figure for the reference part, is at least the box the data sheet rates the part in; a part rated only in free air fails | The selection rule: a part rated for a back volume the product can give |
| Amplifier | The nominal impedance is a load the amplifier is characterised at (pass) or within its range (conditional) | The amplifier's data sheet |
| Connection | The home takes the connection kind; springs reach the board; pads and bare leads, which need hand soldering, fail | Part selection's manufacturing floor: standard prototype and production assembly place and solder it |
| Sound path | A part without its own gasket or adhesive face is conditional on a gasket part | The maker's drawing |

The level at the drive is the data sheet's level moved to 10 cm and to the RMS voltage the amplifier and the part's rating allow, whichever is lower. Where the sheet gives Vas and a resonance, the closed-box resonance in the estimated back volume is Fs·√(1 + Vas/Vb).
