# RK809 exposed pad: conduction to the ground plane

**Question.** Does the RK809's land (U1101, on the back) carry the package's heat into the board well enough? The
land's vias are an OpenDAP choice (the datasheet gives no land, stencil or via pattern), so their adequacy is
checked here instead of noted.

**Method.** The exposed pad is ground; the nearest ground plane is L5, which stack-up v3 makes ground in every zone.
[`run.py`](run.py) computes the thermal resistance of the path from the pad to L5 through the land's vias, as
libs draws them (`kicad/generator/parts/rockchip/RK809-5.toml`, the release the board pins), with the layer
thicknesses of [`stackup-v3.toml`](../../../hardware/stackup/stackup-v3.toml):

- a plated through via: a copper tube, the 0.254 mm drill with 20 µm of plating, the minimum of the fab's 20–30 µm
  outer plating (stack-up spec [PW-PP]; that the barrel equals it is **UNVERIFIED**);
- a copper-filled laser microvia L6–L5: a solid copper cylinder of the 0.10 mm laser drill (libs `pcbway-hdi`);
- copper at 385 W/(m·K), the tabulated value for pure copper (**UNVERIFIED** for plated copper);
- the length from the middle of L6 to the middle of L5: 17.5 + 120 + 12.5 µm = 0.150 mm.

Conduction through the prepreg under the pad and through the vias' resin fill is left out, so each result is an
upper bound.

**Limit.** The land adds at most 10 % of the package's junction-to-board resistance: θJB = 12 °C/W at 2 W (Rockchip
RK809 Datasheet Rev 1.01, Table 6-1, p. 101, on a 4-layer 114 × 76 × 1.6 mm board), so at most 1.2 °C/W. 2 W is
the datasheet's maximum dissipation (§3.2); the junction stays below 125 °C (§6.1). The 10 % share is a method
choice.

**Run.** `python3 run.py` prints the options; `odw sim` runs [`checks.toml`](checks.toml) (the land as libs draws
it). Tests: `python3 -m unittest discover -s tests`.

## Results (libs v0.3.32, stack-up v3)

One through via of the land conducts 22.6 °C/W to L5 and one filled microvia 49.6 °C/W, so the limit needs at least
22 microvias with the land's nine through vias.

| Option | Vias | Path to L5 | ΔT at 2 W | Limit | Result |
|---|---|---|---|---|---|
| Land as drawn (the board today) | 9 through, 0.254 mm | 2.52 °C/W | 5.0 °C | 1.20 °C/W | fail |
| Land + 16 microvias L6–L5 | 9 + 16 | 1.39 °C/W | 2.8 °C | 1.20 °C/W | fail |
| Land + 24 microvias: the paste-free channels | 9 + 24 | 1.13 °C/W | 2.3 °C | 1.20 °C/W | pass, 6 % margin |
| Land + 40 microvias: channels and aperture centres | 9 + 40 | 0.83 °C/W | 1.7 °C | 1.20 °C/W | pass, 31 % margin |

The land as drawn fails: its nine through vias are thin barrels, and the pad needs the board's copper-filled
microvias to L5. Microvias cannot be part of a footprint (a footprint's holes go through the board), so they are
board vias on the ground net inside the pad, placed with the route; the check (`rk809-ep-board`) counts the
microvias L6–L5 the board places inside the pad and passes once they are there.

**Pattern for the board (40 microvias, 0.10 mm laser drill in a 0.25 mm land).** The land's 4 × 4 paste apertures
(1.00 mm at 1.45 mm pitch) leave 0.45 mm paste-free channels at x and y = −1.45, 0 and +1.45 mm from the pad centre,
where the nine through vias sit at the crossings. One microvia goes at each channel midpoint between apertures (x on
a channel, y at ±0.725 and ±2.175 mm, and the same turned: 24) and one at each aperture centre (±0.725 and
±2.175 mm in x and y: 16). Copper-filled, capped microvias are flat, so those under the apertures take paste. The 24
channel microvias alone pass with 6 % margin, if the apertures must stay clear.

The whole device's temperature (the RK3566, RK809, vdd_cpu converter and charger in the sealed body) is outside
this study: the power tree lists it as not modelled (power tree §9, item 10).
