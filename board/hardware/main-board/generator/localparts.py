"""Project-local library parts (hardware/lib/): what is the board's own and stays out of libs kicad/.

- the shield-frame symbol and the frame lands, board geometry from ../shields.toml (pcb/shields.py);
- KiCad's stock chip lands of 0603 and larger redrawn at IPC-7351 level C (pcb/courtyards.py, placement v1
  decision 18), and stock lands whose silk is under 0.15 mm normalised (pcb/silklands.py, decision 19), both
  under their stock names: derivatives of KiCad's library, kept with the board.

The lands of orderable parts placed with a generic symbol (inductors, shunts, the PTS815 switch, the 0.8 mm test
pad) come from libs kicad/ (generator/lands/). The symbol follows the craft standard's symbol rules (§9.3):
2.54 mm pins on the 2.54 mm grid, no hidden pins, ground at the bottom."""

from __future__ import annotations

import os
import sys

import eng
import library

n, q = eng.api.sx.n, eng.api.sx.q

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pcb"))
import courtyards  # noqa: E402  (pcb/courtyards.py: IPC-7351 level C chip courtyards)
import libtable  # noqa: E402  (pcb/libtable.py: the stock library's folder)
import shields  # noqa: E402  (pcb/shields.py: the frames of ../shields.toml)
import makerlands  # noqa: E402  (pcb/makerlands.py: the makers' own lands, placement v1 decision 23)
import silklands  # noqa: E402  (pcb/silklands.py: silk at 0.15 mm, clear of the pads, CRAFT-05 and -07)

# outputs, relative to the project folder (schematic.toml's), written through the engine (api.write)
SYM_PATH = "../lib/symbols/T1_Main_Board.kicad_sym"
FP_DIR = "../lib/footprints/T1_Main_Board.pretty"


def _eff(hide=False, justify=None):
    j = f" (justify {justify})" if justify else ""
    return f"(effects (font (size 1.27 1.27)){j})" + (" (hide yes)" if hide else "")


def _pin(kind, x, y, angle, name, number):
    return (f"\t\t\t(pin {kind} line (at {n(x)} {n(y)} {angle}) (length 2.54) "
            f"(name {q(name)} {_eff()}) (number {q(number)} {_eff()}))")


def shield_frame():
    """Shield-can frame (blk.shields): one pin, the frame land, to ground. Footprint, part number
    and description are per frame (blocks_shields.py), from ../shields.toml."""
    props = [
        ("Reference", "A", (-5.08, 5.08), False, "left"),
        ("Value", "Shield_Frame", (5.08, 5.08), False, "right"),
        ("Footprint", "", (0, -10.16), True, None),
        ("Datasheet", "", (0, -12.7), True, None),
        ("Description", "Shield-can frame, two-piece (frame soldered to the board, lid clipped over it)", (0, -15.24), True, None),
        ("Manufacturer", "", (0, -17.78), True, None),
        ("MPN", "", (0, -20.32), True, None),
        ("ki_keywords", "shield can frame EMC", (0, 0), True, None),
    ]
    out = ['\t(symbol "Shield_Frame" (pin_names (offset 0.508)) (exclude_from_sim yes) (in_bom yes) (on_board yes)']
    for k, v, (x, y), hide, just in props:
        out.append(f"\t\t(property {q(k)} {q(v)} (at {n(x)} {n(y)} 0) {_eff(hide, just)})")
    out.append('\t\t(symbol "Shield_Frame_0_1" (rectangle (start -5.08 2.54) (end 5.08 -5.08) '
               "(stroke (width 0.254) (type default)) (fill (type background))))")
    out.append('\t\t(symbol "Shield_Frame_1_1"\n' + _pin("passive", 0, -7.62, 90, "GND", "1") + ")")
    out.append("\t\t(embedded_fonts no))")
    return "\n".join(out)


def shield_frame_fp(f):
    """The land of one shield frame (../shields.toml through pcb/shields.py): a closed rectangular
    ring of copper, as four SMD pads numbered 1 (the frame's ground), `land` wide; the courtyard is
    the ring from the inside area (`keepout_in` inside the land) to `keepout` beyond the land (two nested rectangles); the
    fabrication layer shows the land outline. Origin at the centre of the inside area (+y down)."""
    li, lo, co, ins = f["land_in"], f["land_out"], f["court_out"], f["inside"]
    cx, cy = f["centre"]

    def r(b):                       # device frame (+y up) to footprint frame (+y down), centred
        return (round(b[0] - cx, 4), round(cy - b[3], 4), round(b[2] - cx, 4), round(cy - b[1], 4))
    li, lo, co, ins = r(li), r(lo), r(co), r(ins)
    pads = [(lo[0], lo[1], lo[2], li[1]), (lo[0], li[3], lo[2], lo[3]),      # top and bottom strips
            (lo[0], li[1], li[0], li[3]), (li[2], li[1], lo[2], li[3])]      # left and right strips
    w, h = f["size"]
    lines = [
        f'(footprint {q(f["footprint"])} (version 20241229) (generator "t1-main-board-generator")',
        '\t(layer "F.Cu")',
        f'\t(descr {q("Shield-can frame land %s (%s): %s x %s mm outside, land %s mm, keep-out %s mm outside and %s mm "
                         "inside, parts inside up to %s mm (../shields.toml)" % (f["id"], f["title"], n(w), n(h), n(f["land"]),
                                                                              n(f["keepout"]), n(f["keepout_in"]), n(f["max_h"])))})',
        '\t(tags "shield can frame EMC")',
        '\t(attr smd)',
        f'\t(property "Reference" "REF**" (at {n(lo[0] + 2.0)} {n(lo[1] - 1.0)} 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12)) (justify left)))',
        f'\t(property "Value" {q(f["footprint"])} (at {n(lo[0] + 2.0)} {n(lo[3] + 1.0)} 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12)) (justify left)))',
    ]
    for b, layer, wd in ((lo, "F.Fab", 0.1), (li, "F.Fab", 0.1), (co, "F.CrtYd", 0.05), (ins, "F.CrtYd", 0.05)):
        lines.append(f'\t(fp_rect (start {n(b[0])} {n(b[1])}) (end {n(b[2])} {n(b[3])}) (stroke (width {n(wd)}) (type solid)) (fill no) (layer "{layer}"))')
    for b in pads:
        x, y = round((b[0] + b[2]) / 2, 4), round((b[1] + b[3]) / 2, 4)
        lines.append(f'\t(pad "1" smd rect (at {n(x)} {n(y)}) (size {n(round(b[2] - b[0], 4))} {n(round(b[3] - b[1], 4))}) '
                     '(layers "F.Cu" "F.Paste" "F.Mask"))')
    lines += ['\t(embedded_fonts no)', ')']
    return "\n".join(lines) + "\n"


def with_model(text, name):
    """The footprint text with its libs envelope model (shield-frames.3dshapes, libs kicad/ envelopes.toml)."""
    key, step = "shield-frames", name
    model = ('\t(model "${OPENDAP_KICAD_3DMODELS}/%s.3dshapes/%s.step" (offset (xyz 0 0 0)) '
             '(scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n' % (key, step))
    body = text.rstrip("\n")
    assert body.endswith(")")
    return body[:-1] + model + ")\n"


def _fp(name, text):
    text = silklands.normalise(text)
    eng.api.write(FP_DIR + "/" + name + ".kicad_mod", with_model(text, name) if name.startswith("Shield_Frame_") else text)


_SILK_WRITTEN = set()


def write_silk_land(stock):
    """A stock land whose silk is under 0.15 mm, or whose maker's land differs from KiCad's (pcb/makerlands.py),
    into the project library under its stock name, with the maker's pads and its silk normalised
    (pcb/silklands.py); once per run."""
    if stock in _SILK_WRITTEN:
        return
    _SILK_WRITTEN.add(stock)
    _fp(stock.split(":", 1)[1], makerlands.apply(stock, silklands.stock_text(stock)))


def level_c_lands():
    """The stock chip lands the catalog takes at IPC-7351 level C (pcb/courtyards.py), as stock ids."""
    from parts import PARTS
    return sorted({p["Footprint"] for p in PARTS.values() if courtyards.policy(p.get("Footprint")) is not None})


def write():
    eng.api.write(SYM_PATH, '(kicad_symbol_lib (version 20251024) (generator "t1-main-board-generator") '
                  '(generator_version "10.0")\n' + shield_frame() + "\n)\n")
    for stock in level_c_lands():
        lib, name = stock.split(":", 1)
        with open(os.path.join(libtable.expand("${KICAD10_FOOTPRINT_DIR}"), lib + ".pretty", name + ".kicad_mod"),
                  encoding="utf-8") as fh:
            _fp(name, courtyards.level_c(makerlands.apply(stock, fh.read())))
    frames = shields.frames()
    for f in frames:
        _fp(f["footprint"], shield_frame_fp(f))
    keep = {f["footprint"] + ".kicad_mod" for f in frames}
    real = eng.api.source(FP_DIR)
    for old in sorted(os.listdir(real) if os.path.isdir(real) else []):  # a frame whose size changed leaves no stale land
        if old.startswith("Shield_Frame_") and old not in keep:
            eng.api.remove(FP_DIR + "/" + old)
    library.reset_local()
