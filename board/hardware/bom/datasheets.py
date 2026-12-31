"""BOM v1 §Datasheets: one row per document the BOM cites, from hardware/bom/lines.toml [[datasheet]] and the libs
part record (parts/manifest.toml, opendap.part/v1) at the tag board/component.toml pins.

A row names a file of the part record by its `id`: the URL, revision, date and sha256 come from libs, so the board
never restates them. A document the part record does not hold (no public file, only a site or search page, not
downloaded) keeps its own `manufacturer`, `url`, `revision`, `date` and `file` cells instead. `part` is the MPN cell
as the BOM writes it, with its context (alternate, rejected, line numbers); `note` is what the row adds.
"""

from __future__ import annotations

import os
import tomllib

HEAD = ("MPN", "Manufacturer", "Datasheet URL", "Revision", "Date", 'sha256 or "not downloaded"', "Manifest id",
        "Notes")
OWN = ("manufacturer", "url", "revision", "date", "file")


def manifest(libs):
    """The part record's files by id, from the libs checkout at `libs`."""
    with open(os.path.join(libs, "parts", "manifest.toml"), "rb") as fh:
        doc = tomllib.load(fh)
    if doc.get("schema") != "opendap.part/v1":
        raise SystemExit(f"bom: {libs}/parts/manifest.toml is not opendap.part/v1 (libs older than v0.3.17)")
    return {f["id"]: f for f in doc["file"]}


def cells(row, files):
    if "id" in row:
        f = files[row["id"]]
        url = f"<{f['url']}>" if f["url"] else "no public file"
        return (row["part"], f["manufacturer"], url, f.get("revision", "UNVERIFIED"), f.get("date", "UNVERIFIED"),
                f.get("sha256", "not downloaded"), f"`{row['id']}`", row.get("note", "—"))
    return (row["part"], *(row[k] for k in OWN), "—", row.get("note", "—"))


def table(rows, files):
    out = ["| " + " | ".join(HEAD) + " |", "|" + "---|" * len(HEAD)]
    out += ["| " + " | ".join(cells(r, files)) + " |" for r in rows]
    return "\n".join(out)


def errors(rows, files):
    out = []
    for n, row in enumerate(rows, 1):
        where = f"lines.toml: [[datasheet]] {n} ({row.get('part', '?')})"
        if not row.get("part"):
            out.append(f"{where}: no part")
        own = [k for k in OWN if k in row]
        if "id" in row:
            if row["id"] not in files:
                out.append(f"{where}: {row['id']} is not in the libs part record at the pinned tag")
            if own:
                out.append(f"{where}: an id row restates {', '.join(own)} (libs holds them)")
        elif len(own) != len(OWN):
            out.append(f"{where}: a row without an id gives {', '.join(OWN)}")
        unknown = set(row) - {"part", "id", "note", *OWN}
        if unknown:
            out.append(f"{where}: unknown keys {', '.join(sorted(unknown))}")
        if any("|" in str(v) for v in row.values()):
            out.append(f"{where}: a '|' would break the table")
    return out
