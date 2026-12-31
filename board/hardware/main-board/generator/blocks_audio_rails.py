"""The headphone amplifier's rail sheets (hpa-rails and its two sub-sheets): the rails and their LDOs.

Sources and conventions: blocks_audio.py."""

from __future__ import annotations

from draw import Flow, Group, corner_notes, divider, ic, part, prow, row_need
from sch import snap, snap_up
from blocks_audio import grp, two_pin_box


# ---------------------------------------------------------------------- blk.hpa-rails

def draw_rails_parent(s):
    corner_notes(s, [
        "1. Function: the amplifier rails (feature blocks #32), drawn on two sub-sheets: the +-7 V",
        "   pre-rails with the -7 V enable shifter, and the paired +-6 V LDOs (ADR 0015).",
        "2. Absent state: HPA_RAIL_EN and HPA_LDO_EN pulled down: every rail off.",
        "3. Sub-sheet IDs (blk.hpa-rails-*) are sheets of blk.hpa-rails, as the SoC's sub-sheets.",
    ])


def draw_rails(s, variants):
    blk = s.block
    f = Flow(s)

    def boost():
        g = Group(s, "+7 V pre-rail: TPS65131 boost (ADR 0015 item 2)")
        u = ic(s, "texas-instruments", "TPS65131RGER", 101.6, 101.6,
               {"VIN": "HPA_BOOST_VIN", "INP": "HPA_BOOST_SW", "INN": "VSYS_LV_AUDIO", "ENP": "HPA_RAIL_EN",
                "PSP": "HPA_BOOST_VIN", "ENN": "GND", "PSN": "GND", "NC": None,
                "VPOS": "AUDIO_P7V0", "FBP": "HPA_BOOST_FB", "CP": "HPA_BOOST_CP", "OUTN": None, "VNEG": "GND",
                "FBN": "GND", "CN": None, "VREF": "HPA_BOOST_VREF", "BSW": None,
                "PGND": "GND", "AGND": "GND", "EP": "GND"})
        g.add(u.bbox)
        x0 = u.bbox[2] + 5.08
        s.flag_net("HPA_BOOST_VIN", since=s.mark()[1], side="right")   # fed through the 100 Ω filter
        g.add(two_pin_box(s, "R_100", x0 + 17.78, u.bbox[1] + 7.62, "VSYS_LV_AUDIO", "HPA_BOOST_VIN"))
        g.add(two_pin_box(s, "L_DFE252012F_4R7", x0 + 17.78, u.bbox[1] + 22.86, "VSYS_LV_AUDIO", "HPA_BOOST_SW", prefix="L"))
        yd = u.bbox[1] + 38.1
        d = part(s, "Diode", "PMEG2010AEH", x0 + 22.86, yd, {"2": "", "1": ""}, key="D_PMEG2010AEH", angle=180,
                 prefix="D")
        da, dk = d.pos(d.pin("2")), d.pos(d.pin("1"))
        s.wire(da, (da[0] - 7.62, yd))
        s.point("HPA_BOOST_SW", da[0] - 7.62, yd, "left", "pas")
        s.wire(dk, (dk[0] + 10.16, yd))
        s.flag_at(dk[0] + 5.08, yd, "down", 2.54)
        s.attach("AUDIO_P7V0", dk[0] + 10.16, yd, "right")
        g.add((x0, yd - 7.62, dk[0] + 25.4, yd + 10.16))
        dv = g.add(divider(s, x0 + 15.24, yd + 25.4, "AUDIO_P7V0", "HPA_BOOST_FB", "GND", "R_475k", "R_100k_0603",
                           cff="C_15p_0402"))
        g.add(prow(s, max(x0 + 50.8, snap_up(dv[2] + 5.08)), yd + 33.02, [("C_10n_0402_C0G", "HPA_BOOST_CP", "GND"),
                                              ("C_220n_0402", "HPA_BOOST_VREF", "GND")]))
        g.add(prow(s, u.bbox[0] + 2.54, u.bbox[3] + 15.24, [("C_100n_0402", "HPA_BOOST_VIN", "GND"),
                                                           ("C_4u7_0402", "VSYS_LV_AUDIO", "GND"), ("C_4u7_0402", "VSYS_LV_AUDIO", "GND"),
                                                           ("C_4u7_0805_25V", "AUDIO_P7V0", "GND"),
                                                           ("C_4u7_0805_25V", "AUDIO_P7V0", "GND"),
                                                           ("C_4u7_0805_25V", "AUDIO_P7V0", "GND"),
                                                           ("C_4u7_0805_25V", "AUDIO_P7V0", "GND")]))
        return g.close()
    grp(f, boost)

    def inverter():
        g = Group(s, "-7 V pre-rail: LMR33630C inverting buck-boost (ADR 0015 item 1)")
        u = ic(s, "texas-instruments", "LMR33630CRNXR", 101.6, 101.6,
               {"VIN": "VSYS_AUDIO", "EN": "HPA_N7_EN", "NC": None, "SW": "HPA_N7_SW", "BOOT": "HPA_N7_BOOT",
                "VCC": "HPA_N7_VCC", "FB": "HPA_N7_FB", "PG": None, "PGND": "AUDIO_N7V0", "AGND": "AUDIO_N7V0"})
        g.add(u.bbox)
        x0 = u.bbox[2] + 5.08
        g.add(two_pin_box(s, "L_XGL4020_222", x0 + 17.78, u.bbox[1] + 7.62, "HPA_N7_SW", "GND", prefix="L"))
        g.add(divider(s, x0 + 15.24, u.bbox[1] + 33.02, "AUDIO_N7V0", "HPA_N7_FB", "GND", "R_16k5", "R_100k_0603",
                      cff="C_22p_0402", cff_on="bottom", flag_top=True))
        g.add(prow(s, x0 + 50.8, u.bbox[1] + 33.02, [("C_100n_0402", "HPA_N7_BOOT", "HPA_N7_SW"),
                                                    ("C_1u_0402", "HPA_N7_VCC", "AUDIO_N7V0")]))
        g.add(prow(s, u.bbox[0] + 2.54, u.bbox[3] + 15.24, [("C_10u_0805_25V", "VSYS_AUDIO", "AUDIO_N7V0"),
                                                           ("C_10u_0805_25V", "VSYS_AUDIO", "AUDIO_N7V0"),
                                                           ("C_4u7_0805_25V", "VSYS_AUDIO", "GND"),
                                                           ("C_22u_1206_16V", "AUDIO_N7V0", "GND"),
                                                           ("C_22u_1206_16V", "AUDIO_N7V0", "GND"),
                                                           ("C_22u_1206_16V", "AUDIO_N7V0", "GND")]))
        return g.close()
    grp(f, inverter)

    def shifter():
        g = Group(s, "-7 V enable level shifter (SNVA856B Fig. 7-1)")
        q1 = part(s, "Transistor_FET", "DMG1012T", 127.0, 116.84, {"1": "HPA_RAIL_EN", "3": "HPA_N7_LS_G", "2": "GND"},
                  key="Q_DMG1012T", prefix="Q")
        g.add((101.6, 101.6, 139.7, 129.54))     # the gate's HPA_RAIL_EN label inside the group
        g.add(prow(s, 147.32, 109.22, [("R_100k", "VSYS_AUDIO", "HPA_N7_LS_G")]))
        part(s, "Transistor_FET", "DMP3099L", 175.26, 116.84, {"1": "HPA_N7_LS_G", "3": "VSYS_AUDIO", "2": "HPA_N7_LS_D"},
             key="Q_DMP3099L", prefix="Q")
        g.add((160.02, 101.6, 190.5, snap_up(124.46 + len("HPA_N7_LS_D") * 1.16 + 2.54)))   # the drain label below
        g.add(prow(s, 200.66, 109.22, [("R_100k", "HPA_N7_LS_D", "HPA_N7_EN"), ("R_100k", "HPA_N7_EN", "AUDIO_N7V0")]))
        return g.close()
    grp(f, shifter)

    s.iface_rows = [
        ["HPA_RAIL_EN", "Input", "100 kΩ pull-down on the host side (blk.soc-vccio-b): both pre-rails off"],
        ["AUDIO_P7V0, AUDIO_N7V0", "Supply out", "Off; the LDOs behind them off first (power tree §6.3)"],
    ]
    s.rail_rows = [
        ["VSYS_LV_AUDIO", "2 x 4.7 µF (INP, INN); 100 nF at VIN behind 100 Ω", "SLVS493E Fig. 8-1, Table 8-1"],
        ["AUDIO_P7V0", "4 x 4.7 µF 25 V X7R; 15 pF feed-forward", "BOM v1 line 111 (SLVS493E Eq. 7, 11)"],
        ["VSYS_AUDIO (-7 V IC)", "2 x 10 µF 25 V to -7 V; 4.7 µF 25 V to GND", "BOM v1 line 118 (SNVA856B Fig. 3-1)"],
        ["AUDIO_N7V0", "3 x 22 µF 16 V X7R 1206; 22 pF feed-forward", "BOM v1 line 118"],
    ]
    corner_notes(s, [
        "1. Function: AUDIO_P7V0 (TPS65131 boost from VSYS_LV_AUDIO, 475 kΩ / 100 kΩ: 6.97 V), AUDIO_N7V0",
        "   (LMR33630C inverting buck-boost from VSYS_AUDIO, IC ground = -7 V, 100 kΩ / 16.5 kΩ: -7.06 V), then",
        "   HPA_P6V0 / HPA_N6V0 from two LT3045 and two LT3094 in parallel (ADR 0015; BOM lines 22-26, 116-119).",
        "2. Absent state: HPA_RAIL_EN and HPA_LDO_EN pulled down on the host side: both pre-rails and",
        "   the LDOs off.",
        "3. TPS65131 inverter half unused: ENN, PSN, VNEG, FBN to ground, OUTN and CN open, INN on",
        "   VSYS_LV_AUDIO with 4.7 µF (BOM line 22; no single-output case in SLVS493E, UNVERIFIED).",
        "4. LMR33630C: EN through the two-FET shifter of SNVA856B Fig. 7-1; PG and NC unused.",
        "5. LDOs: SET tied, 2 x 60.4 kΩ (6.04 V), 2 x 0.47 µF (≈ 65 ms); RILIM 523 Ω / 13.0 kΩ; PGFB to",
        "   IN; PG open; OUT and OUTS joined, then a 20 mΩ trace ballast (net tie) to the shared rail.",
        "6. Sequence: HPA_LDO_EN at least 10 ms after HPA_RAIL_EN (power tree §6.2).",
        "7. Constraints: PCB-A-06, -14, -15. Unless noted: resistors 1 % 0402; X7R capacitors.",
    ])


def draw_ldos(s, variants):
    blk = s.block
    f = Flow(s)

    def ldo_pair(title, name, vin, vout, setn, rlim, cin, sign):
        g = Group(s, title)
        x = 101.6
        for i in range(2):
            tag = f"HPA_{sign}6_{'AB'[i]}"
            pins = {"IN": vin, "EN/UV": "HPA_LDO_EN", "PGFB": vin, "ILIM": f"{tag}_ILIM", "SET": setn,
                    "OUT": tag, "OUTS": tag, "PG": None, "GND": "GND"}
            if name == "LT3094EDD":
                pins["VIOC"] = None
            u = ic(s, "analog-devices", name, x, 101.6, pins)
            g.add(u.bbox)
            nt = two_pin_box(s, "NT_BALLAST", u.bbox[2] + 7.62, u.bbox[1] + 7.62, tag, vout, stub=5.08, above=True)
            g.add(nt)
            if i == 0:
                s.flag_at(u.bbox[2] + 7.62 + 2.54 + 2.54, u.bbox[1] + 7.62, "down", 2.54)
            b1 = prow(s, u.bbox[0] + 2.54, u.bbox[3] + 20.32, [(rlim, f"{tag}_ILIM", "GND")] +
                      [(k, vin, "GND") for k in cin])
            g.add(b1)
            # the three output capacitors (BOM v1.18 item 5) on a row of their own below
            out = [("C_22u_0805_16V_LP", tag, "GND")] * 3
            g.add(prow(s, u.bbox[0] + 2.54, snap(b1[3] + 2.54 + row_need(out) + 3.81), out))
            # pitch: the first ballast's rail text clears the second device's upright IN rail
            x = snap(x + 83.82)
        row = [("R_60k4_TF", setn, "GND"), ("R_60k4_TF", setn, "GND"), ("C_470n_0603", setn, "GND"),
               ("C_470n_0603", setn, "GND")]
        # below the row above, its label clear of that row's ground symbols
        g.add(prow(s, 101.6, snap(max(b[3] for b in g.boxes) + 2.54 + row_need(row) + 3.81), row))
        return g.close()
    grp(f, lambda: ldo_pair("+6 V: two LT3045 in parallel (ADR 0015 item 3)", "LT3045EDD", "AUDIO_P7V0", "HPA_P6V0",
                            "HPA_P6_SET", "R_523", ("C_4u7_0805_X7R",), "P"))
    grp(f, lambda: ldo_pair("-6 V: two LT3094 in parallel (ADR 0015 item 3)", "LT3094EDD", "AUDIO_N7V0", "HPA_N6V0",
                            "HPA_N6_SET", "R_13k", ("C_22u_0805_16V_LP",) * 3, "N"))
    s.iface_rows = [
        ["HPA_LDO_EN", "Input", "Pulled down on the host side: the four LDOs off"],
        ["AUDIO_P7V0, AUDIO_N7V0", "Supply in", "From blk.hpa-rails-pre"],
        ["HPA_P6V0, HPA_N6V0", "Supply out", "Off with HPA_LDO_EN low; OPA1622 EN low first (power tree §6.3)"],
    ]
    s.rail_rows = [
        ["AUDIO_P7V0", "4.7 µF per LT3045", "BOM v1 line 110 (LT3045 Rev. D pp. 16-21)"],
        ["AUDIO_N7V0", "3 x 22 µF 16 V 0805 (1.0 mm) per LT3094", "10 µF minimum at IN (LT3094 Rev. B p. 20): 11.3 µF effective at 7.06 V (BOM v1.18 item 5)"],
        ["HPA_P6V0, HPA_N6V0", "3 x 22 µF 16 V 0805 (1.0 mm) per device at OUT, before the ballast", "10 µF minimum (LT3045 Rev. D p. 16): 13.4 µF effective at 6.04 V (BOM v1.18 item 5); ESR < 20 / 30 mΩ"],
    ]
    corner_notes(s, [
        "1. Function: HPA_P6V0 from two LT3045 and HPA_N6V0 from two LT3094 in parallel, as both ADI",
        "   datasheets describe (LT3045 p. 21 Fig. 7, LT3094 p. 25 Fig. 15; ADR 0015 item 3).",
        "2. Absent state: HPA_LDO_EN pulled down: the four LDOs off; enabled >= 10 ms after HPA_RAIL_EN.",
        "3. SET tied per rail, RSET 2 x 60.4 kΩ (200 µA x 30.2 kΩ = 6.04 V), CSET 2 x 0.47 µF (≈ 65 ms);",
        "   RILIM 523 Ω (LT3045) / 13.0 kΩ (LT3094) per device: pair limits 516-631 / 519-646 mA.",
        "4. PGFB tied to IN (fast start-up off), PG open; OUT and OUTS joined at each device, then a",
        "   20 mΩ PCB trace ballast (net tie) to the shared rail. LT3094 exposed pad is IN (-7 V).",
        "5. Constraints: PCB-A-06, PCB-A-14. Unless noted: resistors 1 % 0603, capacitors X7R.",
    ])
