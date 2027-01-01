# Metal near the antenna

**Question:** how much does a small metal part near the T1's antenna (the stainless M2 screw of a top faceplate anchor and its captive nut) detune the antenna and cost it efficiency, and from which distance is that negligible? Board [ADR 0018](../../../docs/adr/0018-antennas-and-certification-route.md) item 5 keeps the radiating element ≥ 5 mm from any metal. That figure is a provisional design target with no simulation or datasheet behind it, because the Molex 146153-0050's application specification was not obtained. The top anchors H1 and H2 (y 42.3) put the screw's surface 3.0 mm and the nut's face 2.0 mm from the top wall's inner face (y 46.3), where the antenna is mounted.

## Model

NEC-2 method of moments (PyNEC 2.4.1, pinned in `uv.lock`), in free space:

- **Stand-in antennas, tuned to resonance at each band's centre.** The Molex antenna's internal geometry is not public, so the study uses stand-ins:
  - a half-wave strip dipole for each band;
  - for 2.4 GHz, also a meander dipole folded into the Molex outline (34.9 × 9.0 mm), which has a higher Q, closer to a compact commercial antenna.
- **The metal:** a Ø2 × 6 mm screw (axis parallel to the wall, across the antenna strip) with a DIN 562 M2 nut (s 4.0, m 1.2), in AISI 304 stainless.
  - The nut is 1 mm closer to the antenna than the screw.
  - Both are floating: the anchor holes are unplated.
  - Both are placed at the antenna's height, which is the worst case, and swept from the feed to past the antenna's end.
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

At the top anchors (screw 3.0 mm, nut 2.0 mm from the wall), worst position along the antenna:

| Band | Stand-in (Q) | Shift | Efficiency drop | At the band's highest Q, untuned |
|---|---|---|---|---|
| 2.4 GHz | dipole (4.1) | −4.1 MHz | < 0.01 dB | −20 MHz, 0.13 dB |
| 2.4 GHz | meander in the Molex outline (8.6) | −7.7 MHz | < 0.01 dB | −18 MHz, 0.10 dB |
| 5 GHz | dipole (2.8) | +21.9 MHz | 0.01 dB | +43 MHz, 0.01 dB |

- **The screw and nut cost no measurable radiation efficiency** (< 0.01 dB of ohmic loss). A floating part 6 mm long is far shorter than half a wavelength (27 mm at 5.85 GHz), so it carries little current. It acts as a small reactive load that shifts the resonance.
- **The shift is within the criteria from a screw gap of 3.0 mm (nut 2.0 mm) in both bands.** The criteria: a shift within 20 % of the band's half width and a total drop within 0.5 dB. At a screw gap of 2.0 mm (nut 1.0 mm), the meander's 2.4 GHz shift (−13.4 MHz) exceeds the criteria.
- **Even at the highest Q that still covers the band and with no retuning,** the top anchors cost at most 0.13 dB of mismatch. The antenna's match is tuned in the case with the screws fitted anyway (ADR 0018 verification rows, the 0603 matching positions), which absorbs the shift.
- **Limit for small metal:** a floating metal part no larger than the M2 screw and its nut (≤ 6 mm long) keeps its nearest face ≥ 2.0 mm from the antenna's plane. Planes and large parts (battery, pocket floor, display frame, microSD shell, HAT metal) keep the provisional 5 mm; this study does not cover them.

## Limits

- **Free space.** The board's ground, the battery and the case's plastic are not modelled. They change the antenna's Q and resonance, and the scaling to the band's highest Q bounds the Q part only.
- **Stand-ins, not the Molex antenna's real geometry.** Every figure is **UNVERIFIED** until the prototype's antenna measurement (ADR 0018 item 5).
- **A part connected to ground is not covered, and neither is a longer part.** A grounded or longer part is a different structure, and it needs its own run.
- **The criteria** (20 % of the half width, 0.5 dB) and VSWR 2 are design choices, set in `inputs.toml`.
