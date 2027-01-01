#!/usr/bin/env python3
"""The touch faceplate frame's material (faceplate ADR 0003): every candidate against the anchors' M2 thread, the
display frame's stiffness, heat, the antenna, colour and finish, and manufacture at both scales, as a matrix
(results.md). Python 3.11 or later, standard library only.

    python3 study.py [--check]

The thread: an M2 machine screw from the back into a bore in a 3.8 mm standoff. The wall round the bore comes from the
geometry. The thread strips at F = tau x pi d L C (tau = 0.6 x the yield, C = 0.5: simplifications); the assembly
torque is the strip torque K F d over a safety factor. The engagement L is the standoff's 1.3 mm plus what the frame
adds above the seat; the study gives the least frame depth that reaches the least engagement, with the blind tap's
run-out and a skin to the display. Every material value is UNVERIFIED (inputs.toml).
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0

from __future__ import annotations

import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results.md")
OK = ("pass", "marginal", "fail")


def load(path=os.path.join(HERE, "inputs.toml")):
    with open(path, "rb") as f:
        return tomllib.load(f)


def wall(c):
    return (c["boss"]["od_mm"] - c["boss"]["bore_mm"]) / 2


def strip_force(c, m, length):
    d, k = c["design"], c["screw"]["d_mm"]
    return d["shear_over_yield"] * m["yield_mpa"] * math.pi * k * length * d["shear_area_factor"]


def proof_load(c):
    return c["screw"]["rp02_mpa"] * c["screw"]["stress_area_mm2"]


def matched_length(c, m):
    """The engagement at which the thread would carry the screw's proof load (strip no earlier than the screw)."""
    return proof_load(c) / strip_force(c, m, 1.0)


def assembly_torque(c, m, length):
    """N m: the strip torque at this engagement over the safety factor."""
    d = c["design"]
    return d["nut_factor"] * strip_force(c, m, length) * c["screw"]["d_mm"] / 1000 / d["torque_safety"]


def frame_depth(c):
    """The least frame above the seat: the engagement beyond the standoff, the tap's run-out and the skin."""
    d = c["design"]
    beyond = max(0.0, d["min_engagement_mm"] - c["boss"]["standoff_engagement_mm"])
    return beyond + d["tap_runout_mm"] + d["skin_mm"]


def evaluate(c, m):
    length = c["design"]["min_engagement_mm"]
    cols = {"thread": m["thread_ok"], "creep": m["creep_ok"], "antenna": m["antenna_ok"], "finish": m["finish_ok"]}
    for v in cols.values():
        assert v in OK, v
    geometry = wall(c) >= c["design"]["min_wall_mm"]
    fails = [k for k, v in cols.items() if v == "fail"] + ([] if geometry else ["wall"])
    marginal = [k for k, v in cols.items() if v == "marginal"]
    verdict = "fail" if fails else ("marginal" if marginal else "pass")
    return {"key": m["key"], "name": m["name"], "wall_mm": round(wall(c), 2),
            "strip_n": round(strip_force(c, m, length)), "matched_mm": round(matched_length(c, m), 1),
            "torque_nm": round(assembly_torque(c, m, length), 3), "modulus_mpa": m["modulus_mpa"],
            "hdt_c": m["hdt_c"], "cols": cols, "fails": fails, "marginal": marginal, "verdict": verdict, "m": m}


def rank(rows):
    """Pass before marginal before fail; then the thread's strip force (the joint's margin), highest first."""
    order = {"pass": 0, "marginal": 1, "fail": 2}
    return sorted(rows, key=lambda r: (order[r["verdict"]], -r["strip_n"]))


def screw_limit_torque(c):
    """N m: the torque at which the screw itself reaches its proof load."""
    return c["design"]["nut_factor"] * proof_load(c) * c["screw"]["d_mm"] / 1000


def joint(c, o):
    """One screw-joint option against the hand torque, the 3x margin over the specified torque, re-use, the display
    stack and sourcing. The joint's strength is its weakest element: the frame's thread, the nut, or the screw."""
    j, d, k = c["joint"], c["design"], c["screw"]["d_mm"]
    frame = next(m for m in c["material"] if m["key"] == j["frame_material"])
    spec = d["nut_factor"] * j["clamp_n"] * k / 1000
    weakest, strength = "screw", screw_limit_torque(c)
    wall_ok = True
    if o["thread"] == "plastic":
        f = d["shear_over_yield"] * frame["yield_mpa"] * math.pi * k * o["engagement_mm"] * o["shear_area_factor"]
        t = d["nut_factor"] * f * k / 1000
        if t < strength:
            weakest, strength = "frame thread", t
    elif o["thread"] == "metal":
        t = d["nut_factor"] * o["nut_proof_stress_mpa"] * c["screw"]["stress_area_mm2"] * k / 1000
        if t < strength:
            weakest, strength = "nut", t
    elif o["thread"] == "insert":
        wall_ok = (c["boss"]["od_mm"] - o["insert_hole_mm"]) / 2 >= d["min_wall_mm"]
    checks = {
        "wall": wall_ok,
        "hand": strength >= j["hand_torque_nm"],
        "margin": strength / spec >= j["margin_target"],
        "reuse": o["reuse_ok"] != "fail",
        "stack": o["frame_depth_mm"] <= j["stack_allowance_mm"],
        "sourcing": o["sourcing_ok"] != "fail",
    }
    fails = [n for n, ok in checks.items() if not ok]
    marginal = [n for n in ("reuse", "sourcing") if o[n + "_ok"] == "marginal"]
    verdict = "fail" if fails else ("marginal" if marginal else "pass")
    return {"key": o["key"], "name": o["name"], "strength_nm": round(strength, 3), "weakest": weakest,
            "spec_nm": round(spec, 3), "margin": round(strength / spec, 1), "checks": checks, "fails": fails,
            "marginal": marginal, "verdict": verdict, "o": o}


def joint_report(c):
    j = c["joint"]
    order = {"pass": 0, "marginal": 1, "fail": 2}
    rows = sorted((joint(c, o) for o in c["option"]), key=lambda r: (order[r["verdict"]], -r["strength_nm"]))
    out = ["## The screw joint", "",
           "The frame is %s. Each anchor needs %d N of clamp, so the specified torque is %.3f N m (T = K F d). A "
           "repairer's precision screwdriver is taken to apply %.2f N m to an M2 screw (**UNVERIFIED**). A joint "
           "passes when its weakest element survives that hand torque, when it carries at least %.0f x the specified "
           "torque, when it takes 10 re-uses, and when the frame above the seat stays within %.1f mm. The screw "
           "itself reaches its proof load at %.3f N m." % (
               j["frame_material"].upper(), j["clamp_n"], joint(c, c["option"][0])["spec_nm"], j["hand_torque_nm"],
               j["margin_target"], j["stack_allowance_mm"], screw_limit_torque(c)), "",
           "| Option | Fails first | At (N m) | Margin over the specified torque | Hand torque | Re-use | Frame above "
           "the seat (mm) | Sourcing | Verdict | Why |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        o = r["o"]
        why = "; ".join(r["fails"] + ["%s marginal" % m for m in r["marginal"]]) or "-"
        out.append("| %s | %s | %.3f | %.1f x | %s | %s | %.1f | %s | %s | %s |" % (
            o["name"], r["weakest"] if r["checks"]["wall"] else "- (wall)", r["strength_nm"], r["margin"],
            "survives" if r["checks"]["hand"] else "strips", o["reuse"], o["frame_depth_mm"], o["sourcing"],
            r["verdict"], why))
    out += ["", "| Option | Prototype (low scale) | Production (high scale) |", "|---|---|---|"]
    for r in rows:
        out.append("| %s | %s | %s |" % (r["o"]["name"], r["o"]["dfm_low"], r["o"]["dfm_high"]))
    out += ["", "**Chosen joint:** %s." % rows[0]["name"], ""]
    return out, rows


def report(c):
    rows = rank([evaluate(c, m) for m in c["material"]])
    d, b = c["design"], c["boss"]
    out = ["<!-- @generated by study.py; do not edit -->", "",
           "# Touch faceplate frame: the material", "",
           "Anchors: an M2 x 0.4 machine screw from the back into a %.1f mm bore in a %.1f mm standoff: wall %.2f mm "
           "(least %.1f mm). Engagement %.1f mm (the standoff gives %.1f mm; the frame the rest). The screw's proof "
           "load (A2-70) is %.0f N. Every material value is **UNVERIFIED** (no data sheet read)." % (
               b["bore_mm"], b["od_mm"], wall(c), d["min_wall_mm"], d["min_engagement_mm"],
               b["standoff_engagement_mm"], proof_load(c)), "",
           "| Candidate | Wall (mm) | Strip at %.1f mm (N) | Engagement to match the screw (mm) | Assembly torque "
           "(N m) | Modulus (MPa) | HDT 1.8 MPa (°C) | Thread | Creep | Antenna | Finish | Verdict | Why |" %
           d["min_engagement_mm"],
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        why = "; ".join(("%s: %s" % (k, r["m"][k if k != "antenna" else "antenna"])) for k in r["fails"]
                        if k != "wall") or "; ".join("%s: %s" % (k, r["m"][k]) for k in r["marginal"]) or "-"
        out.append("| %s | %.2f | %d | %.1f | %.3f | %d | %d | %s | %s | %s | %s | %s | %s |" % (
            r["name"], r["wall_mm"], r["strip_n"], r["matched_mm"], r["torque_nm"], r["modulus_mpa"], r["hdt_c"],
            r["cols"]["thread"], r["cols"]["creep"], r["cols"]["antenna"], r["cols"]["finish"], r["verdict"], why))
    out += ["", "| Candidate | Prototype (low scale) | Production (high scale) |", "|---|---|---|"]
    for r in rows:
        out.append("| %s | %s | %s |" % (r["name"], r["m"]["dfm_low"], r["m"]["dfm_high"]))
    best = rows[0]
    out += ["", "**Chosen frame:** %s (%s). The columns above rate a thread tapped in the frame itself, the joint "
            "first decided; none of the PC-family threads reaches the screw's proof load within the anchors' room "
            "(%.1f mm of engagement against %.1f mm), so the joint below puts the thread in a metal nut." % (
                best["name"], best["verdict"], best["matched_mm"], d["min_engagement_mm"]), ""]
    out += joint_report(c)[0]
    return "\n".join(out), rows


def main(argv):
    if set(argv) - {"--check"}:
        raise SystemExit(__doc__)
    text, _ = report(load())
    if "--check" in argv:
        have = open(RESULTS).read() if os.path.exists(RESULTS) else ""
        if have != text:
            print("study: %s is not what the inputs give: python3 %s" % (RESULTS, __file__))
            return 1
        return 0
    with open(RESULTS, "w") as f:
        f.write(text)
    print("study: %s written" % RESULTS)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
