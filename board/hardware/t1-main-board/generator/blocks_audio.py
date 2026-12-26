"""blk.audio and its children (feature blocks #27-34), the headphone jacks (#35, #36) and the
audio host-side parts on blk.soc-vccio-b.

Sources: board ADRs 0001, 0010, 0012, 0015, 0019; BOM v1 lines 18-37, 107-111, 116-119, 133-135,
137, 139-141; power tree v0 §2, §3, §4.12, §5, §6.2-6.3; pinout v1 §3 (audio balls, expander
lines); feature blocks §3 (audio) and the audio block records (blocks/); PCB design constraints PCB-A-01 to A-19; the parts' datasheets, as cited in the libs generator data.
Circuits are wired through labels at the IC pins; small networks are hand-wired.

This module holds the block's sheets, its parent sheet and the drawing helpers the other block modules share;
the sheets are drawn by blocks_audio_source (supply, master clock, DACs), blocks_audio_rails (amplifier rails),
blocks_audio_stage (amplifier stages) and blocks_audio_jacks (jacks, host-side parts)."""

from __future__ import annotations

from draw import (Group, corner_notes, hbox, ic, link, link_variants, part, prow, row_need,
                  two_pin_h, two_pin_v)
from sch import snap

KIDS = ["audio-supply", "mclk", "dac-l", "dac-r", "hpa-rails", "hpa-se", "hpa-bal"]
RAIL_KIDS = ["hpa-rails-pre", "hpa-rails-ldo"]
BAL_KIDS = ["hpa-bal-l", "hpa-bal-r"]


def reading_order():
    """blk.audio's sheets in reading order: each parent followed by its own sub-sheets."""
    out = []
    for k in KIDS:
        out.append(k)
        out += {"hpa-rails": RAIL_KIDS, "hpa-bal": BAL_KIDS}.get(k, [])
    return out


def sheets(proj):
    parent = proj.sheet("audio.kicad_sch", "blk.audio", "Audio", "The audio converter boundary: DAC supplies, "
                        "master clocks, two CS43198, the amplifier rails and both output stages", "A4")
    kids = {
        "audio-supply": proj.sheet("audio-supply.kicad_sch", "blk.audio-supply", "Audio: DAC supplies",
                                   "DAC_VP and DAC_DIG_1V8 load switches and the AUDIO_2V2 pre-buck, with their links", "A3"),
        "mclk": proj.sheet("mclk.kicad_sch", "blk.mclk", "Audio: master clocks",
                           "Two oscillators at twice the MCLK, their LDOs and interlock, one divider per DAC (ADR 0019)", "A3"),
        "dac-l": proj.sheet("dac-l.kicad_sch", "blk.dac-l", "Audio: DAC left",
                            "CS43198 for the left channel in mono mode, its VA LDO and serial-port series parts", "A3"),
        "dac-r": proj.sheet("dac-r.kicad_sch", "blk.dac-r", "Audio: DAC right",
                            "CS43198 for the right channel in mono mode, its VA LDO and serial-port series parts", "A3"),
        "hpa-rails": proj.sheet("hpa-rails.kicad_sch", "blk.hpa-rails", "Audio: amplifier rails",
                                "+-7 V pre-rails and the paired +-6 V LDOs of the output stages (ADR 0015)", "A4"),
        "hpa-rails-pre": proj.sheet("hpa-rails-pre.kicad_sch", "blk.hpa-rails-pre", "Amplifier rails: +-7 V pre-rails",
                                    "+7 V TPS65131 boost, -7 V LMR33630C inverting buck-boost and its enable shifter", "A3"),
        "hpa-rails-ldo": proj.sheet("hpa-rails-ldo.kicad_sch", "blk.hpa-rails-ldo", "Amplifier rails: +-6 V LDOs",
                                    "Two LT3045 and two LT3094 in parallel with trace ballasts (ADR 0015 item 3)", "A3"),
        "hpa-se": proj.sheet("hpa-se.kicad_sch", "blk.hpa-se", "Audio: single-ended output stage",
                             "Two OPA1622 with paralleled halves, one per channel, difference amplifiers (ADR 0012)", "A3"),
        "hpa-bal": proj.sheet("hpa-bal.kicad_sch", "blk.hpa-bal", "Audio: balanced output stage",
                              "Four OPA1622 with paralleled halves, one per leg, and the links of their rails (ADR 0012)", "A4"),
        "hpa-bal-l": proj.sheet("hpa-bal-l.kicad_sch", "blk.hpa-bal-l", "Balanced output stage: left channel",
                                "Two OPA1622 with paralleled halves for the L+ and L- legs", "A3"),
        "hpa-bal-r": proj.sheet("hpa-bal-r.kicad_sch", "blk.hpa-bal-r", "Balanced output stage: right channel",
                                "Two OPA1622 with paralleled halves for the R+ and R- legs", "A3"),
    }
    jse = proj.sheet("jack-se.kicad_sch", "blk.jack-se", "3.5 mm headphone jack",
                     "Single-ended output jack with ESD, plug detect and the reference net ties", "A4")
    jbal = proj.sheet("jack-bal.kicad_sch", "blk.jack-bal", "4.4 mm headphone jack",
                      "Balanced output jack (JEITA RC-8141C) with ESD and plug detect", "A4")
    return parent, kids, jse, jbal


def cap(s, key, x, y, top, bottom="GND", **kw):
    return two_pin_v(s, key, x, y, top, bottom, s.block, **kw)


def two_pin_box(s, key, x, y, a, b, **kw):
    """A horizontal two-pin part between nets a and b; returns its bbox."""
    two_pin_h(s, key, x, y, a, b, s.block, **kw)
    return hbox(x, y, key, a, b, kw.get("stub", 2.54))


# ---------------------------------------------------------------------- blk.audio (parent)

def draw_parent(s):
    corner_notes(s, [
        "1. Function: the audio converter boundary (feature blocks #27): DAC supplies, master clocks,",
        "   two CS43198 in dual mono, the amplifier rails and both OPA1622 output stages. Another",
        "   variant may replace any sub-sheet behind this interface (RFC 0011 rule 6).",
        "2. Absent state: never omitted (T1-040). Unpowered: every enable pulled off on the host side",
        "   (blk.soc-vccio-b, PCB-A-13); I2C2 reaches the DACs only through the SN74LVC2G66 there (G2).",
        "3. Interface buses: AUDIO_I2S (I2S1 and DSD), AUDIO_CTL (enables, reset, interrupt, the",
        "   isolated DAC I2C), HP_SE and HP_BAL (outputs and references to the jacks).",
        "4. Decisions: ADR 0001, 0010, 0012, 0015, 0019. Constraints: PCB-A-01 to PCB-A-19.",
    ])


# ---------------------------------------------------------------------- group helpers

def grp(flow, draw, newline=False):
    """Draw one group (draw() returns its bbox) and let the flow place it."""
    m = flow.sheet.mark()
    return flow.place(m, draw(), newline=newline)


def ic_group(s, title, lib, name, pins, rows=(), extra=None, value=None, x=101.6, y=101.6, pad_left=0.0, prefix="U",
             rows_dx=0.0):
    """An IC with passive rows under it, in a titled group. Returns the group bbox. pad_left
    reserves room left of the IC for a label the project staggers out (Project.stagger_labels)."""
    g = Group(s, title)
    u = ic(s, lib, name, x, y, pins, extra=extra, value=value, prefix=prefix)
    g.add(u.bbox)
    if pad_left:
        g.add((u.bbox[0] - pad_left, u.bbox[1], u.bbox[0], u.bbox[1]))
    rx = u.bbox[2] + 5.08 + rows_dx             # passive rows to the right of the IC, top-aligned
                                                # (rows_dx clears a long value above the IC)
    ry = u.bbox[1]
    for r in rows:
        b = g.add(prow(s, rx, snap(ry + row_need(r) + 3.81), r))
        ry = b[3] + 2.54
    return g.close()


def link_group(s, key, src, load, variants, title, x=101.6, y=101.6):
    link(s, key, x, y, src, load, link_variants(key, variants), title=title)
    return s.last_box


def parts_group(s, title, rows, x_max=None):
    """A group of passive rows (each a prow spec list), side by side up to x_max, then wrapped."""
    g = Group(s, title)
    x, y = 101.6, 101.6
    row_bottom = y
    for r in rows:
        box = prow(s, x, snap(y + row_need(r) + 3.81 - 6.35), r)
        if x_max and box[2] > x_max and x > 101.6:
            pass
        g.add(box)
        x = box[2] + 5.08
        row_bottom = max(row_bottom, box[3])
    return g.close()


# ---------------------------------------------------------------------- jacks

def tvs_group(s, title, nets):
    """One TPD1E10B06 per net, signal on top, ground below, text to the right. Returns the bbox."""
    g = Group(s, title)
    x = 101.6
    for net in nets:
        # bidirectional: pin 2 up to the signal; the text centred right of the body (rotated fields
        # take no justification)
        part(s, "Device", "D_TVS", x, 101.6, {"2": net, "1": "GND"}, key="D_TPD1E10B06", angle=90, prefix="D",
             ref_at=(x + 2.54 + 2.9, 100.33), val_at=(x + 2.54 + 5.8, 102.87))
        x += 22.86
    g.add((101.6 - 5.08, 101.6 - 7.62 - len(max(nets, key=len)) * 1.16, x - 2.54, 101.6 + 12.7))
    return g.close()
