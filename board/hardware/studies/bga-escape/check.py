#!/usr/bin/env python3
"""Check a BGA escape result against what README.md establishes.

Run with any Python 3.11 or later, after escape.py (stack v3):

    python3 hardware/studies/bga-escape/check.py [bga-escape-v3.result.json]

The result defaults to the one escape.py writes beside this file (ESCAPE_OUT moves it). It exits 1, with
one line per failure, unless:
- the study closes: DRC 0 errors and 0 unconnected items, no failed or unrouted ball, no via in a land, no
  ground island, every rail one piece and none split by a decoupling relocation (README items 2 to 4);
- README item 1's counts are the result's (used signal balls, balls escaped on L6 and on L4);
- every rail row of README's feed table is the result's (plane, design current, balls, through vias and
  PCB-P-09's need, feed at the package edge, IPC-2221 width).
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
README = os.path.join(HERE, "README.md")
RESULT = os.path.join(os.environ.get("ESCAPE_OUT", HERE), "bga-escape-v3.result.json")


def closure(res):
    """Failures of the study's invariants."""
    bad = []
    drc = res["drc"]
    if drc["errors"] or drc["unconnected"]:
        bad.append("DRC: %d errors, %d unconnected (0 and 0 expected)" % (drc["errors"], drc["unconnected"]))
    for key in ("failed", "unrouted", "via_in_pad"):
        if res[key]:
            bad.append("%s: %s (none expected)" % (key, res[key]))
    if res["ground_islands_left"]:
        bad.append("ground islands left: %d (0 expected)" % res["ground_islands_left"])
    split = {n: r["plane_pieces"] for n, r in res["rails"].items() if r["plane_pieces"] != 1}
    if split:
        bad.append("rails not in one piece: %s" % split)
    if res.get("rails_split_by_decap_relocation"):
        bad.append("rails split by a decoupling relocation: %s" % res["rails_split_by_decap_relocation"])
    return bad


def claims(text):
    """README's item 1 counts and its feed table: ({used, L6, L4}, {rail: row cells})."""
    m = re.search(r"(\d+) used signal balls, (\d+) on L6 and (\d+) on L4", text)
    if not m:
        raise ValueError("README item 1: no '<n> used signal balls, <n> on L6 and <n> on L4'")
    counts = {"used": int(m.group(1)), "L6": int(m.group(2)), "L4": int(m.group(3))}
    rows = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 7 and re.fullmatch(r"v[a-z0-9_]+", cells[0]):
            rows[cells[0]] = cells[1:]
    if not rows:
        raise ValueError("README: no feed table rows")
    return counts, rows


def _feed(r):
    w = r["feed_width_mm"]
    return "track" if w == 0 else "%.2f mm" % w


def compare(res, counts, rows):
    """Failures where the result differs from README's claims."""
    bad = []
    got = {"used": res["used_signal_balls"], "L6": res["escaped"].get("L6", 0), "L4": res["escaped"].get("L4", 0)}
    for k, v in counts.items():
        if got[k] != v:
            bad.append("item 1: %s %d in README, %d in the result" % (k, v, got[k]))
    for rail, (plane, current, balls, vias, feed, ipc) in rows.items():
        r = res["rails"].get(rail)
        if r is None:
            bad.append("feed table: %s is not a rail of the result" % rail)
            continue
        want = {"plane": plane.replace(" ", ""), "current": current, "balls": balls, "vias": vias,
                "feed": re.sub(r" \(track\)$", "", feed), "ipc": ipc}
        have = {"plane": r["layer"], "current": "%.1f A" % r["design_current_A"], "balls": str(r["balls"]),
                "vias": "%d (%d)" % (r["through_vias"], r["vias_needed_PCB_P_09"]), "feed": _feed(r),
                "ipc": "%.2f mm" % r["ipc2221_inner_width_mm"]}
        for k in want:
            if want[k] != have[k]:
                bad.append("feed table: %s %s is %r in README, %r in the result" % (rail, k, want[k], have[k]))
    return bad


def main(argv):
    path = argv[0] if argv else RESULT
    if not os.path.exists(path):
        print("check: no result at %s; run escape.py first (README.md, Run)" % path)
        return 2
    with open(path, encoding="utf-8") as fh:
        res = json.load(fh)
    with open(README, encoding="utf-8") as fh:
        counts, rows = claims(fh.read())
    bad = closure(res) + compare(res, counts, rows)
    for b in bad:
        print("check: " + b)
    print("check: %s: %d failures (%d table rows, item 1 counts)" % (os.path.basename(path), len(bad), len(rows)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
