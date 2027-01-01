# SPDX-FileCopyrightText: 2027 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""What locates the faceplate in plane: for each option of inputs.toml and each scale, the worst-case and
root-sum-square error of the faceplate's visible edge against the walls (the visible gap) and of the display's active
area against the body's centre, with each option's verdict and the one chosen (README).

Usage: python3 run.py [--check]   (--check: results.md is current)
"""
import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
INPUTS = os.path.join(HERE, "inputs.toml")
RESULTS = os.path.join(HERE, "results.md")


def _r(v):
    return round(v + 0.0, 3)


def load():
    with open(INPUTS, "rb") as fh:
        return tomllib.load(fh)


def feature(proc, length):
    """A moulded or machined feature's position tolerance at a distance from its datum."""
    f = proc["feature_mm"]
    return f if isinstance(f, (int, float)) else f[0] + f[1] * length


def edge_points(c):
    """The faceplate's visible edge where it meets each wall: near each corner and at the middle, with the axis the
    gap is measured along (0 across the side walls, 1 across the end walls)."""
    x0, y0, x1, y1 = c["body"]["cavity_mm"]
    pts = [((x, y), 0) for x in (x0, x1) for y in (y0 + 6, 0.0, y1 - 6)]
    pts += [((x, y), 1) for y in (y0, y1) for x in (x0 + 6, 0.0, x1 - 6)]
    return pts


def aa_centre(c):
    d = c["display"]
    m = d["aa_margins_mm"]
    return (d["centre_mm"][0], d["centre_mm"][1] + (m["bottom"] - m["top"]) / 2)


def chain(c, o, proc):
    """The option's locators: (a, span, (t, c2), (e_a worst, e_a rss), (e_b worst, e_b rss))."""
    if o["kind"] == "sleeves":
        b = c["board"]
        a, q = b["anchors"][o["a_hole"]], b["anchors"][o["b_hole"]]
        t = (b["anchor_hole_mm"] - o["spigot_mm"] + proc["board_hole_tol_mm"] + proc["turned_mm"]) / 2
        span = math.hypot(q[0] - a[0], q[1] - a[1])
        sleeve = feature(proc, math.hypot(*a))               # the sleeve's place in the frame
        ea = b["anchor_offset_mm"][o["a_hole"]]
        eb = b["anchor_offset_mm"][o["b_hole"]]
        return a, span, (t, t), (ea[0] + sleeve, math.hypot(ea[1], sleeve)), (eb[0] + sleeve, math.hypot(eb[1], sleeve))
    a, q = o["a_mm"], o["b_mm"]
    span = math.hypot(q[0] - a[0], q[1] - a[1])
    if o["locator"] == "pin":
        t = feature(proc, 3.0) + proc["pin_tol_mm"]           # the frame's hole on a ground pin
    else:
        t = 2 * feature(proc, 3.0)                            # a moulded post or tab in a moulded hole or groove
    ea, eb = feature(proc, math.hypot(*a)), feature(proc, math.hypot(*q))
    return a, span, (t, t), (ea, ea), (eb, eb)


def offset(c, o, proc, p, axis, wall=True):
    """(worst, rss) of the faceplate at point p along axis (0 x, 1 y), from its locators, its frame and (wall) the
    wall's own place. The locators' errors act as a rigid body's: across the line a-b, A at a (t + e_a) and B at b
    (c2 + e_b), interpolated along the line, (1 - s) A + s B; along it, a's alone (t + e_a), plus the rotation
    (B - A) / span times the point's distance from the line."""
    if o["kind"] == "fit":
        return fit_offset(c, o, proc, p, axis, wall)
    a, span, (t, c2), ea, eb = chain(c, o, proc)
    q = o["b_mm"] if "b_mm" in o else c["board"]["anchors"][o["b_hole"]]
    u = ((q[0] - a[0]) / span, (q[1] - a[1]) / span)          # along the line
    v = (-u[1], u[0])                                         # across it
    d = (p[0] - a[0], p[1] - a[1])
    s, n = (d[0] * u[0] + d[1] * u[1]) / span, d[0] * v[0] + d[1] * v[1]
    A, B = (t + ea[0], ea[1] if t == 0 else math.hypot(t, ea[1])), (c2 + eb[0], math.hypot(c2, eb[1]))
    L, ref = A, a
    if "c_mm" in o:                 # a third locator takes the direction along the line (grooves: a and b take x)
        ref = o["c_mm"]
        ec = feature(proc, math.hypot(*ref))
        L = (t + ec, math.hypot(t, ec))
        n = (p[0] - ref[0]) * v[0] + (p[1] - ref[1]) * v[1]
    across_w = abs(1 - s) * A[0] + abs(s) * B[0]
    across_s = math.hypot((1 - s) * A[1], s * B[1])
    along_w = L[0] + abs(n) * (A[0] + B[0]) / span
    along_s = math.hypot(L[1], abs(n) * math.hypot(A[1], B[1]) / span)
    g = (1.0, 0.0) if axis == 0 else (0.0, 1.0)
    ku, kv = abs(u[0] * g[0] + u[1] * g[1]), abs(v[0] * g[0] + v[1] * g[1])
    # the frame from the locator that sets this axis to the point: across the line the nearer of a and b, along it
    # the along-line locator
    near = min((a, q), key=lambda m: math.hypot(p[0] - m[0], p[1] - m[1]))
    frm = near if kv >= ku else ref
    frame = feature(proc, math.hypot(p[0] - frm[0], p[1] - frm[1]))
    w = feature(proc, abs(p[axis])) if wall else 0.0
    return (kv * across_w + ku * along_w + frame + w,
            math.sqrt((kv * across_s) ** 2 + (ku * along_s) ** 2 + frame ** 2 + w ** 2))


def pad_sites(c, o):
    """Each pad's (x, y) on its wall's inner face and the axis it sets (0: the side walls set x, 1: the end walls y)."""
    x0, y0, x1, y1 = c["body"]["cavity_mm"]
    at = {"left": lambda v: ((x0, v), 0), "right": lambda v: ((x1, v), 0),
          "top": lambda v: ((v, y1), 1), "bottom": lambda v: ((v, y0), 1)}
    return [at[s["wall"]](s["at"]) for s in o["pads"]]


def fit_clearance(c, o, proc, axis):
    """Across a pair of opposite pads (worst, rss): the fit's nominal plus the cavity's width, both pads' heights and
    the frame's width between them."""
    x0, y0, x1, y1 = c["body"]["cavity_mm"]
    span = (x1 - x0) if axis == 0 else (y1 - y0)
    h = o["pad_mm"][1]
    t = [feature(proc, span), feature(proc, h), feature(proc, h), feature(proc, span - 2 * h)]
    return o["fit_mm"] + sum(t), o["fit_mm"] + math.sqrt(sum(v * v for v in t))


def fit_close(c, o, proc):
    """The fit's least clearance across any pair of opposite pads (worst, rss: the nominal less the sum, or the
    root-sum-square, of the cavity's width, both pads' heights and the frame's width); negative is interference."""
    x0, y0, x1, y1 = c["body"]["cavity_mm"]
    out = []
    for span in (x1 - x0, y1 - y0):
        h = o["pad_mm"][1]
        t = [feature(proc, span), feature(proc, h), feature(proc, h), feature(proc, span - 2 * h)]
        out.append((o["fit_mm"] - sum(t), o["fit_mm"] - math.sqrt(sum(v * v for v in t))))
    return min(v[0] for v in out), min(v[1] for v in out)


def land(o, deflection):
    """A compliant land (a cantilever along the frame's edge) bent by deflection (mm): (force N, strain) at its
    root, the whole deflection on one land (both lands of a pair share it: a bound)."""
    ld, e = o["land"], o["land_modulus_mpa"]
    i = (o["pad_z"][1] - o["pad_z"][0]) * ld["thickness_mm"] ** 3 / 12
    force = 3 * e * i * deflection / ld["length_mm"] ** 3
    return force, 1.5 * deflection * ld["thickness_mm"] / ld["length_mm"] ** 2


def fit_offset(c, o, proc, p, axis, wall=True):
    """(worst, rss) of a faceplate located by a fit between pads: it floats half the fit's clearance, turns by the side
    pads' clearance over their span, and adds its frame from the nearest pad setting this axis and the wall's place."""
    fw, fs = fit_clearance(c, o, proc, axis)
    sides = [m for m, ax in pad_sites(c, o) if ax == 0]
    span = max(m[1] for m in sides) - min(m[1] for m in sides)
    rw, rs = fit_clearance(c, o, proc, 0)
    lever = abs(p[1]) if axis == 0 else abs(p[0])
    near = min((m for m, ax in pad_sites(c, o) if ax == axis), key=lambda m: math.hypot(p[0] - m[0], p[1] - m[1]))
    frame = feature(proc, math.hypot(p[0] - near[0], p[1] - near[1]))
    w = feature(proc, abs(p[axis])) if wall else 0.0
    return (fw / 2 + rw / span * lever + frame + w,
            math.sqrt((fs / 2) ** 2 + (rs / span * lever) ** 2 + frame ** 2 + w ** 2))


def gap(c, o, proc):
    """The visible gap's half-spread each side (worst, rss), where it is worst, and whether the edge can touch."""
    if o["kind"] == "edge":
        x0, y0, x1, y1 = c["body"]["cavity_mm"]
        rows = []
        for axis, width in ((0, x1 - x0), (1, y1 - y0)):
            tol = 2 * feature(proc, width)                 # the opening's and the frame's width tolerances
            # the frame lies anywhere in its clearance: each side's gap runs from 0 to the whole clearance
            rows.append((tol, tol, axis))
        worst = max(rows)
        return {"worst": _r(worst[0]), "rss": _r(worst[1]), "at": "either wall (%s)" % ("x", "y")[worst[2]],
                "touches": True}
    best = None
    for p, axis in edge_points(c):
        w, s = offset(c, o, proc, p, axis)
        if best is None or w > best[0]:
            best = (w, s, p)
    return {"worst": _r(best[0]), "rss": _r(max(offset(c, o, proc, p, ax)[1] for p, ax in edge_points(c))),
            "at": "(%g, %g)" % best[2], "touches": False}


def internal(c, proc):
    """The display's own terms, the same for every option: its active area in the module and the module in the
    frame's pocket (pushed against its datum walls: their position only; floating: the module's outline too)."""
    d = c["display"]
    pocket = feature(proc, d["outline_mm"][1])                 # the pocket's walls (datum) or far walls (float)
    if d.get("in_pocket", "float") == "float":
        pocket += d["outline_tol_mm"]                          # the module's own outline floats it
    return d["aa_position_tol_mm"], pocket


def aa(c, o, proc):
    """The active area's centre against the body's centre (worst, rss), the larger axis."""
    aa_pos, pocket = internal(c, proc)
    p = aa_centre(c)
    out = []
    for axis in (0, 1):
        if o["kind"] == "edge":
            width = c["body"]["cavity_mm"][2 + axis] - c["body"]["cavity_mm"][axis]
            w = s = feature(proc, width)                      # half the fit's clearance: the frame's float
            w, s = w + feature(proc, abs(p[axis])), math.hypot(s, feature(proc, abs(p[axis])))
        else:
            w, s = offset(c, o, proc, p, axis)
        out.append((w + aa_pos + pocket, math.sqrt(s ** 2 + aa_pos ** 2 + pocket ** 2), s))
    w, s, loc = max(out)
    return {"worst": _r(w), "rss": _r(s), "location_rss": _r(loc)}


def verdict(c, o, proc):
    crit = c["criteria"]
    g, a = gap(c, o, proc), aa(c, o, proc)
    why = []
    if g["touches"]:
        why.append("the edge rests on a wall (no gap there)")
    if g["rss"] > crit["gap_band_rss_mm"] + 1e-9:
        why.append("gap spread %.3f > %.2f" % (g["rss"], crit["gap_band_rss_mm"]))
    if a["location_rss"] > crit["aa_location_rss_mm"] + 1e-9:
        why.append("the location moves the picture %.3f > %.2f" % (a["location_rss"], crit["aa_location_rss_mm"]))
    return g, a, why


def needed(c, o, proc):
    """The largest feature tolerance, held on every feature of the chain (the same +-x at any length), with which
    the option passes at this scale's other figures; None when none down to 0.01 does."""
    x = 0.2
    while x >= 0.01 - 1e-9:
        if not verdict(c, o, dict(proc, feature_mm=round(x, 3)))[2]:
            return round(x, 3)
        x -= 0.005
    return None


def grooves(c, o, proc):
    """The grooves' and tabs' sizes at the worst: a tab's tip against its groove's floor varies by the tab's shift
    normal to its wall plus the tab's reach and the groove's depth tolerances; it engages engage_min past that and
    keeps room_min to the floor. {shift, var, engage, depth, reach, wall_left, gap} in mm."""
    shift = max(offset(c, o, proc, tuple(m), ax)[0] for m, ax in ((o["a_mm"], 1), (o["b_mm"], 1), (o["c_mm"], 0)))
    var = shift + 2 * feature(proc, 1.0)
    g = gap(c, o, proc)["worst"] + c["criteria"]["min_gap_mm"]
    engage = var + o["engage_min_mm"]
    depth = engage + var + o["room_min_mm"]
    return {"shift": _r(shift), "var": _r(var), "engage": _r(engage), "depth": _r(depth), "reach": _r(g + engage),
            "wall_left": _r(c["wall"]["thickness_mm"] - depth), "gap": _r(g)}


def blocks_board(c, o):
    """Whether the option's locators stand over the board's outline above the board: the board goes in from the front
    after the core is prepared (the assembly sequence, step 6), so such a locator needs notches in the board."""
    if o.get("through_board") or "footprint_r_mm" not in o:
        return False
    x0, y0, x1, y1 = c["board"]["outline_mm"]
    r = o["footprint_r_mm"]
    return any(x0 - r < m[0] < x1 + r and y0 - r < m[1] < y1 + r for m in (o["a_mm"], o["b_mm"]))


def shock_force(c):
    """The bound on the faceplate's in-plane shock load (N): the faceplate zone full of glass at T1-093's 7M3."""
    s, (x0, y0, x1, y1) = c["shock"], c["body"]["cavity_mm"]
    grams = (x1 - x0) * (y1 - y0) * (s["zone_z"][1] - s["zone_z"][0]) * 1e-3 * s["density_g_cm3"]
    return grams * 1e-3 * s["accel_m_s2"]


def buildable(c, o, proc):
    """{check: (verdict, text)} for the board's insertion, the thinnest wall, the visible rim and the shock, at
    proc; verdict None where a check does not apply or is not computed."""
    s, wall = c["shock"], c["wall"]
    f = shock_force(c)
    out = {"insertion": (True, "nothing over the board's outline"), "wall": (True, "full wall"),
           "rim": (True, "nothing reaches the rim"), "shock": (None, o.get("shock_note", "not computed")),
           "fit": (None, "-")}
    if blocks_board(c, o):
        out["insertion"] = (False, "over the board's outline: a notch in the board at each")
    if o["kind"] == "fit":
        b = c["board"]
        m = b["edge_gap_mm"] - o["pad_mm"][1] - b["outline_tol_mm"] - feature(proc, o["pad_mm"][1])
        out["insertion"] = (m >= -1e-9, "the board passes the pads with %.3f at the worst" % m)
        k, (w, h) = c["clear"], o["pad_mm"]
        boxes = [[m[0] - w / 2, m[1] - h, m[0] + w / 2, m[1] + h] if ax == 1 else
                 [m[0] - h, m[1] - w / 2, m[0] + h, m[1] + w / 2] for m, ax in pad_sites(c, o)]
        least = min(max(f[0] - b[2], b[0] - f[2], f[1] - b[3], b[1] - f[3]) - k["flex_clearance_mm"]
                    for b in boxes for f in k["flex_parts_mm"])
        out["wall"] = (least >= -1e-9, "full wall; the pads %.2f clear of the flex's head and foot" % least)
        cw, cs = fit_close(c, o, proc)
        fw, sw = land(o, max(0.0, -cw))
        fb, sb = land(o, o["land"]["slot_mm"])
        lim = o["land_strain_max"]
        ok = -cw <= o["land"]["slot_mm"] + 1e-9 and sb <= lim + 1e-9
        out["fit"] = (ok, "the fit %.3f at the worst, %.3f at -3 sigma (RSS): a land bends %.3f, %.2f N, strain "
                          "%.2f %%; bottomed in its %.2f slot %.2f %% (limit %.1f %%)" % (
                              cw, cs, max(0.0, -cw), fw, 100 * sw, o["land"]["slot_mm"], 100 * sb, 100 * lim))
        area = o["pad_mm"][0] * (o["pad_z"][1] - o["pad_z"][0])
        sig = f / area
        out["shock"] = (sig <= s["yield_mpa"]["core"] / s["safety"] + 1e-9,
                        "a pad bearing %.0f N: %.0f MPa (limit %.0f)" % (f, sig, s["yield_mpa"]["core"] / s["safety"]))
    if "c_mm" in o:
        gv = grooves(c, o, proc)
        out["wall"] = (gv["wall_left"] >= wall["min_mm"] - 1e-9, "%.2f behind each groove (min %.1f)" % (
            gv["wall_left"], wall["min_mm"]))
        if o.get("open_front"):
            out["rim"] = (False, "the seam opens to %.2f over each groove at the front rim" % (gv["gap"] + gv["depth"]))
        lever = gv["gap"] + gv["engage"] / 2
        sig = f * lever / (o["tab_height_mm"] * o["tab_width_mm"] ** 2 / 6)
        out["shock"] = (sig <= s["yield_mpa"]["frame"] / s["safety"] + 1e-9,
                        "a tab bending under %.0f N: %.0f MPa (limit %.0f)" % (
                            f, sig, s["yield_mpa"]["frame"] / s["safety"]))
    if "post_d_mm" in o:
        sig = f * o["post_lever_mm"] / (math.pi * o["post_d_mm"] ** 3 / 32)
        out["shock"] = (sig <= s["yield_mpa"]["core"] / s["safety"] + 1e-9,
                        "a post bending under %.0f N: %.0f MPa (limit %.0f)" % (
                            f, sig, s["yield_mpa"]["core"] / s["safety"]))
    return out


def evaluate(c):
    crit = c["criteria"]
    res = []
    for o in c["option"]:
        row = {"key": o["key"], "name": o["name"], "parts": o["parts"], "board": o["board"], "case": o["case"],
               "faceplate": o["faceplate"], "board_change": o["board_change"], "scales": {}}
        if blocks_board(c, o):
            row["board_change"] = True
            row["board"] = ("its locators stand over the board's outline (%s), which enters from the front past them: "
                            "a notch in the board's edge at each" % ", ".join("(%g, %g)" % tuple(m) for m in
                                                                              (o["a_mm"], o["b_mm"])))
        x = needed(c, o, c["process"]["production"])
        row["build"] = buildable(c, o, dict(c["process"]["production"], feature_mm=x or 0.045))
        ok = True
        for scale, proc in c["process"].items():
            g, a, why = verdict(c, o, proc)
            row["scales"][scale] = {"gap": g, "aa": a, "nominal_gap_mm": _r(g["worst"] + crit["min_gap_mm"]),
                                    "pass": not why, "why": why, "needed_mm": needed(c, o, proc)}
            ok = ok and not why
        row["pass"] = ok
        res.append(row)
    # The choice: the options whose chain passes at a tolerance that can be held on a critical dimension
    # ([criteria] holdable_mm) at both scales; among them the fewest new parts, no board change, then the loosest
    # tolerance needed. The chosen option's critical dimensions are given that tolerance.
    floor = c["criteria"]["holdable_mm"] - 1e-9
    ok = [r for r in res if all((s["needed_mm"] or 0) >= floor for s in r["scales"].values())
          and all(v is not False for v, _ in r["build"].values())]
    chosen = min(ok, key=lambda r: (r["parts"], r["board_change"],
                                    -r["scales"]["production"]["needed_mm"])) if ok else None
    return res, chosen


def report(c, res, chosen):
    crit = c["criteria"]
    p = aa_centre(c)
    out = ["# Faceplate location: results", "",
           "Generated by `run.py` from `inputs.toml`; do not edit. mm, frame CASE-012.", "",
           "The visible gap: the faceplate's edge against the walls, its half-spread each side (the faceplate's "
           "in-plane error at its edge, its frame's and the wall's own). The picture: the active area's centre against "
           "the body's, in all and from the location alone. Pass: the edge never rests on a wall, the gap's spread "
           "(RSS) within ±%.2f and the location moving the picture (RSS) by at most ±%.2f (design choices, "
           "`[criteria]`). The nominal gap each option needs is its worst case plus "
           "%.2f, so the edge never touches." % (crit["gap_band_rss_mm"], crit["aa_location_rss_mm"],
                                                  crit["min_gap_mm"]),
           "",
           "| Option | Scale | Gap worst | Gap RSS | Where | Nominal gap | Picture worst | Picture RSS "
           "| From the location (RSS) "
           "| New parts | Result |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        for scale, s in r["scales"].items():
            out.append("| %s | %s | ±%.3f | ±%.3f | %s | %s | ±%.3f | ±%.3f | ±%.3f | %d | %s |" % (
                r["key"], scale, s["gap"]["worst"], s["gap"]["rss"], s["gap"]["at"],
                "—" if s["gap"]["touches"] else "%.2f" % s["nominal_gap_mm"], s["aa"]["worst"], s["aa"]["rss"],
                s["aa"]["location_rss"],
                r["parts"], "pass" if s["pass"] else "fail: " + "; ".join(s["why"])))
    out += ["", "## The tolerance each option needs", "",
            "The largest feature tolerance, the same ± on every feature of its chain whatever its length, with which "
            "the option passes (its other figures as the scale's); — when none down to ±0.01 does. An option is "
            "buildable when it needs no less than ±%.2f (`[criteria] holdable_mm`, UNVERIFIED)." %
            c["criteria"]["holdable_mm"], "",
            "| Option | Prototype | Production |", "|---|---|---|"]
    for r in res:
        out.append("| %s | %s | %s |" % (r["key"], *("—" if r["scales"][k]["needed_mm"] is None else
                                                       "±%.3f" % r["scales"][k]["needed_mm"]
                                                       for k in ("prototype", "production"))))
    out += ["", "## What each option takes to build", "",
            "At production with the tolerance it needs (±0.045 where it needs none): the board's insertion from the "
            "front past the locators, the thinnest wall (`[wall]`), the seam at the front rim, and the shock: the "
            "bound "
            "%.0f N (the faceplate zone full of glass at T1-093's 1 000 m/s², `[shock]`) on one locator, against the "
            "yield over %.1f (typical yields, UNVERIFIED); for a fit, its least clearance, worst and at -3 sigma "
            "(RSS), "
            "and what the compliant land it closes on takes." % (shock_force(c), c["shock"]["safety"]), "",
            "| Option | Insertion | Wall and clearances | Rim | Shock | Fit |", "|---|---|---|---|---|---|"]
    for r in res:
        out.append("| %s | %s |" % (r["key"], " | ".join(
            ("" if v is None else "pass: " if v else "fail: ") + text for v, text in
            (r["build"][k] for k in ("insertion", "wall", "rim", "shock", "fit")))))
    out += ["", "## What each option changes", "", "| Option | Board | Case | Faceplate |", "|---|---|---|---|"]
    out += ["| %s | %s | %s | %s |" % (r["name"], r["board"], r["case"], r["faceplate"]) for r in res]
    aa_pos, _ = internal(c, c["process"]["prototype"])
    out += ["", "## The display's own terms", "",
            "The same for every option: the active area's place in the module (±%.2f, UNVERIFIED that the drawing's "
            "general tolerance applies) and the module's place in the frame's pocket (%s; %s). The active area's "
            "nominal centre is (%.2f, %.2f): %.2f above the module's, since the FPC's margin is the wider. Against a "
            "window printed on the faceplate's lens, these terms, not the location, set the black border's "
            "evenness." % (aa_pos, ", ".join("%s ±%.3f" % (k, internal(c, v)[1]) for k, v in c["process"].items()),
                          ("pushed against the walls its active area is dimensioned from, so only their position "
                           "counts") if c["display"].get("in_pocket") == "datum" else "floating by its own outline",
                          p[0], p[1], p[1] - c["display"]["centre_mm"][1]), ""]
    if chosen:
        o = next(o for o in c["option"] if o["key"] == chosen["key"])
        x = chosen["scales"]["production"]["needed_mm"]
        pr = dict(c["process"]["production"], feature_mm=x)
        g, a, _ = verdict(c, o, pr)
        frame = math.hypot(a["location_rss"], internal(c, pr)[1])
        out.append("**Chosen:** %s. Its critical dimensions at ±%.3f: the visible gap ±%.3f worst, ±%.3f RSS (a "
                   "nominal gap of %.2f); the location moves the picture ±%.3f RSS. With the module's place in the "
                   "pocket the frame moves it ±%.3f RSS, and with the active area's place in the module the "
                   "picture's centre spreads ±%.3f RSS." % (
                       chosen["name"], x, g["worst"], g["rss"], g["worst"] + c["criteria"]["min_gap_mm"],
                       a["location_rss"], frame, a["rss"]))
        if o["kind"] == "fit":
            pr = dict(c["process"]["production"], feature_mm=x)
            fw = max(fit_clearance(c, o, pr, ax)[0] for ax in (0, 1))
            out.append("")
            out.append("Its pads at that tolerance: %d pads %.1f long and %.2f off the walls at z %.1f to %.1f; the "
                       "frame's lands reach %.3f past its edge to them (the %.2f nominal gap less the pad and half the "
                       "%.2f fit), and the fit's clearance is %.3f at the worst. The pads stand %.1f above the "
                       "faceplate "
                       "flex's bare arm at the seat and clear of the corners, where a drop lands." % (
                           len(o["pads"]), o["pad_mm"][0], o["pad_mm"][1], o["pad_z"][0], o["pad_z"][1],
                           g["worst"] + c["criteria"]["min_gap_mm"] - o["pad_mm"][1] - o["fit_mm"] / 2,
                           g["worst"] + c["criteria"]["min_gap_mm"], o["fit_mm"], fw,
                           o["pad_z"][0] - c["clear"]["flex_top_z"]))
    else:
        out.append("**Chosen:** none passes at a holdable tolerance.")
    return "\n".join(out) + "\n"


def main(argv):
    c = load()
    res, chosen = evaluate(c)
    text = report(c, res, chosen)
    if "--check" in argv:
        have = open(RESULTS, encoding="utf-8").read() if os.path.exists(RESULTS) else ""
        if have != text:
            print("run.py: results.md is not current: python3 %s" % __file__, file=sys.stderr)
            return 1
        return 0
    with open(RESULTS, "w", encoding="utf-8") as fh:
        fh.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
