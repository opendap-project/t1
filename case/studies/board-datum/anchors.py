# SPDX-FileCopyrightText: 2027 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""The anchors and the corners (README): for each option of inputs.toml, the worst-case and root-sum-square offset
of the board's anchor holes from the case's bores, of its corners toward the walls, and of the speaker pads and the
faceplate connector, with the board located by its datum."""
import math


def _r(v):
    return round(v + 0.0, 3)


def case_tol(c, kind, length):
    p = c["process"]["case"]
    if kind == "machined":
        return p["machined_mm"]
    if kind == "drawing":
        return p["drawing_mm"]
    a, b = p["sla_mm"] if kind == "sla" else p["moulded_mm"]
    return a + b * length


def edge_distance(facts, p):
    """Distance from p, inside the board, to its rounded-rectangle outline."""
    x0, y0, x1, y1 = facts["board"]["outline"]
    rc = facts["board"]["corner_radius_mm"]
    cx = min(max(p[0], x0 + rc), x1 - rc)
    cy = min(max(p[1], y0 + rc), y1 - rc)
    if (cx, cy) != (p[0], p[1]) and abs(p[0] - cx) > 0 and abs(p[1] - cy) > 0:
        return rc - math.hypot(p[0] - cx, p[1] - cy)
    return min(p[0] - x0, x1 - p[0], p[1] - y0, y1 - p[1])


def box_distance(box, p):
    x0, y0, x1, y1 = box
    return math.hypot(max(x0 - p[0], 0, p[0] - x1), max(y0 - p[1], 0, p[1] - y1))


def courtyards_clear(c, facts, p, half):
    """No placed courtyard (board export) within the datum ring of board PCB-M-08, widened with the hole."""
    s = c["diagonal"]
    ring = {"back": half + s["courtyard_back_mm"], "front": half + s["courtyard_front_mm"]}
    return all(box_distance(q["box"], p) >= ring[q["side"]] - 1e-9 for q in facts["parts"]
               if q.get("box") and not q["ref"].startswith(("H", "DH")))


def top_site(c, model, facts, half):
    """The diagonal datum's site: the farthest from DH1 in the top band that passes the case core's pin-site rules
    (datums.site_ok, with the band as the surface a pillar stands on), keeps the hole's edge off every anchor's
    bearing ring (the boss's top on the back) by the ring margin, and leaves the board's web to its outline."""
    datums, core, p, _ = model
    s = c["diagonal"]
    q = dict(p, pocket_floor=[{"id": "top", "box": s["band_mm"]}])
    a = next(h["at"] for h in facts["holes"] if h["ref"] == "DH1")
    anchors_ = [h["at"] for h in facts["holes"] if h["ref"].startswith("H")]
    best = None
    x0, y0, x1, y1 = s["band_mm"]
    step = s["step_mm"]
    for i in range(int(math.ceil(x0 / step)), int(math.floor(x1 / step)) + 1):
        for j in range(int(math.ceil(y0 / step)), int(math.floor(y1 / step)) + 1):
            st = (round(i * step, 3), round(j * step, 3))
            if any(math.hypot(st[0] - h[0], st[1] - h[1]) - half < s["anchor_ring_mm"] + s["ring_margin_mm"]
                   for h in anchors_):
                continue
            if edge_distance(facts, st) - half < s["edge_web_mm"] - 1e-9:
                continue
            if not courtyards_clear(c, facts, st, half):
                continue
            if not datums.site_ok(core, q, facts, st):
                continue
            key = -math.hypot(st[0] - a[0], st[1] - a[1])
            if best is None or key < best[0]:
                best = (key, st)
    return None if best is None else list(best[1])


def diamond_float(hole_min, pin_max, land):
    """How far a relieved (diamond) pin of width pin_max across its lands, each land land wide along the line,
    moves along the line in a hole of diameter hole_min before a land's corner touches it; None if it does not fit."""
    R, r = hole_min / 2, pin_max / 2
    if r > R + 1e-12:
        return None
    return math.sqrt(R * R - r * r + land * land / 4) - land / 2


def diamond(c, D, need):
    """The largest relieved pin (on the pin grid) that fits a drilled DH2 of size D at its least and floats along the
    line by need, with its cross-line clearance at the largest hole; None if none does."""
    g, tol = c["diamond"], c["process"]["board"]["hole_tol_mm"]
    hmin, step = D - tol, g["pin_step_mm"]
    pin = math.floor(round((hmin - 2 * g["min_radial_mm"]) / step, 6)) * step
    while pin > 0 and (diamond_float(hmin, pin, g["land_mm"]) or -1) < need - 1e-12:
        pin -= step
    if pin <= 0:
        return None
    return {"hole_mm": D, "hole_min_mm": _r(hmin), "pin_max_mm": _r(pin), "land_mm": g["land_mm"],
            "float_mm": _r(diamond_float(hmin, pin, g["land_mm"])), "need_mm": _r(need),
            "c2_mm": _r((D + tol - (pin - g["pin_tol_mm"])) / 2)}


def datum(c, o, facts):
    """(origin, span, t, slot clearance, board and case position of the datum pair)."""
    b, pins = c["process"]["board"], c["pins"]
    pos = b[o["board_position"]]
    if "locators" in o:
        (a, q) = [next(h["at"] for h in facts["holes"] if h["ref"] == r) for r in o["locators"]]
        t = (o["locator_hole_mm"] + b["hole_tol_mm"] - o["locator_spigot_mm"][0]) / 2
        c2 = t
    else:
        (a, q) = [next(h["at"] for h in facts["holes"] if h["ref"] == r) for r in ("DH1", "DH2")]
        q = o["_site"] if o.get("dh2") == "top" else q
        t = (pins["round_mm"] + b["hole_tol_mm"] - pins["d_mm"][0]) / 2
        tol = b["slot_tol_mm"] if o["slot"] == "routed" else b["hole_tol_mm"]
        c2 = (pins["slot_width_mm"] + tol - pins["d_mm"][0]) / 2
    span = math.hypot(q[0] - a[0], q[1] - a[1])
    if o.get("slot") == "diamond":
        o["_diamond"] = diamond(c, o["_hole"], 2 * pos + 2 * case_tol(c, o["case"], span))
        c2 = o["_diamond"]["c2_mm"] if o["_diamond"] else float("inf")
    return tuple(a), span, t, c2, pos, case_tol(c, o["case"], span)


def offset(d, p, board_p, case_p):
    """(worst, rss) at point p."""
    a, span, t, c2, pos, cp = d
    r = math.hypot(p[0] - a[0], p[1] - a[1])
    th_w = (t + c2 + 2 * pos + 2 * cp) / span
    th_s = math.sqrt(t ** 2 + c2 ** 2 + 2 * pos ** 2 + 2 * cp ** 2) / span
    return _r(t + th_w * r + board_p + case_p), _r(math.sqrt(t ** 2 + (th_s * r) ** 2 + board_p ** 2 + case_p ** 2))


def offset_axis(d, p, axis, board_p, case_p):
    """(worst, rss) of the component along axis (0 x, 1 y) at point p: a rotation moves p across its lever only."""
    a, span, t, c2, pos, cp = d
    lever = abs(p[1 - axis] - a[1 - axis])
    th_w = (t + c2 + 2 * pos + 2 * cp) / span
    th_s = math.sqrt(t ** 2 + c2 ** 2 + 2 * pos ** 2 + 2 * cp ** 2) / span
    return _r(t + th_w * lever + board_p + case_p), _r(math.sqrt(t ** 2 + (th_s * lever) ** 2 + board_p ** 2 +
                                                                  case_p ** 2))


def evaluate_option(c, o, facts, pads, conn):
    d = datum(c, o, facts)
    b, an = c["process"]["board"], c["anchors"]
    pos = b[o["board_position"]]
    rows = []
    for h in facts["holes"]:
        if not h["ref"].startswith("H"):
            continue
        cp = case_tol(c, o["case"], math.hypot(h["at"][0] - d[0][0], h["at"][1] - d[0][1]))
        if h["ref"] in o.get("locators", []):
            rows.append(("anchor", h["ref"], None, None, None, "locator"))
            continue
        w, s = offset(d, h["at"], pos, cp)
        bore_tol = c["process"]["case"]["drawing_mm"] if o["case"] == "drawing" else cp
        lim = _r((o["board_hole_mm"] - b["hole_tol_mm"] - an["screw_major_mm"][1]) / 2 +
                 (o.get("case_bore_mm", an["case_bore_mm"]) - bore_tol - an["screw_major_mm"][1]) / 2)
        rows.append(("anchor", h["ref"], w, s, lim, ""))
    x0, y0, x1, y1 = facts["board"]["outline"]
    rc = facts["board"]["corner_radius_mm"]
    gap = o.get("gap_mm", c["corners"]["gap_mm"])
    for p, axis, wall in [((x, y), 0, "side") for x in (x0, x1) for y in (y0 + rc, y1 - rc)] + \
                         [((x, y), 1, "end") for x in (x0 + rc, x1 - rc) for y in (y0, y1)]:
        cp = case_tol(c, o["case"], math.hypot(p[0] - d[0][0], p[1] - d[0][1]))
        w, s = offset_axis(d, p, axis, b[o["outline"]], cp)
        rows.append(("edge", "(%g, %g) to the %s wall" % (p[0], p[1], wall), w, s, gap, ""))
    for name, p in pads + conn:
        cp = case_tol(c, o["case"], math.hypot(p[0] - d[0][0], p[1] - d[0][1]))
        w, s = offset(d, p, pos, cp)
        kind = "pads" if (name, p) in pads else "connector"
        rows.append((kind, name, w, s, c["limits"]["pads_mm"] if kind == "pads" else None, ""))
    ring = {}
    for ref, od in an["bearing_od_mm"].items():
        hole = o["locator_hole_mm"] if ref in o.get("locators", []) else o["board_hole_mm"]
        ring[ref] = _r((od - hole) / 2)
    return {"key": o["key"], "name": o["name"], "rows": rows, "ring": ring, "datum": d, "diamond": o.get("_diamond"),
            "site": o.get("_site")}


def margin(r):
    return min(lim - w for k, _, w, s, lim, _ in r["rows"] if w is not None and lim is not None)


def sited(c, o, model, facts, pads, conn):
    """An option on the top site: a slot on the site for its length; a diamond pin on the best of the drilled sizes,
    each on the site its own hole allows (the one with every limit met and the largest least margin wins)."""
    if o["slot"] != "diamond":
        site = top_site(c, model, facts, max(c["pins"]["slot_len_mm"], c["pins"]["slot_width_mm"]) / 2)
        return None if site is None else evaluate_option(c, dict(o, _site=site), facts, pads, conn)
    best = None
    for D in c["diamond"]["hole_mm"]:
        site = top_site(c, model, facts, D / 2)
        if site is None:
            continue
        r = evaluate_option(c, dict(o, _site=site, _hole=D), facts, pads, conn)
        if r["diamond"] is None:
            continue
        key = margin(r)
        if best is None or key > best[0]:
            best = (key, r)
    return None if best is None else best[1]


def verdict(res, c, base):
    """Per option: does every anchor take its screw and every corner stay off its wall at worst case, the pads stay
    in their budget, the connector no worse than today's, and the board ring under each sleeve hold?"""
    out = {}
    conn_today = max(w for k, _, w, *_ in base["rows"] if k == "connector")
    for r in res:
        rows = [x for x in r["rows"] if x[2] is not None]
        if not rows:
            out[r["key"]] = dict.fromkeys(("anchors", "corners", "pads", "connector", "ring", "all"), False)
            continue
        anchors = all(w <= lim + 1e-9 for k, _, w, s, lim, _ in rows if k == "anchor")
        corners = all(w <= lim + 1e-9 for k, _, w, s, lim, _ in rows if k == "edge")
        pads = all(w <= lim + 1e-9 for k, _, w, s, lim, _ in rows if k == "pads")
        conn = max(w for k, _, w, *_ in rows if k == "connector") <= conn_today + 1e-9
        ring = all(v >= c["anchors"]["min_ring_mm"] - 1e-9 for v in r["ring"].values())
        out[r["key"]] = {"anchors": anchors, "corners": corners, "pads": pads, "connector": conn, "ring": ring,
                         "all": anchors and corners and pads and conn and ring}
    return out


def evaluate(c, facts, model):
    pads = [(q["name"], tuple(next(p["at"] for p in facts["parts"] if p["ref"] == q["ref"])))
            for q in c["point"] if q["kind"] == "pads"]
    conn = [(q["name"], tuple(next(p["at"] for p in facts["parts"] if p["ref"] == q["ref"])))
            for q in c["point"] if q["kind"] == "connector"]
    res = []
    for o in c["option"]:
        r = sited(c, o, model, facts, pads, conn) if o.get("dh2") == "top" else \
            evaluate_option(c, o, facts, pads, conn)
        res.append(r if r is not None else {"key": o["key"], "name": o["name"], "rows": [], "ring": {},
                                           "datum": None, "diamond": None, "site": None})
    return res, verdict(res, c, res[0]), None


def report(res, ver):
    out = ["", "## The anchors and the corners", "",
           "A top-band DH2 is sited by the search (`top_site`) for its own hole: the farthest from DH1 that passes "
           "the core's pin-site rules, keeps off the anchors' bearing rings, leaves the board's web to the outline "
           "(PCB-H-04) and keeps the datum ring of PCB-M-08 clear of every placed courtyard. A diamond pin takes "
           "the drilled size whose site leaves the largest least margin.", "",
           "Each option's worst case and RSS offset, in mm: an anchor hole from its case bore (limit: the M2's float "
           "in both), the board's edge toward a wall where its corner radius ends (the component across that wall; "
           "limit: the gap), the speaker pads (limit 0.40) and the "
           "faceplate connector J5301 (limit: no worse than today). The ring is the board left under the faceplate's "
           "3.8 mm sleeve.", ""]
    for r in res:
        v = ver[r["key"]]
        if r["datum"] is None:
            out += ["### %s" % r["key"], "", r["name"] + ".", "", "No site in the top band passes the rules: "
                    "**fail**.", ""]
            continue
        a, span, t, c2, pos, cp = r["datum"]
        out += ["### %s" % r["key"], "", r["name"] + ".", "",
                "Datum at (%.2f, %.2f), span %.2f; clearances %.3f (round) and %.3f (across); board position %.3f, "
                "case position %.3f at the span." % (a[0], a[1], span, t, c2, pos, cp)
                + (" DH2 at (%.2f, %.2f)." % tuple(r["site"]) if r["site"] else ""), ""]
        if r["diamond"]:
            g = r["diamond"]
            out += ["DH2 a drilled round hole %.2f (least %.3f) on a relieved pin %.3f across its lands, lands %.2f "
                    "wide: it floats %.3f along the line against the %.3f the hole and bore positions need, and "
                    "leaves %.3f across it." % (g["hole_mm"], g["hole_min_mm"], g["pin_max_mm"], g["land_mm"],
                                                g["float_mm"], g["need_mm"], g["c2_mm"]), ""]
        out += [
                "| Kind | Point | Worst | RSS | Limit | Result |", "|---|---|---|---|---|---|"]
        for kind, name, w, s, lim, note in r["rows"]:
            if w is None:
                out.append("| %s | %s | — | — | — | %s |" % (kind, name, note))
                continue
            res_ = "—" if lim is None else ("pass" if w <= lim + 1e-9 else ("RSS only" if s <= lim + 1e-9
                                                                              else "fail"))
            out.append("| %s | %s | %.3f | %.3f | %s | %s |" % (kind, name, w, s, "—" if lim is None else
                                                              "%.3f" % lim, res_))
        out += ["", "Ring under the sleeve: " + ", ".join("%s %.2f" % kv for kv in sorted(r["ring"].items())) +
                ". Verdict: anchors %s, corners %s, pads %s, connector %s, ring %s: **%s**." % tuple(
                    ["pass" if v[k] else "fail" for k in ("anchors", "corners", "pads", "connector", "ring")] +
                    ["pass" if v["all"] else "fail"]), ""]
    return "\n".join(out)
