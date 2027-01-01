"""The touch faceplate flex's schematic (schematic engine plugin API 1): the tail that mates the board's FH35C-51S,
the display module's two FH12 connectors with the reset translator, and the faceplate's own parts (ambient light
sensor, RGB status LED, microphone, privacy LED). Every net of the tail comes from the faceplate interface's
contact map through flex.toml [nets] (nets.py); the rest follows docs/specs/faceplate-flex.md §4 and §5. Run by
`odw sch generate faceplates/touch/hardware/faceplate-flex/schematic.toml`.

Nothing here is edited by hand afterwards: change the data and run it again."""

from __future__ import annotations

import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nets as flex_nets  # noqa: E402
import parts as flex_parts  # noqa: E402

API = 1
RAILS = ["GND", "FP_3V3", "FP_1V8", "MIC_1V8", "MIC_VDD", "FP_VCI"]
# Net classes by net name (the classes are ../rules/faceplate-flex-netclasses.toml's); signal nets are hierarchical
PATTERNS = {"MIPI_100D": ["/DSI_*"], "PWR_FP_3V3": ["FP_3V3"], "PWR_0V3": ["FP_1V8", "FP_VCI", "/BL_LEDK"],
            "PWR_BL_30V": ["/BL_LEDA"], "PWR_MIC": ["MIC_1V8", "MIC_VDD"],
            "LS": ["/I2C_*", "/TP_*", "/LCD_RST*", "/*_INT_N", "/LED_*", "/PDM_*"]}
C100N, C1U = "C_100n_0402", "C_1u_0402"

# FH12-20S to the display's TFT tail (Focus LCDs E35GH-I-MW800-CB spec p. 5; spec §4)
FH12_20 = {"2": "BL_LEDK", "4": "BL_LEDA", "6": "FP_VCI", "7": "FP_1V8", "9": "LCD_RST_1V8",
           "14": "DSI_CLK_P", "15": "DSI_CLK_N", "17": "DSI_D0_P", "18": "DSI_D0_N",
           "10": "GND", "13": "GND", "16": "GND", "19": "GND", "20": "GND",
           "1": None, "3": None, "5": None, "8": None, "11": None, "12": None}
# FH12-6S to the touch panel's tail (GT911; spec §4)
FH12_6 = {"1": "TP_RST_N", "2": "TP_INT", "3": "I2C_SDA", "4": "I2C_SCL", "5": "GND", "6": "FP_3V3"}


def build(proj, api):
    api.configure(rails=RAILS, catalog=types.SimpleNamespace(parts=flex_parts.PARTS, fields=flex_parts.fields,
                                                             compact=flex_parts.compact))
    dt, lo, files = api.drawtables, api.layout, api.files
    data = flex_nets.load(os.path.join(api.config_dir, "flex.toml"))
    tail = flex_nets.tail_nets(data, api.source("../../../../interfaces/faceplate/contacts.toml"))
    root = proj.sheet("faceplate-flex.kicad_sch", "root", "Touch faceplate flex",
                      "The tail to the board's FH35C, the display's FH12 connectors and the faceplate's parts", "A3")
    sheets = [proj.sheet("tail.kicad_sch", "blk.ffx-tail", "Tail",
                         "J201: the tail that mates the board's FH35C-51S (J5301), contact n to contact n", "A3"),
              proj.sheet("display.kicad_sch", "blk.ffx-display", "Display connectors",
                         "FH12-20S (TFT) and FH12-6S (touch panel), the LCD reset translator", "A3"),
              proj.sheet("front.kicad_sch", "blk.ffx-front", "Front parts",
                         "Ambient light sensor, RGB status LED, microphone, privacy LED", "A3")]
    proj.number([root, *sheets])
    for s in proj.sheets:
        s.base = int(s.page) * 100
    for s, draw in zip(sheets, (draw_tail, draw_display, draw_front)):
        draw(s, api, tail)
        dt.finalize_tables(s)
        api.drawparts.local_flags(s)
        root.child(s, 0, 0, w=50.8)
    proj.resolve()
    proj.layout_children()
    lo.layout_rows(root, [("Tail", [sheets[0]]), ("Display", [sheets[1]]), ("Front", [sheets[2]])])
    lo.check_reading(root)
    proj.assign_paths()
    lo.draw_root(root, ["1. The touch faceplate flex (faceplates/touch/docs/specs/faceplate-flex.md): one 2-layer",
                        "   polyimide circuit, generated from flex.toml and the faceplate interface's contact map.",
                        "2. The faceplate adds no I2C pull-ups and no interrupt pull-ups: they are on the board",
                        "   (faceplate interface §2.1). LED_R/G/B are constant-current sources on the board.",
                        "3. Identity controller (I2C 0x2C, HID_INT#): its part is open (interface BC7); its nets",
                        "   reach the tail and wait for it."])
    api.render(proj)
    classes, pats = files.netclasses(api.source("../rules/faceplate-flex-netclasses.toml"), PATTERNS)
    tv = {"OPENDAP_PROJECT": "T1 touch faceplate flex", "OPENDAP_BASE_VARIANT": "full"}
    api.write("faceplate-flex.kicad_pro", files.project_file(
        classes, pats, "${ODAP_LIBS_DIR}/kicad/drawing-sheets/opendap.kicad_wks", {}, tv, {}))
    api.write("sym-lib-table", files.sym_table())
    api.write("fp-lib-table", files.fp_table())


def decoupling(s, api, g, bbox, rails, flag=None):
    """Decoupling groups right of a part, one per rail (smallest capacitor first), stacked downward: `rails` is
    [(rail, [keys])]. `flag` names the rail whose PWR_FLAG hangs from its group's wire (the rail comes from the
    body through the tail, whose rail contacts 40-44 are adjacent)."""
    x, y = bbox[2] + 7.62, api.grid.snap(bbox[1] + 5.08)
    for rail, keys in rails:
        x_end = api.drawparts.decouple(s, rail, keys, x, y, s.block)
        if rail == flag:            # past the last capacitor, clear of its text (CRAFT-85)
            last, xf = x_end - s.last_pitch, x_end + 5.08
            s.junction(last, y)
            s.wire((last, y), (xf, y))
            s.flag_at(xf, y, "down", 2.54)
            x_end = xf + 7.62
        g.add((x - 2.54, y - 7.62, x_end, y + 12.7))
        y += 17.78


def wire_l(s, a, b):
    """A wire from a to b: straight, or down then across."""
    if a[0] == b[0] or a[1] == b[1]:
        s.wire(a, b)
    else:
        s.wire(a, (a[0], b[1]))
        s.wire((a[0], b[1]), b)


def draw_tail(s, api, tail):
    dp, lo, dt = api.drawparts, api.layout, api.drawtables
    fl = lo.Flow(s)
    m = s.mark()
    g = lo.Group(s, "Tail, 51 contacts (spec §2; contact map: the faceplate interface)")
    gnd = [str(c) for c, n in tail.items() if n == "GND"]
    pins = {str(c): ("" if n == "GND" else n) for c, n in tail.items()}
    pl = dp.ic(s, "Connector", "Conn_01x51_Pin", 101.6, 101.6, pins, prefix="J",
               extra={"Footprint": "fpc-tail:FPC-Tail_Hirose_FH35C-51S_P0.3mm", "Constraints": "FFX-01 to FFX-11",
                      "Stiffener_t": "0.05",   # FFX-25: PI 50 um at the mating area (the footprint's stiffener)
                     
                      "Description": "Flex tail mating a Hirose FH35C-51S-0.3SHW (no part: the flex itself)"})
    # The ground contacts run to one collector clear of the labels (CRAFT-85, -171), which carries GND's PWR_FLAG
    # (supplied from the body). The rails' contacts 40-44 are adjacent, so their flags hang from the decoupling
    # wires of the parts they feed (display and front sheets).
    xc = dp.side_collector(s, pl, gnd, "GND", 25.4)
    s.flag_at(xc, pl.pos(pl.pin(gnd[-1]))[1] + 2.54, "right", 5.08)
    g.add((pl.bbox[0], pl.bbox[1], xc + 15.24, pl.bbox[3] + 7.62))
    fl.place(m, g.close())
    s.iface_rows = [
        ["DSI_D0_P/N, DSI_CLK_P/N", "Input", "MIPI D-PHY lane 0 and clock, 100 Ω differential on L1 (FFX-12)"],
        ["I2C_SCL, I2C_SDA", "Bidirectional", "3.3 V open drain, pull-ups on the board"],
        ["TP_INT, TP_RST_N, LCD_RST_N", "Mixed", "Touch interrupt and resets"],
        ["HID_INT_N, ALS_INT_N", "Output", "Open drain, pull-ups on the board"],
        ["LED_R, LED_G, LED_B", "Input", "Constant current from the board, ≤ 17.5 mA"],
        ["PDM_CLK, PDM_DATA", "Mixed", "Microphone, 1.8 V"],
        ["BL_LEDA, BL_LEDK", "Input", "Backlight string, ≤ 30 V class (FFX-24)"],
    ]
    s.rail_rows = [["FP_3V3", "Body (42, 43)", "200 mA budget, ≤ 0.4 A ceiling (FFX-18)"],
                   ["FP_1V8", "Body (41)", "100 mA, ≤ 0.2 A (FFX-19)"],
                   ["MIC_1V8", "Body (40)", "20 mA, ≤ 0.2 A (FFX-20)"],
                   ["FP_VCI", "Body (44)", "100 mA, ≤ 0.2 A (FFX-21)"]]
    dt.corner_notes(s, [
        "1. Contact n of the tail meets contact n of the board's FH35C (contacts toward the display;",
        "   pcb/tests/test_mating.py), so each carries line n of the faceplate interface.",
        "2. FP_DET# (36) is ground on the faceplate (interface §2.1). Contacts with no conductor (pad only): "
        + ", ".join(str(c) for c, n in tail.items() if n is None) + ".",
    ])


def draw_display(s, api, tail):
    dp, lo, dt = api.drawparts, api.layout, api.drawtables
    fl = lo.Flow(s)
    for title, name, pins, cons, rows in (
            ("FH12-20S to the TFT tail (display spec p. 5)", "FH12-20S-0.5SH", FH12_20, "FFX-12 to FFX-24",
             [("FP_1V8", [C100N]), ("FP_VCI", [C100N, C1U])]),
            ("FH12-6S to the touch panel tail (GT911)", "FH12-6S-0.5SH", FH12_6, "FFX-13",
             [("FP_3V3", [C100N])])):
        m = s.mark()
        g = lo.Group(s, title)
        # the orderable code (libs part record: "(55)", embossed tape); the symbol keeps the series name
        u = dp.ic(s, "hirose", name, 101.6, 101.6, pins, prefix="J", extra={"Constraints": cons, "MPN": name + "(55)"})
        g.add(u.bbox)
        decoupling(s, api, g, u.bbox, rows, flag="FP_VCI")
        fl.place(m, g.close())
    m = s.mark()
    g = lo.Group(s, "LCD reset, 3.3 V to 1.8 V (SN74AXC1T45, BOM line 96)")
    u = dp.ic(s, "texas-instruments", "SN74AXC1T45DCKR", 101.6, 101.6,
              {"VCCA": "FP_3V3", "VCCB": "FP_1V8", "A": "LCD_RST_N", "B": "LCD_RST_1V8", "DIR": "FP_3V3",
               "GND": "GND"})
    g.add(u.bbox)
    decoupling(s, api, g, u.bbox, [("FP_3V3", [C100N]), ("FP_1V8", [C100N])], flag="FP_1V8")
    fl.place(m, g.close())
    s.iface_rows = [
        ["DSI_D0_P/N, DSI_CLK_P/N", "Input", "To FH12-20S 17/18 and 14/15"],
        ["BL_LEDA, BL_LEDK", "Input", "To FH12-20S 4 and 2, side by side (FFX-24)"],
        ["LCD_RST_N", "Input", "3.3 V from the board; LCD_RST_1V8 to FH12-20S 9"],
        ["I2C, TP_INT, TP_RST_N", "Mixed", "To FH12-6S 3, 4, 2, 1"],
    ]
    s.rail_rows = [["FP_1V8", "100 nF at IOVCC, 100 nF at VCCB", "SN74AXC1T45: 0.1 µF per supply (TI)"],
                   ["FP_VCI", "1 µF + 100 nF at VCI", "Interface §2.2: ≤ 4.7 µF"],
                   ["FP_3V3", "100 nF at the CTP VDD, 100 nF at VCCA", "Interface §2.2: ≤ 10 µF in all"]]
    dt.corner_notes(s, [
        "1. DIR to VCCA: A (LCD_RST_N, 3.3 V side) drives B (1.8 V side) (SCES882E Table 7-1).",
        "   VCCA and VCCB both come from the body, so B never back-powers the panel (interface §2.7).",
        "2. FH12-20S NC contacts 1, 3, 5, 8, 11, 12 left open (display spec p. 5). Contact 1's position and",
        "   the tails' insertion side are checked on the Hirose and Focus drawings (UNVERIFIED).",
        "3. LCD_TE (28): the panel tail has no TE pin (BOM line 81); the tail pad stays unconnected.",
    ])


def draw_front(s, api, tail):
    dp, lo, dt = api.drawparts, api.layout, api.drawtables
    fl = lo.Flow(s)
    m = s.mark()
    g = lo.Group(s, "Ambient light sensor (VEML6030), I2C 0x10")
    u = dp.ic(s, "vishay", "VEML6030", 101.6, 101.6,
              {"VDD": "FP_3V3", "GND": "GND", "SCL": "I2C_SCL", "SDA": "I2C_SDA", "INT": "ALS_INT_N", "ADDR": "GND"})
    g.add(u.bbox)
    decoupling(s, api, g, u.bbox, [("FP_3V3", [C100N])], flag="FP_3V3")
    fl.place(m, g.close())
    m = s.mark()
    g = lo.Group(s, "RGB status LED (19-337, BOM line 79)")
    u = dp.ic(s, "everlight", "19-337-R6GHBHC-A01-2T", 101.6, 101.6,
              {"A_R": "LED_R", "A_G": "LED_G", "A_B": "LED_B", "K_R": "GND", "K_G": "GND", "K_B": "GND"},
              prefix="D")
    g.add(u.bbox)
    fl.place(m, g.close())
    m = s.mark()
    g = lo.Group(s, "Microphone interlock: MIC_VDD only with FP_3V3 (TPS22916C, BOM line 50)")
    u = dp.ic(s, "texas-instruments", "TPS22916CYFPR", 101.6, 101.6,
              {"VIN": "MIC_1V8", "ON": "FP_3V3", "VOUT": "MIC_VDD", "GND": "GND"})
    g.add(u.bbox)
    decoupling(s, api, g, u.bbox, [("MIC_1V8", [C1U])], flag="MIC_1V8")
    fl.place(m, g.close())
    m = s.mark()
    g = lo.Group(s, "Microphone (MP34DT06J, top port)")
    u = dp.ic(s, "stmicroelectronics", "MP34DT06JTR", 101.6, 101.6,
              {"Vdd": "MIC_VDD", "CLK": "PDM_CLK", "DOUT": "PDM_DATA", "LR": "GND", "GND": "GND"}, prefix="MK")
    g.add(u.bbox)
    decoupling(s, api, g, u.bbox, [("MIC_VDD", [C100N, C1U])])
    fl.place(m, g.close())
    m = s.mark()
    g = lo.Group(s, "Privacy LED: lit only with microphone power (BRD-027, BOM line 80)")
    x, y = 101.6, 101.6
    _, r_bot = dp.vpart(s, "R_680", x, y)
    s.connect(s.last, "1", "FP_3V3", 2.54)
    led = dp.part(s, "Device", "LED", x, y + 12.7, {"1": "", "2": ""}, key="D_LED_RED", prefix="D", angle=90)
    wire_l(s, r_bot, led.pos(led.pin("2")))                       # anode, at the top
    k = led.pos(led.pin("1"))
    q = dp.part(s, "Transistor_FET", "DMG1012T", x - 2.54, k[1] + 7.62, {"1": "MIC_VDD", "2": "GND", "3": ""},
                key="Q_DMG1012T", prefix="Q")
    wire_l(s, k, q.pos(q.pin("3")))                                 # cathode to the drain
    # PRIV_IND (contact 38, interface v3.0 §2.1): this faceplate has an indicator, so it ties the line to the
    # indicator's supply through 1 kΩ; the body's ambient microphone is enabled only by it (BRD-027)
    dp.vpart(s, "R_1k", x + 12.7, y)
    s.connect(s.last, "1", "FP_3V3", 2.54)
    s.connect(s.last, "2", "PRIV_IND", 2.54)
    g.add((x - 20.32, y - 10.16, x + 30.48, k[1] + 22.86))
    fl.place(m, g.close())
    s.iface_rows = [
        ["I2C_SCL, I2C_SDA, ALS_INT_N", "Mixed", "VEML6030 at 0x10 (ADDR low, DS 84366 p. 9)"],
        ["LED_R, LED_G, LED_B", "Input", "19-337 anodes; cathodes to GND"],
        ["PDM_CLK, PDM_DATA", "Mixed", "MP34DT06J, LR low: data valid while the clock is low"],
        ["PRIV_IND", "Output", "Tied to the indicator's supply (FP_3V3) through 1 kΩ: an indicator is fitted"],
    ]
    s.rail_rows = [["FP_3V3", "100 nF at the VEML6030", "DS 84366 p. 9 (one 100 nF at VDD)"],
                   ["MIC_1V8", "1 µF at the TPS22916C VIN", "SLVSDO5F §10 (CIN 1 µF); interface §2.2: ≤ 4.7 µF in all"],
                   ["MIC_VDD", "1 µF + 100 nF at the microphone", "DS12698 Rev 3 p. 6 (100 nF and 1 µF near pin 1)"]]
    dt.corner_notes(s, [
        "1. VEML6030 ADDR to GND: 0x10 (DS 84366 p. 9), clear of 0x2C, 0x5D and 0x14 (interface §4).",
        "2. MP34DT06J LR to GND: data valid while the clock is low, high impedance while high (DS12698 Table 6).",
        "3. Privacy LED: the anode from FP_3V3 through 680 Ω (VF 1.70-2.20 V at 5 mA, DSE-0014128 p. 3:",
        "   about 2 mA), switched by a DMG1012T whose gate is MIC_VDD (VGS(th) ≤ 1.0 V). A red LED does not",
        "   light reliably from 1.8 V, so it needs FP_3V3, a separate switch on the board (FP_IO_EN).",
        "4. Interlock (BRD-027): the microphone's VDD, MIC_VDD, comes through a TPS22916C whose ON is FP_3V3",
        "   (VIH 1 to 5.5 V whatever VIN is, SLVSDO5F §6.3, §8.3.1). The microphone has power only while",
        "   MIC_1V8 and FP_3V3 are both on, never with the LED's supply off (an open LED is not covered).",
        "   Its QOD empties MIC_VDD at switch-off.",
    ])
