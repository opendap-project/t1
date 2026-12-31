"""The makers' own lands on the board's stock chip and discrete footprints (placement v1 decision 23).

The board placed its chip capacitors and two discretes on KiCad's stock lands (IPC-7351 nominal), which
are longer than the lands their makers recommend (land-checks.toml). The maker's land is the source of
record: this module redraws each covered stock land with the maker's pads, in the project library under
its stock name, before the courtyard (courtyards.py) and silk (silklands.py) policies run on it. Body,
model and fab outline stay KiCad's. Pure Python.

Murata's reflow table (GRM specification, Table 2 of "2. Land Dimensions", GRM033R61A104KE15-01A p. 27)
gives a range of a (gap), b (land length) and c (land width) per chip size and dimension tolerance; the
lands below take values inside every tolerance row of the size, so they hold whichever tolerance the
placed part has. Paste equals the land (1:1); the stencil is the fab's call (fab notes Q10). Where a maker
asks for copper to stay out of a part's mounting area (the SC-32S crystal), the land carries that keep-out as a
rule area, which DRC enforces.
"""

from __future__ import annotations

import re

LOCAL_LIB = "T1_Main_Board"

# (a, b, c) of a two-terminal chip land, Murata's letters; the citation names the table rows
_GRM = "Murata GRM033R61A104KE15-01A p. 27, Table 2 (reflow)"
CHIPS = {
    "Capacitor_SMD:C_0201_0603Metric": ((0.24, 0.28, 0.32), _GRM + ", GRM03, all three rows: a 0.23-0.25, b 0.25-0.3, c 0.3-0.35"),
    "Capacitor_SMD:C_0402_1005Metric": ((0.45, 0.42, 0.55), _GRM + ", GRM15, both rows: a 0.4-0.5, b 0.4-0.45, c 0.5-0.6"),
    "Capacitor_SMD:C_0603_1608Metric": ((0.75, 0.70, 0.80), _GRM + ", GRM18, both rows: a 0.7-0.8, b 0.7, c 0.8"),
    "Capacitor_SMD:C_0805_2012Metric": ((1.20, 0.60, 1.25), _GRM + ", GRM21, all three rows: a 1.2, b 0.6, c 1.25"),
    "Capacitor_SMD:C_1206_3216Metric": ((1.90, 1.10, 1.70), _GRM + ", GRM31, both rows: a 1.9-2.0, b 1.0-1.2, c 1.7"),
}

# discretes: pad number -> (x, y, w, h) in the stock footprint's frame
PADS = {
    "Package_TO_SOT_SMD:SOT-23": (
        {"1": (-1.0, -0.95, 0.9, 0.8), "2": (-1.0, 0.95, 0.9, 0.8), "3": (1.0, 0.0, 0.9, 0.8)},
        "Diodes DMP3099L, DS36081 Rev. 5-2 p. 5, Suggested Pad Layout SOT23 (Standard): C 2.0, X 0.8, Y 0.9, Y1 2.9"),
    "Diode_SMD:D_SOD-323F": (
        {"1": (-1.05, 0.0, 0.5, 0.5), "2": (1.05, 0.0, 0.5, 0.5)},
        "NXP PMEG6010CEH_PMEG6010CEJ Rev. 02 p. 7, Fig. 8, reflow footprint SOD323F: lands 0.50 x 0.50, 2.10 apart"),
}

# copper keep-outs the maker asks for: no track, via or pour inside the box (x0, y0, x1, y1), on the footprint's
# own copper layer, enforced by DRC as a footprint rule area
KEEPOUTS = {
    "Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm": (
        (-0.75, -0.75, 0.75, 0.75),
        "SII SC-32S leaflet (SC-32S_Leaflet_e_26) p. 1, remark: do not place circuit patterns on the crystal resonator "
        "mounting area (bottom surface); the box is the body (1.5 mm) between the inner edges of the recommended pads"),
}

# a filled silk mark the maker's pads come too close to (CRAFT-07, 0.15 mm), moved by (dx, dy) and kept next to
# pin 1 (CRAFT-13): KiCad's SOT-23 triangle stands between pads 1 and 2, 0.11 mm from Diodes' wider pad 1 at its
# 0.12 mm stroke; 0.08 mm toward pad 2 leaves 0.19 mm to pad 1 and 0.47 mm to pad 2
MARK_SHIFT = {"Package_TO_SOT_SMD:SOT-23": (0.0, 0.08)}

_NUM = r"-?[0-9.]+"
_PAD = re.compile(r'\(pad "([^"]*)" smd (\w+)\s*\(at (' + _NUM + r") (" + _NUM + r")\)\s*\(size (" + _NUM + r") (" + _NUM + r")\)\s*"
                  r"\(layers ([^)]*)\)(.*?)\n\t\)", re.S)


_POLY = re.compile(r"\(fp_poly\s*\(pts.*?\n\t\)", re.S)


def covers(fpid: str) -> bool:
    return fpid in CHIPS or fpid in PADS or fpid in KEEPOUTS


def keepout(box, why):
    """A footprint rule area (KiCad 10) on F.Cu: no tracks, vias or pour inside `box`."""
    x0, y0, x1, y1 = box
    pts = " ".join("(xy %s %s)" % (_n(x), _n(y)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))
    return ('\t(zone\n\t\t(layer "F.Cu")\n\t\t(name "%s")\n\t\t(hatch full 0.5)\n\t\t(connect_pads\n\t\t\t(clearance 0)\n\t\t)\n'
            '\t\t(min_thickness 0.25)\n\t\t(keepout\n\t\t\t(tracks not_allowed)\n\t\t\t(vias not_allowed)\n'
            '\t\t\t(pads allowed)\n\t\t\t(copperpour not_allowed)\n\t\t\t(footprints allowed)\n\t\t)\n'
            '\t\t(placement\n\t\t\t(enabled no)\n\t\t\t(sheetname "")\n\t\t)\n\t\t(fill\n\t\t\t(thermal_gap 0.5)\n'
            '\t\t\t(thermal_bridge_width 0.5)\n\t\t\t(island_removal_mode 0)\n\t\t)\n\t\t(polygon\n\t\t\t(pts\n\t\t\t\t%s\n'
            '\t\t\t)\n\t\t)\n\t)\n') % ("Maker keep-out: no tracks, vias or pour", pts)


def pads(fpid: str) -> dict:
    """The maker's pads of a covered stock land: pad number -> (x, y, w, h); {} where only a keep-out is added."""
    if fpid in KEEPOUTS and fpid not in CHIPS and fpid not in PADS:
        return {}
    if fpid in PADS:
        return dict(PADS[fpid][0])
    (a, b, c), _ = CHIPS[fpid]
    x = round(a / 2 + b / 2, 4)
    return {"1": (-x, 0.0, b, c), "2": (x, 0.0, b, c)}


def source(fpid: str) -> str:
    return (PADS.get(fpid) or CHIPS.get(fpid) or KEEPOUTS[fpid])[1]


def board_fpid(fpid: str) -> str:
    """A covered stock land comes from the project library under its stock name."""
    return LOCAL_LIB + ":" + fpid.split(":", 1)[1] if covers(fpid) else fpid


def _n(v):
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def apply(fpid: str, text: str) -> str:
    """The stock land text (KiCad 10 format) with the maker's pads: each numbered pad moved and resized, with
    paste equal to the land (a paste-only aperture is kept and drawn on its land). Raises when a pad
    the maker's land names is missing or the land has a pad it does not name."""
    if not covers(fpid):
        return text
    want = pads(fpid)
    seen = set()
    paste_only = any(m.group(1) == "" for m in _PAD.finditer(text))

    def one(m):
        num = m.group(1)
        if num == "":
            if m.group(7).strip() != '"F.Paste"':
                raise ValueError("%s: unnumbered pad on %s" % (fpid, m.group(7)))
            # a paste-only aperture: kept (a route's placement digest counts the pads), on the land of its side
            side = [k for k, v in want.items() if (v[0] < 0) == (float(m.group(3)) < 0) and abs(v[1] - float(m.group(4))) < 1e-6]
            if len(side) != 1:
                raise ValueError("%s: paste aperture at %s %s matches no single land" % (fpid, m.group(3), m.group(4)))
            x, y, w, h = want[side[0]]
            return '(pad "" smd %s\n\t\t(at %s %s)\n\t\t(size %s %s)\n\t\t(layers %s)%s\n\t)' % (
                m.group(2), _n(x), _n(y), _n(w), _n(h), m.group(7), m.group(8))
        if num not in want:
            raise ValueError("%s: pad %s is not in the maker's land" % (fpid, num))
        seen.add(num)
        x, y, w, h = want[num]
        layers = m.group(7)
        if '"F.Paste"' not in layers and not paste_only:
            layers = layers + ' "F.Paste"'
        return '(pad "%s" smd %s\n\t\t(at %s %s)\n\t\t(size %s %s)\n\t\t(layers %s)%s\n\t)' % (
            num, m.group(2), _n(x), _n(y), _n(w), _n(h), layers, m.group(8))

    out = _PAD.sub(one, text) if want else text
    if fpid in MARK_SHIFT:
        dx, dy = MARK_SHIFT[fpid]
        marks = [m for m in _POLY.finditer(out) if '(fill yes)' in m.group(0) and '"F.SilkS"' in m.group(0)]
        if len(marks) != 1:
            raise ValueError("%s: expected one filled silk mark, found %d" % (fpid, len(marks)))
        m = marks[0]
        moved = re.sub(r"\(xy (" + _NUM + r") (" + _NUM + r")\)",
                       lambda v: "(xy %s %s)" % (_n(float(v.group(1)) + dx), _n(float(v.group(2)) + dy)), m.group(0))
        out = out[:m.start()] + moved + out[m.end():]
    if fpid in KEEPOUTS:
        if "(zone" in out:
            raise ValueError("%s: already carries a rule area" % fpid)
        i = out.index("\t(embedded_fonts")
        out = out[:i] + keepout(*KEEPOUTS[fpid]) + out[i:]
    if seen != set(want):
        raise ValueError("%s: pads %s not found" % (fpid, sorted(set(want) - seen)))
    out = re.sub(r'\(descr "([^"]*)"\)', lambda d: '(descr "%s; per %s (T1 main board, placement v1 decision 23)")' % (
        d.group(1), source(fpid).replace('"', "'")), out, count=1)
    return out
