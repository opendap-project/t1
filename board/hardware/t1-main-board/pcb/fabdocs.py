"""The fab package's documents: the stack-up drawing and the fab notes (pure Python 3.11).

Board-independent: the inputs are a stack-up file in the tools `odapkit stackup` format, a notes
file (`version`, `title`, `[[note]]`, `[[question]]`) and the facts of fabboard.py; nothing here
names a board, so the module can move into tools with fab-package.sh.

`stackup_svg` draws the stack-up: each layer with its thickness, material and Dk, the via
structure (read from the stack-up's `build` text: laser chains, stacked or not, and through vias) and the impedance table (class, layer, reference,
target, width and gap). `notes_md` writes the fab notes from the notes file, the board facts
of fabboard.py and the stack-up: every note with its requirement, "to confirm with the fab (Qn)"
where the fab has not confirmed it, the drill pairs, the parts not fitted and the questions.
"""

from __future__ import annotations

import html
import re

COLOURS = {"copper": "#b87333", "dielectric": "#e9e4d4", "mask": "#3d6b5a", "ink": "#1b1d1f",
           "rule": "#9aa0a6", "via": "#7a4a1f", "paper": "#ffffff"}
FONT = "font-family='Inter, Helvetica, Arial, sans-serif'"


def _t(x, y, s, size=11, anchor="start", weight="normal", fill=None):
    return ("<text x='%.1f' y='%.1f' %s font-size='%d' text-anchor='%s' font-weight='%s' fill='%s'>%s</text>"
            % (x, y, FONT, size, anchor, weight, fill or COLOURS["ink"], html.escape(str(s))))


def _heights(layers):
    """Drawn height of each layer (px): proportional, with a floor so thin layers stay legible."""
    return [max(16.0, lay["thickness_um"] * 0.11) for lay in layers]


def _via_columns(stack):
    """[(label, [(first, last), ...])] via columns from the stack-up's `build` text, any build: each
    layer chain `La-Lb[-Lc...]` in a clause naming "through" is a through via, any other chain is a
    laser chain, stacked when it spans more than one layer pair (one segment per pair)."""
    cols = []
    for clause in re.split(r"[,;]", stack.get("build", "")):
        for chain in re.findall(r"L\d+(?:-L\d+)+", clause):
            layers = chain.split("-")
            if "through" in clause:
                cols.append(("through " + chain, [(layers[0], layers[-1])]))
            else:
                kind = "stacked laser " if len(layers) > 2 else "laser "
                cols.append((kind + chain, list(zip(layers, layers[1:]))))
    return cols


def drill_pairs(stack):
    """The build's drill pairs, one drill file each: ["L1-L2 laser", ..., "L1-L6 through"]."""
    return ["%s-%s %s" % (a, b, "through" if label.startswith("through") else "laser")
            for label, segs in _via_columns(stack) for a, b in segs]


def stackup_svg(stack, board=""):
    layers = stack["layer"]
    hs = _heights(layers)
    x0, y0, bar = 40.0, 84.0, 330.0
    total = sum(lay["thickness_um"] for lay in layers)
    out, ys = [], {}
    y = y0
    for lay, h in zip(layers, hs):
        fill = COLOURS[lay["type"]] if lay["type"] in COLOURS else COLOURS["dielectric"]
        out.append("<rect x='%.1f' y='%.1f' width='%.1f' height='%.1f' fill='%s' stroke='%s' stroke-width='0.5'/>"
                   % (x0, y, bar, h, fill, COLOURS["rule"]))
        ys[lay["name"]] = (y, y + h)
        label = "%s  %d um" % (lay["name"], lay["thickness_um"])
        out.append(_t(x0 + bar + 14, y + h / 2 + 4, label, 11, weight="bold" if lay["type"] == "copper" else "normal"))
        er = "  Dk %.2f" % lay["er"] if "er" in lay else ""
        out.append(_t(x0 + bar + 130, y + h / 2 + 4, (lay.get("material", "") + er)[:140], 9))
        y += h
    out.append(_t(x0, y + 22, "Total %d um (%.3f mm) as pressed and finished; drawn not to scale (thin layers widened)."
                  % (total, total / 1000.0), 10))
    # vias, left to right inside the bar: a stacked chain is one column of laser segments
    cols = _via_columns(stack)
    step = bar / (len(cols) + 1)
    for i, (label, segs) in enumerate(cols):
        cx = x0 + step * (i + 1)
        for a, b in segs:
            top = min(ys[a][0], ys[b][0])
            bot = max(ys[a][1], ys[b][1])
            w = 12 if label.startswith("stacked") else 8
            out.append("<rect x='%.1f' y='%.1f' width='%d' height='%.1f' fill='%s' stroke='%s' stroke-width='1'/>"
                       % (cx - w / 2, top, w, bot - top, COLOURS["via"], COLOURS["paper"]))
        out.append(_t(cx, y0 - 8 - 13 * (i % 2), label, 9, anchor="middle"))
    head = _t(x0, 28, "%s: stack-up, vias and impedance" % (board or stack.get("name", "")), 16, weight="bold")
    sub = _t(x0, 46, stack.get("build", ""), 10)
    # impedance table
    ty = y + 56
    out.append(_t(x0, ty, "Impedance classes (target +/-tolerance; width and gap as designed, before the fab's adjustment)", 12,
                  weight="bold"))
    cols_x = [x0, x0 + 90, x0 + 360, x0 + 420, x0 + 500, x0 + 590, x0 + 670, x0 + 750]
    hdr = ["Class", "Net classes", "Layer", "Ref.", "Target", "Width um", "Gap um", "Calc."]
    ty += 20
    for cx, hd in zip(cols_x, hdr):
        out.append(_t(cx, ty, hd, 10, weight="bold"))
    for c in stack.get("class", []):
        ty += 16
        gap = c.get("gap_um", "%s coplanar" % c["coplanar_gap_um"] if "coplanar_gap_um" in c else "")
        row = [c["name"], ", ".join(c.get("netclasses", []))[:44], c["layer"], "/".join(c.get("reference", [])),
               "%g ohm %s +/-%g %%" % (c["target_ohm"], "diff" if c["type"] == "diff" else "SE", c["tolerance_pct"]),
               "%g" % c["width_um"], "%s" % gap, "%g" % c.get("z_ohm", 0)]
        for cx, v in zip(cols_x, row):
            out.append(_t(cx, ty, v, 9))
    height = ty + 30
    return ("<svg xmlns='http://www.w3.org/2000/svg' width='1100' height='%d' viewBox='0 0 1100 %d'>"
            "<rect width='100%%' height='100%%' fill='%s'/>%s%s%s</svg>\n"
            % (height, height, COLOURS["paper"], head, sub, "".join(out)))


def _confirm(item, qids):
    q = item.get("confirm", "")
    if not q:
        return ""
    if q not in qids:
        raise ValueError("note confirms %s, which is not a question" % q)
    return " **To confirm with the fab (%s).**" % q


def notes_md(notes, stack, facts, rev, stackup_file):
    qids = {q["id"] for q in notes.get("question", [])}
    fmt = {"thickness_mm": "%.3f" % facts["thickness_mm"]}
    lines = ["# %s: fabrication and assembly notes" % notes["title"], "",
             "- Source revision: %s; variant: %s." % (rev, facts["variant"]),
             "- %d copper layers; %s." % (facts["copper_layers"], stack.get("build", "")),
             "- Material: %s." % stack.get("material", ""),
             "- Stack-up, vias and impedance: `%s`." % stackup_file,
             "- Finish recorded on the board: %s." % (facts["finish"] or "none"), ""]
    sections = []
    for n in notes["note"]:
        if n["section"] not in sections:
            sections.append(n["section"])
    for sec in sections:
        lines += ["## %s" % sec, ""]
        for n in notes["note"]:
            if n["section"] == sec:
                lines.append("- %s (%s)%s" % (n["text"].format(**fmt), n["sources"], _confirm(n, qids)))
        if sec == "Vias":
            lines += _drills(facts, stack)
        lines.append("")
    lines += ["## Parts not fitted", "",
              "Left off the pick-and-place and the BOM; no paste aperture on either paste layer.", "",
              "| Reference | Value | Side | Footprint |", "|---|---|---|---|"]
    lines += ["| %s | %s | %s | %s |" % (d["ref"], d["value"], d["side"], d["fpid"]) for d in facts["dnp"]]
    lines += ["", "## Questions for the fab", ""]
    lines += ["- **%s.** %s (%s)" % (q["id"], q["text"], q["sources"]) for q in notes.get("question", [])]
    return "\n".join(lines) + "\n"


def _drills(facts, stack):
    out = ["", "Drill files, one per layer pair:", ""]
    if facts["vias"]:
        out += ["- %s to %s, %.3f mm (%s): %d vias" % (v["from"], v["to"], v["drill_mm"], v["type"], v["count"])
                for v in facts["vias"]]
    else:
        out.append("- The board is not routed yet (%d tracks): no vias. The build's pairs: %s." % (
            facts["tracks"], ", ".join(drill_pairs(stack))))
    out.append("- Vias in SMD pads on the board: %d." % facts["vias_in_pads"])
    return out
