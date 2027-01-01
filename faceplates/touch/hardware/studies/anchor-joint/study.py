#!/usr/bin/env python3
"""The touch faceplate's anchor joint (faceplate ADR 0003): where the M2 screw's thread sits, as a matrix
(results.md). Python 3.11 or later, standard library only.

    python3 study.py [--check]

For every option with a thread the tool finds the ISO 7045 M2 length and the counterbore of its head's seat in the
case boss that give the longest engagement while the tip, at the root-sum-square of the grip's tolerances and the
length's js15, stays a clearance under its ceiling (the display, or the frame above the nut). The thread's strength
is its torque per mm times the shortest engagement. Each option is then scored against T1-031's 25.0 mm stack, the
hand torque and the 3 x margin of ADR 0003, the antenna band, repair, manufacture at both scales, the interface and
the flex.
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
RESULTS = os.path.join(HERE, "results.md")


def load(path=os.path.join(HERE, "inputs.toml")):
    with open(path, "rb") as f:
        return tomllib.load(f)


def js15(c, length):
    for lo, hi, t in c["tolerance"]["length_js15"]:
        if lo < length <= hi:
            return t
    raise ValueError(length)


def spread(c, names, length):
    return math.sqrt(sum(c["tolerance"][n] ** 2 for n in names) + js15(c, length) ** 2)


def screw(c, o, length, cb):
    """The tip's range and the shortest engagement for one length and counterbore."""
    zb, zt = o["thread_z_mm"]
    tip = c["stack"]["head_seat_z_mm"] + cb + length
    s = spread(c, o["tolerances"], length)
    engaged = max(0.0, min(zt - zb, tip - s - zb))
    return {"length": length, "cb": round(cb, 3), "lo": round(tip - s, 3), "hi": round(tip + s, 3),
            "engaged": round(engaged, 3), "ok": tip + s <= o["ceiling_z_mm"] - 1e-9}


def best_screw(c, o):
    d = c["design"]
    lo, hi = d["counterbore_mm"]
    n = int(round((hi - lo) / d["counterbore_step_mm"]))
    found = None
    for length in c["screw"]["lengths_mm"]:
        for i in range(n + 1):
            cb = lo + i * d["counterbore_step_mm"]
            if c["screw"]["k_mm"] - cb > d["head_height_limit_mm"] + 1e-9:
                continue
            r = screw(c, o, float(length), cb)
            if r["ok"] and (found is None or r["engaged"] > found["engaged"] + 1e-9
                            or (abs(r["engaged"] - found["engaged"]) < 1e-9 and r["cb"] < found["cb"])):
                found = r
    return found


def shear_areas(c):
    """mm2 per mm of engagement: the screw's external thread at D1, the sleeve's internal thread at d (basic profile)."""
    k = c["screw"]
    p, d = k["pitch_mm"], k["d_mm"]
    d1, d2 = d - 1.0825 * p, d - 0.6495 * p
    ext = math.pi * d1 * (0.5 + 0.57735 * (d2 - d1) / p)
    inner = math.pi * d * (0.5 + 0.57735 * (d - d2) / p)
    return ext, inner


def forces(c, material, engaged):
    """N: the sleeve's internal strip, the screw's external strip, its proof and its break, at this engagement."""
    k = c["screw"]
    ext, inner = shear_areas(c)
    return {"sleeve": 0.6 * material["rm_mpa"] * inner * engaged, "screw_strip": 0.6 * k["rm_mpa"] * ext * engaged,
            "proof": k["rp_mpa"] * k["stress_area_mm2"], "break": k["rm_mpa"] * k["stress_area_mm2"],
            "bearing": bearing(c)}


def bearing_area(c):
    d, k = c["design"], c["screw"]
    return math.pi / 4 * (k["dk_mm"] ** 2 - d["boss_bore_mm"] ** 2)


def bearing(c):
    return c["design"]["boss_bearing_mpa"] * bearing_area(c)


def torque(c, f):
    return c["design"]["nut_factor"] * f * c["screw"]["d_mm"] / 1000


def evaluate(c, o):
    d, st = c["design"], c["stack"]
    mat = {m["key"]: m for m in c["material"]}
    r = {"key": o["key"], "name": o["name"]}
    battery = o.get("battery_from_mm", 0.0)
    r["thickness"] = round(st["body_mm"] + o["above_seat_mm"] - battery, 2)
    r["battery_pct"] = round(-100 * battery / st["battery_layer_mm"])
    r["z_ok"] = r["thickness"] <= st["body_mm"] + 1e-9
    y = o.get("top_y_mm", d["top_anchor_y_mm"])
    r["antenna_mm"] = round(d["antenna_wall_y_mm"] - (y + d["head_radius_mm"]), 2)
    r["antenna_limit"] = d["antenna_tier_mm"][o["metal_form"]]
    if o["metal_form"] == "large":
        r["antenna_mm"] = round(d["antenna_wall_y_mm"] - 42.97, 2)      # the tray's sheet to the display's edge
    reasons = []
    if not r["z_ok"]:
        reasons.append("the device %.2f mm thick, over T1-031's %.1f" % (r["thickness"], st["body_mm"]))
    if battery:
        reasons.append("the battery layer %d %%" % r["battery_pct"])
    if r["antenna_mm"] < r["antenna_limit"] - 1e-9:
        reasons.append("metal %.1f mm from the antenna wall, under %.1f mm" % (r["antenna_mm"], r["antenna_limit"]))
    r["screw"] = None
    if "thread_z_mm" in o:
        s = best_screw(c, o)
        f = forces(c, mat[o["material"]], s["engaged"])
        screw_first = min(f["screw_strip"], f["break"])
        first = min(f["sleeve"], screw_first)
        r.update(screw=s, f=f, ratio=round(f["sleeve"] / screw_first, 2),
                 weakest="the sleeve's thread" if f["sleeve"] < screw_first else
                 ("the screw's thread" if f["screw_strip"] <= f["break"] else "the screw breaks"),
                 first_nm=round(torque(c, first), 3), proof_nm=round(torque(c, f["proof"]), 3),
                 bearing_nm=round(torque(c, f["bearing"]), 3))
        r["margin"] = round(r["first_nm"] / d["spec_torque_nm"], 1)
        r["outlives"] = r["ratio"] >= d["outlive_ratio"] and f["sleeve"] >= f["proof"]
        r["hand"] = min(r["first_nm"], r["proof_nm"]) >= d["hand_torque_nm"]
        if not r["outlives"]:
            reasons.append("the sleeve does not outlive the screw (%.2f x its first failure)" % r["ratio"])
        if not r["hand"]:
            reasons.append("fails under the hand torque (%.3f < %.2f N m)" % (min(r["first_nm"], r["proof_nm"]),
                                                                             d["hand_torque_nm"]))
        r["bearing_ok"] = r["bearing_nm"] >= d["hand_torque_nm"]
        if r["margin"] < d["margin_target"]:
            reasons.append("margin %.1f x under %.0f x" % (r["margin"], d["margin_target"]))
    if o.get("gap_sheet_mm") or o["key"] == "tray":
        reasons.append("a sheet in the display gap")
    if o.get("fails"):
        reasons.append(o["fails"])
    r["reasons"] = reasons
    r["verdict"] = "pass" if not reasons else "fail"
    return r


def rank(c):
    rows = [evaluate(c, o) for o in c["option"]]
    return sorted(rows, key=lambda r: (r["verdict"] != "pass", len(r["reasons"]), -(r.get("ratio") or 0)))


def report(c):
    rows = rank(c)
    d, st, k = c["design"], c["stack"], c["screw"]
    opts = {o["key"]: o for o in c["option"]}
    mats = {m["key"]: m for m in c["material"]}
    ext, inner = shear_areas(c)
    out = ["<!-- @generated by study.py from inputs.toml: edit the data, then run it. -->", "",
           "# The anchor joint", "",
           "Where the anchors' M2 thread sits, within the device's %.1f mm stack (T1-031). The screw is %s; for each "
           "option the tool picks the length and the counterbore of its head's seat in the boss that give the longest "
           "engagement with the tip %.1f mm under its ceiling at the root-sum-square of the tolerances." % (
               st["body_mm"], k["name"], d["display_clearance_mm"]), "",
           "Strength: at the shortest engagement, which thread strips first (shear areas %.2f mm2 per mm for the "
           "screw's external thread, %.2f for the sleeve's internal one; shear 0.6 x Rm), against the screw's proof "
           "(%.0f N, %.3f N m) and its break (%.0f N). A joint passes when the sleeve outlives the screw by %.1f x "
           "and at least its proof, when its first failure is above a repairer's %.2f N m (**UNVERIFIED**), and at "
           "%.0f x the specified %.2f N m. Antenna: the pan head's widest face at the top anchors to the top wall, "
           "against the tier of its metal (board ADR 0018's note: %s)." % (
               ext, inner, k["rp_mpa"] * k["stress_area_mm2"], torque(c, k["rp_mpa"] * k["stress_area_mm2"]),
               k["rm_mpa"] * k["stress_area_mm2"], d["outlive_ratio"], d["hand_torque_nm"], d["margin_target"],
               d["spec_torque_nm"], ", ".join("%s %.1f mm" % kv for kv in d["antenna_tier_mm"].items())), "",
           "The head's seat on the case boss (PC, %.0f MPa, the annulus from the head's %.1f mm to the %.1f mm bore) yields "
           "at %.3f N m, before any thread and under the hand torque: a benign failure, met by a torque-limited PH0 "
           "driver. The design clamp (%d N) loads it to %.1f MPa, %.0f %% of the yield, so a seat that has yielded "
           "still takes the clamp on re-tightening." % (
               d["boss_bearing_mpa"], k["dk_mm"], d["boss_bore_mm"], torque(c, bearing(c)), d["clamp_n"],
               d["clamp_n"] / bearing_area(c), 100 * d["clamp_n"] / bearing_area(c) / d["boss_bearing_mpa"]), "",
           "| Option | Device (mm) | Screw | Tip (z, mm) | Engaged at least (mm) | Sleeve strip / screw first failure (N) "
           "| Threads fail first | Thread failure (N m) | Seat yields (N m) | Antenna (mm) | Verdict |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        s = r["screw"]
        if s:
            scr = "M2 x %g, seat sunk %.2f" % (s["length"], s["cb"])
            cols = (scr, "%.2f to %.2f" % (s["lo"], s["hi"]), "%.2f" % s["engaged"],
                    "%.0f / %.0f (%.2f x)" % (r["f"]["sleeve"], min(r["f"]["screw_strip"], r["f"]["break"]), r["ratio"]),
                    r["weakest"], "%.3f (%.1f x)" % (r["first_nm"], r["margin"]), "%.3f" % r["bearing_nm"])
        else:
            cols = ("—",) * 7
        out.append("| %s | %.2f%s | %s | %s | %s | %s | %s | %s | %s | %.1f of %.1f | **%s**%s |" % (
            (r["name"], r["thickness"], " (battery %d %%)" % r["battery_pct"] if r["battery_pct"] else "") + cols +
            (r["antenna_mm"], r["antenna_limit"], r["verdict"], ": " + "; ".join(r["reasons"]) if r["reasons"] else "")))
    out += ["", "| Material | Rm (MPa) | Source |", "|---|---|---|"]
    for m in c["material"]:
        out.append("| %s | %d | %s |" % (m["name"], m["rm_mpa"], m["source"]))
    out += ["", "| Option | Repair (T1-055) | DFM, prototype | DFM, production | Interface | Flex |",
            "|---|---|---|---|---|---|"]
    for r in rows:
        o = opts[r["key"]]
        out.append("| %s | %s | %s | %s | %s | %s |" % (r["name"], o["repair"], o["dfm_low"], o["dfm_high"],
                                                      o["interface"], o["flex"]))
    out.append("")
    return "\n".join(out)


def main(argv):
    text = report(load())
    if "--check" in argv:
        with open(RESULTS) as f:
            if f.read() != text:
                print("results.md is stale: run study.py", file=sys.stderr)
                return 1
        return 0
    if len(argv) > 1:
        print(__doc__, file=sys.stderr)
        return 2
    with open(RESULTS, "w") as f:
        f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
