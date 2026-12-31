#!/usr/bin/env python3
"""bom: BOM v1 §2 and §Datasheets from hardware/bom/lines.toml, and one BOM per variant generated from the schematic.

Run from the board folder (or anywhere) with Python 3.11 or later; libs and tools come from the checkouts at the tags
board/component.toml pins (hardware/consumes.py: ODAP_LIBS_DIR and ODAP_TOOLS_DIR, or the workspace's), so no `odw`
on the PATH is needed:

    python3 hardware/bom/bom.py render     # rewrite BOM v1 §2 and docs/reference/bom-<variant>.md
    python3 hardware/bom/bom.py check      # exit 1 when a page is stale or the lines and the schematic disagree

- BOM v1 §2: one table per section, between <!-- generated:bom-<section>:start --> and :end --> markers.
- BOM v1 §Datasheets: one row per [[datasheet]] (datasheets.py), the files' URL, revision, date and sha256 read
  from the libs part record (parts/manifest.toml, opendap.part/v1) by id.
- docs/reference/bom-<variant>.md: the pinned tools' `odw variant bom <variant> --json` (electronics/bin/odw-variant)
  for every variant in hardware/variants/
  (the schematic's parts with the variant's DNP and alternates applied), each row with the BOM line its part
  belongs to.
- The check: every part the schematic places, other than a generic capacitor or resistor (footprint C_* or R_*,
  BOM v1 §5), is in the `mpns` of a line or in [[unlisted]] with a reason; no line and [[unlisted]] claim one part
  twice; an `mpns` entry of a removed line is an error; every [[datasheet]] id is in the libs part record.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tomllib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # hardware/: consumes.py
import consumes  # noqa: E402  the pinned libs and tools (D-LIBS-PIN)
import datasheets  # noqa: E402

BOARD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LINES = os.path.join(BOARD, "hardware", "bom", "lines.toml")
SPEC = os.path.join(BOARD, "docs", "specs", "bom.md")
REF = os.path.join(BOARD, "docs", "reference")
VARIANTS = os.path.join(BOARD, "hardware", "variants")
HEAD = ("#", "Subsystem", "Function", "Part (MPN)", "Qty", "Status", "Driver path", "Second source", "Notes")
KEYS = ("line", "subsystem", "function", "part", "qty", "status", "driver", "second_source", "notes")
FIX = "python3 hardware/bom/bom.py render"


def load(path=LINES):
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def section_table(doc, section):
    rows = [ln for ln in doc["line"] if ln["section"] == section]
    out = ["| " + " | ".join(HEAD) + " |", "|" + "---|" * len(HEAD)]
    out += ["| " + " | ".join(str(r[k]) for k in KEYS) + " |" for r in rows]
    return "\n".join(out)


def replace_block(text, name, body):
    start, end = f"<!-- generated:{name}:start -->", f"<!-- generated:{name}:end -->"
    m = re.search(re.escape(start) + r"\n.*?" + re.escape(end), text, re.S)
    if not m:
        raise SystemExit(f"bom: no generated:{name} markers in {os.path.relpath(SPEC, BOARD)}")
    return text[:m.start()] + f"{start}\n\n{body}\n\n{end}" + text[m.end():]


def render_spec(doc, text, files=None):
    """§2 from the lines; with the libs part record's files (datasheets.manifest), §Datasheets too."""
    for section in doc["sections"]:
        text = replace_block(text, f"bom-{section}", section_table(doc, section))
    if files is not None:
        text = replace_block(text, "bom-datasheets", datasheets.table(doc.get("datasheet", []), files))
    return text


# ---- per variant ------------------------------------------------------------------------------------------------


def variants():
    out = []
    for f in sorted(os.listdir(VARIANTS)):
        if f.endswith(".toml"):
            with open(os.path.join(VARIANTS, f), "rb") as fh:
                out.append(tomllib.load(fh)["name"])
    return out


def schematic_bom(variant, tools):
    """The pinned tools' `odw variant bom <variant> --json`: the schematic's parts with the variant applied."""
    exe = os.path.join(tools, "electronics", "bin", "odw-variant")
    if not os.access(exe, os.X_OK):
        raise SystemExit(f"bom: no odw-variant in the pinned tools checkout {tools}")
    p = subprocess.run([exe, "bom", variant, "--json"], cwd=BOARD, capture_output=True, text=True, check=False,
                       stdin=subprocess.DEVNULL)
    if p.returncode not in (0, 1):
        raise SystemExit(f"bom: odw variant bom {variant} failed: {p.stderr.strip() or p.stdout.strip()}")
    return json.loads(p.stdout)


def passive(row):
    return row["footprint"].split(":")[-1].startswith(("C_", "R_"))


def line_of(doc):
    out = {}
    for ln in doc["line"]:
        for m in ln.get("mpns", []):
            out.setdefault(m, []).append(ln["line"])
    return out


def variant_page(doc, variant, bom):
    lines = line_of(doc)
    rows = bom["lines"]
    fitted = sum(r["quantity"] for r in rows if not r["dnp"])
    dnp = sum(r["quantity"] for r in rows if r["dnp"])
    out = [f"<!-- @generated by board/hardware/bom/bom.py from the schematic (odw variant bom {variant}) and "
           "board/hardware/bom/lines.toml; do not edit -->", "",
           f"# Main board BOM, variant `{variant}`", "",
           f"The parts the schematic places, with the variant file `hardware/variants/{variant}.toml` applied "
           "(DNP and alternates), grouped by value, footprint and part. **BOM line** is the line of "
           "[BOM v1](../specs/bom.md) §2 whose `mpns` name the part; a generic capacitor or resistor has none "
           f"(BOM v1 §5). {len(rows)} rows, {fitted} parts fitted, {dnp} not fitted.", "",
           "| Qty | Value | Part (MPN) | Manufacturer | Footprint | BOM line | Blocks | Fitted | References |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        ln = ", ".join(str(x) for x in lines.get(r["mpn"], [])) or "—"
        out.append("| %d | %s | %s | %s | `%s` | %s | %s | %s | %s |" % (
            r["quantity"], r["value"] or "—", r["mpn"] or "—", r["manufacturer"] or "—", r["footprint"], ln,
            ", ".join(f"`{b}`" for b in r["blocks"]) or "—", "no (DNP)" if r["dnp"] else "yes", " ".join(r["refs"])))
    return "\n".join(out) + "\n"


def coverage_errors(doc, boms):
    out = []
    claimed = line_of(doc)
    unlisted = {u["mpn"]: u.get("reason", "") for u in doc.get("unlisted", [])}
    for m in sorted(set(claimed) & set(unlisted)):
        out.append(f"lines.toml: {m} is in a line's mpns and in [[unlisted]]")
    for m, reason in unlisted.items():
        if not reason:
            out.append(f"lines.toml: [[unlisted]] {m} gives no reason")
    for ln in doc["line"]:
        if ln.get("mpns") and ln["status"].startswith("Removed"):
            out.append(f"lines.toml: line {ln['line']} is removed and still names parts")
        if ln["section"] not in doc["sections"]:
            out.append(f"lines.toml: line {ln['line']} is in unknown section {ln['section']}")
    numbers = [ln["line"] for ln in doc["line"]]
    if len(set(numbers)) != len(numbers):
        out.append("lines.toml: two entries share a line number")
    placed = {}
    for variant, bom in boms.items():
        for r in bom["lines"]:
            if r["mpn"] and not passive(r):
                placed.setdefault(r["mpn"], set()).add(variant)
    for m in sorted(set(placed) - set(claimed) - set(unlisted)):
        out.append(f"{m} (placed in {', '.join(sorted(placed[m]))}) is in no BOM line's mpns and not [[unlisted]]")
    for m in sorted(set(unlisted) - set(placed)):
        out.append(f"lines.toml: [[unlisted]] {m} is not placed in any variant")
    return out


def run(mode):
    doc = load()
    errors = []
    with open(SPEC, encoding="utf-8") as fh:
        text = fh.read()
    files = datasheets.manifest(consumes.dir("libs"))
    errors += datasheets.errors(doc.get("datasheet", []), files)
    if errors:  # a row the part record cannot render: report it, render nothing
        for e in errors:
            print(f"bom: {e}", file=sys.stderr)
        return 1
    pages = {SPEC: render_spec(doc, text, files)}
    tools = consumes.dir("tools")
    boms = {v: schematic_bom(v, tools) for v in variants()}
    for v, bom in boms.items():
        pages[os.path.join(REF, f"bom-{v}.md")] = variant_page(doc, v, bom)
    for path, new in pages.items():
        old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
        if old != new:
            if mode == "render":
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(new)
                print(f"rendered {os.path.relpath(path, BOARD)}")
            else:
                errors.append(f"{os.path.relpath(path, BOARD)} is stale (fix: {FIX})")
    errors += coverage_errors(doc, boms)
    for e in errors:
        print(f"bom: {e}", file=sys.stderr)
    return 1 if errors else 0


def main(argv):
    if len(argv) != 1 or argv[0] not in ("render", "check"):
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    return run(argv[0])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
