"""The case parts' fab drawings: one engine for every part the case makes (core, back cover, pocket-floor sheet,
speaker box). Each part keeps a drawing.toml (the sheet, its datums, its critical rows) and a cad/drawing.py (its
views); this module resolves the rows against the part's plan features, checks them, and writes the readable table
(drawing.md) and the A3 sheet (SVG, printed to PDF by odw render from case/outputs.toml).

A critical row names plan feature ids (fnmatch patterns), what it controls and its tolerances: plus/minus in mm with
either `from` (file#dotted.key: the value there must equal the larger side, the other side 0 or the same) or `source` (a stated
origin). A missing feature or a stale `from` is a problem; a part's --check fails on any.
"""
import fnmatch
import math
import os
import sys
import tomllib

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _f(v):
    return ("%.3f" % v).rstrip("0").rstrip(".")


def load_module(name, path):
    """A part's module by its path under its own name, so parts' plan.py files never shadow each other."""
    import importlib.util
    if name in sys.modules:
        return sys.modules[name]
    sys.path.insert(0, os.path.dirname(path))       # its own imports (the core's plan reads its siblings)
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def load_toml(path):
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def resolve(ref):
    """The value at file#dotted.key (list indices as numbers)."""
    path, key = ref.split("#", 1)
    d = load_toml(os.path.join(REPO, path))
    for k in key.split("."):
        d = d[int(k)] if isinstance(d, list) else d[k]
    return d


def match(features, pattern):
    return [f for f in features if fnmatch.fnmatchcase(f["id"], pattern)]


def nominal(f):
    """The feature's nominal from the plan: a bore's diameter and centre, a box's size and centre, with its z."""
    z = f.get("z")
    zs = " z %s to %s" % (_f(z[0]), _f(z[1])) if z else ""
    if f["kind"] == "cyl":
        return "Ø%s at (%s, %s)%s" % (_f(2 * f["r"]), _f(f["at"][0]), _f(f["at"][1]), zs)
    if f["kind"] == "rrect":
        return "%s × %s R%s, centred%s" % (_f(f["size"][0]), _f(f["size"][1]), _f(f["radius"]), zs)
    b = f["box"]
    return "%s × %s at (%s, %s)%s" % (_f(b[2] - b[0]), _f(b[3] - b[1]), _f((b[0] + b[2]) / 2),
                                       _f((b[1] + b[3]) / 2), zs)


def tol_text(t):
    if t["plus"] == 0 and t["minus"] == 0:
        return "%s: see source" % t["on"]
    if t["plus"] == t["minus"]:
        return "%s ±%s" % (t["on"], _f(t["plus"]))
    return "%s +%s/−%s" % (t["on"], _f(t["plus"]), _f(t["minus"]))


def evaluate(spec, features):
    """Rows (each critical row with its matched features) and problems (a missing feature, a stale tolerance)."""
    problems, rows = [], []
    s = spec["sheet"]
    if "general_from" in s and abs(resolve(s["general_from"]) - s["general_mm"]) > 1e-9:
        problems.append("general tolerance: %s at %s, the drawing says %s" % (
            resolve(s["general_from"]), s["general_from"], s["general_mm"]))
    for d in spec["datum"]:
        for pat in d["features"]:
            if not match(features, pat):
                problems.append("datum %s: no plan feature %s" % (d["name"], pat))
    for i, c in enumerate(spec["critical"], 1):
        got = []
        for pat in c["features"]:
            m = match(features, pat)
            if not m:
                problems.append("%s: no plan feature %s" % (c["name"], pat))
            got += [f for f in m if f not in got]
        for t in c["tol"]:
            if "from" in t:
                v = resolve(t["from"])
                big, small = max(t["plus"], t["minus"]), min(t["plus"], t["minus"])
                if abs(v - big) > 1e-9 or small not in (0, big):
                    problems.append("%s: %s is %s at %s, the drawing says +%s/-%s" % (
                        c["name"], t["on"], v, t["from"], t["plus"], t["minus"]))
            elif not t.get("source"):
                problems.append("%s: %s has no source" % (c["name"], t["on"]))
        rows.append(dict(c, tag=i, matched=got))
    return {"spec": spec, "rows": rows, "problems": problems, "features": features}


def markdown(r, heading, intro):
    s = r["spec"]["sheet"]
    out = ["# %s" % heading, "", intro, "",
           "- **Units and frame:** %s." % s["units"],
           "- **General tolerance:** %s (%s)." % (s["general"], s["general_source"]),
           "- **Material:** %s." % s["material"], ""]
    out += ["%d. %s" % (i, n) for i, n in enumerate(s["notes"], 1)]
    out += ["", "## Datums", "", "| Datum | Feature | Nominal |", "|---|---|---|"]
    for d in r["spec"]["datum"]:
        for pat in d["features"]:
            for f in match(r["features"], pat):
                out.append("| %s | %s (%s) | %s |" % (d["name"], d["what"], f["id"], nominal(f)))
    out += ["", "## Critical features", "",
            "| Tag | Feature | Controls | Tolerances | Sources | Note |", "|---|---|---|---|---|---|"]
    for c in r["rows"]:
        out.append("| %d | %s | %s | %s | %s | %s |" % (
            c["tag"], c["name"], c["what"], "; ".join(tol_text(t) for t in c["tol"]),
            "; ".join(t.get("from") or t["source"] for t in c["tol"]), c.get("note", "")))
    out += ["", "## Nominals from the plan", "", "| Tag | Plan feature | Nominal |", "|---|---|---|"]
    for c in r["rows"]:
        out += ["| %d | %s | %s |" % (c["tag"], f["id"], nominal(f)) for f in c["matched"]]
    out += ["", "**Drawing checks: %s.**" % ("pass" if not r["problems"] else "fail: " + "; ".join(r["problems"]))]
    return "\n".join(out) + "\n"


# ---- The sheet: A3 landscape, mm ----

W3, H3 = 420, 297
INK, FAINT, MARK = "#1a1a1a", "#9a9a9a", "#c4411d"


def _esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, t, size=2.5, anchor="start", weight="normal", fill=INK):
    return ('<text x="%s" y="%s" font-family="Helvetica, Arial, sans-serif" font-size="%s" text-anchor="%s" '
            'font-weight="%s" fill="%s">%s</text>' % (_f(x), _f(y), _f(size), anchor, weight, fill, _esc(t)))


def line(x1, y1, x2, y2, stroke=FAINT, width=0.15, dash="3 1 0.5 1"):
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    return '<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="%s"%s/>' % (
        _f(x1), _f(y1), _f(x2), _f(y2), stroke, _f(width), d)


def shape(f, tx, ty, s, stroke, width=0.25, dash=None):
    """A plan feature drawn in a view: tx, ty map (u, v) model coordinates to the sheet; s the scale."""
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    if f["kind"] == "cyl":
        return '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="%s"%s/>' % (
            _f(tx(f["at"][0])), _f(ty(f["at"][1])), _f(f["r"] * s), stroke, _f(width), d)
    rx = ""
    if f["kind"] == "rrect":                   # centred on the origin, corners rounded
        w, h = f["size"]
        b, rx = [-w / 2, -h / 2, w / 2, h / 2], ' rx="%s"' % _f(f["radius"] * s)
        d += ' stroke-dasharray="2 0.8"'
    else:
        b = f["box"]
    x0, x1 = sorted((tx(b[0]), tx(b[2])))
    y0, y1 = sorted((ty(b[1]), ty(b[3])))
    return '<rect x="%s" y="%s" width="%s" height="%s"%s fill="none" stroke="%s" stroke-width="%s"%s/>' % (
        _f(x0), _f(y0), _f(x1 - x0), _f(y1 - y0), rx, stroke, _f(width), d)


def wrap(t, n):
    """Lines of at most n characters, broken at spaces."""
    out, ln = [], ""
    for w in t.split():
        if ln and len(ln) + 1 + len(w) > n:
            out.append(ln)
            ln = w
        else:
            ln = (ln + " " + w).strip()
    return out + ([ln] if ln else [])


def tag(x, y, n):
    return ('<circle cx="%s" cy="%s" r="2.2" fill="white" stroke="%s" stroke-width="0.3"/>' % (_f(x), _f(y), MARK) +
            text(x, y + 0.9, str(n), 2.4, "middle", "bold", MARK))


def datum_box(x, y, name):
    return ('<rect x="%s" y="%s" width="5" height="4" fill="white" stroke="%s" stroke-width="0.3"/>' % (
        _f(x), _f(y), INK) + text(x + 2.5, y + 3.1, name, 2.8, "middle", "bold"))


def centre(f):
    if f["kind"] == "cyl":
        return f["at"]
    if f["kind"] == "rrect":                   # tagged on its right side, where it meets the wall
        return [f["size"][0] / 2, 0.0]
    b = f["box"]
    return [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]


def clear(x, y, a, placed, gap=6.0):
    """A tag's place near (x, y): on bearing a at 5.5 mm, else the next bearing round, then farther out, that keeps gap
    from every tag already placed (their circles are 2.2 in radius)."""
    for reach in (5.5, 7.5, 9.5, 11.5):
        for k in range(18):
            b = a + k * math.pi / 9
            px, py = x + reach * math.cos(b), y - reach * math.sin(b)
            if all(math.hypot(px - qx, py - qy) >= gap for qx, qy in placed):
                placed.append((px, py))
                return px, py
    placed.append((x + 5.5 * math.cos(a), y - 5.5 * math.sin(a)))
    return placed[-1]


def free(x, placed, gap=5.2):
    """The first x at or right of x that keeps gap from every tag already placed on the row."""
    while any(abs(x - q) < gap for q in placed):
        x += 0.5
    placed.append(x)
    return x


def project(f, axes):
    """The feature in a view's (u, v) coordinates: axes 'xy' (from the front), 'xz' (from -y), 'yz' (from +x), as a
    box feature; a cylinder seen from the side is its diameter by its height."""
    z = f.get("z") or [0.0, 0.0]
    if f["kind"] == "cyl":
        (x, y), r = f["at"], f["r"]
        b3 = [x - r, y - r, z[0], x + r, y + r, z[1]]
    elif f["kind"] == "rrect":
        w, h = f["size"]
        b3 = [-w / 2, -h / 2, z[0], w / 2, h / 2, z[1]]
    else:
        b = f["box"]
        b3 = [b[0], b[1], z[0], b[2], b[3], z[1]]
    i, j = {"xy": (0, 1), "xz": (0, 2), "yz": (1, 2)}[axes]
    if axes == "xy":
        return f
    return {"kind": "box", "box": [b3[i], b3[j], b3[i + 3], b3[j + 3]]}


def view(r, axes, ox, oy, s, window, title, context=(), tags=None, placed=None, datums=True):
    """A view of the part: window [u0, v0, u1, v1] in model mm at scale s, v up; context features drawn faint, then
    the critical rows' features (every row, or the tags given) with their tags; each datum's box at its mark for
    this view, else (plan views only) beside its first feature, when that lies in the window."""
    u0, v0, u1, v1 = window

    def tx(u):
        return ox + (u - u0) * s

    def ty(v):
        return oy + (v1 - v) * s

    out = [text(ox, oy - 4, title, 3.0, weight="bold")]
    def inside(g):                              # clipped to the window; None when it lies outside
        if g["kind"] == "cyl":
            (u, v), rr = g["at"], g["r"]
            return g if u0 - rr <= u <= u1 + rr and v0 - rr <= v <= v1 + rr else None
        if g["kind"] == "rrect":
            return g
        b = g["box"]
        c = [max(b[0], u0), max(b[1], v0), min(b[2], u1), min(b[3], v1)]
        return dict(g, box=c) if c[0] < c[2] and c[1] < c[3] else None

    for f in context:
        g = inside(project(f, axes))
        if g:
            out.append(shape(g, tx, ty, s, FAINT, 0.25))
    placed = [] if placed is None else placed
    for c in r["rows"]:
        if tags is not None and c["tag"] not in tags:
            continue
        fs = [g for g in (inside(project(f, axes)) for f in c["matched"]) if g]
        for g in fs:
            out.append(shape(g, tx, ty, s, INK, 0.3))
        if fs:
            u, v = c.get("tag_at", {}).get(axes) or centre(fs[0])   # a row may say where its tag goes, model mm
            x, y = clear(tx(u), ty(v), c["tag"] * 0.9, placed)
            out.append(tag(x, y, c["tag"]))
    if datums:
        for d in r["spec"]["datum"]:
            mark = d.get("mark", {}).get(axes)       # where the box goes in this view, model mm; else by the feature
            if mark == []:                            # an empty mark: not shown in this view
                continue
            if mark is None:
                if axes != "xy":                      # a side view shows only the datums marked for it
                    continue
                u, v = centre(project(match(r["features"], d["features"][0])[0], axes))
                if not (u0 <= u <= u1 and v0 <= v <= v1):
                    continue
                x, y = tx(u) + 5, ty(v) + 3.5
            else:
                if not (u0 - 3 <= mark[0] <= u1 + 3 and v0 - 3 <= mark[1] <= v1 + 3):
                    continue
                x, y = tx(mark[0]), ty(mark[1])
            out.append(datum_box(x, y, d["name"]))
    return out


def table(r, ox, oy, w):
    cols = [(0, "Tag"), (9, "Feature"), (52, "Controls"), (150, "Tolerance")]
    out = [text(ox, oy - 3, "Critical features (every other dimension: %s; the STEP governs)" %
                r["spec"]["sheet"]["general"], 3.0, weight="bold")]
    y = oy
    out.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="0.3"/>' % (
        _f(ox), _f(y), _f(ox + w), _f(y), INK))
    y += 3.2
    out += [text(ox + x, y, t, 2.3, weight="bold") for x, t in cols]
    for c in r["rows"]:
        y += 4.2
        out.append(text(ox + 1, y, str(c["tag"]), 2.3, weight="bold", fill=MARK))
        out.append(text(ox + 9, y, c["name"], 2.2))
        what = wrap(c["what"], 88)
        tol = wrap("; ".join(tol_text(t) for t in c["tol"]), 80)
        for i, ln in enumerate(what):
            out.append(text(ox + 52, y + i * 2.6, ln, 1.9))
        for i, ln in enumerate(tol):
            out.append(text(ox + 150, y + i * 2.6, ln, 1.9))
        y += 2.6 * (max(len(what), len(tol)) - 1)
    return out, y


def sheet(r, views, table_y, generated, x=170):
    """The A3 sheet: the frame, the part's views, the critical table at (x, table_y), the notes and the title block."""
    s = r["spec"]["sheet"]
    body = ['<rect x="5" y="5" width="410" height="287" fill="none" stroke="%s" stroke-width="0.5"/>' % INK]
    body += views
    tbl, y = table(r, x, table_y, 415 - x - 5)
    body += tbl
    y = max(y + 8, 232)
    for i, n in enumerate(s["notes"], 1):
        for k, ln in enumerate(wrap("%d. %s" % (i, n), 150)):
            body.append(text(x, y, ln if k == 0 else "   " + ln, 1.9))
            y += 3.2
    tb = 270
    body += ['<rect x="%s" y="%s" width="%s" height="22" fill="none" stroke="%s" stroke-width="0.4"/>' % (
                 x, tb, 415 - x, INK),
             text(x + 3, tb + 6, s["title"], 3.6, weight="bold"),
             text(x + 3, tb + 11, "Model: %s   Units: %s" % (s["step"], s["units"])[:150], 1.9),
             text(x + 3, tb + 15, "General: %s   Material: %s   Scale: %s" % (
                 s["general"], s["material"], s["scale"]), 1.9),
             text(x + 3, tb + 19, "%s Checks: %s." % (generated, "pass" if not r["problems"] else "FAIL"), 1.9)]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="%dmm" height="%dmm" viewBox="0 0 %d %d">\n'
            '<rect width="%d" height="%d" fill="white"/>\n%s\n</svg>\n' % (W3, H3, W3, H3, W3, H3, "\n".join(body)))


def write(tool, outputs, problems, check):
    """Write each (path, text), or with check compare them; 1 when one is stale or a check fails."""
    if problems:
        print("%s: %s" % (tool, "; ".join(problems)), file=sys.stderr)
    if check:
        stale = [p for p, new in outputs if not os.path.isfile(p) or open(p, encoding="utf-8").read() != new]
        for p in stale:
            print("%s: %s is not current: run python3 %s" % (tool, os.path.relpath(p, REPO), tool), file=sys.stderr)
        return 1 if stale or problems else 0
    for p, new in outputs:
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(new)
    return 1 if problems else 0
