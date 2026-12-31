# RK809 exposed pad: junction temperature through the board

**Question.** Does the RK809's land (U1101, on the back) carry the package's 2 W into the board with the junction
inside its limit? The land's vias are an OpenDAP choice (the datasheet gives no land, stencil or via pattern), so
their adequacy is checked here instead of noted.

**Method.** The exposed pad is ground; the nearest ground plane is L5, which stack-up v3 makes ground in every zone.
[`run.py`](run.py) computes, for the land as libs draws it (`kicad/generator/parts/rockchip/RK809-5.toml`, the
release the board pins), for added microvias and for the board as placed:

- **the junction temperature** at the datasheet's maximum dissipation, Tj = Ta + P × (θJA + R_land): θJA = 21.99 °C/W
  at 2 W (Rockchip RK809 Datasheet Rev 1.01, Table 6-1, p. 101, on a 4-layer 114 × 76 × 1.6 mm board), with the
  land's resistance added in series. The JEDEC board has vias of its own, so adding the land's counts them twice and
  errs high;
- **the land's resistance** from the pad to L5 (secondary metric), against 10 % of θJB (12 °C/W, Table 6-1): 1.2 °C/W.

The land's resistance takes the layer thicknesses of [`stackup-v3.toml`](../../../hardware/stackup/stackup-v3.toml)
(L6 to L5 middle to middle: 17.5 + 120 + 12.5 µm = 0.150 mm) and:

- a plated through via: a copper tube, the 0.254 mm drill with 20 µm of plating, the minimum of the fab's 20–30 µm
  outer plating (stack-up spec [PW-PP]; that the barrel equals it is **UNVERIFIED**);
- a copper-filled laser microvia L6–L5: a solid copper cylinder of the 0.125 mm laser drill
  ([ADR 0032](../../../docs/adr/0032-first-laser-level-0125-mm.md));
- copper at 385 W/(m·K), the tabulated value for pure copper (**UNVERIFIED** for plated copper).

Conduction through the prepreg under the pad and through the vias' resin fill is left out, so each resistance is an
upper bound.

**Pass.** The junction stays at least 10 °C under its 125 °C limit (§6.1) with the air inside the closed body at
60 °C. The [device thermal model](../device/README.md) bounds the 60 °C: with the dissipation governed to the
IEC 62368-1 TS1 budget (T1-083), the air at the RK809 reaches 53.0 °C at worst (its check `device-governed-air`). Each
option also reports the highest internal air temperature it holds with the margin (Ta max). The 10 °C margin is a
method choice.

**Run.** `python3 run.py` prints the options; `odw sim` runs [`checks.toml`](checks.toml) (`rk809-tj-margin`, the
board as placed: the libs land and the microvias L6–L5 the board places inside the pad). Tests:
`python3 -m unittest discover -s tests`.

## Results (libs v0.3.31, stack-up v3, ADR 0032)

One through via of the land conducts 22.6 °C/W to L5 and one filled microvia 31.8 °C/W.

| Option | Vias | Land to L5 | Tj at 2 W, Ta 60 °C | Margin | Ta max | Result |
|---|---|---|---|---|---|---|
| Land as drawn | 9 through, 0.254 mm | 2.52 °C/W | 109.0 °C | 16.0 °C | 66.0 °C | pass |
| Land + 16 microvias L6–L5 | 9 + 16 | 1.11 °C/W | 106.2 °C | 18.8 °C | 68.8 °C | pass |
| Land + 24 microvias: the paste-free channels | 9 + 24 | 0.87 °C/W | 105.7 °C | 19.3 °C | 69.3 °C | pass |
| Land + 40 microvias: channels and aperture centres | 9 + 40 | 0.60 °C/W | 105.2 °C | 19.8 °C | 69.8 °C | pass |
| The board as placed: the 24 channel microvias | 9 + 24 | 0.87 °C/W | 105.7 °C | 19.3 °C | 69.3 °C | pass |

The land as drawn passes the junction budget with 16 °C of margin. It does not meet the secondary metric (2.52 against
1.2 °C/W): the package's own θJA dominates the path, and the land adds 5 °C at 2 W.

**Microvias, because they are free.** Microvias L6–L5 on the ground net inside the pad conflict with nothing: L6
under the pad is the pad itself, L5 is the ground plane, and the paste-free channels hold them without touching a
paste aperture. The 24 channel microvias bring the land to 0.87 °C/W (within the secondary metric) and the junction
3.3 °C lower. The 16 under the apertures add 0.5 °C more and put holes under paste, so they are left out. Microvias
cannot be part of a footprint (a footprint's holes go through the board), so they are board vias, placed with the
route: the main board's `pcb/ep_microvias.py` writes them into the route data, and the board carries them.

**Pattern for the board (24 microvias, 0.125 mm laser drill in a 0.275 mm land).** The land's 4 × 4 paste apertures
(1.00 mm at 1.45 mm pitch) leave 0.45 mm paste-free channels at x and y = −1.45, 0 and +1.45 mm from the pad centre,
where the nine through vias sit at the crossings. One microvia goes at each channel point between apertures: x on a
channel and y at ±0.725 and ±2.175 mm (12), and the same turned (12). Each 0.275 mm land leaves 0.0875 mm to the
apertures on either side and 0.36 mm to the nearest through via.

The whole device's temperature (the RK3566, RK809, vdd_cpu converter and charger in the sealed body) is outside
this study: the power tree lists it as not modelled (power tree §9, item 10). The internal air temperature it would
give replaces the 60 °C assumption here.
