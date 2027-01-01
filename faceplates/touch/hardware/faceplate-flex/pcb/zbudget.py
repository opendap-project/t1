"""The component area's level in the faceplate: the window for the flex's back face (L2) that keeps the L2 parts out
of the board-to-seat gap and the L1 parts inside the front zone (flex.toml [z]; spec §9 item 3; interface §8).

    python3 faceplates/touch/hardware/faceplate-flex/pcb/zbudget.py     # prints the window; exit 1 when it is empty
"""

from __future__ import annotations

import os
import re
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
FLEX = os.path.join(HERE, "..", "flex.toml")
INTERFACE = os.path.join(HERE, "..", "..", "..", "..", "..", "interfaces", "faceplate", "interface.toml")
STACKUP = os.path.join(HERE, "..", "stackup.toml")


def anchors_z():
    """The board's front face and the faceplate's seat (interface.toml anchors z_mm)."""
    text = open(INTERFACE, encoding="utf-8").read()
    m = re.search(r"^anchors = \{.*?z_mm = \[([0-9.]+), ([0-9.]+)\]", text, re.M)
    return float(m.group(1)), float(m.group(2))


def l2_parts():
    """The references placed on L2 (flex.toml [pcb.parts], side "B")."""
    with open(FLEX, "rb") as fh:
        parts = tomllib.load(fh)["pcb"]["parts"]
    return sorted(r for r, p in parts.items() if p[3] == "B")


def window():
    with open(FLEX, "rb") as fh:
        z = tomllib.load(fh)["z"]
    with open(STACKUP, "rb") as fh:
        t = tomllib.load(fh)["thickness"]["max_mm"]
    front, seat = anchors_z()
    hang = max(p["height_mm"] + p["seat_mm"] for p in z["l2"])
    low = seat + hang + z["margin_mm"]
    high = front + z["front_zone_mm"] - z["margin_mm"] - z["l1_tallest"]["height_mm"] - t
    return {"board_front": front, "seat": seat, "l2_hang": round(hang, 3), "flex_max": t, "low": round(low, 3),
            "high": round(high, 3)}


def main():
    w = window()
    print("component area back face (L2): z %.3f to %.3f (seat %.1f, L2 parts hang %.3f; L1 top within %.1f)"
          % (w["low"], w["high"], w["seat"], w["l2_hang"], w["board_front"] + 6.8))
    return 0 if w["low"] <= w["high"] else 1


if __name__ == "__main__":
    sys.exit(main())
