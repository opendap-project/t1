"""The overview sheets (root block diagram, power, interconnect); the placement of sheet symbols is the
engine's (api.layout: reading_order, layout_rows, check_reading, layout_column)."""

from __future__ import annotations

import eng
from draw import corner_notes
from powerdata import RAIL_ROWS  # power/rails.toml
from sch import uid

_layout = eng.api.layout
n, q = eng.api.sx.n, eng.api.sx.q
reading_order, layout_rows = _layout.reading_order, _layout.layout_rows
check_reading, layout_column = _layout.check_reading, _layout.layout_column


def draw_power(s):
    # rail table on the left, power tree as an indented column of boxes on the right
    s.table(25.4, 35.56, [27.94, 20.32, 45.72, 40.64, 60.96, 20.32, 30.48],
            [["Rail", "Voltage", "Source", "Switch or enable", "Consumers", "Net class", "Measure"]] + RAIL_ROWS,
            "railtab", title="Rail table (power tree v0.11 §3, §4.12)")
    s.text("Power tree (drawn blocks)", 279.4, 35.56 - 1.27, size=2.54)
    # (label, sub-label, indent level, parent index)
    boxes = [
        ("VSYS 6.0-8.8 V", "BQ25798 (blk.charger)", 0, None),
        ("TPS62136", "VSYS_LV 3.8 V", 1, 0),
        ("TPS62827", "vcc3v3_sys 3.3 V", 2, 1),
        ("RK809-5 BUCK5, LDO1-9, SWOUT2", "VCC5-9 from vcc3v3_sys", 3, 2),
        ("RK809-5 BUCK1-4", "VCC1-4 from VSYS_LV", 2, 1),
        ("TPS7A1006", "vcc0v6_ddr 0.60 V from vcc_ddr", 3, 4),
        ("TPS62870Z4", "vdd_cpu 0.85-1.10 V", 2, 1),
        ("TPS62903", "P5V1_SRC 5.1 V from VSYS", 1, 0),
    ]
    pos = []
    for i, (a, b, lvl, parent) in enumerate(boxes):
        x, y = 279.4 + lvl * 12.7, 38.1 + i * 20.32
        pos.append((x, y))
        s.add(f"(rectangle (start {n(x)} {n(y)}) (end {n(x + 55.88)} {n(y + 12.7)}) (stroke (width 0) (type solid)) "
              f"(fill (type none)) (uuid {q(uid(s.name, 'pbox', a))}))")
        s.text(a, x + 2.54, y + 5.08)
        s.text(b, x + 2.54, y + 10.16)
        if parent is not None:
            px, py = pos[parent]
            s.add(f"(polyline (pts (xy {n(px + 6.35)} {n(py + 12.7)}) (xy {n(px + 6.35)} {n(y + 6.35)}) "
                  f"(xy {n(x)} {n(y + 6.35)})) (stroke (width 0) (type solid)) "
                  f"(fill (type none)) (uuid {q(uid(s.name, 'parrow', i))}))")
    corner_notes(s, [
        "1. Rail names are the power tree's; every power symbol on every sheet names one (CRAFT-84, -85).",
        "2. Only the rails of the blocks drawn so far are listed; the rest join with their blocks.",
        "3. Measure: the block measurement links of BOM v1 line 137 (shunt in full, 0 Ω in production,",
        "   H5 kept); the five INA236 channels and their shunts are on blk.current-monitors.",
        "4. PWR_FLAG: KiCad 10.0.7's ERC reports a flag on a net island of power symbols as",
        "   pin_not_connected, so each flag sits on the sheet that feeds its rail, on a branch of the",
        "   rail's wire outside the block's groups (link load side, inductor output). Local nets fed",
        "   through a passive part (TPM_VDD, RP_DVDD) take their flag the same way on their own sheet.",
        "5. Net class '-': the class rules of the product apply through the switch nodes and DDR",
        "   classes; rail copper widths come with the layout (PCB design constraints).",
    ])


def draw_interconnect(s):
    s.text("External connectors", 25.4, 30.48, size=2.54)
    s.table(25.4, 35.56, [38.1, 66.04, 101.6], [
        ["Connector", "Block", "Pin map"],
        ["USB-C (USB4105-GF-A)", "blk.usb-c", "added when the block is drawn"],
        ["HAT connector", "blk.hat-signals", "follows the connector decision (RFC 0014; hats standard/ interface v2)"],
        ["Faceplate (FH35C-51S)", "blk.fp-connector", "added when the block is drawn (faceplate interface v1)"],
        ["Battery contacts (6 x 70-9258)", "blk.charger", "added when the block is drawn (ADR 0020)"],
        ["Headphone jacks 3.5 / 4.4 mm", "blk.jack-se, blk.jack-bal", "added when the blocks are drawn"],
        ["microSD (DM3AT)", "blk.microsd", "added when the block is drawn"],
    ], "conn")
    corner_notes(s, [
        "1. One pin-map table per external connector (pin, net, direction, block, notes), named as on the",
        "   block sheets (CRAFT-110). No external connector is drawn yet: the blocks drawn so far",
        "   (power converters, PMIC, vdd_cpu, SoC, LPDDR4X, eMMC) are internal to the board.",
    ], w=129.54)


def draw_root(root):
    """The root's headings and its notes (the engine's layout.draw_root)."""
    lines = [
        "1. Reading order: overviews first, then blocks left to right as power and signals flow;",
        "   page numbers follow it (CRAFT-111). The SoC's sub-sheets follow the SoC.",
        "2. Rails cross the hierarchy as power symbols named as the power tree; signals as sheet pins",
        "   named as each block's interface (CRAFT-112). Buses cross as one bus pin through the",
        "   project's bus aliases (DDR_CHA, DDR_CHB, EMMC); their members keep their names.",
        "3. Every block in use has a sheet; a net with a single pin by design ends in a local label.",
    ]
    _layout.draw_root(root, lines)
