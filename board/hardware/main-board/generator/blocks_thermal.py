"""The hardware thermal backstop: blk.thermal-backstop (board ADR 0037).

Sources: board ADR 0037 (the circuit, its values and the loads it sheds); studies/thermal/backstop (the values,
sized over every tolerance from the device thermal model); TI SLVSE13J (TLV7041: pin 1 OUT, 2 V-, 3 IN+, 4 IN-,
5 V+, p. 3; open-drain output high-Z below the power-on reset, p. 17); BQ25798 SLUSDV2C Table 5-1 pin 13 (CE,
active-low); Diodes DS31783 (DMG1012T, BOM v1 line 35)."""

from __future__ import annotations

from blocks_audio import grp
from draw import Flow, Group, corner_notes, part, prow


def sheets(proj):
    return proj.sheet("thermal-backstop.kicad_sch", "blk.thermal-backstop", "Thermal backstop",
                      "TLV7041 on a board NTC: above the trip it stops charging and sheds the HAT supply and the headphone stage",
                      "A3")


# The enables THERM_TRIP pulls low: (drain net, what that does). Charging stops through the BQ25798 CE pin, which
# THERM_TRIP drives through 1 kΩ on blk.charger-core (active-low, SLUSDV2C Table 5-1 pin 13): no register overrides it.
# The OPA1622 enables fall with the rails' enable; the amplifiers shut down while the LDO outputs still decay on their
# capacitors, the order of the normal power-down (power tree §6.2: OPA1622 EN low, then the rails).
SHED = [("HAT5V_EN", "eFuse #A and the 5.1 V buck off: no HAT 5 V"),
        ("HPA_LDO_EN", "LT3045 x2, LT3094 x2 off: the headphone rails off"),
        ("HPA_SE_EN", "the 3.5 mm OPA1622s shut down"),
        ("HPA_BAL_EN", "the 4.4 mm OPA1622s shut down")]
DRIVERS = [("HAT5V_DRV_EN", "HAT5V_EN"), ("HPA_LDO_DRV_EN", "HPA_LDO_EN"), ("HPA_SE_DRV_EN", "HPA_SE_EN"),
           ("HPA_BAL_DRV_EN", "HPA_BAL_EN")]


def draw_thermal_backstop(s, variants):
    f = Flow(s)

    def comparator():
        g = Group(s, "Comparator: TLV7041 on vcc3v3_sys (SLVSE13J)")
        part(s, "Comparator", "TLV7041DBV", 116.84, 116.84,
             {"5": "vcc3v3_sys", "2": "GND", "3": "TBS_REF", "4": "TBS_NTC", "1": "THERM_TRIP"},
             key="U_TLV7041", prefix="U", ref_at=(124.46, 107.95), val_at=(124.46, 110.49))
        g.add((101.6, 101.6, 139.7, 132.08))
        g.add(prow(s, 147.32, 109.22, [("C_100n_0402", "vcc3v3_sys", "GND"), ("R_100k", "vcc3v3_sys", "THERM_TRIP")]))
        return g.close()
    grp(f, comparator)

    def divider():
        g = Group(s, "Board NTC divider, reference and hysteresis (studies/thermal/backstop)")
        g.add(prow(s, 101.6, 109.22, [("R_31k6_TF", "vcc3v3_sys", "TBS_NTC"), ("TH_100k", "TBS_NTC", "GND"),
                                      ("R_365k_TF", "vcc3v3_sys", "TBS_REF"), ("R_301k_TF", "TBS_REF", "GND"),
                                      ("R_4M22", "TBS_REF", "THERM_TRIP")]))
        return g.close()
    grp(f, divider)

    def shed():
        g = Group(s, "Load shedding and the readback: five DMG1012T (BOM v1 line 35)")
        for i, net in enumerate([n for n, _ in SHED] + ["THERM_TRIP_N"]):
            x = 116.84 + i * 30.48
            part(s, "Transistor_FET", "DMG1012T", x, 121.92, {"1": "THERM_TRIP", "3": net, "2": "GND"},
                 key="Q_DMG1012T", prefix="Q")
        g.add((101.6, 101.6, 116.84 + 4 * 30.48 + 15.24, 137.16))     # THERM_TRIP_N, the longest drain label, clears the title
        # the readback's own pull-up: expander P05 reads THERM_TRIP_N and, even driven as an output, never THERM_TRIP
        g.add(prow(s, 116.84 + 5 * 30.48, 109.22, [("R_100k", "vcc3v3_sys", "THERM_TRIP_N")]))
        return g.close()
    grp(f, shed)

    def series():
        g = Group(s, "Series resistors at the software drivers: wired-AND with the FETs")
        g.add(prow(s, 101.6, 109.22, [("R_1k", drv, load) for drv, load in DRIVERS]))
        return g.close()
    grp(f, series)
    always = "None: always fitted (T1-086)"
    s.iface_rows = [
        ["HAT5V_DRV_EN", "Input", always + "; expander P02, 1 kΩ to HAT5V_EN"],
        ["HPA_LDO_DRV_EN, HPA_SE_DRV_EN, HPA_BAL_DRV_EN", "Input",
         always + "; balls 1T6, 1L1, AC2, 1 kΩ to HPA_LDO_EN, HPA_SE_EN, HPA_BAL_EN"],
        ["THERM_TRIP", "Output", always + "; high when tripped: the BQ25798 CE through 1 kΩ (charging off)"],
        ["THERM_TRIP_N", "Output", always + "; low when tripped, to expander P05 (the readback, its own FET)"],
    ] + [[net, "Output", always + "; low while tripped: " + what] for net, what in SHED]
    s.rail_rows = [["vcc3v3_sys", "100 nF at V+ (C7001)", "SLVSE13J; always on (EN from VSYS_LV, from VSYS): 30 µA at 25 °C"]]
    corner_notes(s, [
        "1. Function: a safeguard against thermal burns that does not rest on software (T1-086, T1-083;",
        "   board ADR 0037). The governor (product ADR 0010) holds the faces 4 °C under TS1; this trips above",
        "   it and below the faces' TS1 crossing, and sheds charging (CE), the HAT 5 V and the headphone stage:",
        "   the OPA1622 enables with the rails' enable, so the amplifiers shut down while the rails decay.",
        "2. Trip: board 57.8 °C nominal, 56.9-59.1 °C over every tolerance; release 54.0 °C nominal.",
        "   Values from studies/thermal/backstop; the prototype sets them again (evaluation v5-15).",
        "3. Fails safe: no supply, or the comparator in power-on reset, leaves OUT high-Z, so the pull-up",
        "   trips; the inputs are fault tolerant (SLVSE13J p. 17). Absent state: none (always fitted).",
        "4. Software cannot override it: each enable's driver reaches it through 1 kΩ (wired-AND),",
        "   CE has no software driver, and P05 reads THERM_TRIP_N behind its own FET.",
        "5. Placement: the NTC reads the board's mean temperature, >= 5 mm from the SoC, the RK809, the",
        "   OPA1622s and the converters' inductors; each FET beside its target.",
    ])
