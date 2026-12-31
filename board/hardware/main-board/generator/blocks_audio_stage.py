"""The headphone amplifier stages: the single-ended stage, the balanced parent and each balanced half, with
their interface tables.

Sources and conventions: blocks_audio.py."""

from __future__ import annotations

from draw import Flow, Group, corner_notes, hpart, ic, prow, vpart
from sch import snap
from blocks_audio import grp, link_group


# ---------------------------------------------------------------------- output stages

def _branch(s, x, y, inp, out, ret):
    """One input of a difference amplifier on row y: label inp at x, 1.00 kΩ to the node, the node
    on to label out; from the node 1.62 kΩ // 100 pF down to ret (GND, or a label to the left)."""
    ll, lr = hpart(s, "R_1k_TF", x + 7.62, y)
    s.point(inp, x, y, "left", "pas")
    s.wire((x, y), ll)
    n = x + 17.78
    s.wire(lr, (n, y), (x + 43.18, y))
    s.point(out, x + 43.18, y, "right", "pas")
    s.junction(n, y)
    t1, b1 = vpart(s, "R_1k62_TF", n, y + 8.89, text="left")
    t2, b2 = vpart(s, "C_100p_0603", n + 12.7, y + 8.89)
    s.wire((n, y), t1)
    s.wire(t1, t2)
    s.junction(*t1)
    s.wire(b1, b2)
    s.wire(b1, (n, y + 15.24))
    s.junction(*b1)
    s.wire((n, y + 15.24), (n, y + 17.78))
    if ret == "GND":
        s.power("GND", n, y + 17.78)
    else:
        s.wire((n, y + 17.78), (n - 5.08, y + 17.78))
        s.point(ret, n - 5.08, y + 17.78, "left", "pas")


def diff_half(s, x, y, inp, inn, ref, tag, half):
    """One half's difference amplifier (BOM v1 lines 37, 108; SBOS727B Fig. 52 topology): R3
    1.00 kΩ inp -> +IN with R4 1.62 kΩ // C2 100 pF to ref; R1 1.00 kΩ inn -> -IN with R2 1.62 kΩ //
    C1 100 pF to the half's own output (feedback before the ballast). Returns its bbox."""
    _branch(s, x, y, inp, f"{tag}_P{half}", ref)
    _branch(s, x, y + 30.48, inn, f"{tag}_N{half}", f"{tag}_O{half}")
    w = max(len(inp), len(inn)) * 1.16 + 2.54
    return (x - w, y - 10.16, x + 43.18 + len(f"{tag}_P{half}") * 1.16 + 2.54, y + 30.48 + 22.86)


def opa_cell(s, title, tag, inp, inn, ref, en, vpos, vneg, leg):
    """One OPA1622 with both halves in parallel: networks for half A and B side by side, the
    amplifier to their right, a 1.0 Ω ballast per half joined at the leg. Returns the group bbox."""
    g = Group(s, title)
    x, y = 101.6, 101.6
    ba = g.add(diff_half(s, x, y, inp, inn, ref, tag, "A"))
    bb = g.add(diff_half(s, snap(ba[2] + 2.54 + len(inp) * 1.16 + 2.54), y, inp, inn, ref, tag, "B"))
    u = ic(s, "texas-instruments", "OPA1622IDRCR", snap(bb[2] + 22.86), y + 15.24,
           {"+INA": f"{tag}_PA", "-INA": f"{tag}_NA", "+INB": f"{tag}_PB", "-INB": f"{tag}_NB", "EN": en,
            "OUTA": "", "OUTB": "", "V+": vpos, "V-": "", "GND": "GND", "EP": ""},
           extra={"Constraints": "PCB-A-08 PCB-A-09 PCB-A-14 PCB-A-15"})
    g.add(u.bbox)
    # V- and the thermal pad either side of GND: each to its label, turned outward
    for name in ("V-", "EP"):
        px, py = u.pos(u.pin(name))
        gx = u.pos(u.pin("GND"))[0]
        d = -1 if px < gx else 1
        s.wire((px, py), (px, py + 2.54), (px + d * 2.54, py + 2.54))
        s.point(vneg, px + d * 2.54, py + 2.54, "left" if d < 0 else "right", "pas")
    xa, ya = u.pos(u.pin("OUTA"))
    xb, yb = u.pos(u.pin("OUTB"))
    xr = 0.0
    for half, (px, py) in (("A", (xa, ya)), ("B", (xb, yb))):
        jx = px + 5.08
        ll, lr = hpart(s, "R_1R0", px + 12.7, py, text="above" if py == min(ya, yb) else "below")
        s.wire((px, py), (jx, py), ll)
        s.junction(jx, py)
        up = py == min(ya, yb)
        s.wire((jx, py), (jx, py - 2.54 if up else py + 2.54))
        s.point(f"{tag}_O{half}", jx, py - 2.54 if up else py + 2.54, "up" if up else "down", "pas")
        xr = lr[0] + 2.54
        s.wire(lr, (xr, py))
    s.wire((xr, ya), (xr, yb))
    top = min(ya, yb)
    s.wire((xr, top), (xr + 5.08, top))
    s.junction(xr, top)
    s.point(leg, xr + 5.08, top, "right", "pas")
    xe = xr + 5.08 + len(leg) * 1.16 + 2.54
    g.add((xa, u.bbox[1], xe, u.bbox[3]))
    g.add(prow(s, snap(xe + 5.08), snap(ya + 2.54), [("C_100n_0402", vpos, "GND"), ("C_100n_0402", vneg, "GND")]))
    return g.close()


def stage_cells(kind, side=None):
    bal = kind == "bal"
    if bal:
        cells = {"L": [("LP", "DACL_AOUT_P", "DACL_AOUT_N", "GND", "HPBAL_L_P"),
                       ("LN", "DACL_AOUT_N", "DACL_AOUT_P", "GND", "HPBAL_L_N")],
                 "R": [("RP", "DACR_AOUT_P", "DACR_AOUT_N", "GND", "HPBAL_R_P"),
                       ("RN", "DACR_AOUT_N", "DACR_AOUT_P", "GND", "HPBAL_R_N")]}[side]
    else:
        cells = [("L", "DACL_AOUT_P", "DACL_AOUT_N", "HPSE_REF_L", "HPSE_L"),
                 ("R", "DACR_AOUT_P", "DACR_AOUT_N", "HPSE_REF_R", "HPSE_R")]
    return cells


def draw_stage(s, variants, kind, side=None):
    """blk.hpa-se (two packages, one per channel) or a blk.hpa-bal sub-sheet (two legs of one channel)."""
    bal = kind == "bal"
    tagbase = "HPB" if bal else "HPS"
    vp, vn = f"HPA_P6V0_{'BAL' if bal else 'SE'}", f"HPA_N6V0_{'BAL' if bal else 'SE'}"
    en = "HPA_BAL_EN" if bal else "HPA_SE_EN"
    f = Flow(s)
    for i, (leg, inp, inn, ref, out) in enumerate(stage_cells(kind, side)):
        title = (f"Leg {leg[0]}{'+' if leg[1] == 'P' else '-'}" if bal else f"Channel {leg}") + " (OPA1622, halves in parallel)"
        grp(f, lambda: opa_cell(s, title, f"{tagbase}_{leg}", inp, inn, ref, en, vp, vn, out), newline=i > 0)
    if not bal:                     # the links of the stage's rails in a column right of the channels
        col = Flow(s, x0=snap(f.x_right + 7.62))
        col.x_max = col.x0 + 90.0
        grp(col, lambda: link_group(s, "LINK_H20", "HPA_P6V0", vp, variants, "Link #7"))
        grp(col, lambda: link_group(s, "LINK_H20", "HPA_N6V0", vn, variants, "Link #8"))
    if bal:
        _stage_tables(s, kind, en, vp, vn, None, None)
        return
    _stage_tables(s, kind, en, vp, vn, 7, 8)


def draw_bal_parent(s, variants):
    f = Flow(s, x0=165.1)               # the sub-sheet column takes the left of the page
    grp(f, lambda: link_group(s, "LINK_H20", "HPA_P6V0", "HPA_P6V0_BAL", variants, "Link #9"))
    grp(f, lambda: link_group(s, "LINK_H20", "HPA_N6V0", "HPA_N6V0_BAL", variants, "Link #10"))
    _stage_tables(s, "bal", "HPA_BAL_EN", "HPA_P6V0_BAL", "HPA_N6V0_BAL", 9, 10, parent=True)


def _stage_tables(s, kind, en, vp, vn, first, second, parent=False):
    bal = kind == "bal"
    s.iface_rows = [
        ["DACx_AOUT_P, DACx_AOUT_N", "Input", "Both stages load the DAC pins; with this output module left off the other "
                                               "stage is their only load; a stage fitted but unpowered still loads them"],
        [en, "Input", "Pulled down on the host side: packages in shutdown (5 µA per channel)"],
        ["HPBAL_x_P / _N" if bal else "HPSE_L, HPSE_R", "Output",
         "To the module's jack only; a disabled OPA1622 output is not high-impedance (SBOS727B §7.4.1), so stage "
         "and jack are fitted or left off together (blk.hp-out-" + ("bal" if bal else "se") + ")"],
    ]
    if first:
        s.rail_rows = [[vp + ", " + vn, "100 nF per supply pin, after the links",
                        "SBOS727B §10.1; the H20 links sit before them (power tree §4.12)"]]
    else:
        s.rail_rows = [[vp + ", " + vn, "100 nF per supply pin", "SBOS727B §10.1; links #9, #10 on blk.hpa-bal"]]
    if parent:
        corner_notes(s, [
            "1. Function: four OPA1622, one per leg (L+, L-, R+, R-) of the 4.4 mm output, drawn on two",
            "   sub-sheets (left and right channel); this sheet carries the H20 links #9 and #10 of their",
            "   rails, before the local capacitors (power tree §4.12; ADR 0012).",
            "2. Absent state: HPA_BAL_EN pulled down on the host side: shutdown. A disabled output is not",
            "   high-impedance: never fitted but unpowered while the other stage plays (feature blocks #34).",
            "   Left off with blk.jack-bal as the 4.4 mm output module blk.hp-out-bal (feature blocks #52).",
            "3. Sub-sheet IDs (blk.hpa-bal-*) are sheets of blk.hpa-bal, as the SoC's sub-sheets.",
        ])
        return
    corner_notes(s, [
        "1. Function: " + ("two OPA1622, one per leg of the " + ("left" if "L" in s.block else "right") +
                           " channel of the 4.4 mm output" if bal else
                           "two OPA1622, one per channel of the 3.5 mm output") + "; each half its own",
        "   difference amplifier (R1 = R3 1.00 kΩ, R2 = R4 1.62 kΩ, gain 1.62, 100 pF across R2 and R4),",
        "   feedback at the half's pin, 1.0 Ω ballast to the leg (ADR 0012; BOM v1 lines 19, 37, 107, 108).",
        "2. Absent state: " + en + " pulled down on the host side: shutdown. A disabled output is not",
        "   high-impedance: never fitted but unpowered while the other stage plays (feature blocks #33-34);",
        "   left off only with its jack, as one output module (blk.hp-out-se, -bal: feature blocks #51-52).",
        "3. " + ("R4 returns to ground; the jack's ground pin joins it at the jack." if bal else
                 "R4 returns to HPSE_REF_x, the same 3.5 mm sleeve sense as the DAC's REFA and REFB (PCB-A-16)."),
        "4. Thermal pad (EP) to V- (PCB-A-08). Halves of a package symmetric, legs symmetric (PCB-A-09, -10).",
        ("5. Links H20 #7, #8 on each rail branch, before the local capacitors (power tree §4.12)." if not bal else
         "5. Rails from blk.hpa-bal, after links H20 #9 and #10 (power tree §4.12)."),
        "6. Unless noted: network resistors 0.1 % 0603 thin film, network capacitors C0G 50 V 0603;",
        "   ballast 1 % 0603; decoupling X7R 0402. Mute shunt footprints (BOM v1 line 100): open item.",
    ])
