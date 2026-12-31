"""Lands with silk at the craft width, clear of pads and of the neighbours' pads (CRAFT-05, CRAFT-07).

KiCad's stock lands draw silk at 0.12 mm or 0.10 mm, under CRAFT-05's 0.15 mm and the prototype
fab's 0.15 mm legend minimum (PCBWay capabilities, "Minimum Character Width (Legend) 0.15mm"), and
much of it within CRAFT-07's 0.15 mm of its own pads or outside its own courtyard, where it
meets the neighbours' pads. `normalise` rewrites a land (.kicad_mod text, KiCad 10 format): every
unfilled front silk stroke is at least 0.15 mm wide; a horizontal or vertical line outside the
courtyard moves inside it; and each line, circle and arc keeps only the parts whose stroke stands
0.15 mm from every copper pad of the land and lies inside its courtyard. Placement keeps
courtyards 0.1 mm apart (PCB-G-06) and every land's pads at least 0.1 mm inside its own courtyard
(IPC-7351 level C, the smallest excess the board uses), so a stroke inside its courtyard stands
0.2 mm from every neighbour's pad. Pieces shorter than 0.15 mm are dropped. When clipping would
leave no pin-1 or polarity mark (CRAFT-13, Q1) where the land had one, the marks are kept whole.

The generator writes every land of the project library through `normalise`, and copies each
stock land whose silk needs it into the project library under its stock name (`board_fpid`), so
the board, the schematic and the library carry one land (as `courtyards.py` does for level C).
Pure Python.
"""
from __future__ import annotations

import math
import os
import re
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", ".."))

import consumes  # noqa: E402  board/hardware: the releases the board pins
import libtable  # noqa: E402
import makerlands  # noqa: E402  the makers' own lands (placement v1 decision 23)
from silkgeom import circle_keep, line_keep  # noqa: E402

sexpr = consumes.core_kicad("sexpr")   # tools' core/kicad reader at the pinned tools release (Python 3.9)

WIDTH = 0.15            # CRAFT-05; the fab's legend minimum
CLEARANCE = 0.15        # CRAFT-07, silk to pads
INSET = 0.0             # the stroke's edge inside the courtyard (PCB-G-06 0.1 mm + 0.1 mm pad excess)
MIN_LEN = 0.15
LOCAL_LIB = "T1_Main_Board"
SILK = ("F.SilkS", "F.Silkscreen")
STROKES = ("fp_line", "fp_circle", "fp_arc", "fp_rect", "fp_poly")
USED = {}               # local land name -> stock fpid, filled by board_fpid for the generator

_ITEM = re.compile(r"\((fp_line|fp_circle|fp_arc|fp_rect|fp_poly|pad)[\s(]")


def _balanced(text, start):
    """The end index (exclusive) of the S-expression that opens at text[start]: one form's extent in a land's
    text, which the reader has no call for."""
    depth, i, instr = 0, start, False
    while i < len(text):
        c = text[i]
        if instr:
            if c == "\\":
                i += 1
            elif c == '"':
                instr = False
        elif c == '"':
            instr = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError("unbalanced S-expression")


def _num(v):
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _xy(node, name):
    k = sexpr.kid(node, name)
    return (float(k[1]), float(k[2])) if k is not None else None


def _items(text):
    """Top-level items of a land: (kind, start, end, parsed)."""
    out, depth, i, instr = [], 0, 0, False
    while i < len(text):
        c = text[i]
        if instr:
            if c == "\\":
                i += 2
                continue
            instr = c != '"'
        elif c == '"':
            instr = True
        elif c == "(":
            m = _ITEM.match(text, i) if depth == 1 else None
            if m:
                end = _balanced(text, i)
                out.append((m.group(1), i, end, sexpr.parse(text[i:end])))
                i = end
                continue
            depth += 1
        elif c == ")":
            depth -= 1
        i += 1
    return out


def _layer(node):
    return sexpr.val(node, "layer", "")


def _width(node):
    st = sexpr.kid(node, "stroke")
    return float(sexpr.val(st, "width", 0)) if st is not None else 0.0


def _filled(node):
    return sexpr.val(node, "fill", "no") not in ("no", "none")


def pad_box(node):
    """Axis-aligned box of a copper pad, its rotation included; None for a pad without copper."""
    layers = sexpr.kid(node, "layers") or []
    if not any(str(lay).endswith(".Cu") for lay in layers[1:]):
        return None
    at = sexpr.kid(node, "at")
    x, y = float(at[1]), float(at[2])
    rot = math.radians(float(at[3])) if len(at) > 3 else 0.0
    w, h = (float(v) for v in sexpr.kid(node, "size")[1:3])
    hw = abs(w / 2 * math.cos(rot)) + abs(h / 2 * math.sin(rot))
    hh = abs(w / 2 * math.sin(rot)) + abs(h / 2 * math.cos(rot))
    return (x - hw, y - hh, x + hw, y + hh)


def courtyard(items):
    pts = []
    for kind, _s, _e, node in items:
        if kind != "pad" and _layer(node) == "F.CrtYd":
            for name in ("start", "end", "center", "mid"):
                p = _xy(node, name)
                if p:
                    pts.append(p)
            pk = sexpr.kid(node, "pts")
            if pk is not None:
                pts += [(float(k[1]), float(k[2])) for k in sexpr.kids(pk, "xy")]
    if not pts:
        return None
    return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))


def _box_gap(x, y, b):
    return math.hypot(max(b[0] - x, 0.0, x - b[2]), max(b[1] - y, 0.0, y - b[3]))


def is_mark(centre, body, lands, first):
    """CRAFT-13's test (tools `pcb/craft/pin1.py`): a stroke whose centre lies outside the body and
    nearer to the edge of pin 1's land than to any other land is the pin-1 or polarity mark."""
    x, y = centre
    if body and body[0] < x < body[2] and body[1] < y < body[3]:
        return False
    merged = {}
    for number, bx in lands:
        merged.setdefault(tuple(round(v, 4) for v in bx), set()).add(number)
    own = [_box_gap(x, y, bx) for bx, nums in merged.items() if first in nums]
    others = [_box_gap(x, y, bx) for bx, nums in merged.items() if first not in nums]
    return bool(own) and all(min(own) < g - 1e-6 for g in others)


def _bbox_of(node):
    pts = [p for p in (_xy(node, k) for k in ("start", "end", "mid")) if p]
    c = _xy(node, "center")
    if c:
        e = _xy(node, "end")
        r = math.dist(c, e)
        pts = [(c[0] - r, c[1] - r), (c[0] + r, c[1] + r)]
    pk = sexpr.kid(node, "pts")
    if pk is not None:
        pts += [(float(k[1]), float(k[2])) for k in sexpr.kids(pk, "xy")]
    return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))


def _fab_body(items):
    boxes = [_bbox_of(n) for kind, _s, _e, n in items if kind != "pad" and _layer(n) == "F.Fab"]
    if not boxes:
        return courtyard(items)
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def needs(text):
    """True when a front silk stroke of this land is narrower than WIDTH."""
    return any(kind != "pad" and _layer(n) in SILK and not _filled(n) and 0 < _width(n) < WIDTH - 1e-9
               for kind, _s, _e, n in _items(text))


def _uid(node, k):
    u = sexpr.val(node, "uuid")
    return ' (uuid "%s")' % uuid.uuid5(uuid.NAMESPACE_URL, "t1-silk:%s:%d" % (u, k)) if u else ""


def _line(a, b, w, layer, tail):
    return '(fp_line (start %s %s) (end %s %s) (stroke (width %s) (type solid)) (layer "%s")%s)' % (
        _num(a[0]), _num(a[1]), _num(b[0]), _num(b[1]), _num(w), layer, tail)


def _arc(c, r, t0, t1, w, layer, tail):
    p = [(c[0] + r * math.cos(math.radians(t)), c[1] + r * math.sin(math.radians(t))) for t in (t0, (t0 + t1) / 2, t1)]
    return '(fp_arc (start %s %s) (mid %s %s) (end %s %s) (stroke (width %s) (type solid)) (layer "%s")%s)' % (
        _num(p[0][0]), _num(p[0][1]), _num(p[1][0]), _num(p[1][1]), _num(p[2][0]), _num(p[2][1]), _num(w), layer, tail)


def _pull_in(a, b, w, inside):
    """A horizontal or vertical line whose stroke lies outside `inside` across its run, moved in."""
    if inside is None:
        return (a, b)
    h = w / 2.0
    for k in (0, 1):                       # k = 0: a vertical line (constant x); 1: horizontal
        if abs(a[k] - b[k]) < 1e-9:
            lo, hi = inside[k] + h, inside[k + 2] - h
            v = min(max(a[k], lo), hi) if lo <= hi else a[k]
            if v != a[k]:
                a, b = list(a), list(b)
                a[k] = b[k] = v
                return (tuple(a), tuple(b))
    return (a, b)


def _rewrite(kind, node, boxes, inside):
    """New text for one silk stroke, or None to keep it as it is (beyond its width)."""
    w = max(_width(node), WIDTH)
    layer = _layer(node)
    segs = []
    if kind == "fp_line":
        segs = [_pull_in(_xy(node, "start"), _xy(node, "end"), w, inside)]
    elif kind == "fp_rect":
        (x0, y0), (x1, y1) = _xy(node, "start"), _xy(node, "end")
        segs = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
    elif kind == "fp_poly":
        pts = [(float(k[1]), float(k[2])) for k in sexpr.kids(sexpr.kid(node, "pts"), "xy")]
        segs = list(zip(pts, pts[1:] + pts[:1]))
    out, k = [], 0
    if segs:
        kept = [line_keep(a, b, w, boxes, CLEARANCE, MIN_LEN, inside) for a, b in segs]
        if kind == "fp_line" and kept[0] == [(_xy(node, "start"), _xy(node, "end"))] and _width(node) >= WIDTH - 1e-9:
            return None
        for pieces in kept:
            for a, b in pieces:
                out.append(_line(a, b, w, layer, _uid(node, k)))
                k += 1
        return out
    c = _xy(node, "center")
    if kind == "fp_circle":
        e = _xy(node, "end")
        r = math.dist(c, e)
        arcs = circle_keep(c, r, w, boxes, CLEARANCE, MIN_LEN, inside)
        if arcs is None:
            arcs = [(0.0, 360.0)]
            if _width(node) >= WIDTH - 1e-9:
                return None
            return ['(fp_circle (center %s %s) (end %s %s) (stroke (width %s) (type solid)) (fill no) (layer "%s")%s)'
                    % (_num(c[0]), _num(c[1]), _num(e[0]), _num(e[1]), _num(w), layer, _uid(node, 0))]
        return [_arc(c, r, t0, t1, w, layer, _uid(node, i)) for i, (t0, t1) in enumerate(arcs)]
    return None       # fp_arc: widened in place below


def _centre(bx):
    return ((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2)


def normalise(text):
    """The land with its front silk at WIDTH, clipped clear of its pads and inside its courtyard.

    When clipping leaves no stroke that marks pin 1 (CRAFT-13) where the land had one, the marks
    are kept whole (widened) and only the other strokes are clipped."""
    items = _items(text)
    boxes = [b for kind, _s, _e, n in items if kind == "pad" for b in [pad_box(n)] if b]
    cy = courtyard(items)
    inside = (cy[0] + INSET, cy[1] + INSET, cy[2] - INSET, cy[3] - INSET) if cy else None
    lands = [(str(sexpr.parse(text[s:e])[1]), pad_box(n)) for kind, s, e, n in items if kind == "pad" and pad_box(n)]
    nums = {num for num, _ in lands}
    first = "1" if "1" in nums else "A1" if "A1" in nums else None
    body = _fab_body(items)
    marking = (lambda bx: first is not None and len(lands) > 1 and is_mark(_centre(bx), body, lands, first))
    silk = [(kind, s, e, n) for kind, s, e, n in items if kind != "pad" and _layer(n) in SILK]
    plan, had, has = [], False, False
    for kind, s, e, node in silk:
        mark = marking(_bbox_of(node))
        had |= mark
        if _filled(node) or _width(node) <= 0:
            has |= mark
            continue
        new = _rewrite(kind, node, boxes, inside)
        pieces = [_bbox_of(node)] if new is None else [_bbox_of(sexpr.parse(t)) for t in new]
        has |= any(marking(pb) for pb in pieces)
        plan.append((kind, s, e, node, mark, new))
    out, pos = [], 0
    for kind, s, e, node, mark, new in plan:
        if had and not has and mark:
            new = None                          # clipping would lose the pin-1 mark: keep it whole
        if new is None:
            if _width(node) < WIDTH - 1e-9:     # kept whole: widen in place
                seg = re.sub(r"\(width [0-9.]+\)", "(width %s)" % _num(WIDTH), text[s:e], count=1)
                out.append(text[pos:s] + seg)
                pos = e
            continue
        if new:
            out.append(text[pos:s] + "\n\t".join(new))
            pos = e
        else:                                   # nothing left: drop the item and its line
            out.append(text[pos:s].rstrip(" \t"))
            pos = e + 1 if text[e:e + 1] == "\n" else e
    out.append(text[pos:])
    return "".join(out)


def stock_dirs():
    stock = libtable.expand("${KICAD10_FOOTPRINT_DIR}")
    return {nick: path for nick, path in libtable.read().items() if path.startswith(stock)}


_STOCK = None


def board_fpid(fpid: str) -> str:
    """The land the board uses: a stock land whose silk is under WIDTH comes from the project
    library under its stock name (recorded in USED for the generator); any other is used as it is."""
    global _STOCK
    if not fpid or ":" not in fpid:
        return fpid
    lib, name = fpid.split(":", 1)
    if _STOCK is None:
        _STOCK = stock_dirs()
    path = os.path.join(_STOCK.get(lib, ""), name + ".kicad_mod")
    if lib not in _STOCK or not os.path.exists(path):
        return fpid
    with open(path, encoding="utf-8") as fh:
        if not needs(fh.read()):
            return fpid
    USED[name] = fpid
    return LOCAL_LIB + ":" + name


def stock_text(fpid: str) -> str:
    lib, name = fpid.split(":", 1)
    global _STOCK
    if _STOCK is None:
        _STOCK = stock_dirs()
    with open(os.path.join(_STOCK[lib], name + ".kicad_mod"), encoding="utf-8") as fh:
        return fh.read()


_BACK = {}


def stock_of(fpid: str) -> str:
    """The stock id behind a project-library silk copy (the key of the tables kept by stock id:
    heights, model envelopes, craft exemptions); any other id unchanged."""
    if not fpid or not fpid.startswith(LOCAL_LIB + ":"):
        return fpid
    name = fpid.split(":", 1)[1]
    if name not in _BACK:
        global _STOCK
        if _STOCK is None:
            _STOCK = stock_dirs()
        _BACK[name] = fpid
        for lib, path in sorted(_STOCK.items()):
            f = os.path.join(path, name + ".kicad_mod")
            if os.path.exists(f):
                with open(f, encoding="utf-8") as fh:
                    if needs(fh.read()) or makerlands.covers(lib + ":" + name):
                        _BACK[name] = lib + ":" + name
                break
    return _BACK[name]
