# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""Size the hardware thermal backstop (board ADR 0037, README): a TLV7041 open-drain comparator on a board NTC.

The circuit: Rtop from vcc to the NTC node (IN-), the NTC to ground; the reference R1 from vcc to IN+, R2 to ground,
Rh from IN+ to OUT; OUT pulled up to vcc (THERM_TRIP, high when tripped). Cool, the NTC node sits above the
reference and OUT sinks (low); as the board warms the node falls below the reference (lowered by Rh while OUT is
low) and OUT releases: the trip. OUT high lifts the reference through Rh and the pull-up: the release comes only
when the board cools by the hysteresis.

The trip window comes from the device thermal model (../device): above the board node's reading when the face sits
at TS1 less the margin in the hottest pose, at or below its reading when the face reaches TS1 in the coolest pose.
The search tries every E96 triple (Rtop, R1, R2) and E96 Rh, keeps the candidates whose worst-case trip (NTC R25 and
B, resistors, the comparator's offset and internal hysteresis at their extremes) stays inside the window, and ranks
them by margin. Usage: python3 run.py [--json]
"""
import itertools
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEVICE = os.path.join(HERE, "..", "device")
T0 = 298.15

E96 = [1.00, 1.02, 1.05, 1.07, 1.10, 1.13, 1.15, 1.18, 1.21, 1.24, 1.27, 1.30, 1.33, 1.37, 1.40, 1.43, 1.47, 1.50,
       1.54, 1.58, 1.62, 1.65, 1.69, 1.74, 1.78, 1.82, 1.87, 1.91, 1.96, 2.00, 2.05, 2.10, 2.15, 2.21, 2.26, 2.32,
       2.37, 2.43, 2.49, 2.55, 2.61, 2.67, 2.74, 2.80, 2.87, 2.94, 3.01, 3.09, 3.16, 3.24, 3.32, 3.40, 3.48, 3.57,
       3.65, 3.74, 3.83, 3.92, 4.02, 4.12, 4.22, 4.32, 4.42, 4.53, 4.64, 4.75, 4.87, 4.99, 5.11, 5.23, 5.36, 5.49,
       5.62, 5.76, 5.90, 6.04, 6.19, 6.34, 6.49, 6.65, 6.81, 6.98, 7.15, 7.32, 7.50, 7.68, 7.87, 8.06, 8.25, 8.45,
       8.66, 8.87, 9.09, 9.31, 9.53, 9.76]


def load(path=os.path.join(HERE, "backstop.toml")):
    import tomllib
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def e96(lo, hi):
    out, dec = [], 1.0
    while dec <= hi:
        out += [round(v * dec, 6) for v in E96 if lo <= v * dec <= hi]
        dec *= 10
    return out


def ntc_r(t_c, r25, b):
    return r25 * math.exp(b * (1.0 / (t_c + 273.15) - 1.0 / T0))


def ntc_t(r, r25, b):
    return 1.0 / (1.0 / T0 + math.log(r / r25) / b) - 273.15


def par(a, b):
    return a * b / (a + b)


def thresholds(c, rtop, r1, r2, rh, d=None):
    """Trip and release temperatures (°C). d: deviations {r25, b, rtop, r1, r2, rh, vos, hys} as fractions or volts."""
    d = d or {}
    v = c["supply"]["vcc_v"]
    r25 = c["ntc"]["r25_ohm"] * (1 + d.get("r25", 0))
    b = c["ntc"]["b_k"] * (1 + d.get("b", 0))
    rtop, r1, r2, rh = (x * (1 + d.get(k, 0)) for x, k in ((rtop, "rtop"), (r1, "r1"), (r2, "r2"), (rh, "rh")))
    rpu = c["comparator"]["pullup_ohm"]
    vref_lo = v * par(r2, rh) / (r1 + par(r2, rh)) - d.get("hys", 0) / 2 + d.get("vos", 0)    # OUT low
    vref_hi = v * r2 / (r2 + par(r1, rh + rpu)) + d.get("hys", 0) / 2 + d.get("vos", 0)       # OUT high

    def t_at(vn):          # the NTC node at vn: Rntc = Rtop vn / (v - vn)
        return ntc_t(rtop * vn / (v - vn), r25, b)
    return t_at(vref_lo), t_at(vref_hi)


def corners(c):
    rt, nt, cm = c["resistors"]["tol"], c["ntc"], c["comparator"]
    axes = [("r25", (-nt["r25_tol"], nt["r25_tol"])), ("b", (-nt["b_tol"], nt["b_tol"]))]
    axes += [(k, (-rt[k], rt[k])) for k in ("rtop", "r1", "r2", "rh")]
    axes += [
            ("vos", (-cm["offset_v"], cm["offset_v"])), ("hys", tuple(cm["hysteresis_v"]))]
    for combo in itertools.product(*(vals for _, vals in axes)):
        yield dict(zip((k for k, _ in axes), combo))


def window(c=None, governor_margin=None):
    """The trip window from the device model: (lowest allowed, highest allowed) board-node temperature, °C, with the
    governor holding the face governor_margin under TS1 (the model's margin when None)."""
    sys.path.insert(0, DEVICE)
    import importlib.util
    spec = importlib.util.spec_from_file_location("device_run", os.path.join(DEVICE, "run.py"))
    dev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dev)
    import network
    th = network.engine()
    env, core, model = network.inputs()
    ts1 = model["limit"]["ts1_c"]
    gm = model["limit"]["margin_c"] if governor_margin is None else governor_margin
    at = {}
    for margin in (gm, 0.0):
        for pose in dev.POSES:
            m = {k: dict(v) if isinstance(v, dict) else v for k, v in model.items()}
            m["limit"]["margin_c"] = margin
            at[(margin, pose)] = dev.budget(th, env, core, m, pose)["board_c"]
    gov = max(at[(gm, p)] for p in dev.POSES)
    ts1_min = min(at[(0.0, p)] for p in dev.POSES)
    return {"governor_margin_c": gm, "governed_max_c": gov, "ts1_min_c": ts1_min, "ts1_c": ts1, "readings": {"%s@%g" % (p, ts1 - mg): t
                                                                                  for (mg, p), t in at.items()}}


def search(c, win, top=8):
    lo, hi = win["governed_max_c"], win["ts1_min_c"]
    mid = (lo + hi) / 2
    rel = c["target"]["release_below_trip_c"]
    rntc = ntc_r(mid, c["ntc"]["r25_ohm"], c["ntc"]["b_k"])
    cands = []
    rtops = [r for r in e96(rntc * 0.7, rntc * 1.4)]
    refs = e96(c["resistors"]["min_ref_ohm"], 1e6)
    rhs = e96(c["resistors"]["min_hyst_ohm"], 1e7)
    for rtop in rtops:
        for r1 in refs:
            # R2 for the reference at the window's middle with OUT low, then its E96 neighbours
            v = c["supply"]["vcc_v"]
            vn = v * rntc / (rntc + rtop)
            for rh in rhs[::4]:
                # solve R2 || Rh from vref_lo = vn: (R2||Rh) = R1 vn / (v - vn)
                p = r1 * vn / (v - vn)
                if p >= rh:
                    continue
                r2x = p * rh / (rh - p)
                for r2 in [x for x in refs if 0.97 * r2x <= x <= 1.03 * r2x]:
                    trip, release = thresholds(c, rtop, r1, r2, rh)
                    if abs(trip - mid) > 0.6 or abs((trip - release) - rel) > 1.5:
                        continue
                    ts = [thresholds(c, rtop, r1, r2, rh, d) for d in corners(c)]
                    tmin, tmax = min(t[0] for t in ts), max(t[0] for t in ts)
                    rmin = min(t[1] for t in ts)
                    margin = min(tmin - lo, hi - tmax)
                    i_ua = 1e6 * v * (1 / (rntc + rtop) + 1 / (r1 + r2))
                    cands.append({"rtop": rtop, "r1": r1, "r2": r2, "rh": rh, "trip_c": round(trip, 2),
                                  "release_c": round(release, 2), "trip_min_c": round(tmin, 2),
                                  "trip_max_c": round(tmax, 2), "release_min_c": round(rmin, 2),
                                  "margin_c": round(margin, 2), "pass": margin >= 0, "draw_ua": round(i_ua, 1)})
    cands.sort(key=lambda x: (-x["pass"], -x["margin_c"], x["draw_ua"]))
    return cands[:top]


def evaluate(c, win):
    """The chosen values against the window: nominal trip and release, their worst cases, the margin."""
    k = c["chosen"]
    args = (k["rtop_ohm"], k["r1_ohm"], k["r2_ohm"], k["rh_ohm"])
    trip, release = thresholds(c, *args)
    ts = [thresholds(c, *args, d) for d in corners(c)]
    tmin, tmax = min(t[0] for t in ts), max(t[0] for t in ts)
    margin = min(tmin - win["governed_max_c"], win["ts1_min_c"] - tmax)
    v = c["supply"]["vcc_v"]
    draw = 1e6 * v * (1 / (c["ntc"]["r25_ohm"] + k["rtop_ohm"]) + 1 / (k["r1_ohm"] + k["r2_ohm"]))
    return {"chosen": True, "trip_c": round(trip, 2), "release_c": round(release, 2), "trip_min_c": round(tmin, 2),
            "trip_max_c": round(tmax, 2), "release_max_c": round(max(t[1] for t in ts), 2),
            "release_min_c": round(min(t[1] for t in ts), 2), "margin_c": round(margin, 2), "pass": margin >= 0,
            "draw_25c_ua": round(draw, 1)}


def ntc_sensitivity(c, win, b_tols=(0.01, 0.015, 0.02, 0.03, 0.04)):
    """The chosen values' margin as the NTC's B25/50 tolerance widens: the NTC's datasheet values are UNVERIFIED, so
    this says how wide a tolerance the chosen set still covers."""
    out = []
    for bt in b_tols:
        cc = dict(c, ntc=dict(c["ntc"], b_tol=bt))
        e = evaluate(cc, win)
        out.append({"b_tol": bt, "trip_min_c": e["trip_min_c"], "trip_max_c": e["trip_max_c"],
                    "margin_c": e["margin_c"], "pass": e["pass"]})
    return out


def rows(search_all=True):
    c = load()
    out = []
    for gm in c["target"]["governor_margins_c"]:
        win = window(c, gm)
        chosen = gm == c["target"]["governor_margin_c"]
        out.append({"window": win, "candidates": search(c, win) if search_all else [], "chosen": chosen,
                    "evaluation": evaluate(c, win) if chosen else None,
                    "ntc_sensitivity": ntc_sensitivity(c, win) if chosen else None})
    return out


def main(argv):
    rs = rows()
    if "--json" in argv:
        print(json.dumps(rs, indent=1, sort_keys=True))
        return 0
    for r in rs:
        w = r["window"]
        print("%sgovernor at TS1 - %.0f C: trip above %.2f C (board at the governed limit, hottest pose), at or below "
              "%.2f C (board with the face at TS1 %.0f C, coolest pose)" % (
                  "* " if r["chosen"] else "  ", w["governor_margin_c"], w["governed_max_c"], w["ts1_min_c"],
                  w["ts1_c"]))
        for k in r["candidates"]:
            print("    Rtop %6.0f  R1 %7.0f  R2 %7.0f  Rh %8.0f | trip %.2f C (%.2f..%.2f)  release %.2f C (min %.2f)"
                  " | margin %+.2f C  %s  %.0f uA" % (k["rtop"], k["r1"], k["r2"], k["rh"], k["trip_c"],
                                                   k["trip_min_c"], k["trip_max_c"], k["release_c"],
                                                   k["release_min_c"], k["margin_c"],
                                                   "PASS" if k["pass"] else "FAIL", k["draw_ua"]))
        e = r["evaluation"]
        if e:
            print("    chosen: trip %.2f C (%.2f..%.2f), release %.2f C (%.2f..%.2f), margin %+.2f C, %s, %.1f uA at 25 C"
                  % (e["trip_c"], e["trip_min_c"], e["trip_max_c"], e["release_c"], e["release_min_c"],
                     e["release_max_c"], e["margin_c"], "PASS" if e["pass"] else "FAIL", e["draw_25c_ua"]))
            for s in r["ntc_sensitivity"]:
                print("    NTC B25/50 +-%.1f %%: trip %.2f..%.2f C, margin %+.2f C, %s" % (
                    100 * s["b_tol"], s["trip_min_c"], s["trip_max_c"], s["margin_c"], "PASS" if s["pass"] else "FAIL"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
