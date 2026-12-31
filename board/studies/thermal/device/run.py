# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""The T1's whole-device steady-state thermal model (README): every scenario of model.toml in both poses, and the
largest sustained dissipation that keeps the hottest accessible face within IEC 62368-1 TS1.

For each scenario and pose: the node temperatures, the hottest accessible face (front, back cover when it is
accessible, shell), the air at the RK809 (the mean of the board and the pocket floor: the back components' air gap,
still air with a linear profile), and pass when the hottest face stays at least the margin under TS1. Then, per pose,
the budget: the factor on the T1-083 scenario's sources that brings the hottest face to TS1 less the margin, the
dissipation it allows, and the air at the RK809 there (the internal air temperature a governed device reaches).

Usage: python3 run.py [--json]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import network  # noqa: E402

POSES = ("held", "table")
FACES = {"held": ("front", "cover", "shell"), "table": ("front", "shell")}


def evaluate(thermal, env, core, model, scenario, pose):
    net, _ = network.network(env, core, model, scenario, pose)
    r = thermal.solve(net)
    t = r["t_c"]
    face = max(FACES[pose], key=lambda n: t[n])
    limit = model["limit"]["ts1_c"] - model["limit"]["margin_c"]
    total = sum(s["w"] for s in net["sources"])
    return {"scenario": scenario["id"], "pose": pose, "w": round(total, 3),
            "t_c": {k: round(v, 2) for k, v in t.items() if k != "ambient"},
            "hottest_face": face, "hottest_face_c": round(t[face], 2),
            "air_rk809_c": round((t["board"] + t["floor"]) / 2.0, 2),
            "limit_c": limit, "pass": t[face] <= limit}


def budget(thermal, env, core, model, pose, scenario_id="t1-083"):
    sc = next(s for s in model["scenario"] if s["id"] == scenario_id)
    net, _ = network.network(env, core, model, sc, pose)
    limit = model["limit"]["ts1_c"] - model["limit"]["margin_c"]
    best = None
    for face in FACES[pose]:
        f, r = thermal.power_for(net, face, limit)
        if best is None or f < best[0]:
            best = (f, r, face)
    f, r, face = best
    t = r["t_c"]
    total = sum(s["w"] for s in net["sources"])
    return {"budget": scenario_id, "pose": pose, "factor": round(f, 4), "w": round(f * total, 3),
            "w_full": round(total, 3), "limiting_face": face,
            "air_rk809_c": round((t["board"] + t["floor"]) / 2.0, 2), "board_c": round(t["board"], 2),
            "floor_c": round(t["floor"], 2), "battery_c": round(t["battery"], 2)}


# The governor's inputs (product ADR 0010): the node each on-board sensor reads. The board NTC (BOM line 48) is pressed
# against the pocket floor; the pack NTC (on the BQ25798 TS) sits in the pack; the RK3566's TSADC reads the SoC die,
# at or above the board node.
SENSORS = (("board-ntc", "floor_c"), ("pack-ntc", "battery_c"), ("soc-tsadc", "board_c"))


def governor(thermal, env, core, model):
    """Each sensor's reading when the hottest accessible face reaches TS1 less the margin under the T1-083 sources
    scaled down together: the lowest over both poses and the sweep is the threshold at which the governor must hold
    the sustained dissipation (it then reads no higher anywhere in the range), the highest shows the spread."""
    cases = []
    for pose in POSES:
        cases.append(budget(thermal, env, core, model, pose))
        for table, key, factors in SWEEP:
            for f in factors:
                m = {k: dict(v) if isinstance(v, dict) else v for k, v in model.items()}
                m[table][key] = model[table][key] * f
                cases.append(budget(thermal, env, core, m, pose))
    out = {"governor": "t1-083", "w_hold": min(c["w"] for c in cases)}
    for name, key in SENSORS:
        out[name] = {"threshold_c": min(c[key] for c in cases), "max_c": max(c[key] for c in cases)}
    return out


# The UNVERIFIED inputs and the range each is swept over (a factor on the value, or the value itself).
SWEEP = [("material", "display_k_w_mk", (0.5, 2.0)), ("material", "foam_k_w_mk", (0.5, 2.0)),
         ("material", "pc_k_w_mk", (0.5, 2.0)), ("geometry", "foam_mm", (0.5, 2.0)),
         ("material", "floor_k_w_mk", (0.8, 1.2)), ("geometry", "floor_contact_gap_mm", (0.5, 3.0)),
         ("material", "emissivity", (0.8 / 0.9, 0.95 / 0.9))]


def sensitivity(thermal, env, core, model):
    """The budget in each pose with each UNVERIFIED input at the ends of its range: the lowest dissipation and the
    highest air at the RK809 over the sweep."""
    out = []
    for pose in POSES:
        lo_w, hi_air, worst = None, None, {}
        for table, key, factors in SWEEP:
            for f in factors:
                m = {k: dict(v) if isinstance(v, dict) else v for k, v in model.items()}
                m[table][key] = model[table][key] * f
                b = budget(thermal, env, core, m, pose)
                if lo_w is None or b["w"] < lo_w:
                    lo_w, worst["w"] = b["w"], "%s x %.2f" % (key, f)
                if hi_air is None or b["air_rk809_c"] > hi_air:
                    hi_air, worst["air"] = b["air_rk809_c"], "%s x %.2f" % (key, f)
        out.append({"sensitivity": "t1-083", "pose": pose, "w_min": lo_w, "w_min_at": worst["w"],
                    "air_rk809_max_c": hi_air, "air_max_at": worst["air"]})
    return out


def isothermal_bound(thermal, env, core, model, scenario_id="t1-083"):
    """The best any internal design could do: every outer face at one temperature (perfect spreading), held in still
    air. The face temperature the T1-083 dissipation needs, and the dissipation TS1 less the margin allows."""
    sc = next(s for s in model["scenario"] if s["id"] == scenario_id)
    total = sum(float(sc.get(n, 0.0)) for n in ("board", "battery", "display"))
    _, gm = network.network(env, core, model, sc, "held")
    eps, amb = model["material"]["emissivity"], model["ambient"]["t_c"]
    faces = [(gm["outer_front"] + gm["outer_back"], gm["height"]), (gm["outer_sides"] + gm["rims"], gm["height"])]

    def q(t):
        return sum((thermal.h_natural(t, amb, "vertical", l * network.MM) + thermal.h_radiation(t, amb, eps)) * a
                   * network.MM2 * (t - amb) for a, l in faces)
    lo, hi = amb, amb + 200.0
    while hi - lo > 1e-4:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if q(mid) < total else (lo, mid)
    limit = model["limit"]["ts1_c"] - model["limit"]["margin_c"]
    return {"bound": scenario_id, "w_full": round(total, 3), "face_c": round(lo, 2), "w_at_limit": round(q(limit), 3)}


def rows():
    thermal = network.engine()
    env, core, model = network.inputs()
    out = [evaluate(thermal, env, core, model, sc, pose) for sc in model["scenario"] for pose in POSES]
    out += [budget(thermal, env, core, model, pose) for pose in POSES]
    out += sensitivity(thermal, env, core, model)
    out.append(isothermal_bound(thermal, env, core, model))
    out.append(governor(thermal, env, core, model))
    return out


def main(argv):
    for row in rows():
        if "--json" in argv:
            print(json.dumps(row, sort_keys=True))
        elif "governor" in row:
            print("governor  hold %.2f W; at TS1 less margin the sensors read at least: %s" % (row["w_hold"], ", ".join(
                "%s %.1f C (up to %.1f)" % (n, row[n]["threshold_c"], row[n]["max_c"]) for n, _ in SENSORS)))
        elif "bound" in row:
            print("bound  perfect spreading, held: %.2f W puts every face at %.1f C; TS1 less margin allows %.2f W" % (
                row["w_full"], row["face_c"], row["w_at_limit"]))
        elif "sensitivity" in row:
            print("sweep  %-6s budget down to %.2f W (%s); air at the RK809 up to %.1f C (%s)" % (
                row["pose"], row["w_min"], row["w_min_at"], row["air_rk809_max_c"], row["air_max_at"]))
        elif "budget" in row:
            print("budget %-6s TS1 less margin on the %s at %.2f W (%.0f %% of the %.2f W worst case); air at the "
                  "RK809 %.1f C, board %.1f C" % (row["pose"], row["limiting_face"], row["w"], 100 * row["factor"],
                                                   row["w_full"], row["air_rk809_c"], row["board_c"]))
        else:
            print("%-20s %-6s %5.2f W  hottest %-6s %5.1f C (limit %.0f)  air at RK809 %5.1f C  board %5.1f C  %s" % (
                row["scenario"], row["pose"], row["w"], row["hottest_face"], row["hottest_face_c"], row["limit_c"],
                row["air_rk809_c"], row["t_c"]["board"], "PASS" if row["pass"] else "FAIL"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
