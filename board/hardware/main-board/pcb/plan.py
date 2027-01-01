"""Placement plan of the T1 main board: zones per block, fixed parts, targets and the placement
decisions taken at this stage (pure Python data).

Sources: floorplan v1 (docs/specs/floorplan.md) for the zones, the fixed parts and the
corridors; ADR 0016 for the sides and heights; ADR 0018 for the antenna feeds; ADR 0020 for the
battery contacts; the BGA escape study for the SoC's position and its decoupling under the ball
field. Every change against floorplan v1 is a row of DELTAS with its reason; docs/specs/placement.md
records them as decisions.
"""

from __future__ import annotations

import geometry as g

# ---- block -> zone (floorplan v1 §2). Sub-sheets follow their parent block.
ZONE_OF_BLOCK = {}
for _b in ("soc", "soc-ddr", "soc-pmuio", "soc-ground", "soc-phy", "soc-power", "soc-vccio-a", "soc-vccio-b",
           "lpddr4x", "emmc", "microsd", "pmic", "vdd-cpu", "pwr-3v3-sys", "rp2354", "rp2354-core",
           "rp2354-power", "tpm", "gpio-expander", "board-id", "imu", "haptics", "nfc-tag",
           "status-led", "maskrom", "buttons", "debug"):
    ZONE_OF_BLOCK["blk." + _b] = "CORE"
for _b in ("audio", "audio-supply", "mclk", "dac-l", "dac-r", "hpa-se", "hpa-bal", "hpa-bal-l", "hpa-bal-r",
           "hpa-rails", "hpa-rails-ldo", "jack-se", "jack-bal", "mic-ambient"):
    ZONE_OF_BLOCK["blk." + _b] = "AUDIO"
for _b in ("charger", "charger-input", "charger-core", "charger-battery", "gauge", "pwr-vsys-lv", "pwr-5v1",
           "hat-5v", "usb-vbus-out", "current-monitors", "hpa-rails-pre", "speaker", "fp-backlight",
           "cover-detect"):
    ZONE_OF_BLOCK["blk." + _b] = "POWER"
for _b in ("usb-c", "hat-signals", "fp-connector", "fp-display", "fp-controls", "mic-main"):
    ZONE_OF_BLOCK["blk." + _b] = "IO"
for _b in ("radio", "radio-module", "radio-power", "antennas"):
    ZONE_OF_BLOCK["blk." + _b] = "RADIO"

# Sides a flat test pad may take (placement v1 decision 9, revised 2026-10-28: flying probe for
# prototypes and first runs, board ADR 0027): both, front first on a tie
TEST_PAD_SIDES = ("F", "B")

# The faceplate connection area carries the FH35C and its ESD only (ADR 0016 item 1, floorplan v1 §2)
FACEPLATE_REFS = {"J5301", "U5301", "U5302", "U5303", "U5304", "U5305", "U5306", "U5307", "U5308", "D5301"}

# ---- fixed parts: ref -> (x, y, rotation, side, reason). A part on the back is placed as KiCad's
# Flip left-right followed by SetOrientationDegrees(rot) (packer.transform): its local y is mirrored,
# a top/bottom mirror, so at rotation 0 a ball on the footprint's left stays on the left and a ball
# at its top goes to the bottom. Rotation 180 on the back is the left/right mirror. Check a back
# part's ball groups against the parts they serve with FACING below, never by assumption.
# The rest of the fixed-part syntax: "edge:bottom"/"edge:top" as y puts the
# courtyard against that edge with the mouth outward (rotation chosen by build.py as in the floorplan
# study); x then is the courtyard centre.
SOC = (0.0, 10.0)
FIXED = {
    "U1301": (SOC[0], SOC[1], 180, "B", "RK3566 on the back at the floorplan's and escape study's position (ADR 0016 item 3); rotation 180, the left/right mirror, puts its DDR balls toward the LPDDR4X, its eMMC balls toward the eMMC and its DSI balls toward the FH35C (FACING)"),
    "U2101": (16.9, 11.0, 0, "B", "LPDDR4X right of the SoC, facing the SoC's DDR balls, channels A and B in the SoC's order (FACING_ORDER); 2.05 mm courtyard gap to the SoC (PCB-D-01)"),
    "U3801": (-17.75, 12.0, 180, "B", "eMMC left of the SoC (floorplan v1); rotation 180 puts its signal balls toward the SoC (FACING)"),
    "U1101": (-4.8, 25.0, 0, "B", "RK809-5 above the SoC on the back, next to the vdd_cpu buck, with room for its five 1.2 mm inductors (back only); 2 mm from the SoC and eMMC courtyards (PCB-D-01). Floorplan v1 had it below the SoC, where the grown audio and power zones leave 10 x 8 mm. Placement v1.3: 1.1 mm lower and 1.2 mm right (was -6.0, 25.7), at the SoC's and eMMC's 2 mm, so its top row of pins stands 1.3 mm from the radio zone and all 27 of its capacitors find room within their bound (capacitor proximity). Placement v1.6: 0.4 mm higher (was -4.8, 24.6), clear of the SoC shield frame's land and keep-out (decision 15)"),
    "U3501": (-16.0, 24.5, 0, "F", "RP2354A on the front (floorplan v1), above the eMMC: its exposed pad's thermal vias must not land under the eMMC's balls, and the audio zone grew up to y 6"),
    "U2501": (-20.0, -18.0, 0, "B", "CS43198 left channel on the back under the pocket (floorplan v1)"),
    "U2601": (-11.5, -18.0, 0, "B", "CS43198 right channel, mirror of the left about x = -15.75 (CRAFT-34)"),
    "Y2401": (-17.3, -11.0, 0, "B", "NZ2520 45.1584 MHz (floorplan v1), mirrored with Y2402 about the DACs' axis x = -15.75"),
    "Y2402": (-14.2, -11.0, 0, "B", "NZ2520 49.152 MHz (floorplan v1 had -13.0), mirrored with Y2401 about x = -15.75"),
    "J3401": (-22.3, "edge:bottom", None, "B", "3.5 mm jack, bottom edge, left (PCB-M-05)"),
    "J4001": (-11.55, "edge:bottom", None, "B", "4.4 mm jack, bottom edge (PCB-M-05)"),
    "J4601": (0.0, "edge:bottom", None, "B", "USB-C centred on the bottom edge (PCB-M-05)"),
    "J6201": (13.5, "edge:top", None, "B", "microSD at the top edge, right (floorplan v1), 0.5 mm right of the study so the core top band holds the two band inductors"),
    "J5201": (-14.0, 41.5, 0, "B", "U.FL ANT0 in the top band near the top wall (ADR 0018 item 4, PCB-R-02)"),
    "J5202": (-8.3, 41.5, 0, "B", "U.FL ANT1 in the top band near the top wall (ADR 0018 item 4, PCB-R-02)"),
    "J5301": (2.5, -32.9, 0, "F", "FH35C in the faceplate connection area, clear of the USB-C and jack through-holes (floorplan v1 §5)"),
    "J4701": (16.95, -31.3, 0, "B", "DF40C-50DS in the bottom band, length along the edge: the HAT cable's nearest legal receptacle centre (ADR 0035)"),
    "U5001": (-17.0, 32.5, 0, "B", "Murata Type 2EL under the pocket, above the SDIO side (floorplan v1)"),
}
# Parts taller than 1.5 mm stand only in the bands (PCB-Z-02); the bands are small, so each band part
# has its place here, next to the converter or contact it serves:
# - power band above the USB-C (y -36 to -28.55): the battery fuse under the P+ contacts (the 5.1 V
#   converter's 1210 output capacitor stood here until placement v1.3: two 0805 replace it, BOM v1.18);
# - power band at the right edge (x 21 to 27.3, under the bottom-right hole): the VSYS_LV and pre-rail
#   inductors (XGL4020, 2.1 mm).
# The vdd_cpu, vcc3v3_sys, radio AVDD18, charger and 5.1 V inductors are 1.2-1.5 mm since the compaction
# study (placement v1 decision 12) and are placed by the search. In the wider body (ADR 0025) the
# VSYS_LV converter's 0805 C904 finds back room too, so no part uses PCB-Z-04 (placement v1 decision 4).
FIXED.update({
    "F701": (-2.4, -30.45, 0, "B", "battery fuse (NANO2, 2.69 mm) in the band under the P+ contacts (PCB-P-01)"),
    "L901": (24.2, -42.4, 0, "B", "VSYS_LV inductor (XAL4020, 2.1 mm) in the right band"),
    "L2802": (24.2, -37.7, 0, "B", "pre-rail inductor (XAL4020, 2.1 mm) in the right band"),
    "C2817": (24.8, -33.19, 270, "B", "pre-rail output 1206 by L2802's output pad, between J4701 and C2818 (PCB-P-07; J4701 moved, ADR 0035)"),
})

# The 5.1 V converter at its v1.10 position (placement v1.11): with libs v0.3.6's courtyard, grown to
# cover the pin-1 mark, the search turned it 180 degrees and its input capacitor C4402 stood 5 mm from
# pin 6 (bound 3 mm, decision 14)
FIXED["U4401"] = (20.35, -16.65, 0, "F", "TPS62903 at its v1.10 position, so C4402 stays within its bound (placement v1.11)")

# Battery-contact ESD (PCB-L-08, ADR 0020 item 6): one TPD1E10B06 per signal contact, within 3 mm of
# it, just past the contact pads' top end (inside BATTERY_CONNECTOR, which allows battery nets and GND)
FIXED.update({
    "D702": (g.contact_x(3), g.CONTACT_Y + g.CONTACT_PAD[1] / 2 + 1.2, 0, "B", "mid-cell tap ESD at its contact (PCB-L-08)"),
    "D703": (g.contact_x(4), g.CONTACT_Y + g.CONTACT_PAD[1] / 2 + 1.2, 0, "B", "NTC ESD at its contact (PCB-L-08)"),
})

# Speaker contact pads under the speaker body (BOM v1 line 33: spring contacts on gold pads); pad
# spacing UNVERIFIED until the speaker's contact drawing
FIXED.update({
    "TP5501": (-4.30, -35.60, 0, "B", "speaker spring pad (+) under the speaker box's tower, outside AUDIO_ANALOG (ADR 0035)"),
    "TP5502": (-1.80, -35.60, 0, "B", "speaker spring pad (-) under the speaker box's tower, outside AUDIO_ANALOG (ADR 0035)"),
})

# Side buttons at the edges (controls spec §1.4: Action, Vol+, Vol- on the left edge from the top;
# Main on the right). Long side along the edge, courtyard against the edge, above the eMMC's rework
# clearance. Positions UNVERIFIED (case); their 1.9-2.5 mm bodies stand 2 mm into PCB-Z-01 (open item).
FIXED.update({
    "SW6904": (-g.HX + 1.9, 36.42, 90, "B", "Action, left edge, top (v1.9: the PTS815 land, BOM v1.22 line 76; against Vol+; v1.26: 0.3 mm lower, 1.0 mm from H1's edge, the sleeve joint's ring)"),
    "SW6902": (-g.HX + 1.9, 30.3, 90, "B", "Vol+, left edge below Action (v1.6: the PTS815 land is 6.0 mm long with its courtyard)"),
    "SW6903": (-g.HX + 1.9, 24.2, 90, "B", "Vol-, left edge below Vol+, on the eMMC's 2 mm rework clearance (PCB-D-01)"),
    "SW6901": (g.HX - 1.9, 29.5, 90, "B", "Main (power), right edge"),
})
# Pocket reliefs (case interface, ADR 0025; PCB-Z-06 to Z-08): parts that stand over PCB-Z-01's 1.5 mm
# where the pocket floor and the pack keep out of their volume. build.py reports each relief's
# courtyard and height (placement-result.json "pocket_reliefs") instead of a PCB-Z-01 finding.
POCKET_RELIEFS = {
    "J4001": "PCB-Z-06", "J6201": "PCB-Z-07",
    "SW6901": "PCB-Z-08", "SW6902": "PCB-Z-08", "SW6903": "PCB-Z-08", "SW6904": "PCB-Z-08",
}
# Battery contacts (ADR 0020 item 2, PCB-L-04): P+, P+, empty, mid-cell tap, NTC, P-, P-
CONTACT_ORDER = {"BAT_P": [0, 1], "BAT_MID": [3], "BAT_NTC": [4], "BAT_N": [5, 6]}

# ---- placement deltas against floorplan v1 (each recorded in docs/specs/placement.md)
# (zone, rect, layers, reason): area added to a zone on those copper layers (floorplan v1's layer
# sets: None every layer, "front" F.Cu and In1.Cu, "back" B.Cu); the same rect leaves every other
# zone on those layers.
ZONE_DELTAS = [
    ("AUDIO", (-g.HX, g.Y_SPLIT, g.X_AUDIO, 2.4), None,
     "The audio zone grows from y -8 to y 2.4 (x < -6.2) on every layer, up to the eMMC's rework clearance: its "
     "parts need 1,596 mm2 of courtyard against 1,557 mm2 of floorplan zone on both sides; the core has room"),
    ("AUDIO", (-g.HX, 2.4, g.X_AUDIO, 14.0), "front",
     "On the front (L1, L2) the audio zone reaches y 14, over the eMMC, which keeps the back and inner layers there "
     "(an area may cover only some layers where two zones share a spot on opposite sides, floorplan v1 §2)"),
    ("POWER", (g.X_POWER, g.Y_SPLIT, g.HX, 0.0), None,
     "The power zone grows from y -8 to y 0 (x > 6.2): the charger's twelve 0805 capacitors (1.25 mm, back only) "
     "find no back area outside the battery-contact window otherwise"),
    ("CORE", (-5.5, g.POCKET[3], g.X_RADIO, g.HY), None,
     "Top band x -5.5 to 3 moves from the radio zone to the core: the vdd_cpu and vcc3v3_sys inductors (2.1 and "
     "2.0 mm) fit no core band otherwise"),
    ("POWER", (4.0, g.CW[1], g.X_POWER, 0.0), None,
     "The power zone's left edge moves from x 6.2 to x 4.0 between the battery-contact window and y 0: the "
     "charger, gauge and VSYS_LV converter passives need it, and the I/O zone keeps x -6.2 to 4.0 (34 % used)"),
    ("POWER", (g.FP[2], g.HAT_STRIP[1], g.HAT_STRIP[2], g.HAT_STRIP[3]), "front",
     "The front of the HAT strip right of the faceplate area moves from the I/O zone to the power zone: the "
     "DF40C-50DS sits on the back, its front is free"),
    ("POWER", (-2.0, g.CW[3], 4.0, g.Y_SPLIT), "back",
     "The back layer of the I/O column's right part above the battery-contact window (x -2 to 4, y -18.8 to -8) "
     "moves to the power zone: the charger's twelve 0805 capacitors (1.25 mm) and the VSYS_LV input capacitor "
     "are back-only and the power zone's back is full of parts over 1.0 mm; the I/O pairs pass there on L4 and L1"),
    ("POWER", (g.X_AUDIO, -36.0, g.X_POWER, g.POCKET[1]), "back",
     "Bottom band above the USB-C (x -6.2 to 6.2, y -36.0 to -28.55) moves from the I/O zone's back layer to the "
     "power zone: the fuse, the 5.1 V converter's 1210 and the band inductors exceed the power zone's band"),
]

# Corridors moved with the zone boundaries (floorplan v1 §4 item 3: a corridor straddles the boundary it serves)
CORRIDOR_DELTAS = {
    "core-audio": ((-11.0, -1.0, -5.0, 5.0), "straddles the audio zone's new top edge on the back and inner layers (y 2.4), next to the SoC's I2S side"),
    "core-power": ((8.0, -3.0, 14.0, 3.0), "straddles the power zone's new top edge (y 0)"),
}

# ---- blocks moved off their floorplan zone, block -> (zone, reason)
BLOCK_ZONE = {
    "blk.audio-supply": ("POWER", "its TPS62840 buck has a switch node, and switch nodes stay in the power zone "
                         "(floorplan v1 §4 item 6, PCB-A-06)"),
    "blk.mic-ambient": ("CORE", "placement v1.6: the ambient microphone is not on the playback path, so the audio "
                        "zone's back keeps its room for the DACs and the headphone stage (decisions 15, 16)"),
}
FLOORPLAN_ZONE_OF_BLOCK = dict(ZONE_OF_BLOCK)
ZONE_OF_BLOCK.update({b: z for b, (z, _) in BLOCK_ZONE.items()})

# ---- parts moved off their block's zone, ref -> (zone, reason)
PART_ZONE = {}
# the thermal backstop (board ADR 0037): the comparator cluster below the LPDDR4X's shield frame in the power
# zone's strip; each shedding FET beside the enable it pulls down, in that enable's zone
for _r in ("U7001", "RT7001", "C7001", "R7001", "R7002", "R7003", "R7004", "R7005", "R7006"):
    PART_ZONE[_r] = ("POWER", "backstop comparator cluster below the SoC shield frame (ADR 0037)")
PART_ZONE["Q7001"] = ("POWER", "backstop FET beside HAT5V_EN at the HAT supply (ADR 0037)")
PART_ZONE["Q7002"] = ("AUDIO", "backstop FET beside HPA_LDO_EN at the headphone LDOs (ADR 0037)")
# the amplifier enables' FETs by their 1 kOhm series resistors below the SoC's escape, on the load side: the audio
# zone is full around the amplifiers, and the enables are static
for _r, _n in (("Q7003", "HPA_SE_EN"), ("Q7004", "HPA_BAL_EN")):
    PART_ZONE[_r] = ("POWER", "backstop FET on %s by its series resistor (ADR 0037)" % _n)
# the readback FET and HAT5V_EN's series resistor: the core's back by the expander is full, so the FET joins the
# comparator cluster and the resistor the HAT FET; both nets are static and slow
PART_ZONE["Q7005"] = ("POWER", "backstop readback FET in the comparator cluster (ADR 0037)")
PART_ZONE["R7007"] = ("POWER", "HAT5V_EN's 1 kOhm by the backstop's HAT FET (ADR 0037)")

# ---- block targets: where a block's first unplaced part goes (device frame); its other parts follow
# the pads they connect to.
TARGET = {
    "blk.soc-pmuio": (-5.0, 14.0), "blk.soc-vccio-a": (-4.0, 6.0), "blk.soc-vccio-b": (-8.0, -2.0),
    "blk.soc-power": SOC, "blk.soc-ddr": SOC, "blk.soc-phy": SOC,
    "blk.lpddr4x": (16.9, 11.0), "blk.emmc": (-17.75, 12.0), "blk.microsd": (13.5, 36.0),
    "blk.pmic": (-6.0, 25.7), "blk.vdd-cpu": (6.0, 22.5), "blk.pwr-3v3-sys": (1.5, 40.5),
    "blk.rp2354-core": (-16.0, 0.0), "blk.rp2354-power": (-20.0, -3.0), "blk.tpm": (20.0, -3.0),
    "blk.gpio-expander": (10.0, -2.0), "blk.board-id": (6.0, 26.0), "blk.imu": (0.0, 26.0),
    "blk.haptics": (-8.0, 26.0), "blk.nfc-tag": (13.0, 28.0),
    "blk.status-led": (2.0, -5.0), "blk.maskrom": (8.0, 2.0), "blk.buttons": (-26.0, 20.0),
    "blk.debug": (0.0, -4.0),
    "blk.audio-supply": (-9.0, -12.0), "blk.mclk": (-15.75, -11.0), "blk.dac-l": (-20.0, -18.0),
    "blk.dac-r": (-11.5, -18.0), "blk.hpa-se": (-22.0, -25.0), "blk.hpa-bal": (-12.0, -25.0),
    "blk.hpa-bal-l": (-14.0, -24.0), "blk.hpa-bal-r": (-10.0, -24.0), "blk.hpa-rails-ldo": (-8.5, -15.0),
    "blk.jack-se": (-22.3, -37.0), "blk.jack-bal": (-11.55, -34.0), "blk.mic-ambient": (-25.0, -10.0),
    "blk.charger-input": (12.0, -12.0), "blk.charger-core": (12.0, -22.0), "blk.charger-battery": (2.0, -30.0),
    "blk.gauge": (8.0, -18.0), "blk.pwr-vsys-lv": (22.0, -14.0), "blk.pwr-5v1": (20.0, -22.0),
    "blk.hat-5v": (20.0, -30.0), "blk.usb-vbus-out": (16.0, -26.0), "blk.current-monitors": (18.0, -10.0),
    "blk.hpa-rails-pre": (8.0, -14.0), "blk.speaker": (13.5, -39.5), "blk.fp-backlight": (12.0, -36.0),
    "blk.cover-detect": (26.5, -16.0), "blk.thermal-backstop": (24.0, -5.5),
    "blk.usb-c": (0.0, -30.0), "blk.hat-signals": (13.1, -31.0), "blk.fp-connector": (0.0, -26.0),
    "blk.fp-display": (-3.0, -24.0), "blk.fp-controls": (3.0, -24.0), "blk.mic-main": (-4.0, -20.0),
    "blk.radio-module": (-17.0, 32.5), "blk.radio-power": (-22.0, 26.0), "blk.antennas": (-12.0, 38.0),
}

# Parts placed at their own target (contact pads for parts mounted in the case, edge pads)
PART_TARGET = {
    "C5403": ((8.05, -39.40), "B", "TPS61160 output, 0805 for SLVS791E's 0.47 µF at 22 V (GRM21BZ71H475KE15L keeps 1.06 µF)"),
    "TP5801": ((g.HX - 1.25, -14.0), "B", "cover-detect pad at the board edge (ADR 0020 item 7, PCB-L-10)"),
    "TP5802": ((g.HX - 1.25, -17.5), "B", "cover-detect ground pad at the board edge (ADR 0020 item 7)"),
    # placement v1.6: the 1.45 mm SOT-23-5 audio parts take their room first, next to their DACs and
    # clocks (decision 15; kept when decision 16 dropped the audio frame they stood outside of)
    "U2502": ((-26.65, -20.8), "B", "DAC L supply regulator, 1.45 mm, left of the DACs"),
    "U2602": ((-26.65, -16.6), "B", "DAC R supply regulator, 1.45 mm, left of the DACs"),
    "U2402": ((-18.8, -24.75), "B", "master-clock oscillator, 1.45 mm, below the DACs"),
    "U2403": ((-18.8, -28.25), "B", "master-clock oscillator, 1.45 mm, below the DACs"),
    "U2902": ((-20.35, -4.45), "F", "amplifier-rail LDO at its v1.5 position, over its output capacitors on the back (placement v1.6)"),
    # placement v1.6: the six OPA1622 of the headphone stage take their room before the passives, at
    # their v1.5 positions; U3201 and U3202 keep the v1.6 positions decision 15 gave them
    "U3001": ((-14.6, 0.4), "B", "OPA1622, SE stage, v1.5 position"),
    "U3002": ((-15.55, -3.1), "F", "OPA1622, SE stage, v1.5 position"),
    "U3201": ((-9.7, -5.6), "B", "OPA1622, balanced L, placement v1.6 (was -8.2, -4.6)"),
    "U3202": ((-13.7, -5.6), "B", "OPA1622, balanced L, placement v1.6 (was -12.2, -4.75)"),
    "U3301": ((-10.6, -8.1), "F", "OPA1622, balanced R, v1.5 position"),
    "U3302": ((-10.75, -11.4), "B", "OPA1622, balanced R, v1.5 position"),
    "TP6801": ((-20.0, 22.0), "B", "LRA contact (actuator in the case, feature block 44)"),
    "TP6802": ((-17.5, 22.0), "B", "LRA contact (actuator in the case, feature block 44)"),
    "TP6401": ((2.0, 23.5), "B", "NFC tag loop antenna contact (BOM line 126)"),
    "TP6402": ((4.5, 23.5), "B", "NFC tag loop antenna contact (BOM line 126)"),
    # the two LT3094 first, so their back-only 0805 output capacitors (BOM v1.18 items 3 and 5) find
    # room within their bound (capacitor proximity, placement v1.3)
    "U2903": ((-22.4, 0.35), "B", "LT3094 A with its capacitors (PCB-P-10, placement v1.3)"),
    "U2904": ((-26.5, -6.6), "B", "LT3094 B with its capacitors (PCB-P-10, placement v1.3)"),
    # the RK809's vdd_gpu output capacitor by L1102's output pad, before the RP2354's parts fill the
    # front there (capacitor proximity, placement v1.3)
    "C1104": ((-13.15, 27.55), "F", "vdd_gpu output capacitor over L1102's output pad (PCB-P-07, placement v1.3)"),
    "C904": ((27.6, -42.55), "B", "VSYS_LV output capacitor by L901's output pad in the right band (PCB-P-07, placement v1.3)"),
    "C2819": ((27.75, -38.45), "B", "pre-rail output 1206 by L2802's output pad in the right band (PCB-P-07, placement v1.3)"),
    "C2818": ((27.95, -33.6), "B", "pre-rail output 1206 by L2802's output pad in the right band (PCB-P-07, placement v1.3)"),
    # the thermal backstop (board ADR 0037): the comparator cluster below the LPDDR4X's shield frame, between the
    # SoC and the charger, its NTC beside it at 5 mm or more from every hot part; the FETs follow their enables
    "U7001": ((27.4, -5.5), "B", "backstop comparator below the SoC shield frame, in the side band: its 1.55 mm model "
              "is over the pocket's 1.5 mm (ADR 0037)"),
    "RT7001": ((23.0, -6.0), "B", "backstop NTC between the SoC and the charger, 5 mm or more from hot parts (ADR 0037)"),
    **{_r: ((25.5, -5.0), "B", "backstop divider, reference and pull-up, by the comparator (ADR 0037)")
       for _r in ("R7001", "R7002", "R7003", "R7004", "R7005", "R7006")},
    "C7001": ((26.6, -3.4), "B", "the comparator's supply decoupling by its VDD pin (PCB-P-07, ADR 0037)"),
    "Q7001": ((13.5, -25.5), "F", "backstop FET by the HAT supply's HAT5V_EN, at eFuse #A (ADR 0037)"),
    "Q7002": ((-21.0, -6.0), "F", "backstop FET by the headphone LDOs' HPA_LDO_EN (ADR 0037)"),
    "Q7003": ((9.0, -2.5), "F", "backstop FET on HPA_SE_EN by R7009 (ADR 0037)"),
    "Q7004": ((11.0, -2.5), "F", "backstop FET on HPA_BAL_EN by R7010 (ADR 0037)"),
    "Q7005": ((25.5, -5.0), "B", "backstop readback FET in the comparator cluster (ADR 0037)"),
    "R7007": ((13.5, -25.5), "F", "HAT5V_EN's 1 kOhm by the backstop's HAT FET (ADR 0037)"),
    "R7008": ((3.0, -0.8), "F", "HPA_LDO_EN's 1 kOhm at its driver's escape, below the SoC (ADR 0037)"),
    "R7009": ((9.0, -0.8), "F", "HPA_SE_EN's 1 kOhm at its driver's escape, outside the LPDDR4X area (ADR 0037)"),
    "R7010": ((10.3, -0.8), "F", "HPA_BAL_EN's 1 kOhm at its driver's escape, outside the LPDDR4X area (ADR 0037)"),
}
# Edge parts exempt from PCB-B-01 (J*, SW*) that may reach the edge
EDGE_OK = ("J", "SW")

# Decoupling under a BGA, on the front under its ball field (ADR 0016 item 3, PCB-P-10):
# capacitors of these blocks whose nets are only a rail and GND
UNDER_BGA = {"blk.soc-power": "U1301", "blk.lpddr4x": "U2101", "blk.emmc": "U3801"}

# Interface direction (facing.py): (part, partner, interface, must). The part's balls on the signal
# nets it shares with the partner have their centroid on the partner's side of the part's centre. A
# must row fails the build; the others are reported. The RK3566 has its interfaces on every edge of
# its ball field, so one orientation cannot face them all: the LPDDR4X channels (PCB-I-05), the eMMC
# and the DSI link come first, being the widest and fastest buses; the HAT USB 3 pairs, the PMIC's and
# the RP2354A's control lines take the longer way.
FACING = [
    ("U1301", "U2101", "LPDDR4X channels A and B", True),
    ("U1301", "U3801", "eMMC HS400", True),
    ("U3801", "U1301", "eMMC HS400", True),
    ("U1301", "J5301", "DSI to the faceplate", True),
    ("U2101", "U1301", "LPDDR4X channels A and B (symmetric ball map: reported)", False),
    ("U1301", "J4701", "HAT USB 3", False),
    ("U1301", "U1101", "PMIC control", False),
    ("U1101", "U1301", "PMIC control", False),
    ("U1301", "U3501", "RP2354A control", False),
]
# Two groups of one interface keep their order across it (facing.order): (part, partner, interface,
# group A, group B), the groups as regular expressions on the net names
FACING_ORDER = [
    ("U1301", "U2101", "LPDDR4X channel A beside channel A", r"_A$", r"_B$"),
]

# Footprint fields the product rules read (hardware/rules/README.md, conventions); set here until
# the symbols carry them
THERMAL_HOT = {"U1301", "U1101", "U1201", "U1001", "U601", "U901", "U4401", "U2801", "U2802", "U4501", "U4502",
               "U4801", "U501", "U5103", "U2303", "U5401"}
REWORK_BGA = {"U1301", "U2101", "U3801"}
# Craft-check exemptions by footprint (field Craft_Exempt, listed in the craft report): a two-terminal
# crystal has interchangeable terminals, so CRAFT-13 has no pin 1 to mark on it
CRAFT_EXEMPT = {"Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm": "CRAFT-13: two interchangeable terminals, no polarity to mark"}

# Board-only parts (not in the schematic): fiducials (PCB-M-09: three global per populated side, not
# symmetric, and two local at the RK3566; PCB-D-02 to D-04: 1 mm dot, 1 mm clear area). Each keeps
# a 3.2 mm square free of other parts (dot, clear area, 0.1 mm).
FIDUCIAL_FP = "Fiducial:Fiducial_1mm_Mask2mm"
FIDUCIALS = [
    ("FID1", -23.0, 36.0, "F", "global"), ("FID2", 23.0, 35.0, "F", "global"), ("FID3", -23.0, -22.0, "F", "global"),
    ("FID4", -7.8, 31.4, "B", "global"), ("FID5", 23.0, -1.5, "B", "global"), ("FID6", 22.5, 24.0, "B", "global"),
    ("FID7", -13.0, 0.8, "B", "local"), ("FID8", 8.0, 22.8, "B", "local"),
]
# Placement v1.6: FID4, FID7 and FID8 moved clear of the shield frames' lands and keep-outs
# (decision 15); the two local fiducials stay at opposite corners of the RK3566, outside its frame.
FIDUCIAL_KEEP = 3.2

# Board identity (CRAFT-20, Q1): title and revision on the back silk, in an area kept free of parts
IDENTITY = {"rect": (-9.0, 33.5, 5.0, 37.3),   # v1.6: right of the radio frame (was x -11.5)
            "side": "B", "size": 0.8,
            "lines": ["${TITLE}", "rev ${REVISION} ${ISSUE_DATE}"]}

# Nets that do not pull a part towards them (ground and wide rails reach every part through planes)
WEAK_NETS = {"GND", "VSYS", "VSYS_LV", "vcc3v3_sys", "vcc_1v8", "vcca1v8_pmu", "vcc3v3_pmu", "VBAT"}

# 3D models for KiCad stock footprints whose KiCad 10 library ships none: libs kicad/ envelopes
# (generator/envelopes.toml, libs v0.3.3), by footprint, and by MPN where one land carries parts
# of several heights. The board writes them in place of the stock model path.
LIB_MODEL = "${OPENDAP_KICAD_3DMODELS}/%s.3dshapes/%s.step"
MODEL_BY_FOOTPRINT = {
    "Fuse:Fuse_Littelfuse-NANO2-451_453": LIB_MODEL % ("littelfuse", "Fuse_Littelfuse-NANO2-451_453"),
    "Package_TO_SOT_SMD:SOT-523": LIB_MODEL % ("diodes-inc", "SOT-523"),
}
MODEL_BY_MPN = {
    "XGL4012-221MEC": LIB_MODEL % ("coilcraft", "L_Coilcraft_XxL4020_H1.2"),
    "XEL4012-920NEC": LIB_MODEL % ("coilcraft", "L_Coilcraft_XxL4020_H1.2"),
    "XGL4015-102MEC": LIB_MODEL % ("coilcraft", "L_Coilcraft_XxL4020_H1.5"),
    "XGL4015-471MEC": LIB_MODEL % ("coilcraft", "L_Coilcraft_XxL4020_H1.5"),
    "XGL4020-102MEC": LIB_MODEL % ("coilcraft", "L_Coilcraft_XxL4020_H2.1"),
    "XGL4020-152MEC": LIB_MODEL % ("coilcraft", "L_Coilcraft_XxL4020_H2.1"),
    "XGL4020-222MEC": LIB_MODEL % ("coilcraft", "L_Coilcraft_XxL4020_H2.1"),
    "XAL4020-102MEC": LIB_MODEL % ("coilcraft", "L_Coilcraft_XxL4020_H2.1"),
}


def model_for(fpid, mpn):
    """The libs envelope that replaces a missing stock model, or None (keep the footprint's own)."""
    if fpid == "Inductor_SMD:L_Coilcraft_XxL4020":
        if mpn not in MODEL_BY_MPN:
            raise ValueError("no XxL4020 envelope for %s: add its height to MODEL_BY_MPN" % mpn)
        return MODEL_BY_MPN[mpn]
    return MODEL_BY_FOOTPRINT.get(fpid)


# Footprints with no land in the libraries yet: placed as courtyard-only placeholders (no pads), with
# the body named by the part (UNVERIFIED) and the field Placeholder.
PLACEHOLDER = {}
