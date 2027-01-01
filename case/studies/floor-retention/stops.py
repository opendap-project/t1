# SPDX-FileCopyrightText: 2027 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""The preload's rigid stops (README): the stubs the back parts leave room for, the polygon they make under the
pack, the contacts' compression chain and the foam's room once the pack bottoms on them."""
import math


def _r(v):
    return round(v + 0.0, 3)


def _blocker(parts, box, top, cl):
    x0, y0, x1, y1 = box
    for q in parts:
        b = q["box"]
        if q["bottom"] < top + cl and b[0] - cl < x1 and x0 < b[2] + cl and b[1] - cl < y1 and y0 < b[3] + cl:
            return q["ref"]
    return None


def stubs(p, parts, c, wall, pocket):
    """One stub per run of clear y on each side: [{'side', 'y', 'box', 'run'}], and the runs."""
    s = c["stops"]
    top = p["board"]["back"] - s["board_clearance_mm"]
    reach = pocket[2] - s["overlap_mm"]
    w, step = s["width_mm"], s["search_step_mm"]
    out, runs = [], []
    for side in (-1, 1):
        cur = None
        keep = s.get("keep_out_y_mm", {}).get("left" if side < 0 else "right", [])
        n0, n1 = math.ceil((pocket[1] + w / 2) / step), math.floor((pocket[3] - w / 2) / step)
        for j in range(n0, n1 + 2):
            y = j * step
            box = (-wall, y - w / 2, -reach, y + w / 2) if side < 0 else (reach, y - w / 2, wall, y + w / 2)
            # a side-key strip's band is taken in the wall band as a part is (ADR 0009)
            free = (j <= n1 and _blocker(parts, box, top, s["part_clearance_mm"]) is None and
                    not any(y - w / 2 < k1 and k0 < y + w / 2 for k0, k1 in keep))
            if free:
                cur = [y, y] if cur is None else [cur[0], y]
            elif cur is not None:
                runs.append((side, cur[0], cur[1]))
                y_mid = _r((cur[0] + cur[1]) / 2)
                half = min(cur[1] - cur[0] + w, s.get("width_max_mm", w)) / 2
                ya, yb = y_mid - half, y_mid + half
                for k0, k1 in s.get("keep_out_y_mm", {}).get("left" if side < 0 else "right", []):
                    if ya < k0 < yb:
                        yb = k0
                    if ya < k1 < yb:
                        ya = k1
                inner = reach
                while pocket[2] - inner + step <= s.get("overlap_max_mm", s["overlap_mm"]) + 1e-9:
                    nxt = inner - step
                    box = (-wall, ya, -nxt, yb) if side < 0 else (nxt, ya, wall, yb)
                    if _blocker(parts, box, top, s["part_clearance_mm"]) is not None:
                        break
                    inner = nxt
                out.append({"side": side, "y": y_mid, "run": (cur[0], cur[1]),
                            "box": tuple(_r(v) for v in ((-wall, ya, -inner, yb) if side < 0
                                                         else (inner, ya, wall, yb)))})
                cur = None
    return out, runs


def terminal_stubs(p, parts, c, pocket):
    """A third stop at the pack's terminal end: a stub from the core at the pocket's bottom edge, standing the full
    gap, over the pocket by the overlap. The clear runs of its centre x and the parts that block it."""
    s = c["stops"]
    top = p["board"]["back"] - s["board_clearance_mm"]
    w, step, y = s["width_mm"], s["search_step_mm"], pocket[1]
    runs, cur, blockers = [], None, set()
    n0, n1 = math.ceil((pocket[0] + w / 2) / step), math.floor((pocket[2] - w / 2) / step)
    for i in range(n0, n1 + 2):
        x = i * step
        b = None if i > n1 else _blocker(parts, (x - w / 2, y - s["terminal_root_mm"], x + w / 2,
                                                 y + s["overlap_mm"]), top, s["part_clearance_mm"])
        if i <= n1 and b is None:
            cur = [x, x] if cur is None else [cur[0], x]
        else:
            if b:
                blockers.add(b)
            if cur is not None:
                runs.append((_r(cur[0]), _r(cur[1])))
                cur = None
    return {"runs": runs, "blockers": sorted(blockers)}


def hull(pts):
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for q in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], q) <= 0:
            hi.pop()
        hi.append(q)
    return lo[:-1] + hi[:-1]


def margin(poly, q):
    """The point's least distance inside the convex polygon (negative outside)."""
    if len(poly) < 3:
        return -math.inf
    m = math.inf
    for a, b in zip(poly, poly[1:] + poly[:1]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        m = min(m, ((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])) / L)
    return m


def contact_points(st, pocket):
    """Where the pack meets each stub: the stub's part over the pocket, its inner corners."""
    pts = []
    for s in st:
        x0, y0, x1, y1 = s["box"]
        xin = max(x0, pocket[0]) if s["side"] < 0 else min(x1, pocket[2])
        xe = x1 if s["side"] < 0 else x0
        pts += [(xin, y0), (xin, y1), (xe, y0), (xe, y1)]
    return pts


def chain(p, c, lv):
    """The contacts' working height range per pad kind, with the pack on the stops."""
    s, g = c["springs"], c["stops"]
    face = lv["sheet_bot"] - g["proud_mm"]
    front = p["board"]["front"]
    tol = s["stop_tol_mm"] + s["recess_tol_mm"] + s["flatness_mm"]
    out = {}
    for kind, rec in s["recess_mm"].items():
        lo = front - s["board_thickness_mm"][1] - (face - rec) - tol
        hi = front - s["board_thickness_mm"][0] - (face - rec) + tol
        out[kind] = (_r(lo), _r(hi))
    return face, out


def foam(c, face):
    f = c["foam"]
    gap = _r(face - f["pack_max_mm"] - f["cover_face_z"])
    solid = f["free_mm"] * f["solid_fraction"]
    return gap, _r(gap - solid)


def stiffness(st, c, wall, pocket, p, lv):
    """mm per newton at each stub's tip, as a cantilever in z from the wall (its full height, its width)."""
    g = c["stops"]
    h = p["board"]["back"] - g["board_clearance_mm"] - (lv["sheet_bot"] - g["proud_mm"])
    inertia = g["width_mm"] * h ** 3 / 12
    length = wall - (pocket[2] - g["overlap_mm"])
    return _r(h), _r(length ** 3 / (3 * g["e_pc_mpa"] * inertia))


def over_stops(st, c, pocket, heights, coef):
    """ADR 0010: a preload patch over each stop. The net push goes straight through the pack into the stubs, with no
    span; the pack carries only the contacts' force, between the bottom-corner stubs, within the contacts' headroom
    to their largest working height. The patches' pressure per pack mass: their area is each stub's part over the
    pocket grown by grow_mm, inside the pocket."""
    o, s, k = c["over_stops"], c["seating"], c["pack"]
    load = k["contacts"] * s["contact_force_n"]
    room = _r(c["springs"]["working_mm"][1] - max(v[1] for v in heights.values()))
    ei = _r(load * coef / room) if room > 0 else None
    def area(g):
        tot = 0.0
        for q in st:
            x0, y0, x1, y1 = q["box"]
            x0, x1 = max(x0, pocket[0]), min(x1, pocket[2])
            x0, y0 = max(x0 - g, pocket[0]), max(y0 - g, pocket[1])
            x1, y1 = min(x1 + g, pocket[2]), min(y1 + g, pocket[3])
            tot += max(0.0, x1 - x0) * max(0.0, y1 - y0)
        return tot
    bearing = area(0.0)
    rows = []
    for m in s["pack_mass_g"]:
        n = s["margin"] * s["acceleration_m_s2"] * m / 1000
        total = n + load
        rows.append((m, _r(n), _r(total), _r(total / bearing), tuple(_r(total / area(g)) for g in o["grow_mm"])))
    e, f = c["preload_element"], c["foam"]
    gap = (f["gap_mm"], _r(f["gap_mm"] + e["pack_tol_mm"]))    # ADR 0006: 0.5 mm at the thickest pack
    foams = []
    for n in e["foam_layers"]:
        free = n * f["free_mm"]
        comp = (_r((free - gap[1]) / free), _r((free - gap[0]) / free))
        foams.append({"layers": n, "compression": comp, "ok": comp[1] <= e["foam_max_compression"] + 1e-9})
    share = c["load"]["force_n"] / len(st)
    need = (_r(rows[0][2] / len(st)), _r(rows[-1][2] / len(st)))
    spring = {"need": need, "share": _r(share), "rate_max": _r((share - need[1]) / e["pack_tol_mm"]),
              "ok": share > need[1]}
    return {"load": _r(load), "room": room, "ei": ei, "bearing": _r(bearing), "grow": o["grow_mm"],
            "foams": foams, "spring": spring, "gap": gap,
            "patches": len(st), "rows": rows,
            "hooks_ok": all(r[2] <= c["load"]["force_n"] + 1e-9 for r in rows)}


def pack_span(st, c, pocket, heights=None):
    """The bending pack: the span between the bottom-corner stubs, the load's position on it, the stiffness (N mm2
    per newton of one contact's force) that keeps the face within each margin, for each patch ratio, and the
    unsupported length along the left edge beyond the left stub."""
    g, k = c["stops"], c["pack"]
    left = min((s for s in st if s["side"] < 0), key=lambda s: s["y"])
    right = min((s for s in st if s["side"] > 0), key=lambda s: s["y"])
    xl, xr = (pocket[0] + left["box"][2]) / 2, (pocket[2] + right["box"][0]) / 2
    L = xr - xl
    a = g["load_at"][0] - xl
    b = L - a
    coef = a ** 2 * b ** 2 / (3 * L)              # deflection at the load = F coef / EI
    per_net = (coef / g["proud_mm"], coef / (g["proud_mm"] + k["sheet_clearance_mm"]))
    net = (k["patch_ratio"] - 1) * k["contacts"]
    out = [("ADR 0006 ratio", k["patch_ratio"], net, _r(net * per_net[0]), _r(net * per_net[1]))]
    s = c["seating"]
    seat = []
    for m in s["pack_mass_g"]:
        n = s["margin"] * s["acceleration_m_s2"] * m / 1000
        seat.append((m, _r(n), _r(n * per_net[0]), _r(n * per_net[1]),
                     _r(n + k["contacts"] * s["contact_force_n"])))
    far = pocket[3] - left["box"][3]
    return {"span": _r(L), "load_x": _r(a), "rows": out, "seating": seat, "per_net": tuple(_r(v) for v in per_net),
            "seat_inputs": dict(s, e_gpa=c["bending"]["e_gpa"], hooks_n=c["load"]["force_n"],
                                foam_max_compression=c["preload_element"]["foam_max_compression"],
                                terminal_root_mm=g["terminal_root_mm"]),
            "left_free": _r(far), "left_at": left["y"],
            "over": None if heights is None else over_stops(st, c, pocket, heights, coef)}


def evaluate(p, parts, c, wall, lv, sheet_cuts, pocket):
    st, runs = stubs(p, parts, c, wall, pocket)
    poly = hull(contact_points(st, pocket))
    m = _r(margin(poly, tuple(c["stops"]["load_at"])))
    face, heights = chain(p, c, lv)
    gap, room = foam(c, face)
    h, per_n = stiffness(st, c, wall, pocket, p, lv)

    def inside(s):
        return any(b[0] <= s["box"][0] and s["box"][2] <= b[2] and b[1] <= s["box"][1] and s["box"][3] <= b[3]
                   for b in sheet_cuts)
    for s in st:
        s["in_cut"] = inside(s)
    w = c["springs"]["working_mm"]
    checks = [
        ("the net preload inside the stops' polygon", "%.2f mm inside" % m, ">= %.1f" % c["stops"]["margin_mm"],
         m >= c["stops"]["margin_mm"] - 1e-9),
    ] + [("contact working height, %s pads" % k, "%.3f to %.3f mm" % v, "within %.1f to %.1f" % tuple(w),
          w[0] - 1e-9 <= v[0] and v[1] <= w[1] + 1e-9) for k, v in heights.items()] + [
        ("the pack's face on the stops, in its own layer", "z %.3f" % face, "<= z %.3f (the battery layer's "
         "front face)" % lv["layer_bot"], face <= lv["layer_bot"] + 1e-9),
        ("the foam's room to swell, at the thickest pack", "%.3f mm (compressed to %.3f of %.1f)" % (
            room, gap, c["foam"]["free_mm"]), "> 0 (UNVERIFIED solid height)", room > 0),
    ]
    span = pack_span(st, c, pocket, heights)
    return {"span": span, "stubs": st, "runs": runs, "poly": poly, "margin": m, "face": face, "heights": heights, "foam": (gap, room),
            "height": h, "per_n": per_n, "checks": checks, "ok": all(ok for *_, ok in checks)}
