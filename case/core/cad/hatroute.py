"""The HAT flat cable's route through the case (board hat-flat-cable §15), as an evaluation matrix. Plain Python.

The cable mates the board's DF40 receptacle (the board facts' J4701, on the board's back) with its header facing +z,
leaves it towards the bottom wall (§15 item 4, "as drawn"), folds 180 degrees about an axis along x, and runs back
under itself to the device-side piece's receptacle, which faces +z from the back cover's plane (the HAT case replaces
the back cover, CASE-006). In the y-z plane:

- leg 1 lies at z1 = board back - mated stack - t/2, from the header's bottom edge to the fold's start y_t;
- the fold is a half circle of inside radius r: it spans z from z2 - t/2 to z1 + t/2 and y from y_t - (r + t) to y_t;
- leg 2 lies at z2 = back cover's inner face + device-side stack + t/2, from y_t back to the device-side header.

The fold's height fixes r: 2 r + t = z1 - z2. Every candidate y_t (from the header's edge to the bottom wall, in
steps) is checked against the cable's width along x (centred on J4701) for: the case's material (floor, shelf,
walls), the board's back parts that hang into the band, and the speaker's volume (CB-05's footprint, the data sheet's
height below the shelf). The design radius HFC-25 (>= 4.2 mm) and the absolute HFC-24 (2.8 mm) are checked on r.
"""

STEP = 0.5


def route_inputs(core, p, facts, dx=0.0):
    """The cable's planes and x span; dx moves the receptacle along x (the sweep of what a moved receptacle gives)."""
    h = core["hat_cable"]
    dfa = next(q for q in facts["parts"] if q["ref"] == h["board_receptacle"])
    t = h["thickness_mm"]
    z1 = p["board"]["back"] - h["mated_stack_mm"] - t / 2
    z2 = p["planes"]["back-cover"][0] + h["device_stack_mm"] + t / 2
    x0 = (dfa["box"][0] + dfa["box"][2]) / 2 + dx - h["width_mm"] / 2
    return {"receptacle": dfa, "t": t, "z1": round(z1, 4), "z2": round(z2, 4), "x": [round(x0, 4),
            round(x0 + h["width_mm"], 4)], "r": round((z1 - z2 - t) / 2, 4)}


def _hits(box, z, b, bz):
    return box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3] and z[0] < bz[1] and bz[0] < z[1]


def candidates(core, p, facts, dx=0.0, bend=None):
    """bend None: one 180-degree fold (its radius set by the height). bend r: two 90-degree bends of inside radius r
    with a straight run in z between them, so the route takes r + t along y instead of the fold's."""
    ri = route_inputs(core, p, facts, dx)
    h = core["hat_cable"]
    t, z1, z2, r, xs = ri["t"], ri["z1"], ri["z2"], ri["r"], ri["x"]
    if bend is not None:
        r = ri["r"] = bend
    front = p["board"]["front"]
    hy = p["body"][1] / 2 - 1.2
    hx = p["body"][0] / 2 - 1.2
    start = ri["receptacle"]["box"][1]                         # the header's edge towards the bottom wall
    sp = core["shelf"]["footprint"]
    spk_top = p["planes"]["pocket-floor"][1]
    speaker = ([sp[0], sp[1], sp[2], sp[3]], [round(spk_top - h["speaker_height_mm"], 4), spk_top])
    obstacles = [("speaker", speaker[0], speaker[1])]
    for f in p["features"]:
        if f["op"] == "add" and f["kind"] == "box":
            obstacles.append((f["id"], f["box"], f["z"]))
        elif f["op"] == "add" and f["kind"] == "cyl":
            c, r_ = f["at"], f["r"]
            obstacles.append((f["id"], [c[0] - r_, c[1] - r_, c[0] + r_, c[1] + r_], f["z"]))
    for q in facts["parts"]:
        if q["side"] == "back" and q["z"] is not None and q["ref"] != h["board_receptacle"]:
            obstacles.append((q["ref"], q["box"], [front + q["z"][0], front + q["z"][1]]))
    rows = []
    y = start
    while y - (r + t) >= -hy - 1e-9:
        leg1 = ([xs[0], y, xs[1], start], [z1 - t / 2, z1 + t / 2])
        fold = ([xs[0], y - (r + t), xs[1], y], [z2 - t / 2, z1 + t / 2])
        met = sorted({name for name, b, bz in obstacles
                      if _hits(leg1[0], leg1[1], b, bz) or _hits(fold[0], fold[1], b, bz)})
        if xs[0] < -hx or xs[1] > hx:
            met = sorted(set(met) | {"wall"})
        rows.append({"fold_start_y": round(y, 3), "fold_y": [round(y - (r + t), 3), round(y, 3)], "met": met})
        y -= STEP
    verdict_r = "design" if r >= h["design_radius_mm"] else ("absolute" if r >= h["min_radius_mm"] else "fail")
    return ri, verdict_r, rows


def table(ri, verdict_r, rows):
    out = ["Cable: x %.2f to %.2f mm; leg 1 at z %.3f, leg 2 at z %.3f; fold inside radius %.3f mm (%s: HFC-25 asks "
           ">= 4.2, HFC-24 >= 2.8)." % (ri["x"][0], ri["x"][1], ri["z1"], ri["z2"], ri["r"], verdict_r), "",
           "| Fold start y (mm) | Fold spans y (mm) | Meets | Verdict |", "|---|---|---|---|"]
    for r in rows:
        out.append("| %.2f | %.2f to %.2f | %s | %s |" % (r["fold_start_y"], r["fold_y"][0], r["fold_y"][1],
                                                         ", ".join(r["met"]) or "-", "fail" if r["met"] else "pass"))
    passing = [r for r in rows if not r["met"]]
    out.append("")
    out.append("%d of %d positions pass." % (len(passing), len(rows)))
    return out


def sweep(core, p, facts, lo=-24.0, hi=12.0, step=1.0):
    """Every receptacle x shift in [lo, hi] (mm), with the fold right at the header's edge: what it meets. Tells the
    board which receptacle positions along the bottom band leave the fold a free volume, the rest held."""
    out = []
    dx = lo
    while dx <= hi + 1e-9:
        ri, _, rows = candidates(core, p, facts, dx)
        out.append({"dx": round(dx, 2), "x": ri["x"], "met": rows[0]["met"] if rows else ["no room"]})
        dx += step
    return out


def sweep_table(rows):
    out = ["| Receptacle shift x (mm) | Cable x (mm) | Fold at the header's edge meets | Verdict |", "|---|---|---|---|"]
    for r in rows:
        out.append("| %+.1f | %.2f to %.2f | %s | %s |" % (r["dx"], r["x"][0], r["x"][1], ", ".join(r["met"]) or "-",
                                                         "fail" if r["met"] else "pass"))
    return out
