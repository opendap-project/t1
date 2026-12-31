"""blk.audio's supply, master clock and DAC sheets: the audio supplies, the master clocks and each DAC channel.

Sources and conventions: blocks_audio.py."""

from __future__ import annotations

import library
from draw import Flow, Group, corner_notes, hpart, ic, prow, under
from sch import snap_up
from blocks_audio import grp, ic_group, link_group, parts_group, two_pin_box


# ---------------------------------------------------------------------- blk.audio-supply

def draw_supply(s, variants):
    blk = s.block
    f = Flow(s)
    grp(f, lambda: ic_group(s, "DAC_VP switch", "texas-instruments", "TPS22916CYFPR",
                            {"VIN": "VSYS_LV_AUDIO", "ON": "DAC_VP_EN", "VOUT": "DAC_VP",
                             "GND": "GND"}, rows=[[("C_1u_0402", "VSYS_LV_AUDIO", "GND")]]))
    grp(f, lambda: ic_group(s, "DAC_DIG_1V8 switch", "texas-instruments", "TPS22916CYFPR",
                            {"VIN": "vcc_1v8", "ON": "DAC_DIG_EN", "VOUT": "DAC_DIG_1V8_SRC", "GND": "GND"}, rows=[[("C_1u_0402", "vcc_1v8", "GND")]]))
    grp(f, lambda: link_group(s, "LINK_L1", "DAC_DIG_1V8_SRC", "DAC_DIG_1V8", variants, "Link #25"))

    def buck():
        g = Group(s, "AUDIO_2V2 pre-buck (TPS62840)")
        u = ic(s, "texas-instruments", "TPS62840DLCR", 101.6, 101.6,
               {"VIN": "VSYS_LV_AUDIO", "EN": "AUDIO_LN_EN", "MODE": "GND", "STOP": "GND", "VSET": "AUDIO_VSET",
                "SW": "AUDIO_SW", "VOS": "AUDIO_2V2_SRC", "GND": "GND"})
        g.add(u.bbox)
        g.add(two_pin_box(s, "L_DFE201610E_2R2", u.bbox[2] + 22.86, 93.98, "AUDIO_SW", "AUDIO_2V2_SRC", prefix="L"))
        g.add(under(s, u.bbox, [("C_4u7_0402_10V", "VSYS_LV_AUDIO", "GND"), ("R_4k32", "AUDIO_VSET", "GND"),
                                ("C_10u_0402_4V", "AUDIO_2V2_SRC", "GND")], x=u.bbox[0] + 2.54))
        return g.close()
    grp(f, buck, newline=True)
    grp(f, lambda: link_group(s, "LINK_L1", "AUDIO_2V2_SRC", "AUDIO_2V2", variants, "Link #26"))
    s.iface_rows = [
        ["DAC_VP_EN, DAC_DIG_EN", "Input", "Pulled down on the host side (blk.soc-vccio-b): switches off"],
        ["AUDIO_LN_EN", "Input", "Pulled down on the host side: TPS62840 off, output discharged"],
    ]
    s.rail_rows = [
        ["VSYS_LV_AUDIO", "1 µF; 4.7 µF 10 V (TPS62840 VIN)", "TPS22916C CIN 1 µF (BOM v1 line 50); TPS62840 CI 4.7 µF (SLVSEC6D Table 2)"],
        ["vcc_1v8", "1 µF", "TPS22916C CIN 1 µF (BOM v1 line 50)"],
        ["AUDIO_2V2", "10 µF 4 V", "TPS62840 CO 10 µF (SLVSEC6D Table 2); each LDO adds 2.2 µF"],
    ]
    corner_notes(s, [
        "1. Function: DAC_VP (TPS22916C from VSYS_LV: VP of both CS43198), DAC_DIG_1V8 (TPS22916C from",
        "   vcc_1v8: VD, VL, VCP, the I2C2 switch controls, the MCLK interlock) and AUDIO_2V2 (TPS62840",
        "   at 2.2 V, VSET 4.32 kΩ, SLVSEC6D Table 1) for the VA and MCLK_1V8 LDOs (power tree §2, §3).",
        "2. Absent state: enables pulled down on the host side; QOD tied to VOUT empties DAC_VP and",
        "   DAC_DIG_1V8 at switch-off (SLVSEN5B §8.3.3); the TPS62840 discharges its output via VOS.",
        "3. Sequence (power tree §6.2): DAC_VP_EN first, then DAC_DIG_EN and AUDIO_LN_EN; VP off last.",
        "4. TPS62840 MODE and STOP low: power save (SLVSEC6D p. 5); MODE high is the fallback if",
        "   bursts are audible (UNVERIFIED, BOM v1 line 27). Links L1 #25, #26 (0 Ω in production).",
        "5. VSYS_LV_AUDIO: the audio branch of VSYS_LV behind the 0x41 INA236 shunt (blk.current-monitors).",
        "6. Unless noted: resistors 1 % 0402; capacitors X5R/X7R rated at least twice the rail.",
    ])


# ---------------------------------------------------------------------- blk.mclk

def draw_mclk(s, variants):
    blk = s.block
    f = Flow(s)
    grp(f, lambda: ic_group(s, "Interlock (G3)", "texas-instruments", "SN74LVC1G57DCKR",
                            {"In0": "vcca1v8_pmu", "In1": "AUDIO_LN_EN", "In2": "DAC_DIG_1V8", "Y": "MCLK_3V1_EN",
                             "VCC": "vcca1v8_pmu", "GND": "GND"}, rows=[[("C_100n_0402", "vcca1v8_pmu", "GND")]]))
    grp(f, lambda: link_group(s, "LINK_L1", "VSYS_LV_AUDIO", "MCLK3V1_IN", variants, "Link #27"))
    grp(f, lambda: ic_group(s, "MCLK_3V1 LDO", "texas-instruments", "TPS7A2031PDBVR",
                            {"IN": "MCLK3V1_IN", "EN": "MCLK_3V1_EN", "N/C": None, "OUT": "MCLK_3V1", "GND": "GND"},
                            rows=[[("C_2u2_0402_LDO", "MCLK3V1_IN", "GND"), ("C_2u2_0402_LDO", "MCLK_3V1", "GND")]]))
    grp(f, lambda: link_group(s, "LINK_L1", "AUDIO_2V2", "MCLK1V8_IN", variants, "Link #36"))
    grp(f, lambda: ic_group(s, "MCLK_1V8 LDO (ADR 0019 item 3)", "texas-instruments", "TPS7A2018PDBVR",
                            {"IN": "MCLK1V8_IN", "EN": "DAC_DIG_1V8", "N/C": None, "OUT": "MCLK_1V8", "GND": "GND"},
                            rows=[[("C_2u2_0402_LDO", "MCLK1V8_IN", "GND"), ("C_2u2_0402_LDO", "MCLK_1V8", "GND")]]))

    def oscillators():
        g = Group(s, "Oscillators (ADR 0019 item 1)")
        for i, (mpn, fam, en, val) in enumerate((("NSC5083D-45.158M", "441", "MCLK441_EN", "45.1584 MHz"),
                                                 ("NSC5083D-49.152M", "48", "MCLK48_EN", "49.152 MHz"))):
            x, y = 101.6 + i * 106.68, 101.6
            sym = library.load("ndk", mpn)
            pl = s.place(sym, s.next_ref("Y"), x + 38.1, y, fields={"Block": blk}, value=val)
            s.connect_all(pl, {"4": "MCLK_3V1", "2": "GND"})
            st, out = pl.pos(pl.pin("1")), pl.pos(pl.pin("3"))
            ll, lr = hpart(s, "R_0_0402", st[0] - 7.62, y)          # ST through a 0 Ohm footprint
            s.wire(lr, st)
            s.wire(ll, (ll[0] - 2.54, y))
            s.point(en, ll[0] - 2.54, y, "left", "pas")
            ol, orr = hpart(s, "R_33", out[0] + 7.62, y)             # 33 Ohm into the shared net
            s.wire(out, ol)
            s.wire(orr, (orr[0] + 2.54, y))
            s.point("MCLK_OSC", orr[0] + 2.54, y, "right", "pas")
            g.add((ll[0] - 2.54 - len(en) * 1.16 - 1.27, y - 25.4, orr[0] + 2.54 + 11.0, y + 20.32))
        return g.close()
    grp(f, oscillators)
    grp(f, lambda: parts_group(s, "Pulls and bypass", [
        [("R_100k", "MCLK441_ST", "GND"), ("R_100k", "MCLK48_ST", "GND"), ("R_100k", "MCLK_OSC", "GND"),
         ("R_100k", "MCLK_DIV_RUN", "GND"), ("C_10n_0402", "MCLK_3V1", "GND"), ("C_10n_0402", "MCLK_3V1", "GND")]]))

    def dividers():
        g = Group(s, "Dividers by two (ADR 0019 item 2)")
        x = 101.6
        for i, side in enumerate(("L", "R")):
            u = ic(s, "texas-instruments", "SN74AUC1G74DCUR", x, 101.6,
                   {"D": f"DIV{side}_QN", "CLK": "MCLK_OSC", "~{PRE}": "MCLK_1V8", "~{CLR}": "MCLK_DIV_RUN",
                    "Q": "", "~{Q}": f"DIV{side}_QN", "VCC": "MCLK_1V8", "GND": "GND"})
            q = u.pos(u.pin("Q"))
            # Q through 27 Ohm to XTI; the resistor past the Q-bar label one row below
            rl, rr = hpart(s, "R_27", snap_up(q[0] + 2.54 + len(f"DIV{side}_QN") * 1.16 + 1.27 + 5.08), q[1])
            s.wire(q, rl)
            s.wire(rr, (rr[0] + 2.54, q[1]))
            s.point(f"MCLK_{side}", rr[0] + 2.54, q[1], "right", "out")
            g.add(u.bbox)
            g.add((u.bbox[0], u.bbox[1], rr[0] + 2.54 + 10.16, u.bbox[3]))
            x = rr[0] + 48.26
        g.add(prow(s, x - 20.32, 93.98, [("C_100n_0402", "MCLK_1V8", "GND"), ("C_100n_0402", "MCLK_1V8", "GND")]))
        return g.close()
    grp(f, dividers)
    s.iface_rows = [
        ["MCLK441_EN, MCLK48_EN", "Input", "100 kΩ pull-down after the 0 Ω: both oscillators tri-stated"],
        ["MCLK_DIV_RUN", "Input", "100 kΩ pull-down: dividers held clear"],
        ["MCLK_L, MCLK_R", "Output", "Low while the dividers are held or unpowered (G3)"],
    ]
    s.rail_rows = [
        ["vcca1v8_pmu", "100 nF", "Gate VCC bypass (capture choice; SCES414P gives none)"],
        ["MCLK_3V1", "2.2 µF + 2 x 10 nF", "TPS7A20 COUT 0.47 µF effective minimum (SBVS338H §5.3; BOM v1.18 item 2); 0.01 µF per oscillator (NZ2520SDA p. 1)"],
        ["MCLK_1V8", "2.2 µF + 2 x 100 nF", "TPS7A20 COUT 0.47 µF effective minimum; 100 nF per divider (BOM v1 line 140)"],
        ["LDO inputs", "2.2 µF each", "TPS7A20 CIN 0.47 µF effective minimum (SBVS338H §5.3; BOM v1.18 item 2)"],
    ]
    corner_notes(s, [
        "1. Function: NDK NSC5083D at 45.1584 / 49.152 MHz on MCLK_3V1 (TPS7A2031), one at a time,",
        "   33 Ω each into MCLK_OSC (100 kΩ pull-down); one SN74AUC1G74 per DAC divides by two (Q-bar",
        "   to D, PRE-bar high), Q through 27 Ω to its XTI (ADR 0019; BOM v1 lines 20, 21, 29, 139, 140).",
        "2. Absent state: ST pulled down, dividers held by MCLK_DIV_RUN. MCLK_3V1 EN = AUDIO_LN_EN AND",
        "   DAC_DIG_1V8 (SN74LVC1G57 with In0 high: Y = In1 AND In2, SCES414P Table 1) and MCLK_1V8",
        "   EN = DAC_DIG_1V8, so no clock reaches an unpowered XTI (G3).",
        "3. Start (ADR 0019 item 6): ST and CLR-bar low before the rails; CLR-bar released while",
        "   MCLK_OSC is low; then one ST high. Family change: DACs to the RCO, CLR-bar low, swap ST.",
        "4. Layout (item 5): one cluster; oscillator to divider <= 10 mm, divider to XTI <= 15 mm.",
        "5. Open: ST rating at 3.3 V drive into a 3.1 V or unpowered oscillator (pinout O11);",
        "   the 45.1584 MHz value on an NDK document (UNVERIFIED). Links L1 #27, #36.",
        "6. Unless noted: resistors 1 % 0402; capacitors X7R.",
    ])


# ---------------------------------------------------------------------- blk.dac-l, blk.dac-r

def draw_dac(s, variants, side):
    """Both DAC sheets come from this function, mirrored by reference block (CRAFT-87)."""
    blk = s.block
    master = side == "L"
    n = f"DAC{side}"
    va = "DAC1_VA" if master else "DAC2_VA"
    f = Flow(s)

    def serial():
        g = Group(s, "Serial port (BOM v1 lines 134, 141)")
        rows = [("I2S_SDO0", f"{n}_SDIN", "R_0_0402"),
                ("I2S_BCLK", f"{n}_SCLK", "R_22" if master else "R_0_0402"),
                ("I2S_LRCK", f"{n}_LRCK", "R_22" if master else "R_0_0402"),
                (f"DSD_{side}", f"{n}_DSDA", "R_0_0402"),
                ("I2S_BCLK", f"{n}_DSDCLK", "R_0_0402")]
        for i, (a_, b_, key) in enumerate(rows):
            g.add(two_pin_box(s, key, 101.6, 101.6 + i * 15.24, a_, b_))
        if not master:
            g.add(prow(s, 101.6 - 3.81, 101.6 + 5 * 15.24 + 5.08, [("R_4k99", f"{n}_ADR", "GND")]))
        return g.close()
    grp(f, serial)
    pins = {"SCL": "DAC_I2C_SCL", "SDA": "DAC_I2C_SDA", "ADR": "GND" if master else f"{n}_ADR",
            "RESET": "DAC_RST_N", "SDIN1": f"{n}_SDIN", "SCLK1": f"{n}_SCLK", "LRCK1": f"{n}_LRCK",
            "DSDA/SDIN2": f"{n}_DSDA", "DSDB/LRCK2": None, "DSDCLK/SCLK2": f"{n}_DSDCLK",
            "XTI/MCLK": f"MCLK_{side}", "XTO": None, "HP_DETECT": "GND",
            "AOUTA": f"{n}_AOUT_P", "REFA": f"HPSE_REF_{side}", "AOUTB": f"{n}_AOUT_N", "REFB": f"HPSE_REF_{side}",
            "INT": "DAC_INT_N", "CLKOUT": None, "TSO": None,
            "FILT+": f"{n}_FILTP", "FILT-": f"{n}_FILTN", "-VA": f"{n}_NVA", "FLYP_VA": f"{n}_FLYP_VA",
            "FLYN_VA": f"{n}_FLYN_VA", "VCP_FILT+": f"{n}_VCPF_P", "VCP_FILT-": f"{n}_VCPF_N",
            "FLYP_VCP": f"{n}_FLYP_VCP", "FLYC_VCP": f"{n}_FLYC_VCP", "FLYN_VCP": f"{n}_FLYN_VCP",
            "VA": va, "VCP": "DAC_DIG_1V8", "VP": "DAC_VP", "VD": "DAC_DIG_1V8", "VL": "DAC_DIG_1V8",
            "GNDA": "GND", "GNDCP": "GND", "GNDD": "GND", "EP": "GND"}
    grp(f, lambda: ic_group(s, "CS43198 in mono mode (DS1156F2 Fig. 2-2)", "cirrus-logic", "CS43198-CNZR", pins,
                            extra={"Constraints": "PCB-A-01 PCB-A-02 PCB-A-04 PCB-A-05"}))
    # the VA supply (link, LDO) as a column beside the converter; the wide capacitor group below
    from blocks_should import column
    col = column(s, f)
    grp(col, lambda: link_group(s, "LINK_L1", "AUDIO_2V2", f"{n}_VA_IN", variants, f"Link #{28 if master else 29}"))
    grp(col, lambda: ic_group(s, "VA LDO (TPS7A2018)", "texas-instruments", "TPS7A2018PDBVR",
                            {"IN": f"{n}_VA_IN", "EN": "AUDIO_LN_EN", "N/C": None, "OUT": va, "GND": "GND"},
                            rows=[[("C_2u2_0402_LDO", f"{n}_VA_IN", "GND"), ("C_2u2_0402_LDO", va, "GND")]]))
    grp(f, lambda: parts_group(s, "Supplies and charge pumps (Fig. 2-1)", [
        [("C_100n_0402", "DAC_DIG_1V8", "GND"), ("C_100n_0402", "DAC_DIG_1V8", "GND"),
         ("C_2u2_0402", "DAC_DIG_1V8", "GND"), ("C_100n_0402", "DAC_VP", "GND"), ("C_4u7_0603_10V", "DAC_VP", "GND")],
        [("C_2u2_0402", va, "GND"), ("C_15u_0603", va, f"{n}_FILTP"), ("C_2u2_0402", f"{n}_NVA", "GND"),
         ("C_15u_0603", f"{n}_NVA", f"{n}_FILTN")],
        [("C_2u2_0402", f"{n}_FLYP_VA", f"{n}_FLYN_VA"), ("C_2u2_0402", f"{n}_VCPF_P", "GND"),
         ("C_2u2_0402", f"{n}_VCPF_N", "GND")],
        [("C_2u2_0402", f"{n}_FLYP_VCP", f"{n}_FLYC_VCP"), ("C_2u2_0402", f"{n}_FLYC_VCP", f"{n}_FLYN_VCP")]]))
    s.iface_rows = [
        ["I2S_SDO0, I2S_BCLK, I2S_LRCK, DSD_x", "Bidirectional", "Series parts here; the SoC parks the lines low (G2, G21)"],
        ["DAC_I2C_SCL, DAC_I2C_SDA", "Bidirectional", "Isolated on the host side while DAC_DIG_1V8 is off (G2)"],
        ["DAC_RST_N", "Input", "Pulled down on the host side: converter in reset (PCB-A-13)"],
        ["DAC_INT_N", "Output", "Open drain; pull-up on DAC_DIG_1V8 on the host side"],
        [f"MCLK_{side}", "Input", "Low while the dividers are held or off"],
        [f"{n}_AOUT_P, {n}_AOUT_N", "Output", "Into both output stages"],
        [f"HPSE_REF_{side}", "Passive", "REFA, REFB to the 3.5 mm sleeve through its net tie (PCB-A-03, -16)"],
    ]
    s.rail_rows = [
        ["DAC_DIG_1V8", "VL, VD 100 nF each; VCP 2.2 µF", "DS1156F2 Fig. 2-1"],
        ["DAC_VP", "100 nF + 4.7 µF 10 V", "DS1156F2 Fig. 2-1"],
        [va, "2.2 µF; FILT+ 15 µF to VA; LDO 2.2 µF", "DS1156F2 Fig. 2-1; SBVS338H Fig. 7-4"],
        ["-VA, VCP_FILT±", "2.2 µF each; flying 2.2 µF x 3", "DS1156F2 Fig. 2-1, internal VCP_FILT (EXT_VCPFILT = 0)"],
    ]
    corner_notes(s, [
        f"1. Function: Cirrus Logic CS43198 for the {'left' if master else 'right'} channel in mono mode (dual mono, BOM v1",
        "   line 18): AOUTA and AOUTB a differential pair into both output stages; I2C2 address "
        + ("0x30 (ADR to ground)." if master else "0x31 (ADR 4.99 kΩ to ground)."),
        "2. Absent state: never omitted (T1-040). RESET held low by the host-side pull-down; INT pulled",
        "   up only on DAC_DIG_1V8; I2C isolated while DAC_DIG_1V8 is off (G2).",
        "3. " + ("Clock master: SCLK1 and LRCK1 drive I2S_BCLK and I2S_LRCK through 22 Ω (HDG p. 70)."
                 if master else "Clock slave: SCLK1 and LRCK1 from the left DAC through 0 Ω."),
        "   XTI/MCLK from its own divider (blk.mclk); XTO, CLKOUT, TSO and DSDB/LRCK2 unused.",
        "   DSD: DSDA from DSD_x, DSDCLK from I2S_BCLK (native DSD reserved, blackbird-os ADR 0006).",
        "4. HP_DETECT tied low: plug detection is on the jacks (expander P10, P11).",
        "5. VA from its own TPS7A2018 (EN = AUDIO_LN_EN) behind link L1; VL, VD, VCP on DAC_DIG_1V8;",
        "   VP on DAC_VP (PCB-A-05). GNDA, GNDCP, GNDD and the pad in one ground (PCB-A-01, -02).",
        "6. Open: series values other than 0 Ω (bring-up, G2); CS43198 pins fail-safe unpowered (UNVERIFIED).",
    ])
