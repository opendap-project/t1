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
    """The display's own terms, the same for every option: its active area in the module and the module's float in
    the frame's pocket (the pocket drawn to clear the largest module at its smallest)."""
    d = c["display"]
    pocket = d["outline_tol_mm"] + feature(proc, d["outline_mm"][1])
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
    """The grooves' and tabs' sizes from the worst shift of each tab normal to its wall: the tab reaches across the
    nominal gap and margin past that shift into the groove; the groove is that engagement, the shift and margin
    deep. {shift, engage, depth, reach, wall_left, gap} in mm."""
    shift = max(offset(c, o, proc, tuple(m), ax)[0] for m, ax in ((o["a_mm"], 1), (o["b_mm"], 1), (o["c_mm"], 0)))
    g = gap(c, o, proc)["worst"] + c["criteria"]["min_gap_mm"]
    engage = shift + o["margin_mm"]
    depth = engage + shift + o["margin_mm"]
    return {"shift": _r(shift), "engage": _r(engage), "depth": _r(depth), "reach": _r(g + engage),
            "wall_left": _r(o["wall_mm"] - depth), "gap": _r(g)}


def tab_boxes(c, o, gv):
    """Each tab's box in plan: its width along its wall, from the frame's edge (the nominal gap off the wall) to its
    reach past it."""
    x0, y0, x1, y1 = c["body"]["cavity_mm"]
    w, out = o["tab_width_mm"] / 2, []
    for m, axis in ((o["a_mm"], 1), (o["b_mm"], 1), (o["c_mm"], 0)):
        edge = m[axis] - math.copysign(gv["gap"], m[axis])
        tip = edge + math.copysign(gv["reach"], m[axis])
        lo, hi = sorted((edge, tip))
        out.append([m[0] - w, lo, m[0] + w, hi] if axis == 1 else [lo, m[1] - w, hi, m[1] + w])
    return out


def tab_clearances(c, o, gv):
    """The least gap from any tab to the faceplate flex's outline (less its clearance) and whether the tabs stand
    above the board's front parts."""
    k = c["clear"]
    least = min(max(max(f[0] - b[2], b[0] - f[2]), max(f[1] - b[3], b[1] - f[3])) - k["flex_clearance_mm"]
                for b in tab_boxes(c, o, gv) for f in k["flex_mm"])
    return {"flex_mm": _r(least), "over_parts": k["tab_z"][0] > k["board_parts_top_z"]}


def blocks_board(c, o):
    """Whether the option's locators stand over the board's outline above the board: the board goes in from the front
    after the core is prepared (the assembly sequence, step 6), so such a locator needs notches in the board."""
    if o.get("through_board") or "footprint_r_mm" not in o:
        return False
    x0, y0, x1, y1 = c["board"]["outline_mm"]
    r = o["footprint_r_mm"]
    return any(x0 - r < m[0] < x1 + r and y0 - r < m[1] < y1 + r for m in (o["a_mm"], o["b_mm"]))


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
    ok = [r for r in res if all((s["needed_mm"] or 0) >= floor for s in r["scales"].values())]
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
    out += ["", "## What each option changes", "", "| Option | Board | Case | Faceplate |", "|---|---|---|---|"]
    out += ["| %s | %s | %s | %s |" % (r["name"], r["board"], r["case"], r["faceplate"]) for r in res]
    aa_pos, _ = internal(c, c["process"]["prototype"])
    out += ["", "## The display's own terms", "",
            "The same for every option: the active area's place in the module (±%.2f, UNVERIFIED that the drawing's "
            "general tolerance applies) and the module's float in the frame's pocket (%s). The active area's "
            "nominal centre is (%.2f, %.2f): %.2f above the module's, since the FPC's margin is the wider. Against a "
            "window printed on the faceplate's lens, these terms, not the location, set the black border's "
            "evenness." % (aa_pos, ", ".join("%s ±%.3f" % (k, internal(c, v)[1]) for k, v in c["process"].items()),
                          p[0], p[1], p[1] - c["display"]["centre_mm"][1]), ""]
    if chosen:
        o = next(o for o in c["option"] if o["key"] == chosen["key"])
        x = chosen["scales"]["production"]["needed_mm"]
        g, a, _ = verdict(c, o, dict(c["process"]["production"], feature_mm=x))
        out.append("**Chosen:** %s. Its critical dimensions at ±%.3f: the visible gap ±%.3f worst, ±%.3f RSS (a "
                   "nominal gap of %.2f); the location moves the picture ±%.3f RSS." % (
                       chosen["name"], x, g["worst"], g["rss"], g["worst"] + c["criteria"]["min_gap_mm"],
                       a["location_rss"]))
        if "c_mm" in o:
            gv = grooves(c, o, dict(c["process"]["production"], feature_mm=x))
            out.append("")
            out.append("Its grooves and tabs at that tolerance: the worst shift of a tab normal to its wall ±%.3f; "
                       "each tab "
                       "reaches %.2f past the frame's edge (the %.2f gap and %.2f into its groove, %.2f groove wide, "
                       "%.2f tab); each groove is %.2f deep, leaving %.2f of the %.2f wall." % (
                           gv["shift"], gv["reach"], gv["gap"], gv["engage"], o["groove_width_mm"],
                           o["tab_width_mm"], gv["depth"], gv["wall_left"], o["wall_mm"]))
            cl = tab_clearances(c, o, gv)
            out.append("")
            out.append("The tabs clear the faceplate flex's outline by %.2f beyond its %.1f clearance, and stand %s "
                       "the "
                       "board's front parts (z %.1f to %.1f over %.1f)." % (
                           cl["flex_mm"], c["clear"]["flex_clearance_mm"], "above" if cl["over_parts"] else "INTO",
                           c["clear"]["tab_z"][0], c["clear"]["tab_z"][1], c["clear"]["board_parts_top_z"]))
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
