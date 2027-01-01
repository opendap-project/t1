#!/usr/bin/env python3
"""How the faceplate flex's arm and head pass the left anchor standoffs (H1, H3): every option, its geometry and its
verdict, as a matrix (results.md). Python 3.11 or later, standard library only.

    python3 anchors.py [--check]

Inputs, all read from the repository: the flex's cavity, corner radius, envelope clearance and head-bus geometry
(faceplate-flex flex.toml, pcb/headbus.py), the copper-to-outline rule (pcbway-flex 0.30 mm, in headbus.EDGE), the
display footprint (interfaces/faceplate/interface.toml), the anchors as they stood when the study decided
(inputs.toml), and the main board's courtyards (board/export facts). The arm and head carry the head bus: six
lines on L2 at headbus.PITCH, headbus.EDGE from each edge, so the band they need is (n - 1) x PITCH + 2 x EDGE
wide; the envelope clearance keeps it off the wall and off
each standoff.
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

import json
import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, *[os.pardir] * 5))
FLEX = os.path.join(REPO, "faceplates", "touch", "hardware", "faceplate-flex")
sys.path.insert(0, os.path.join(FLEX, "pcb"))
sys.path.insert(0, os.path.join(REPO, "interfaces"))
import headbus  # noqa: E402
import interfaces  # noqa: E402

OUT = os.path.join(HERE, "results.md")
ODS = (4.6, 4.2, 4.0, 3.8, 3.6)       # standoff diameters tried: the interface's 4.6 down to the 3.6 mm the case's
                                  # column search used (case core.toml column_od_mm)
HOLE_KEEPOUT = 1.1 + 1.4          # PCB-H-01: courtyards 1.4 mm from a 2.2 mm hole's edge, both sides (and the
                                  # case boss, 5.0 mm, on the back)
DATUM_KEEP = {"B": 1.4, "F": 1.05}  # PCB-M-08: courtyards from a datum hole's centre
SEARCH_Y = 1.0                    # H3 may also slide along y by up to this, in 0.05 mm steps, to clear courtyards
STEP = 0.05


def load():
    with open(os.path.join(FLEX, "flex.toml"), "rb") as f:
        pcb = tomllib.load(f)["pcb"]
    with open(os.path.join(HERE, "inputs.toml"), "rb") as f:     # the anchors as the decision found them
        anchors = tomllib.load(f)
    anchors.setdefault("thread", {"status": "pending"})
    with open(os.path.join(REPO, "board", "export", "t1-main-board.facts.json")) as f:
        facts = json.load(f)
    return pcb, anchors, facts


def band_needed():
    return round((len(headbus.NETS) - 1) * headbus.PITCH + 2 * headbus.EDGE, 3)


def conflicts(facts, c, skip=()):
    """Board parts whose courtyard comes within the hole keep-out of a mounting hole at c."""
    out = []
    for p in facts["parts"]:
        if p["ref"] in skip or p["ref"].startswith(("H", "DH")):
            continue
        x0, y0, x1, y1 = p["box"]
        d = math.hypot(max(x0 - c[0], 0, c[0] - x1), max(y0 - c[1], 0, c[1] - y1))
        if d < HOLE_KEEPOUT - 1e-9:
            out.append((p["ref"], p["side"][0].upper(), round(d, 2)))
    return sorted(out, key=lambda r: r[2])


def diag_band(cc, h, r, c, radius):
    """The band's width along the cavity corner's diagonal, between the corner (inset by c) and H1's clearance circle."""
    offset = ((h[0] - cc[0]) - (h[1] - cc[1])) / math.sqrt(2)
    return round((radius - c) - (r + c - offset), 3)


def options(pcb, anchors, facts):
    """Every option with its numbers and verdict: dicts {key, name, od, h1, h3, arm, head, board, verdict, why}."""
    wall_x, top_y = pcb["cavity"][0], pcb["cavity"][3]
    c = pcb["envelope_clearance"]
    need = band_needed()
    disp = interfaces.display_rect()
    h1, h3 = (tuple(a) for a in (anchors["at_mm"][0], anchors["at_mm"][2]))
    od0 = anchors["standoff_od_mm"]
    rows = []
    # A: the arm inboard of H3, between the standoff and the display; it must stay off the display (interface §8)
    x_in = h3[0] + od0 / 2 + c
    rows.append({"key": "A", "name": "Arm inboard of the standoffs", "od": od0, "h1": h1, "h3": h3,
                 "arm": round(x_in + need - disp[0], 2), "head": None, "board": [],
                 "verdict": "fail", "why": "the arm would lie %.2f mm inside the display footprint, where nothing of the "
                 "faceplate but the tail enters the 1.3 mm gap (faceplate interface §8, board ADR 0016)"
                 % (x_in + need - disp[0])})
    # B: a widened arm with a hole round each standoff: the outboard rim between the wall and the hole carries the bus
    rim = round(h3[0] - od0 / 2 - c - (wall_x + c), 3)
    rows.append({"key": "B", "name": "Widened arm, a hole round each standoff", "od": od0, "h1": h1, "h3": h3,
                 "arm": rim, "head": None, "board": [], "verdict": "fail",
                 "why": "the rim outboard of H3 is %.2f mm, the bus needs %.2f; the inboard rim lies in the display gap "
                 "(interface §8)" % (rim, need)})
    # C: the standoffs smaller and, where still needed, moved inboard (H1 also down) so the band passes outboard
    for od in ODS:
        r = od / 2
        x_min = wall_x + c + need + c + r                    # the standoff's centre at least here
        y_max = top_y - c - need - c - r                     # H1's centre at most here (the head above it)
        n1 = (round(max(h1[0], x_min), 3), round(min(h1[1], y_max), 3))
        # the corner: the band turns between the cavity's rounded corner and an inner edge drawn round H1's
        # clearance circle; along the corner's diagonal it is (radius - c) - (r + c - offset), offset being how far
        # H1 lies inboard of the corner's centre along that diagonal; H1 slides inboard along it until the band fits
        cc = (wall_x + pcb["cavity_radius"], top_y - pcb["cavity_radius"])
        while diag_band(cc, n1, r, c, pcb["cavity_radius"]) < need - 1e-9:
            n1 = (round(n1[0] + STEP, 3), round(n1[1] - STEP, 3))
        n3 = (round(max(h3[0], x_min), 3), h3[1])
        b1 = conflicts(facts, n1) if n1 != h1 else []
        b3 = conflicts(facts, n3) if n3 != h3 else []
        if b3:                                                # slide H3 along y to clear courtyards
            for k in range(1, int(SEARCH_Y / STEP) + 1):
                for s in (-1, 1):
                    t = (n3[0], round(h3[1] + s * k * STEP, 3))
                    if not conflicts(facts, t):
                        n3, b3 = t, []
                        break
                if not b3:
                    break
        moved = [n for n, o, p in (("H1", h1, n1), ("H3", h3, n3)) if o != p]
        board = [("H1",) + x for x in b1] + [("H3",) + x for x in b3]
        verdict = "pass" if not board else "conditional"
        why = ("no board change" if not moved else "moves %s; " % " and ".join(
            "%s to (%.2f, %.2f)" % (n, *(n1 if n == "H1" else n3)) for n in moved)
            + ("courtyards clear (PCB-H-01)" if not board else "courtyards inside PCB-H-01: "
               + ", ".join("%s %s(%s) %.2f mm" % b for b in board)))
        thread, tverdict = thread_check(anchors.get("thread", {"status": "pending"}), od)
        if tverdict == "fail":
            verdict = "fail"
        rows.append({"thread": thread, "key": "C-%.1f" % od, "name": "Standoffs %.1f mm, moved as needed" % od, "od": od,
                     "h1": n1, "h3": n3, "arm": need, "head": need, "board": board, "verdict": verdict,
                     "why": why, "move": round(math.hypot(n1[0] - h1[0], n1[1] - h1[1])
                                               + math.hypot(n3[0] - h3[0], n3[1] - h3[1]), 3)})
    return rows


THREAD_NOTE = ("Thread inputs: inputs.toml [thread] (faceplate-touch ADR 0003, under review): the least wall and "
               "engagement are design choices. The captive nut (DIN 562, 2.83 mm to its corners) overlaps the flex in "
               "plan at H1; it is separated in z: the flex passes each anchor bare, in a channel in the frame's "
               "underside under a 0.30 mm frame floor below the nut (anchor-stack.toml, faceplate-flex "
               "pcb/tests/test_anchor_stack.py); in plan this check applies.")


def thread_check(th, od):
    """The wall round the faceplate's bore and the thread engagement at a standoff of diameter od: ("pending",
    None) until the case sets the thread form, else a summary and "pass" or "fail"."""
    if th.get("status") != "decided":
        if "bore_mm" in th:
            return "pending: wall %.2f round a %.1f mm bore; %s" % ((od - th["bore_mm"]) / 2, th["bore_mm"],
                                                                   th.get("reason", "")), None
        return "pending", None
    wall = (od - th["bore_mm"]) / 2
    ok = wall >= th["min_wall_mm"] - 1e-9 and th["engagement_mm"] >= th["min_engagement_mm"] - 1e-9
    return ("%s: wall %.2f (min %.2f), engagement %.2f (min %.2f)" % (
        th["form"], wall, th["min_wall_mm"], th["engagement_mm"], th["min_engagement_mm"]), "pass" if ok else "fail")


def choose(rows):
    """The passing option with the least hole movement, then the largest standoff; if none passes, the conditional
    one with the fewest board courtyards to move, then the largest standoff (the most wall round the faceplate's
    thread), then the least hole movement."""
    ok = [r for r in rows if r["verdict"] == "pass"]
    if ok:
        return min(ok, key=lambda r: (r["move"], -r["od"]))
    cond = [r for r in rows if r["verdict"] == "conditional"]
    return min(cond, key=lambda r: (len(r["board"]), -r["od"], r["move"])) if cond else None


def render(rows, pick, need, pcb):
    lines = ["<!-- @generated by anchors.py; do not edit -->", "",
             "# Faceplate flex: passing the left anchor standoffs", "",
             "The arm and head carry the head bus, six lines on L2: a band of %.2f mm (5 x %.2f mm pitch + 2 x %.2f mm "
             "to the outline), kept %.2f mm off the wall and off each standoff (flex.toml envelope_clearance). Cavity "
             "corner radius %.1f mm." % (need, headbus.PITCH, headbus.EDGE, pcb["envelope_clearance"],
                                         pcb["cavity_radius"]), "",
             "| Option | Standoff OD | H1 | H3 | Band (mm) | Board | Thread | Verdict | Why |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append("| %s %s | %.1f | (%.2f, %.2f) | (%.2f, %.2f) | %s | %s | %s | %s | %s |" % (
            r["key"], r["name"], r["od"], *r["h1"], *r["h3"], r["arm"], len(r["board"]) or "-",
            r.get("thread", "-"), r["verdict"], r["why"]))
    lines += ["", "**Proposed:** " + ("%s (%s): %s." % (pick["key"], pick["name"], pick["why"]) if pick else
                                      "none: a decision outside the flex."), "",
              "A conditional option needs the board and the case: the holes and bosses move, and the courtyards "
              "named move out of the keep-out. Options A and B fail on the faceplate interface (§8) whatever the "
              "standoff.", ""]
    if pick and not str(pick.get("thread", "")).startswith("pending") and THREAD_NOTE:
        lines[-1:-1] = [THREAD_NOTE, ""]
    if pick and str(pick.get("thread", "")).startswith("pending"):
        lines[-1:-1] = ["**Not final:** the thread column is pending; the case sets the faceplate's thread form, "
                        "its bore, least wall and engagement (inputs.toml [thread]), and the proposal stands only "
                        "if its standoff passes.", ""]
    return "\n".join(lines).rstrip("\n") + "\n"


def main(argv):
    pcb, anchors, facts = load()
    rows = options(pcb, anchors, facts)
    text = render(rows, choose(rows), band_needed(), pcb)
    if "--check" in argv:
        with open(OUT) as f:
            return 0 if f.read() == text else 1
    with open(OUT, "w") as f:
        f.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
