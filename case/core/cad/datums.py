"""The board's in-plane datum for the speaker box's spring pins (board ADR 0035 stack-up).

Each option in core.toml [board_datum] gets its worst-case locating error at a locator (every clearance and position
tolerance at its worst), its assembly clearance (the tightest fit at its worst, which must stay positive), and the
error that reaches the speaker pads with both locators at their worst: a point on the locator line moves at most the
locator error; off the line, the rotation the two errors allow adds (e1 + e2) h / L, h the point's distance from the
line and L the locators' span. The pads' budget is their half-width less the box in the core and the pin in the box;
what is left over is the room for the spring pin's plunger play (UNVERIFIED until Mill-Max states it).

pin_sites() searches the board's bottom area for the two locating pins: each a pillar from the pocket floor's top to
the board's back face, clear of every back part, with its board hole clear of every part on either side, inside the
outline; the pair with the longest span and the smallest offset from the pads wins.
"""

from __future__ import annotations

import math


def option(d, key):
    return next(o for o in d["options"] if o["key"] == key)


def fit(d, o):
    """{locator_mm, lateral_mm, assembly_mm}: the error at the round locator, at the second one across the line
    (a slot's width), and the tightest diametral clearance at assembly."""
    ht, hp, ct, cp = d["board_hole_tol_mm"], d["board_hole_position_mm"], d["case_bore_tol_mm"], d["case_position_mm"]
    if "pin_mm" in o:
        pmin, pmax = o["pin_mm"]
        loc = (o["board_hole_mm"] + ht - pmin) / 2 + hp + cp
        lat = (o["slot_mm"][0] + ht - pmin) / 2 + hp + cp
        return {"locator_mm": round(loc, 4), "lateral_mm": round(lat, 4),
                "assembly_mm": round(o["board_hole_mm"] - ht - pmax, 4)}
    smin, smax = d["screw_major_mm"]
    loc = (o["board_hole_mm"] + ht - smin) / 2 + (o["case_bore_mm"] + ct - smin) / 2 + hp + cp
    asm = min(o["board_hole_mm"] - ht, o["case_bore_mm"] - ct) - smax
    return {"locator_mm": round(loc, 4), "lateral_mm": round(loc, 4), "assembly_mm": round(asm, 4)}


def at_pads(e1, e2, a, b, p):
    """The worst displacement at point p of a board located at a (error e1) and b (error e2 across the line)."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    h = abs((b[0] - a[0]) * (a[1] - p[1]) - (a[0] - p[0]) * (b[1] - a[1])) / L
    return round(e1 + (e1 + e2) * h / L, 4)


def holes(facts, refs):
    return [next(h["at"] for h in facts["holes"] if h["ref"] == r) for r in refs]


def _clear(box, x, y, r):
    x0, y0, x1, y1 = box
    return math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)) >= r


def site_ok(core, p, facts, s):
    d = core["board_datum"]
    x, y = s
    hx, hy = facts["board"]["size"][0] / 2, facts["board"]["size"][1] / 2
    hr = option(d, "pins")["board_hole_mm"] / 2
    half = max(option(d, "pins")["slot_mm"]) / 2            # either site may take the slot, along x
    if abs(x) > hx - d["pin_board_edge_mm"] - half - 1e-9 or abs(y) > hy - d["pin_board_edge_mm"] - hr:
        return False
    for f in facts["parts"]:
        if f["ref"] in d.get("datum_refs", []):           # the datum holes' own footprints, once placed
            continue
        if not _clear(f["box"], x, y, hr + d["pin_hole_keep_mm"]):
            return False
        if f["side"] == "back" and not _clear(f["box"], x, y, d["pin_pillar_mm"] / 2 + d["pin_pillar_keep_mm"]):
            return False
    pr = d["pin_pillar_mm"] / 2
    plates = list(p["features"]) + [dict(f, id="floor") for f in p.get("pocket_floor", [])[:1]]  # the sheet (ADR 0007)
    for f in plates:
        if f["id"].startswith("relief-") and not _clear(f["box"], x, y, pr):
            return False
        if f["id"] == "floor":
            x0, y0, x1, y1 = f["box"]
            if not (x0 + pr <= x <= x1 - pr and y0 + pr <= y <= y1 - pr):
                return False
    return True


def pin_sites(core, p, facts):
    """The two pins' sites (left, right), or None when no pair is clear."""
    d = core["board_datum"]
    step, (ya, yb) = d["pin_search_step_mm"], d["pin_search_y_mm"]
    hx = facts["board"]["size"][0] / 2
    ok = []
    y = ya
    while y <= yb + 1e-9:
        x = -hx
        while x <= hx + 1e-9:
            if site_ok(core, p, facts, (round(x, 3), round(y, 3))):
                ok.append((round(x, 3), round(y, 3)))
            x += step
        y += step
    left = [s for s in ok if s[0] < -10]
    right = [s for s in ok if s[0] > 10]
    if not left or not right:
        return None
    f = fit(d, option(d, "pins"))
    pads = d["pads_mm"]
    best = None
    for a in left:
        for b in right:
            e = max(at_pads(f["locator_mm"], f["lateral_mm"], a, b, q) for q in pads)
            key = (round(e, 4), -round(b[0] - a[0], 2), a, b)
            if best is None or key < best:
                best = key
    return best[2], best[3]


def pin_load(core, facts):
    """(deflection simply supported, clamped, strain at the surface simply supported): the spring pins' total load
    at the pads' midpoint on a beam the board's full width between H3 and H4."""
    d = core["board_datum"]
    pl = d["pin_load"]
    P = max(pl["force_n"]) * pl["pins"]
    (a, b) = holes(facts, ["H3", "H4"])
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    w, t = facts["board"]["size"][0], facts["board"]["thickness"]
    inertia = w * t ** 3 / 12
    E = pl["e_mpa"]
    simple = P * L ** 3 / (48 * E * inertia)
    clamped = P * L ** 3 / (192 * E * inertia)
    strain = (P * L / 4) * (t / 2) / inertia / E
    return round(simple, 4), round(clamped, 4), round(strain * 1e6, 1)


def pin_tips(core, p, facts):
    """Each datum pin's top over its length tolerance, against the board's front face at the thinnest board and its
    back: (ref, top low, top high, front at the thinnest board, in the board at the shortest pin, ok)."""
    pt = core["board_datum"]["pin_tips"]
    back = p["board"]["back"]
    front = round(back + facts["board"]["thickness_range"][0], 4)
    out = []
    for q in pt["pins"]:
        top = q["hole_bottom_z"] + q["length_mm"]
        lo, hi = round(top - q["length_tol_mm"], 4), round(top + q["length_tol_mm"], 4)
        depth = round(lo - back, 4)
        ok = hi <= front - pt["front_keep_mm"] + 1e-9 and depth >= pt["in_board_min_mm"] - 1e-9
        out.append((q["ref"], lo, hi, front, depth, ok))
    return out


def area_arrays(core, facts):
    """[(ref, footprint, distance to the pads' midpoint mm, beam strain at its x in microstrain)] for every area-array
    part between H3 and H4 within the span's y window: the beam simply supported, the load at the pads' midpoint."""
    d = core["board_datum"]
    pl = d["pin_load"]
    (a, b) = holes(facts, ["H3", "H4"])
    L = b[0] - a[0]
    px = sum(q[0] for q in d["pads_mm"]) / len(d["pads_mm"])
    py = sum(q[1] for q in d["pads_mm"]) / len(d["pads_mm"])
    P = max(pl["force_n"]) * pl["pins"]
    w, t = facts["board"]["size"][0], facts["board"]["thickness"]
    inertia = w * t ** 3 / 12
    sa = px - a[0]
    out = []
    for f in facts["parts"]:
        if not any(k in f["footprint"].upper() for k in pl["area_array"]):
            continue
        x, y = f["at"]
        if not (a[0] < x < b[0] and pl["span_y_mm"][0] <= y <= pl["span_y_mm"][1]):
            continue
        s = x - a[0]
        moment = P * (L - sa) * s / L if s <= sa else P * sa * (L - s) / L
        ue = moment * (t / 2) / inertia / pl["e_mpa"] * 1e6
        out.append((f["ref"], f["footprint"].split(":")[-1], round(math.hypot(x - px, y - py), 1), round(ue, 1)))
    return sorted(out)


def matrix(core, p, facts):
    """One row per option: its fit, its error at the pads, the margin left for the plunger's play, pass or fail."""
    d = core["board_datum"]
    budget = d["pad_half_mm"] - d["box_in_core_mm"] - d["pin_in_box_mm"]
    rows = []
    for o in d["options"]:
        f = fit(d, o)
        a, b = d["pin_sites_mm"] if "pin_mm" in o else holes(facts, ["H3", "H4"])
        if a is None:
            rows.append(dict(o, **f, at_pads_mm=None, margin_mm=None, sites=None, **{"pass": False}))
            continue
        e = max(at_pads(f["locator_mm"], f["lateral_mm"], a, b, q) for q in d["pads_mm"])
        margin = round(budget - e, 4)
        rows.append(dict(o, **f, at_pads_mm=e, margin_mm=margin, sites=(a, b),
                         **{"pass": margin > 0 and f["assembly_mm"] > 0}))
    return rows


def report(core, p, facts):
    d = core["board_datum"]
    budget = d["pad_half_mm"] - d["box_in_core_mm"] - d["pin_in_box_mm"]
    out = ["", "## Board datum for the speaker pins", "",
           "Worst case for each way of locating the board in plane (datums.py). Pads' budget %.2f mm: half-width %.2f "
           "less the box in the core %.2f and the pin in the box %.2f. Margin is what is left for the spring pin's "
           "plunger play (UNVERIFIED). Chosen: **%s**." % (budget, d["pad_half_mm"], d["box_in_core_mm"],
                                                           d["pin_in_box_mm"], d["chosen"]), "",
           "| Option | Locators (mm) | At a locator (mm) | Assembly clearance (mm) | At the pads (mm) | Margin (mm) | "
           "Verdict | DFM, low scale | DFM, high scale | Assembly | Rework |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in matrix(core, p, facts):
        sites = "none clear" if not r["sites"] else "; ".join("(%.2f, %.2f)" % tuple(s) for s in r["sites"])
        fmt = lambda v: "-" if v is None else "%.3f" % v  # noqa: E731
        out.append("| %s | %s | %.3f | %.3f | %s | %s | %s | %s | %s | %s | %s |" % (
            r["name"], sites, r["locator_mm"], r["assembly_mm"], fmt(r["at_pads_mm"]), fmt(r["margin_mm"]),
            "pass" if r["pass"] else "fail", r["dfm_low"], r["dfm_high"], r["assembly"], r["rework"]))
    simple, clamped, ue = pin_load(core, facts)
    pl = d["pin_load"]
    out += ["", "Spring pins' load on the board: %d x %.1f N at most, between H3 and H4, the board's full width. "
            "Deflection %.3f mm simply supported, %.3f mm clamped; surface strain %.0f microstrain (simply supported); "
            "E %d MPa (%s). The pins keep contact over that change (their extension margin is 1.6 mm)."
            % (pl["pins"], max(pl["force_n"]), simple, clamped, ue, pl["e_mpa"], pl["e_source"])]
    fm = core["faceplate_mount"]
    rows = []
    for h in facts["holes"]:
        if h["ref"] not in d.get("datum_refs", []):
            continue
        hx, hy = h["at"]
        half = (h.get("slot", [h["drill"]])[0]) / 2
        r = h["drill"] / 2
        for m in facts["holes"]:
            if m["ref"].startswith("H"):
                mx, my = m["at"]
                # nearest point of the hole (a slot along x, or a circle) to the screw hole's centre
                nx = min(max(mx, hx - (half - r)), hx + (half - r))
                gap = math.hypot(mx - nx, my - hy) - r - fm["standoff_od_mm"] / 2
                if gap < 2.0:
                    rows.append((h["ref"], m["ref"], round(gap, 3)))
    out += ["", "The datum holes beside the screw holes: the faceplate's standoff (%.1f mm) and the boss stand on the "
            "board around the screw; a negative gap is the width of the standoff's foot over the datum hole's edge "
            "(the dowel stops below the board's front face):" % fm["standoff_od_mm"], ""]
    out += ["- %s by %s: %.3f mm" % r for r in rows] or ["- none"]
    aa = area_arrays(core, facts)
    out += ["", "Area-array parts in the span (y %.1f to %.1f, between H3 and H4), the beam's strain at their x (upper "
            "bound); the limit is %s:" % (pl["span_y_mm"][0], pl["span_y_mm"][1], pl["limit_source"]), ""]
    out += ["- %s (%s): %.1f mm from the pads, %.0f microstrain" % r for r in aa] or ["- none"]
    out += ["", "Tolerances: board hole ±%.3f (%s); hole position ±%.3f (%s); case bore ±%.3f and position ±%.3f "
            "(%s); M2 major %.3f to %.3f (%s)." % (d["board_hole_tol_mm"], d["board_hole_tol_source"],
                                                    d["board_hole_position_mm"], d["board_hole_position_source"],
                                                    d["case_bore_tol_mm"], d["case_position_mm"],
                                                    d["case_bore_tol_source"], d["screw_major_mm"][0],
                                                    d["screw_major_mm"][1], d["screw_major_source"])]
    return out
