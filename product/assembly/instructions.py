#!/usr/bin/env python3
"""The T1 prototype's assembly instructions: one A4 page per assembly step, and a cover, as SVG sheets.

Usage:
    python3 product/assembly/instructions.py [--check | --update]

--update regenerates the whole document in order: assembly.py (the BOM and sequence), figures.py (the scenes),
odw render update product (the figures' views), these pages, odw render update product again (the PDF).

Reads the sequence and the mechanical BOM (assembly.py: assembly.toml and the case's export) and instructions.toml
(what a page needs beyond them: the fixture). Each step's page lists the parts it adds with their BOM lines,
quantities, kinds and status; the tools, torques, forces and consumables; the fixture; the action; the check to pass
before the next step; why the step sits there; its source. Anything the data marks UNVERIFIED, or a part whose
status is UNVERIFIED or open, carries the UNVERIFIED mark on the page. Writes product/assembly/instructions/
page-NN.svg; odw render prints them as one PDF (product/outputs.toml). With --check it writes nothing and fails
when a page is not current, product/outputs.toml does not list exactly the pages, a step has no entry in
instructions.toml (or an entry names no step, or the entries are out of the steps' order), a figure's render is
missing, or a page's content overflows it. Each step with a figure in instructions.toml shows the iso view odw render
made of its scene (figures.py), embedded in the page.
"""

from __future__ import annotations

import base64
import os
import shutil
import subprocess
import sys
import tomllib
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import assembly  # noqa: E402

DATA = os.path.join(HERE, "instructions.toml")
OUT = os.path.join(HERE, "instructions")
SCHEMA = "opendap.t1-assembly-instructions/v1"
W, H, M = 210.0, 297.0, 15.0                   # A4 portrait, margin (mm)
INK, MUTED, RULE, MARK = "#1E2226", "#5C646C", "#B8BEC4", "#F3C66B"   # design-system greys; state.warning
BLUE, GREY = "#4786B4", "#9DA1A4"            # the legend: the tones the studio-lit render gives info blue and grey
FONT = "sans-serif"
OUTPUTS = os.path.join(assembly.REPO, "product", "outputs")
FIG_H, FIG_SIZE = 100.0, (1050, 900)          # the figure's frame height (mm); odw render's size for the scenes
KIND = {"fabricated": "made", "bought": "bought", "material": "consumable", "component": "assembly"}


class PageError(Exception):
    pass


def unverified(*texts):
    return any("UNVERIFIED" in str(t) for t in texts)


def wrap(s, width, size):
    """Lines of s within width mm at a font size (mm): about half the size per character, a sans-serif's average."""
    n = max(int(width / (0.5 * size)), 8)
    out, line = [], ""
    for w in str(s).split():
        if line and len(line) + 1 + len(w) > n:
            out.append(line)
            line = w
        else:
            line = (line + " " + w).strip()
    return out + ([line] if line else [])


class Page:
    def __init__(self):
        self.parts, self.y = [], M

    def text(self, x, y, s, size=3.4, fill=INK, weight="normal", anchor="start"):
        self.parts.append('<text x="%.2f" y="%.2f" font-family="%s" font-size="%.2f" font-weight="%s" fill="%s" '
                          'text-anchor="%s">%s</text>' % (x, y, FONT, size, weight, fill, anchor, escape(str(s))))

    def rule(self, y, x0=M, x1=W - M, colour=RULE, width=0.25):
        self.parts.append('<path d="M%.2f %.2f H%.2f" stroke="%s" stroke-width="%.2f"/>' % (x0, y, x1, colour, width))

    def box(self, x, y, w, h, stroke=RULE, fill="none", r=0.0, width=0.25):
        self.parts.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="%.2f" fill="%s" stroke="%s" '
                          'stroke-width="%.2f"/>' % (x, y, w, h, r, fill, stroke, width))

    def mark(self, x, y):
        """The UNVERIFIED mark, its baseline at y."""
        self.box(x, y - 2.6, 17.5, 3.4, stroke="none", fill=MARK, r=0.8)
        self.text(x + 8.75, y, "UNVERIFIED", size=2.2, weight="bold", anchor="middle")

    def para(self, x, s, width, size=3.4, fill=INK, lead=1.35, flag=False):
        """A wrapped paragraph from the current y; the mark after its last line when flag."""
        lines = wrap(s, width - (19 if flag else 0), size)
        for i, ln in enumerate(lines):
            self.y += size * lead
            self.text(x, self.y, ln, size=size, fill=fill)
        if flag:
            self.mark(x + min(len(lines[-1]) * 0.5 * size + 2, width - 17.5), self.y)
        return self

    def label(self, s):
        self.y += 6.0
        self.text(M, self.y, s.upper(), size=2.6, fill=MUTED, weight="bold")
        self.y += 0.6

    def svg(self):
        if self.y > H - M:
            raise PageError("content runs to y %.1f, past the page's %.1f" % (self.y, H - M))
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="%gmm" height="%gmm" viewBox="0 0 %g %g">\n'
                '<rect width="%g" height="%g" fill="#FFFFFF"/>\n%s\n</svg>\n' %
                (W, H, W, H, W, H, "\n".join(self.parts)))


def header(pg, doc, right):
    pg.text(M, M, doc["title"], size=2.8, fill=MUTED)
    pg.text(W - M, M, right, size=2.8, fill=MUTED, anchor="end")
    pg.rule(M + 2.5, colour=INK, width=0.35)
    pg.y = M + 2.5


def bom_lines(parts, steps):
    """Each part's line in the mechanical BOM (its table's order: by step, then id)."""
    at = {p: s["n"] for s in steps for p in s["parts"]}
    order = sorted(parts.values(), key=lambda p: (at[p["id"]], p["id"]))
    return {p["id"]: i for i, p in enumerate(order, 1)}


def parts_table(pg, rows):
    """rows: (BOM line, name, qty, kind, status); a row whose status is UNVERIFIED or open carries the mark."""
    cols = (M, M + 12, M + 122, M + 136, M + 158)
    pg.y += 4.2
    for x, h in zip(cols, ("BOM", "Part", "Qty", "Kind", "Status")):
        pg.text(x, pg.y, h, size=2.6, fill=MUTED)
    pg.y += 1.2
    pg.rule(pg.y)
    for line, name, qty, kind, status in rows:
        lines = wrap(name, 106, 3.2)
        pg.y += 4.2
        pg.text(cols[0], pg.y, "%d" % line if line else "—", size=3.2, fill=MUTED)
        pg.text(cols[2], pg.y, "× %d" % qty if qty else "", size=3.2)
        pg.text(cols[3], pg.y, KIND.get(kind, kind), size=3.2)
        if status in ("UNVERIFIED", "open"):
            pg.mark(cols[4], pg.y)
        else:
            pg.text(cols[4], pg.y, status, size=3.2, fill=MUTED)
        for i, ln in enumerate(lines):
            if i:
                pg.y += 4.0
            pg.text(cols[1], pg.y, ln, size=3.2)


def figure(pg, doc, page, step, parts):
    """The step's figure (odw render's iso view of figures.py's scene) in its frame, the legend, and the parts of the
    step no figure draws because they have no STEP export yet; without a figure, the frame names those parts."""
    top, h = pg.y + 4.0, FIG_H
    pg.box(M, top, W - 2 * M, h)
    models = doc.get("model", {})
    shown = page.get("figure", {}).get("added", [])
    missing = [parts[p]["name"] for p in step["parts"] if p not in models and p not in shown]
    missing += [models[p]["not_drawn"] for p in step["parts"] if p in shown and models[p].get("not_drawn")]
    if "figure" in page:
        png = os.path.join(OUTPUTS, "figure-step-%02d" % step["n"], "render", "iso.png")
        if not os.path.isfile(png):
            raise PageError("no %s: run python3 product/assembly/figures.py, then odw render update product" %
                            os.path.relpath(png, assembly.REPO))
        with open(png, "rb") as fh:
            data = base64.b64encode(fh.read()).decode("ascii")
        note = "Not drawn, no STEP export yet: " + "; ".join(missing)   # a model's not_drawn names what it leaves out
        below = (len(wrap(note, W - 2 * M - 6, 2.6)) * 2.6 * 1.35 + 3.0) if missing else 0.0
        ih = h - 2.0 - below                        # the caption below the image, never over it
        iw = ih * FIG_SIZE[0] / FIG_SIZE[1]
        pg.parts.append('<image x="%.2f" y="%.2f" width="%.2f" height="%.2f" href="data:image/png;base64,%s"/>' %
                        ((W - iw) / 2, top + 1.0, iw, ih, data))
        pg.box(M + 3, top + 3.2, 3.0, 3.0, stroke="none", fill=BLUE)
        pg.text(M + 7.5, top + 5.6, "added in this step", size=2.6, fill=MUTED)
        pg.box(M + 3, top + 7.7, 3.0, 3.0, stroke=RULE, fill=GREY)
        pg.text(M + 7.5, top + 10.1, "already in place", size=2.6, fill=MUTED)
        if missing:
            pg.y = top + h - below
            pg.para(M + 3, note, W - 2 * M - 6, size=2.6, fill=MUTED)
    else:
        pg.y = top + h / 2 - 4.0
        pg.para(M + 20, "No figure: no STEP export yet for " + "; ".join(missing or ["these parts"]),
                W - 2 * M - 40, size=3.0, fill=MUTED)
    pg.y = top + h


def step_page(doc, page, step, parts, lines, total):
    pg = Page()
    header(pg, doc, "Step %d of %d" % (step["n"], total))
    pg.y += 9.0
    pg.text(M, pg.y, "%d. %s" % (step["n"], step["title"]), size=6.0, weight="bold")
    figure(pg, doc, page, step, parts)
    pg.label("Parts this step adds")
    parts_table(pg, [(lines[p], parts[p]["name"], parts[p]["qty"], parts[p]["kind"], parts[p]["status"])
                     for p in step["parts"]] + [(0, w, 0, "brought in", "") for w in
                                                step.get("with", [])])
    pg.label("Tools and consumables")
    pg.para(M, "Tool: " + step["tool"], W - 2 * M, flag=unverified(step["tool"]))
    for k in ("torque", "force"):
        if k in step:
            pg.para(M, "%s: %s" % (k.capitalize(), step[k]), W - 2 * M, flag=unverified(step[k]))
    cons = [p for p in step["parts"] if parts[p]["kind"] == "material"]
    for p in cons:
        q = parts[p]
        pg.para(M, "Consumable: %s (BOM %d): %s" % (q["name"], lines[p], q["spec"]), W - 2 * M,
                flag=q["status"] in ("UNVERIFIED", "open") or unverified(q["spec"]))
    pg.label("Fixture")
    pg.para(M, page["fixture"], W - 2 * M, flag=unverified(page["fixture"]))
    pg.label("Do")
    pg.para(M, step["action"], W - 2 * M)
    pg.label("Check before the next step")
    pg.y += 1.0
    pg.box(M, pg.y + 0.9, 3.4, 3.4, stroke=INK, width=0.3)
    y0 = pg.y
    pg.para(M + 6, step["check"], W - 2 * M - 6, flag=unverified(step["check"]))
    pg.y = max(pg.y, y0 + 4.6)
    pg.label("Why here")
    pg.para(M, step["basis"], W - 2 * M, size=3.0, fill=MUTED)
    pg.label("Source")
    pg.para(M, step["source"], W - 2 * M, size=2.8, fill=MUTED)
    return pg.svg()


def cover(doc, parts, steps, lines):
    pg = Page()
    header(pg, doc, "%d steps" % len(steps))
    pg.y += 14.0
    pg.text(M, pg.y, "OpenDAP T1", size=9.0, weight="bold")
    pg.y += 9.0
    pg.text(M, pg.y, "Prototype assembly instructions", size=6.0)
    pg.y += 2.0
    pg.para(M, doc["scope"], W - 2 * M, size=3.2, fill=MUTED)
    pg.para(M, "Generated from the assembly sequence and the mechanical BOM (product/assembly), which read the "
               "components' exports; every page names its source. Do the steps in order: each ends with a check to "
               "pass before the next.", W - 2 * M, size=3.2, fill=MUTED)
    pg.label("How to read a page")
    pg.para(M, "Kinds, as the BOM gives them: made (fabricated to its drawing and STEP), bought, consumable "
               "(material), assembly (another component, assembled); brought in (a sub-assembly from an earlier step "
               "or another component).", W - 2 * M, size=3.2)
    pg.y += 4.2
    pg.mark(M, pg.y)
    pg.text(M + 20, pg.y, "a value or part not yet verified (typical values, or not chosen): confirm it before use.",
            size=3.2)
    pg.label("Steps")
    for s in steps:
        pg.y += 4.4
        pg.text(M, pg.y, "%d" % s["n"], size=3.2, fill=MUTED)
        pg.text(M + 8, pg.y, s["title"], size=3.2)
        pg.text(W - M, pg.y, "page %d" % (s["n"] + 1), size=3.0, fill=MUTED, anchor="end")
    pg.label("Tools for the whole build, by step")
    for s in steps:
        if s["tool"] in assembly.NO_TOOL and "torque" not in s:
            continue
        t = s["tool"] + ("; torque " + s["torque"] if "torque" in s else "")
        pg.para(M, "%d. %s" % (s["n"], t), W - 2 * M, size=3.0, lead=1.3, flag=unverified(t))
    made = sum(1 for p in parts.values() if p["kind"] == "fabricated")
    pg.label("Parts")
    pg.para(M, "%d lines in the mechanical BOM: %d made, %d bought, %d consumables, %d assemblies from other "
               "components; %d lines not yet verified." % (
                   len(parts), made, sum(p["kind"] == "bought" for p in parts.values()),
                   sum(p["kind"] == "material" for p in parts.values()),
                   sum(p["kind"] == "component" for p in parts.values()),
                   sum(p["status"] in ("UNVERIFIED", "open") for p in parts.values())), W - 2 * M, size=3.2)
    return pg.svg()


def build(repo=assembly.REPO):
    """{page file name: SVG text}; raises PageError or assembly.RefError."""
    data, case = assembly.load(assembly.DATA, assembly.SCHEMA), assembly.load(assembly.CASE, assembly.CASE_SCHEMA)
    parts, steps = assembly.device(data, case)
    with open(DATA, "rb") as fh:
        doc = tomllib.load(fh)
    if doc.get("schema") != SCHEMA:
        raise PageError("%s: schema %r, expected %s" % (DATA, doc.get("schema"), SCHEMA))
    src = {s["n"]: (data["step"][s["n"] - 1].get("case") or s["title"]) for s in steps}
    pages = {p["step"]: p for p in doc["page"]}
    missing = [k for k in src.values() if k not in pages]
    extra = [k for k in pages if k not in src.values()]
    if missing or extra:
        raise PageError("instructions.toml: no page for %s; no step for %s" % (missing or "-", extra or "-"))
    if [p["step"] for p in doc["page"]] != [src[s["n"]] for s in steps]:
        raise PageError("instructions.toml: the pages are not in the steps' order (figures.py numbers them by it)")
    lines = bom_lines(parts, steps)
    out = {"page-00.svg": cover(doc, parts, steps, lines)}
    for s in steps:
        try:
            out["page-%02d.svg" % s["n"]] = step_page(doc, pages[src[s["n"]]], s, parts, lines, len(steps))
        except PageError as e:
            raise PageError("step %d: %s" % (s["n"], e)) from None
    return out


def outputs_pages():
    """The sheets product/outputs.toml prints as the instructions' PDF, path then pages."""
    path = os.path.join(assembly.REPO, "product", "outputs.toml")
    if not os.path.isfile(path):
        return []
    with open(path, "rb") as fh:
        src = [s for s in tomllib.load(fh).get("source", []) if s.get("name") == "t1-assembly-instructions"]
    return [src[0]["path"]] + list(src[0].get("pages", [])) if src else []


def update():
    """The whole chain, in order; the first step that fails stops it."""
    odw = shutil.which("odw")
    if not odw:
        print("instructions.py: odw not found (the Developer Toolkit, public/tools)", file=sys.stderr)
        return 1
    py = sys.executable
    chain = [[py, os.path.join(HERE, "assembly.py")], [py, os.path.join(HERE, "figures.py")],
             [odw, "render", "update", os.path.join(assembly.REPO, "product")], [py, os.path.abspath(__file__)],
             [odw, "render", "update", os.path.join(assembly.REPO, "product")]]
    for cmd in chain:
        r = subprocess.run(cmd)
        if r.returncode:
            print("instructions.py: %s failed (%d)" % (" ".join(os.path.basename(c) for c in cmd[:3]), r.returncode),
                  file=sys.stderr)
            return r.returncode
    return 0


def main(argv):
    if "--update" in argv:
        return update()
    check = "--check" in argv
    try:
        pages = build()
    except (PageError, assembly.RefError) as e:
        print("instructions.py: %s" % e, file=sys.stderr)
        return 2
    have = sorted(f for f in os.listdir(OUT) if f.endswith(".svg")) if os.path.isdir(OUT) else []
    stale = [n for n, t in pages.items() if not (os.path.isfile(os.path.join(OUT, n)) and
                                                 open(os.path.join(OUT, n), encoding="utf-8").read() == t)]
    stale += [n for n in have if n not in pages]
    listed = outputs_pages()
    want = ["assembly/instructions/" + n for n in sorted(pages)]
    if listed != want:
        print("instructions.py: product/outputs.toml lists %s; the pages are %s" % (listed, want), file=sys.stderr)
        return 1
    if check:
        for n in stale:
            print("instructions.py: instructions/%s is not current: run python3 product/assembly/instructions.py" % n,
                  file=sys.stderr)
        return 1 if stale else 0
    os.makedirs(OUT, exist_ok=True)
    for n in have:
        if n not in pages:
            os.remove(os.path.join(OUT, n))
    for n, t in pages.items():
        with open(os.path.join(OUT, n), "w", encoding="utf-8") as fh:
            fh.write(t)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
