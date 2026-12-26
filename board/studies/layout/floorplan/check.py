#!/usr/bin/env python3
"""Check a floorplan study run against floorplan v1 (docs/specs/floorplan.md).

Run with any Python 3.11 or later, after `odw pcb floorplan floorplan.toml`:

    python3 studies/layout/floorplan/check.py [floorplan-v1.result.json] [--no-drc] [--table]

The result defaults to the one odw pcb floorplan writes beside this file (FLOORPLAN_OUT names its --out). It exits 1,
with one line per failure, unless:
- every row of §2.1's area budget table is the result's, rounded as the table shows it (need, back, band
  and front areas in mm², band, back and front use in %), and its board row the total need, the board's
  both sides and the use;
- KiCad's DRC with the composed rules reports 0 errors on the study board beside the result (§ header,
  "DRC with the composed T1 rules: 0 errors"); --no-drc skips it.
--table prints §2.1's table rows from the result, for the spec after a change of inputs.
"""

import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "hardware"))
SPEC = os.path.normpath(os.path.join(HERE, "..", "..", "..", "docs", "specs", "floorplan.md"))
RESULT = os.path.join(os.environ.get("FLOORPLAN_OUT", HERE), "floorplan-v1.result.json")
ZONES = ("CORE", "AUDIO", "POWER", "IO", "RADIO", "FACEPLATE")


def _n(v):
    return "{:,.0f}".format(v)


def _pct(v, over=100.0):
    s = "%.0f %%" % v
    return "**%s**" % s if v > over else s


def rows(res):
    """§2.1's table rows from a result: {zone: [need, back, band, band use, back use, front, front use]},
    and the board row's need, both sides and use."""
    out = {}
    for z in ZONES:
        r = res["zones"][z]
        if not r["back_area_mm2"]:
            back = ["—"] * 4
        else:
            back = [_n(r["back_area_mm2"]), _n(r["back_band_mm2"]), _pct(r["band_use_pct"] or 0),
                    _pct(r["back_use_pct"] or 0)]
        out[z] = [_n(r["board_need_mm2"])] + back + [_n(r["front_area_mm2"]), _pct(r["front_use_pct"] or 0)]
    board = (_n(res["total_need_mm2"]), _n(res["board_both_sides_mm2"]), "%.0f %%" % res["total_use_pct"])
    return out, board


def table(text):
    """§2.1's table as written: ({zone: cells}, (need, both sides, use))."""
    sec = re.search(r"### 2\.1 .*?\n(.*?)\n## ", text, re.S)
    if not sec:
        raise ValueError("floorplan v1: no §2.1")
    zones, board = {}, None
    for line in sec.group(1).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] in ZONES:
            zones[cells[0]] = cells[1:]
        elif cells and cells[0] == "**Board**":
            m = re.fullmatch(r"\*\*([\d,]+)\*\*", cells[1])
            u = re.fullmatch(r"\*\*(\d+ %) of ([\d,]+) mm² \(both sides\)\*\*", cells[-1])
            if not (m and u):
                raise ValueError("floorplan v1 §2.1: board row not '**<need>** … **<use> % of <area> mm² (both sides)**'")
            board = (m.group(1), u.group(2), u.group(1))
    if set(zones) != set(ZONES) or board is None:
        raise ValueError("floorplan v1 §2.1: zone rows %s, board row %s" % (sorted(zones), board is not None))
    return zones, board


def compare(res, text):
    want, wboard = table(text)
    have, hboard = rows(res)
    bad = []
    heads = ("need", "back area", "band area", "band use", "back use", "front area", "front use")
    for z in ZONES:
        for h, w, g in zip(heads, want[z], have[z]):
            if w != g:
                bad.append("§2.1 %s %s: %s in the spec, %s in the result" % (z, h, w, g))
    for h, w, g in zip(("need", "both sides", "use"), wboard, hboard):
        if w != g:
            bad.append("§2.1 board %s: %s in the spec, %s in the result" % (h, w, g))
    return bad


def drc_errors(board):
    """KiCad's DRC error count on the study board (its own rules copy beside it)."""
    import kicadcli
    out = board[:-len(".kicad_pcb")] + ".drc.json"
    subprocess.run([kicadcli.cli() or "kicad-cli", "pcb", "drc", "--format", "json", "--severity-all",
                    "-o", out, board], check=True, capture_output=True, env=kicadcli.env())
    with open(out, encoding="utf-8") as fh:
        rep = json.load(fh)
    os.remove(out)
    return sum(1 for v in rep["violations"] if v["severity"] == "error")


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    path = args[0] if args else RESULT
    if not os.path.exists(path):
        print("check: no result at %s; run odw pcb floorplan first (README.md, Run)" % path)
        return 2
    with open(path, encoding="utf-8") as fh:
        res = json.load(fh)
    if "--table" in argv:
        zones, board = rows(res)
        for z in ZONES:
            print("| %s | %s |" % (z, " | ".join(zones[z])))
        print("| **Board** | **%s** | | | | | | **%s of %s mm² (both sides)** |" % (board[0], board[2], board[1]))
        return 0
    with open(SPEC, encoding="utf-8") as fh:
        bad = compare(res, fh.read())
    if "--no-drc" not in argv:
        n = drc_errors(path.replace(".result.json", ".kicad_pcb"))
        if n:
            bad.append("DRC: %d errors (0 expected)" % n)
    for b in bad:
        print("check: " + b)
    print("check: %s: %d failures" % (os.path.basename(path), len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
