"""The component area's level in the faceplate (flex.toml [z]; spec §9 item 3; interface §8, amended 2027-01-01).
The foot lies at the seat with its parts on L1; its FR-4 stiffener hangs below the seat over the board's front parts.
This stacks the tolerances from the board's front face to the stiffener's underside and checks every board part under
the stiffener (the main board's export facts) against flex.toml [z.heights]: worst case and root sum square. It fails
when a part's MPN is not listed, when the worst case leaves no clearance, when a part sits on L2, or when the L1
parts leave the front zone.

    python3 faceplates/touch/hardware/faceplate-flex/pcb/zbudget.py     # the table; exit 1 on a failure
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
FLEX = os.path.join(HERE, "..", "flex.toml")
REPO = os.path.join(HERE, "..", "..", "..", "..", "..")
INTERFACE = os.path.join(REPO, "interfaces", "faceplate", "interface.toml")
FACTS = os.path.join(REPO, "board", "export", "t1-main-board.facts.json")
STACKUP = os.path.join(HERE, "..", "stackup.toml")


def anchors_z():
    """The board's front face and the faceplate's seat (interface.toml anchors z_mm)."""
    with open(INTERFACE, encoding="utf-8") as fh:
        text = fh.read()
    m = re.search(r"^anchors = \{.*?z_mm = \[([0-9.]+), ([0-9.]+)\]", text, re.M)
    return float(m.group(1)), float(m.group(2))


def load():
    with open(FLEX, "rb") as fh:
        return tomllib.load(fh)


def l2_parts(data=None):
    """The references placed on L2 (flex.toml [pcb.parts], side "B"): none may be, the gap takes only the stiffener."""
    data = data or load()
    return sorted(r for r, p in data["pcb"]["parts"].items() if p[3] == "B")


def stiffener_box(data=None):
    """The foot's FR-4 stiffener's extent (device frame x0, y0, x1, y1): the foot (regions.stiffeners)."""
    return tuple((data or load())["pcb"]["foot"])


def parts_under(box, facts=None):
    """The board's front parts whose box overlaps `box` (the facts' boxes: courtyard extents)."""
    if facts is None:
        with open(FACTS, encoding="utf-8") as fh:
            facts = json.load(fh)
    x0, y0, x1, y1 = box
    return sorted((p for p in facts["parts"] if p["side"] == "front" and p["box"][2] > x0 and p["box"][0] < x1
                   and p["box"][3] > y0 and p["box"][1] < y1), key=lambda p: p["ref"])


def stack(data=None):
    """The stiffener's underside over the board's front face: nominal, worst-case low, and the tolerances."""
    z = (data or load())["z"]
    nom = sum(s["mm"] for s in z["stack"])
    tols = [s["tol_mm"] for s in z["stack"]]
    return {"nominal": round(nom, 4), "low": round(nom - sum(tols), 4), "tols": tols}


def rows(data=None, facts=None):
    """One row per board part under the stiffener: its height and its clearance to the stiffener's underside."""
    data = data or load()
    z = data["z"]
    st = stack(data)
    sol = z["solder"]
    out = []
    for p in parts_under(stiffener_box(data), facts):
        h = z["heights"].get(p["mpn"])
        if h is None:
            out.append({"ref": p["ref"], "mpn": p["mpn"], "listed": False})
            continue
        hmin = h.get("min_mm", h["max_mm"])
        nom_h, tol_h = (h["max_mm"] + hmin) / 2, (h["max_mm"] - hmin) / 2
        top_max = h["max_mm"] + sol["mm"] + sol["tol_mm"]
        nominal = st["nominal"] - nom_h - sol["mm"]
        rss = nominal - math.sqrt(sum(t * t for t in st["tols"] + [tol_h, sol["tol_mm"]]))
        out.append({"ref": p["ref"], "mpn": p["mpn"], "listed": True, "max_mm": h["max_mm"], "source": h["source"],
                    "worst": round(st["low"] - top_max, 3), "rss": round(rss, 3), "nominal": round(nominal, 3)})
    return out


def front_zone(data=None):
    """The L1 parts' top over the board's front face, and the front zone's limit less the margin."""
    data = data or load()
    z = data["z"]
    with open(STACKUP, "rb") as fh:
        t = tomllib.load(fh)["thickness"]["max_mm"]
    front, seat = anchors_z()
    top = seat + 0.05 + t + z["l1_tallest"]["height_mm"]      # the flex's back face 0.05 over the seat (anchor stack)
    return {"top": round(top, 3), "limit": round(front + z["front_zone_mm"] - z["margin_mm"], 3)}


def failures(data=None, facts=None):
    data = data or load()
    out = ["%s (%s): MPN not in flex.toml [z.heights]" % (r["ref"], r["mpn"]) for r in rows(data, facts)
           if not r["listed"]]
    out += ["%s (%s): worst case %+.3f mm" % (r["ref"], r["mpn"], r["worst"]) for r in rows(data, facts)
            if r["listed"] and r["worst"] < 0]
    out += ["%s on L2: the gap takes only the stiffener" % r for r in l2_parts(data)]
    fz = front_zone(data)
    if fz["top"] > fz["limit"]:
        out.append("L1 parts reach %.3f over the front zone's %.3f" % (fz["top"], fz["limit"]))
    return out


def main():
    data = load()
    st = stack(data)
    front, _ = anchors_z()
    print("stiffener underside: z %.4f nominal, %.4f worst case (board front %.1f)"
          % (front + st["nominal"], front + st["low"], front))
    for r in rows(data):
        if r["listed"]:
            print("  %-6s %-18s max %.2f  worst %+.3f  rss %+.3f  nominal %+.3f"
                  % (r["ref"], r["mpn"], r["max_mm"], r["worst"], r["rss"], r["nominal"]))
        else:
            print("  %-6s %-18s not listed" % (r["ref"], r["mpn"]))
    print("board bow: %s" % data["z"]["board_bow"])
    bad = failures(data)
    for f in bad:
        print("FAIL: " + f)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
