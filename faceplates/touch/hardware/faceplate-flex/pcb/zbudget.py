"""The flex's levels in the faceplate (flex.toml [z]; spec §9 item 3; interface §8, amended 2027-01-01; touch ADR 0005).
The display module's back rests on the seat and covers the neck and the foot's top edge, so the foot and the neck lie
in the board-to-seat gap (region "gap", with a stainless stiffener under the foot), and the arm and the head stay at
the seat in the frame's channel (region "head", with its FR-4 stiffener). For each region this stacks the tolerances
from the board's front face to the region's underside and checks every board part under the region (the main
board's export facts) against flex.toml [z.heights]: worst case and root sum square. It fails when a part's MPN is
not listed, when a part is taller than the region's cap, when the worst case leaves no clearance, when the flex's L1
in the gap reaches the display's back, when a part sits on L2, or when the L1 parts leave the front zone.

    python3 faceplates/touch/hardware/faceplate-flex/pcb/zbudget.py     # the table; exit 1 on a failure
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

import json
import math
import os
import re
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from outline import outline_vertices  # noqa: E402  the flex's edge

FLEX = os.path.join(HERE, "..", "flex.toml")
REPO = os.path.join(HERE, "..", "..", "..", "..", "..")
INTERFACE = os.path.join(REPO, "interfaces", "faceplate", "interface.toml")
FACTS = os.path.join(REPO, "board", "export", "t1-main-board.facts.json")
STACKUP = os.path.join(HERE, "..", "stackup.toml")
STEP = 0.05                      # the sampling step over a part's box (mm)
REGIONS = ("gap", "head")


def anchors_z():
    """The board's front face and the faceplate's seat (interface.toml anchors z_mm)."""
    with open(INTERFACE, encoding="utf-8") as fh:
        text = fh.read()
    m = re.search(r"^anchors = \{.*?z_mm = \[([0-9.]+), ([0-9.]+)\]", text, re.M)
    return float(m.group(1)), float(m.group(2))


def load():
    with open(FLEX, "rb") as fh:
        return tomllib.load(fh)


def board_facts():
    with open(FACTS, encoding="utf-8") as fh:
        return json.load(fh)


def l2_parts(data=None):
    """The references placed on L2 (flex.toml [pcb.parts], side "B"): none may be, the gap takes only the stiffener."""
    data = data or load()
    return sorted(r for r, p in data["pcb"]["parts"].items() if p[3] == "B")


def geometry(data, facts):
    """The outline's inputs (layout.geometry), the tail placed on the board's connector from the board facts."""
    p = data["pcb"]
    ref = data["connector"]["board_ref"]
    jx, jy = next(q["at"] for q in facts["parts"] if q["ref"] == ref)
    tip = (jx, jy - p["tail_tip_from_connector"])
    g = dict(p)
    g["tail_x"] = (tip[0] - 7.8, tip[0] + 7.8)
    g["tail_end_y"] = round(tip[1] - 3.5, 6)
    return g


def inside(poly, x, y):
    c = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def region_test(data, facts, name):
    """A point test (device frame) for the region: gap, the outline south of the tail's end, less the arm north of
    its rise; head, the head's FR-4 stiffener (regions.stiffeners)."""
    z = data["z"][name]
    g = geometry(data, facts)
    if name == "head":
        _, hy0, hx1, hy1 = g["head"]
        hx0, notches = g["head_step_x"], g["head_stiffener_notches"]
        return lambda x, y: (hx0 <= x <= hx1 and hy0 <= y <= hy1
                             and not any(a < x < b and y < hy0 + d for a, b, d in notches))
    poly = [v[:2] for v in outline_vertices(g)]
    y_max = g["tail_end_y"]
    arm_x1, arm_y = g["arm"][2], z["arm_y_max"]
    return lambda x, y: y <= y_max and not (x <= arm_x1 and y > arm_y) and inside(poly, x, y)


def parts_under(data, facts, name):
    """The board's front parts whose box, grown by grow_mm, meets the region, less the region's exempt parts."""
    test, grow = region_test(data, facts, name), data["z"]["grow_mm"]
    exempt = data["z"][name].get("exempt", {})
    out = []
    for p in facts["parts"]:
        if p["side"] != "front" or p["ref"] in exempt:
            continue
        x0, y0, x1, y1 = p["box"][0] - grow, p["box"][1] - grow, p["box"][2] + grow, p["box"][3] + grow
        nx, ny = math.ceil((x1 - x0) / STEP), math.ceil((y1 - y0) / STEP)
        if any(test(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny) for i in range(nx + 1) for j in range(ny + 1)):
            out.append(p)
    return sorted(out, key=lambda p: p["ref"])


def stack(data=None, name="gap"):
    """The region's underside over the board's front face: nominal, worst-case low, and the tolerances."""
    rows_ = (data or load())["z"][name]["stack"]
    nom = sum(s["mm"] for s in rows_)
    tols = [s["tol_mm"] for s in rows_]
    return {"nominal": round(nom, 4), "low": round(nom - sum(tols), 4), "tols": tols}


def display_clear(data=None):
    """The gap's L1 under the display's back (the seat) at the worst case: the rows between the seat and L1 (the
    sleeve, common to both, left out)."""
    z = (data or load())["z"]["gap"]
    rows_ = z["stack"][1:z["to_l1"]]
    return round(-sum(s["mm"] for s in rows_) - sum(s["tol_mm"] for s in rows_), 4)


def levels(data=None):
    """The flex's L2 levels over the board's front face's z (device frame): the gap's (foot and neck) and the seat's
    (arm and head, the head's stack), the lift between them, and where the arm's S-bend ends (two arcs of the flex's
    bend radius: 2R(1 - cos t) = lift, run 2R sin t)."""
    data = data or load()
    z = data["z"]
    front, seat = anchors_z()
    gap = seat + sum(s["mm"] for s in z["gap"]["stack"][1:z["gap"]["to_l1"] + 1])
    at_seat = seat + sum(s["mm"] for s in z["head"]["stack"][1:4])
    lift = at_seat - gap
    r = z["gap"]["rise"]["radius_mm"]
    t = math.acos(1 - lift / (2 * r))
    run = 2 * r * math.sin(t)
    return {"gap_l2": round(gap, 4), "seat_l2": round(at_seat, 4), "lift": round(lift, 4), "run": round(run, 3),
            "rise_end_y": round(z["gap"]["rise"]["y_start"] + run, 3)}


def height(data, p):
    """A part's (max, min, source) by MPN; a part with no MPN (a DNP site, a test point) takes the board facts'
    height."""
    h = data["z"]["heights"].get(p["mpn"])
    if h is not None:
        return h["max_mm"], h.get("min_mm", h["max_mm"]), h["source"]
    if not p["mpn"] and (p.get("value") == "DNP" or p.get("height_source") == "copper only"):
        return p["height"], p["height"], "board facts (%s), not fitted" % p.get("height_source", "")
    return None


def rows(data=None, facts=None, name="gap"):
    """One row per board part under the region: its height and its clearance to the region's underside."""
    data, facts = data or load(), facts or board_facts()
    z = data["z"]
    st, sol, cap = stack(data, name), z["solder"], z[name].get("cap_mm")
    out = []
    for p in parts_under(data, facts, name):
        h = height(data, p)
        if h is None:
            out.append({"ref": p["ref"], "mpn": p["mpn"], "listed": False})
            continue
        hmax, hmin, src = h
        nom_h, tol_h = (hmax + hmin) / 2, (hmax - hmin) / 2
        top_max = hmax + sol["mm"] + sol["tol_mm"]
        nominal = st["nominal"] - nom_h - sol["mm"]
        rss = nominal - math.sqrt(sum(t * t for t in st["tols"] + [tol_h, sol["tol_mm"]]))
        out.append({"ref": p["ref"], "mpn": p["mpn"], "listed": True, "max_mm": hmax, "source": src,
                    "over_cap": cap is not None and hmax > cap + 1e-9,
                    "worst": round(st["low"] - top_max, 3), "rss": round(rss, 3), "nominal": round(nominal, 3)})
    return out


def front_zone(data=None):
    """The L1 parts' top over the board's front face (the foot, in the gap), and the front zone's limit less the
    margin."""
    data = data or load()
    z = data["z"]
    front, seat = anchors_z()
    l1 = seat + sum(s["mm"] for s in z["gap"]["stack"][1:z["gap"]["to_l1"]])
    top = l1 + z["l1_tallest"]["height_mm"]
    return {"top": round(top, 3), "limit": round(front + z["front_zone_mm"] - z["margin_mm"], 3)}


def failures(data=None, facts=None):
    data, facts = data or load(), facts or board_facts()
    out = []
    for name in REGIONS:
        cap = data["z"][name].get("cap_mm")
        for r in rows(data, facts, name):
            if not r["listed"]:
                out.append("%s (%s): MPN not in flex.toml [z.heights]" % (r["ref"], r["mpn"]))
                continue
            if r["over_cap"]:
                out.append("%s (%s): %.2f mm over the %s cap of %.2f" % (r["ref"], r["mpn"], r["max_mm"], name, cap))
            if r["worst"] < 0:
                out.append("%s (%s): worst case %+.3f mm under the %s" % (r["ref"], r["mpn"], r["worst"], name))
    lv = levels(data)
    if lv["rise_end_y"] > data["z"]["gap"]["arm_y_max"]:
        out.append("the arm's rise ends at y %.2f, past the gap region's %.2f" % (lv["rise_end_y"],
                                                                                 data["z"]["gap"]["arm_y_max"]))
    dc = display_clear(data)
    if dc < data["z"]["gap"]["display_clear_min_mm"]:
        out.append("the gap's L1 reaches %.3f mm into the display's back" % -dc)
    out += ["%s on L2: the gap takes only the stiffener" % r for r in l2_parts(data)]
    fz = front_zone(data)
    if fz["top"] > fz["limit"]:
        out.append("L1 parts reach %.3f over the front zone's %.3f" % (fz["top"], fz["limit"]))
    return out


def main():
    data, facts = load(), board_facts()
    front, seat = anchors_z()
    for name in REGIONS:
        st, cap = stack(data, name), data["z"][name].get("cap_mm")
        print("%s: underside z %.4f nominal, %.4f worst case (board front %.1f)%s"
              % (name, front + st["nominal"], front + st["low"], front, "; cap %.2f" % cap if cap else ""))
        for r in rows(data, facts, name):
            if r["listed"]:
                print("  %-6s %-20s max %.2f  worst %+.3f  rss %+.3f  nominal %+.3f%s"
                      % (r["ref"], r["mpn"], r["max_mm"], r["worst"], r["rss"], r["nominal"],
                         "  OVER CAP" if r["over_cap"] else ""))
            else:
                print("  %-6s %-20s not listed" % (r["ref"], r["mpn"]))
    lv = levels(data)
    print("levels: L2 %.3f in the gap, %.3f at the seat; the arm rises %.3f over %.2f mm, level by y %.2f"
          % (lv["gap_l2"], lv["seat_l2"], lv["lift"], lv["run"], lv["rise_end_y"]))
    print("gap L1 under the display's back (seat %.2f): %.3f mm at the worst case" % (seat, display_clear(data)))
    print("board bow: %s" % data["z"]["board_bow"])
    bad = failures(data, facts)
    for f in bad:
        print("FAIL: " + f)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
