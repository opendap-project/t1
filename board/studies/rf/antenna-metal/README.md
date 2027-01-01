# Metal near the antenna

**Question:** how much does a small metal part near the T1's antenna (the metal of a top faceplate anchor: a screw with its nut, or a screw with a threaded sleeve) detune the antenna and cost it efficiency, and from which distance is that negligible? Board [ADR 0018](../../../docs/adr/0018-antennas-and-certification-route.md) item 5 keeps the radiating element ≥ 5 mm from any metal. That figure is a provisional design target with no simulation or datasheet behind it, because the Molex 146153-0050's application specification was not obtained. The top anchors H1 and H2 (y 42.3) put a part 4.0 mm across (a DIN 562 nut, an M2 pan head) 2.0 mm from the top wall's inner face (y 46.3), where the antenna is mounted.

## Model

NEC-2 method of moments (PyNEC 2.4.1, pinned in `uv.lock`), in free space:

- **Stand-in antennas, tuned to resonance at each band's centre.** The Molex antenna's internal geometry is not public, so the study uses stand-ins:
  - a half-wave strip dipole for each band;
  - for 2.4 GHz, also a meander dipole folded into the Molex outline (34.9 × 9.0 mm), which has a higher Q, closer to a compact commercial antenna.
- **The metal:** each part is a body of revolution, its axis parallel to the wall and across the antenna strip, in AISI 304 stainless (zinc-plated steel conducts better in its plating, so 304 is the lossier case).
  - Its sections (diameter, length) are modelled as a cage of wires on their surfaces, joined by rings and by spokes at every step, so the part is one conductor. An earlier version modelled the screw as a single thin wire, which NEC-2's thin-wire kernel does not support at 2 mm across; it gave about 20 % less shift.
  - Parts: an M2 × 6 screw with a DIN 562 nut; the touch faceplate's joint (an ISO 7045 M2 × 3 pan-head screw, its shank through the board, a threaded steel sleeve 3.8 × 1.3 on the board's front, about 4.6 mm of metal); and a Ø4.0 × 5.0 mm cylinder, the envelope of any part of that class.
  - The gap is the widest section's face to the antenna's plane. Every part is floating (the anchor holes are unplated), placed at the antenna's height (the worst case) and swept from the feed to past the antenna's end.
- **Results for each gap and band, at the worst position:**
  - the resonance shift;
  - the radiation efficiency, from the metal's ohmic loss;
  - the mismatch against the unperturbed match;
  - the total efficiency drop.
- **Scaling to the real antenna's Q.** A small disturbance moves the resonance in proportion to the antenna's Q. The real antenna's Q in the case is not known, but to cover its band within VSWR 2 it cannot exceed f0 (s − 1) / (BW √s): 20.7 at 2.4 GHz and 5.6 at 5 GHz (Yaghjian and Best). The matrix also shows each shift scaled to that highest Q, and the mismatch that shift would cost without retuning.

## Run

```sh
uv run --project board/studies/rf/antenna-metal python board/studies/rf/antenna-metal/study.py
uv run --project board/studies/rf/antenna-metal python -m unittest discover -s board/studies/rf/antenna-metal/tests
```

It writes `results/matrix.md`, which git ignores. It runs single-threaded in seconds. Without PyNEC the geometry tests still run and the solver tests are skipped.

## Result (2026-12-31)

**Criterion** (`inputs.toml`, a design choice): the total efficiency drop at the stand-in's own Q, and the mismatch its resonance shift would cost an antenna of the band's highest Q left untuned, both within 0.5 dB. A shift costs nothing by itself; it costs the mismatch, which the in-case tuning removes, so the untuned loss at the highest Q is the bound. The study's first version judged the shift against 20 % of the band's half width instead, which measured no loss.

Worst position along the antenna; each cell is the shift, then the untuned loss at the band's highest Q (20.7 at 2.4 GHz, 5.6 at 5 GHz):

| Part | Gap | 2.4 GHz, dipole (Q 4.1) | 2.4 GHz, meander (Q 8.6) | 5 GHz, dipole (Q 2.8) | Verdict |
|---|---|---|---|---|---|
| M2 × 6 screw with a DIN 562 nut | 2.0 mm | −5.5 MHz, 0.23 dB | −9.7 MHz, 0.16 dB | +27.5 MHz, 0.01 dB | negligible (from 1.5 mm) |
| M2 × 3 pan head with the 3.8 mm sleeve | 2.0 mm | −9.6 MHz, **0.66 dB** | −15.9 MHz, 0.43 dB | +55.6 MHz, 0.05 dB | significant at 2.4 GHz |
| M2 × 3 pan head with the 3.8 mm sleeve | 3.0 mm | −5.5 MHz, 0.23 dB | −9.3 MHz, 0.15 dB | +36.1 MHz, 0.02 dB | negligible |
| Ø4.0 × 5.0 mm envelope | 3.0 mm | −7.2 MHz, 0.39 dB | −11.6 MHz, 0.23 dB | +25.2 MHz, 0.01 dB | negligible |

- **No part costs measurable radiation efficiency.** The ohmic loss plus the mismatch at the stand-ins' own Q stays ≤ 0.07 dB from a 2.0 mm gap (0.25 dB at 1.0 mm). A floating part a few millimetres long is far shorter than half a wavelength (27 mm at 5.85 GHz), so it carries little current. It acts as a reactive load that shifts the resonance, and the shift grows with the part's length.
- **The screw with a nut passes at the anchors' 2.0 mm.** The sleeve joint, about 4.6 mm of metal, needs 3.0 mm. At 2.0 mm it costs up to 0.66 dB if the antenna were left untuned at the band's highest Q. With the in-case tuning the verification rows already plan, the cost falls to the stand-ins' ≤ 0.07 dB, but the untuned bound is what the criterion guards.
- **The sleeve joint at H1 (y 41.57, the pan head's face 2.73 mm from the wall)** costs at most 0.29 dB untuned at the band's highest Q (2.4 GHz dipole; −10.7 MHz on the meander), within the criterion. The curve: 0.66 dB at 2.0 mm, 0.38 dB at 2.5 mm, 0.29 dB at 2.73 mm, 0.23 dB at 3.0 mm.
- **Limits for small floating metal**, from the widest face to the antenna's plane:
  - within an M2 × 6 screw with a DIN 562 nut: ≥ 2.0 mm (negligible from 1.5 mm in the study; the rule keeps 0.5 mm over it);
  - within a Ø4.0 × 5.0 mm cylinder: ≥ 3.0 mm.
  - Planes and large parts (battery, pocket floor, display frame, microSD shell, HAT metal) keep the provisional 5 mm, and so do grounded or longer parts; the study does not cover them.

## Limits

- **Free space.** The board's ground, the battery and the case's plastic are not modelled. They change the antenna's Q and resonance, and the scaling to the band's highest Q bounds the Q part only.
- **Stand-ins, not the Molex antenna's real geometry.** Every figure is **UNVERIFIED** until the prototype's antenna measurement (ADR 0018 item 5).
- **A part connected to ground is not covered, and neither is a longer part.** A grounded or longer part is a different structure, and it needs its own run.
- **The criterion** (0.5 dB) and VSWR 2 are design choices, set in `inputs.toml`.
