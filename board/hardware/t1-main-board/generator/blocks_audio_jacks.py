"""The headphone jacks (feature blocks #35, #36) and the audio host-side parts on blk.soc-vccio-b.

Sources and conventions: blocks_audio.py."""

from __future__ import annotations

from draw import Flow, Group, corner_notes, ic, two_pin_h, two_pin_v
from blocks_audio import cap, grp, tvs_group, two_pin_box


def draw_jack_se(s, variants):
    blk = s.block
    f = Flow(s)

    def jack():
        g = Group(s, "3.5 mm jack (SJ2-35954D)")
        u = ic(s, "same-sky", "SJ2-35954D-SMT-TR", 101.6, 101.6, prefix="J", pins=
               {"2": "HPSE_L", "3": "HPSE_R", "4": "GND", "1": "GND", "10": "HP_DET_SE", "11": None},
               extra={"Constraints": "PCB-A-11 PCB-A-17"})
        g.add(u.bbox)
        return g.close()
    grp(f, jack)

    def ties():
        g = Group(s, "Reference net ties at the sleeve (PCB-A-03, -16)")
        g.add(two_pin_box(s, "NT_SENSE", 101.6, 101.6, "HPSE_REF_L", "GND"))
        g.add(two_pin_box(s, "NT_SENSE", 101.6, 114.3, "HPSE_REF_R", "GND"))
        return g.close()
    grp(f, ties)
    grp(f, lambda: tvs_group(s, "ESD and detect (BOM v1 line 36)", ("HPSE_L", "HPSE_R", "HP_DET_SE")))
    s.iface_rows = [
        ["HPSE_L, HPSE_R", "Input", "Left off with blk.hpa-se as the 3.5 mm output module (blk.hp-out-se): the nets "
                                    "go with it"],
        ["HPSE_REF_L, HPSE_REF_R", "Passive", "Tied to ground at the sleeve land by the net-tie copper, on the board in "
                                              "every variant: the DACs' REFA and REFB stay referenced (DS1156F2 §8.3)"],
        ["HP_DET_SE", "Output", "Pull-up on the host side; reads the tip switch"],
    ]
    corner_notes(s, [
        "1. Function: 3.5 mm TRRS jack used as TRS (tip L, ring 1 R, ring 2 and sleeve ground; BOM v1",
        "   line 30); TPD1E10B06 on each output and the detect line (line 36).",
        "2. Absent state: passive; left off only with blk.hpa-se (blk.hp-out-se). Plug detect: the tip switch (pin 10,",
        "   normally closed to the tip, UNVERIFIED by text) on HP_DET_SE, read by expander P10 with its pull-up on the",
        "   host side, so the line reads \"absent\" with the jack left off.",
        "3. HPSE_REF_L and _R (DAC REFA, REFB and the SE references) each a separate trace joining",
        "   ground at the sleeve pin through a net tie (PCB-A-03, PCB-A-16, PCB-A-17); the ties are copper and",
        "   stay with the jack left off, so REFA and REFB keep their ground (DS1156F2 §8.3).",
        "4. Open: RF filter footprints near the jack (PCB-A-19, Q2); the detect polarity (sample).",
    ], w=None)


def draw_jack_bal(s, variants):
    blk = s.block
    f = Flow(s)

    def jack():
        g = Group(s, "4.4 mm jack (GT-3321667P-01)")
        u = ic(s, "g-switch", "GT-3321667P-01", 101.6, 101.6, prefix="J", pins=
               {"7": "HPBAL_L_P", "8": "HPBAL_L_P", "6": "HPBAL_L_N", "4": "HPBAL_R_P", "5": "HPBAL_R_P",
                "2": "HPBAL_R_N", "3": "HPBAL_R_N", "10": "HP_DET_BAL", "9": "GND", "1": "GND"},
               extra={"Constraints": "PCB-A-10 PCB-A-11"})
        g.add(u.bbox)
        return g.close()
    grp(f, jack)
    grp(f, lambda: tvs_group(s, "ESD (BOM v1 line 36)",
                             ("HPBAL_L_P", "HPBAL_L_N", "HPBAL_R_P", "HPBAL_R_N", "HP_DET_BAL")))
    s.iface_rows = [
        ["HPBAL_L_P, _L_N, _R_P, _R_N", "Input", "Left off with blk.hpa-bal as the 4.4 mm output module "
                                                 "(blk.hp-out-bal): the nets go with it"],
        ["HP_DET_BAL", "Output", "Pull-up on the host side; reads the detect switch"],
    ]
    corner_notes(s, [
        "1. Function: 4.4 mm 5-pole jack (L+, L-, R+, R-, GND; JEITA RC-8141C, BOM v1 line 31);",
        "   TPD1E10B06 on each leg and the detect line (line 36).",
        "2. Absent state: passive; left off only with blk.hpa-bal (blk.hp-out-bal). Detect: pin 10 to HP_DET_BAL,",
        "   pin 9 to ground (switch state UNVERIFIED on the drawing), read by expander P11 with its pull-up on the",
        "   host side, so the line reads \"absent\" with the jack left off.",
        "3. Pin-to-pad assignment UNVERIFIED (libs kicad/ note): check against a sample before boards.",
        "4. Open: RF filter footprints near the jack (PCB-A-19, Q2); the Pentaconn alternate land.",
    ])


# ---------------------------------------------------------------------- host side (blk.soc-vccio-b)

def draw_host(s, y0, variants, y_right=None):
    """Absent-state and isolation parts of blk.audio on the host side (feature blocks §1). The
    isolation group starts at y0, the pulls group at y_right (default y0)."""
    blk = s.block
    s.group_box("DAC I2C isolation (BOM v1 line 133, G2)", 25.4, y0, 132.08, 63.5)
    cap(s, "C_100n_0402", 33.02, y0 + 25.4, "vcca1v8_pmu")
    ic(s, "texas-instruments", "SN74LVC2G66DCUR", 83.82, y0 + 33.02,
       {"1A": "I2C2_SCL", "1B": "DAC_I2C_SCL", "1C": "DAC_DIG_1V8", "2A": "I2C2_SDA", "2B": "DAC_I2C_SDA",
        "2C": "DAC_DIG_1V8", "VCC": "vcca1v8_pmu", "GND": "GND"})
    for i, (net, alt) in enumerate((("SCL", "I2C2_SCL"), ("SDA", "I2C2_SDA"))):
        two_pin_v(s, "R_4k7", 116.84 + i * 15.24, y0 + 20.32, "DAC_DIG_1V8", f"DAC_I2C_{net}", blk)   # rail values apart
        two_pin_h(s, "R_0_0402", 129.54, y0 + 45.72 + i * 10.16, alt, f"DAC_I2C_{net}", blk,
                  extra={"Alternate": "dac-i2c-bypass"}, dnp=True)
    y0 = y0 if y_right is None else y_right
    s.group_box("Host-side pulls of the audio and coprocessor blocks, RX clock option (B9; pinout v1)", 170.18, y0, 226.06, 63.5)
    pulls = [("R_4k7", "DAC_DIG_1V8", "DAC_INT_N")] + [
        ("R_100k", net, "GND") for net in ("DAC_RST_N", "DAC_VP_EN", "DAC_DIG_EN", "AUDIO_LN_EN", "HPA_SE_EN",
                                           "HPA_BAL_EN", "HPA_LDO_EN", "HPA_RAIL_EN", "RP_IRQ", "RP_BOOTSEL_DRV")]
    for i, (key, a, b) in enumerate(pulls):
        two_pin_v(s, key, 180.34 + i * 19.05, y0 + 25.4, a, b, blk)     # room above for RP_BOOTSEL_DRV
    for i, (a, b) in enumerate((("I2S_BCLK_RX", "I2S_BCLK"), ("I2S_LRCK_RX", "I2S_LRCK"))):
        two_pin_h(s, "R_0_0402", 205.74 + i * 66.04, y0 + 48.26, a, b, blk,
                  extra={"Alternate": "i2s-rx-clocks"}, dnp=True)
