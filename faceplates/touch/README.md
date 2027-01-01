# Faceplate Touch

Touch faceplate, the default faceplate: touch display, status LED, microphone.

## Layout

- `hardware/`
- `case/frame/`: the frame, the part that carries the display and the lens and locates in the case core ([README](case/frame/README.md)): its data, plan, STEP build and fab drawing.
- `outputs/`: the frame's fab drawing as PDF (`odw render update faceplates/touch`, from `outputs.toml`).
- `blocks/`: the faceplate's feature block records (`opendap.block/v1`), from the faceplate interface and this faceplate's requirements and ADRs; no schematic yet.
- `verification/matrix.toml`: every must requirement with how it is verified and what covers it (`opendap.verification/v1`, rendered with `odw verify render` into [`matrix.md`](verification/matrix.md)).
- `export/`
- `docs/`

## License

This folder follows the [REUSE](https://reuse.software) layout: license texts live in the root's `LICENSES/` and the root's `REUSE.toml` maps each path to its license.

- Default: **Creative Commons Attribution-ShareAlike 4.0** (`CC-BY-SA-4.0`)
- `blocks/`, `hardware/`: **CERN Open Hardware Licence v2 – Strongly Reciprocal** (`CERN-OHL-S-2.0`)
- `case/`: **CERN Open Hardware Licence v2 – Strongly Reciprocal** (`CERN-OHL-S-2.0`)
- `firmware/`: **MIT** (`MIT`)
- `sim/`: **GNU GPL v3.0 or later** (`GPL-3.0-or-later`)
- `export/`: **CERN Open Hardware Licence v2 – Weakly Reciprocal** (`CERN-OHL-W-2.0`)
- `outputs/`: **CERN Open Hardware Licence v2 – Strongly Reciprocal** (`CERN-OHL-S-2.0`), its `README.md` CC-BY-SA-4.0
- `renders/`: **Creative Commons Attribution-ShareAlike 4.0** (`CC-BY-SA-4.0`)
- `docs/`: **Creative Commons Attribution-ShareAlike 4.0** (`CC-BY-SA-4.0`)

Copyright © 2026 The OpenDAP Project.
