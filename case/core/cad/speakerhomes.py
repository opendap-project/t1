"""Every home for the speaker module in the whole device, as an evaluation matrix. Plain Python, on the board facts,
the case plan and core.toml [speaker_search].

A pose is the speaker (the data sheet's maximum outline) with its front `gasket_mm` from one outer face (a wall or the
back cover), in any of its two orientations about that face's normal, on a `step_mm` grid, at any height between the
back cover and the board. The module around it is the speaker grown by `wall_mm` on every side but its front. A pose
is refused when the module leaves the cavity, or meets the case's material, the battery and its contacts, an edge
connector or switch, or the HAT cable's volumes (both cables of [speaker_search]); the board's other back parts it
meets are its moved set. Scored per pose: the face's use (rank), the moved set, the back volume (the free prism behind
the speaker inside its outline, less the back wall), the distances to the microphones, to the radio (its parts, its
area and the antenna wall), to the magnet-sensitive parts and to the amplifier, and the connection (springs when the
module's face towards the board is within `spring_reach_mm` of bare board, otherwise a flex or wires).
"""
import math

import hatposes

AX = {"x": 0, "y": 1, "z": 2}


def _box3(b, z):
    return [b[0], b[1], z[0], b[2], b[3], z[1]]


def _hit(a, b):
    return all(a[i] < b[i + 3] - 1e-9 and b[i] < a[i + 3] - 1e-9 for i in range(3))


def _dist(a, b):
    d = [max(0.0, b[i] - a[i + 3], a[i] - b[i + 3]) for i in range(3)]
    return math.sqrt(sum(v * v for v in d))


def setting(core, p, facts):
    ss = core["speaker_search"]
    s = hatposes.setting(core, p, facts, speaker="soft")
    hard, soft = [], []
    for f in p["features"]:
        if f["op"] != "add" or f["id"] in ("shell",) or f["id"].startswith(("speaker", "shelf")):
            continue
        if f["kind"] == "box":
            hard.append((f["id"], _box3(f["box"], f["z"])))
        elif f["kind"] == "cyl":
            (x, y), r = f["at"], f["r"]
            hard.append((f["id"], _box3([x - r, y - r, x + r, y + r], f["z"])))
    for ref, g, b, z in s["obstacles"]:
        if ref != "speaker":
            (hard if g == "hard" else soft).append((ref, _box3(b, z)))
    for c in ss["cables"]:
        vol = hatposes.volumes(s, c["at"][0], c["at"][1], c["exit"], c["width"], c["r"], c.get("route", "under"))
        hard += [("cable-%s-%s" % (c["id"], k), _box3(v[0], v[1])) for k, v in vol.items() if k != "r"]
    parts = {q["ref"]: q for q in facts["parts"]}
    front = p["board"]["front"]

    def pbox(ref):
        q = parts[ref]
        return _box3(q["box"], [front + q["z"][0], front + q["z"][1]] if q["side"] == "back" else
                     [front + q["z"][0], front + q["z"][1]])
    hx, hy = s["inner"]
    return {"hard": hard, "soft": soft, "hx": hx, "hy": hy, "ri": p["corner_radius"] - 1.2 if "corner_radius" in p
            else core_radius(p) - 1.2, "cover": s["cover"], "board_back": p["board"]["back"], "pbox": pbox,
            "board_outline": p["board"]["outline"]}


def core_radius(p):
    return next(f["radius"] for f in p["features"] if f["id"] == "shell")


def inside(m, st):
    hx, hy, ri = st["hx"], st["hy"], st["ri"]
    if m[0] < -hx - 1e-9 or m[3] > hx + 1e-9 or m[1] < -hy - 1e-9 or m[4] > hy + 1e-9:
        return False
    if m[2] < st["cover"] - 1e-9 or m[5] > st["board_back"] + 1e-9:
        return False
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = (m[3] if sx > 0 else m[0]), (m[4] if sy > 0 else m[1])
            cx, cy = sx * (hx - ri), sy * (hy - ri)
            if sx * px > sx * cx and sy * py > sy * cy and math.hypot(px - cx, py - cy) > ri + 1e-9:
                return False
    return True


def poses(core, st):
    """Every (face, mount, orientation, box) with the sound leaving through the face: the speaker with its front to the
    face ("front"), or, for a wall, lying flat with its front down over a front gap and a duct to the wall ("duct",
    a side-firing module; the box is the speaker and its front gap)."""
    ss = core["speaker_search"]
    a, b, t = (v + ss["outline_tol_mm"] for v in ss["outline_mm"])
    g, w, step = ss["gasket_mm"], ss["wall_mm"], ss["step_mm"]
    lo = [-st["hx"], -st["hy"], st["cover"]]
    hi = [st["hx"], st["hy"], st["board_back"]]
    for f in ss["faces"]:
        ax, sgn = AX[f["face"][1]], (1 if f["face"][0] == "+" else -1)
        others = [i for i in range(3) if i != ax]
        mounts = [("front", t)] if ax == 2 else [("front", t), ("duct", None)]
        for mount, thin in mounts:
            for da, db in ((a, b), (b, a)):
                if mount == "front":
                    dims = [0, 0, 0]
                    dims[ax], dims[others[0]], dims[others[1]] = t, da, db
                    f0 = hi[ax] - g - t if sgn > 0 else lo[ax] + (g if ax != 2 else 0.0)
                    yield from _grid(f, mount, ax, sgn, dims, f0, others, lo, hi, w, step)
                else:
                    dims = [0, 0, 0]
                    dims[2], dims[ax], dims[others[0]] = t + ss["duct_front_gap_mm"], da, db
                    f0 = hi[ax] - g - da if sgn > 0 else lo[ax] + g
                    z0 = lo[2] + ss.get("duct_floor_mm", w)
                    u0 = lo[others[0]] + w
                    while u0 + dims[others[0]] + w <= hi[others[0]] + 1e-9:
                        lo3 = [0, 0, 0]
                        lo3[ax], lo3[others[0]], lo3[2] = f0, u0, z0
                        yield f, mount, ax, sgn, [round(lo3[i], 4) for i in range(3)] + \
                            [round(lo3[i] + dims[i], 4) for i in range(3)]
                        u0 += step


def _grid(f, mount, ax, sgn, dims, f0, others, lo, hi, w, step):
    u0 = lo[others[0]] + w
    while u0 + dims[others[0]] + w <= hi[others[0]] + 1e-9:
        v0 = lo[others[1]] + w
        while v0 + dims[others[1]] + w <= hi[others[1]] + 1e-9:
            lo3 = [0, 0, 0]
            lo3[ax], lo3[others[0]], lo3[others[1]] = f0, u0, v0
            yield f, mount, ax, sgn, [round(lo3[i], 4) for i in range(3)] + [round(lo3[i] + dims[i], 4) for i in range(3)]
            v0 += step
        u0 += step


def module(spk, ax, sgn, w):
    m = [spk[i] - w for i in range(3)] + [spk[i + 3] + w for i in range(3)]
    if sgn > 0:
        m[ax + 3] = spk[ax + 3]
    else:
        m[ax] = spk[ax]
    return m


def back_depth(spk, ax, sgn, st, things):
    """Free depth behind the speaker inside its outline, up to the first thing or the far wall."""
    far = st["cover"] if ax == 2 and sgn > 0 else None
    limits = [-st["hx"], -st["hy"], st["cover"]], [st["hx"], st["hy"], st["board_back"]]
    if sgn < 0:
        edge, end = spk[ax + 3], limits[1][ax]
        for _, b in things:
            if all(b[i] < spk[i + 3] and spk[i] < b[i + 3] for i in range(3) if i != ax) and b[ax] >= edge - 1e-9:
                end = min(end, b[ax])
        return end - edge
    edge, end = spk[ax], limits[0][ax]
    for _, b in things:
        if all(b[i] < spk[i + 3] and spk[i] < b[i + 3] for i in range(3) if i != ax) and b[ax + 3] <= edge + 1e-9:
            end = max(end, b[ax + 3])
    return edge - end if far is None else edge - end


def chamber(spk, ax, sgn, st, things, w, cl, step=0.25):
    """The largest box grown from the speaker away from its front (back first, then sideways and up or down) whose
    walls (`w`, `cl` clear) stay in the cavity and meet nothing: the back volume a moulded or module enclosure can
    take there."""
    r = list(spk)
    dirs = [(ax, -sgn)] + [(i, d) for i in range(3) if i != ax for d in (-1, 1)]

    def ok(b):
        g = [b[i] - w - cl for i in range(3)] + [b[i + 3] + w + cl for i in range(3)]
        g[ax if sgn < 0 else ax + 3] = b[ax if sgn < 0 else ax + 3]
        m = [b[i] - w for i in range(3)] + [b[i + 3] + w for i in range(3)]
        m[ax if sgn < 0 else ax + 3] = b[ax if sgn < 0 else ax + 3]
        return inside(m, st) and not any(_hit(g, o) for _, o in things)
    for _ in range(2):
        for i, d in dirs:
            while True:
                b = list(r)
                if d > 0:
                    b[i + 3] += step
                else:
                    b[i] -= step
                if not ok(b):
                    break
                r = b
    return r


def contact_site(ss, st, things, mc, grid=0.5):
    """Where the module's springs meet the board: a window for the pads (their pitch along x or y) on bare board over
    the module's footprint (or, with `board_pads` set, at those pads only), `board_edge_mm` inside the board's outline, outside the keep-out areas, with a tower from the module's top to `clearance` below the
    lowest thing over the window grown by `clearance`. The site whose springs are shortest, then nearest the module's
    centre. None when no window fits."""
    c = ss["contact"]
    things = [(r, b) for r, b in things if r not in c.get("pad_refs", [])]   # the pads themselves, once placed
    cl = ss["clearance_mm"]
    n, pad, pitch = c["pads"], c["pad_mm"], c["pitch_mm"]
    long_ = pad + (n - 1) * pitch
    edge = c["board_edge_mm"]
    best = None
    fixed = c.get("board_pads")
    if fixed:
        xs, ys = [q[0] for q in fixed], [q[1] for q in fixed]
        win = [min(xs) - pad / 2, min(ys) - pad / 2, max(xs) + pad / 2, max(ys) + pad / 2]
        if not (mc[0] <= win[0] and win[2] <= mc[3] and mc[1] <= win[1] and win[3] <= mc[4]):
            return None
        return _site(st, things, mc, win, cl, c["keepout"])
    for wx, wy in ((long_, pad), (pad, long_)):
        x = mc[0]
        while x + wx <= mc[3] + 1e-9:
            y = mc[1]
            while y + wy <= mc[4] + 1e-9:
                win = [x, y, x + wx, y + wy]
                bo = st["board_outline"]
                if win[0] < bo[0] + edge or win[1] < bo[1] + edge or win[2] > bo[2] - edge or win[3] > bo[3] - edge or any(win[0] < k[2] and k[0] < win[2] and win[1] < k[3] and k[1] < win[3] for k in c["keepout"]):
                    y += grid
                    continue
                col = [win[0], win[1], mc[5], win[2], win[3], st["board_back"]]
                if any(_hit(col, b) for _, b in things):
                    y += grid
                    continue
                g = [win[0] - cl, win[1] - cl, mc[5], win[2] + cl, win[3] + cl, st["board_back"]]
                low = min([b[2] for _, b in things if _hit(g, b)] + [st["board_back"] + cl])
                tower = max(mc[5], low - cl)
                cand = {"window": [round(v, 3) for v in win], "tower_top": round(tower, 3),
                        "spring_mm": round(st["board_back"] - tower, 3)}
                d = abs((win[0] + win[2]) / 2 - (mc[0] + mc[3]) / 2) + abs((win[1] + win[3]) / 2 - (mc[1] + mc[4]) / 2)
                k = (cand["spring_mm"], round(d, 3))
                if best is None or k < best[0]:
                    best = (k, cand)
                y += grid
            x += grid
    return best[1] if best else None


def _site(st, things, mc, win, cl, keepout):
    if any(win[0] < k[2] and k[0] < win[2] and win[1] < k[3] and k[1] < win[3] for k in keepout):
        return None
    if any(_hit([win[0], win[1], mc[5], win[2], win[3], st["board_back"]], b) for _, b in things):
        return None
    g = [win[0] - cl, win[1] - cl, mc[5], win[2] + cl, win[3] + cl, st["board_back"]]
    low = min([b[2] for _, b in things if _hit(g, b)] + [st["board_back"] + cl])
    tower = max(mc[5], low - cl)
    return {"window": [round(v, 3) for v in win], "tower_top": round(tower, 3),
            "spring_mm": round(st["board_back"] - tower, 3)}


def evaluate(core, p, facts, st=None, refused=None):
    ss = core["speaker_search"]
    st = st or setting(core, p, facts)
    w, cl = ss["wall_mm"], ss["clearance_mm"]
    mic = []
    for m in ss["mics"]:
        mic.append((m["id"], st["pbox"](m["ref"]) if "ref" in m else m["at"] + m["at"]))
    radio = [st["pbox"](r) for r in ss["radio_refs"]]
    ra = ss["radio_area"]
    sens = [st["pbox"](r) for r in ss["sensitive_refs"]]
    amp = st["pbox"](ss["amp_ref"])
    rows = []
    for f, mount, ax, sgn, spk in poses(core, st):
        m = module(spk, ax, sgn, w)
        k = (f["face"], mount)
        if not inside(m, st):
            if refused is not None:
                refused.setdefault(k, {}).setdefault("cavity", 0)
                refused[k]["cavity"] += 1
            continue
        grown = [m[i] - cl for i in range(3)] + [m[i + 3] + cl for i in range(3)]
        grown[ax if sgn < 0 else ax + 3] = m[ax if sgn < 0 else ax + 3]
        hits = [r for r, b in st["hard"] if _hit(grown, b)]
        if hits:
            if refused is not None:
                why = "cable" if any(h.startswith("cable") for h in hits) else \
                    "battery" if "battery" in hits else "case" if any(not h[:1].isupper() for h in hits) else "edge part"
                refused.setdefault(k, {}).setdefault(why, 0)
                refused[k][why] += 1
            continue
        moved = sorted(r for r, b in st["soft"] if _hit(grown, b))
        things = st["hard"] + [(r, b) for r, b in st["soft"] if r not in moved]
        depth = back_depth(spk, ax, sgn, st, things) - cl - w
        inner = [spk[i + 3] - spk[i] for i in range(3) if i != ax]
        vol = max(depth, 0.0) * inner[0] * inner[1] / 1000.0
        room = chamber(spk, ax, sgn, st, things, w, cl)
        vbox = (math.prod(room[i + 3] - room[i] for i in range(3)) - math.prod(spk[i + 3] - spk[i] for i in range(3)))
        mc = [room[i] - w for i in range(3)] + [room[i + 3] + w for i in range(3)]
        site = contact_site(ss, st, things, mc)
        springs = site is not None and site["spring_mm"] <= ss["spring_reach_mm"] + 1e-9
        gap = site["spring_mm"] if site else None
        c = [(m[i] + m[i + 3]) / 2 for i in range(3)]
        ac = [(amp[i] + amp[i + 3]) / 2 for i in range(3)]
        rows.append({
            "face": f["face"], "mount": mount, "rank": f["rank"], "speaker": spk, "module": [round(v, 3) for v in m],
            "moved": moved, "back_depth": round(depth, 2), "prism_cc": round(vol, 3),
            "back_cc": round(vbox / 1000.0, 3), "chamber": [round(v, 3) for v in room],
            "mic": {k: round(_dist(m, b), 1) for k, b in mic},
            "radio": round(min([_dist(m, b) for b in radio] + [_dist(m, [ra[0], ra[1], -99, ra[2], ra[3], 99])]), 1),
            "antenna_wall": round(st["hy"] - m[4], 1),
            "sensitive": round(min(_dist(m, b) for b in sens), 1),
            "amp_mm": round(abs(c[0] - ac[0]) + abs(c[1] - ac[1]), 1),
            "connection": "springs" if springs else "flex or wires", "gap_to_board": gap, "pads": site})
    return rows


def key(r, rated):
    return (r["rank"], len(r["moved"]), r["back_cc"] < rated, r["connection"] != "springs",
            -min(r["mic"].values()), r["amp_mm"])


def best(rows, rated, n=3, sep=8.0):
    """The best n homes, each at least `sep` mm (plan) from the ones before (distinct places, not neighbours)."""
    out = []
    for r in sorted(rows, key=lambda r: key(r, rated)):
        c = ((r["module"][0] + r["module"][3]) / 2, (r["module"][1] + r["module"][4]) / 2)
        if all(math.hypot(c[0] - o[0], c[1] - o[1]) >= sep for o, _ in out):
            out.append((c, r))
        if len(out) == n:
            break
    return [r for _, r in out]


def per_face(rows, rated):
    """The best home on each face: the matrix's summary rows."""
    seen = {}
    for r in sorted(rows, key=lambda r: key(r, rated)):
        seen.setdefault(r["face"], r)
    return seen


def conn(r):
    if not r["pads"]:
        return r["connection"]
    w = r["pads"]
    length = "any spring length" if w["spring_mm"] < 0.05 else "springs %.1f mm or longer" % w["spring_mm"]
    return "%s: pads in x %.2f..%.2f, y %.2f..%.2f; tower up to z %.2f, %s" % (
        r["connection"], w["window"][0], w["window"][2], w["window"][1], w["window"][3], w["tower_top"], length)


def report(core, p, facts):
    ss = core["speaker_search"]
    refused = {}
    rows = evaluate(core, p, facts, refused=refused)
    rated = ss["rated_box_cc"]
    names = {f["face"]: f for f in ss["faces"]}
    out = ["# Speaker homes in the whole device", "",
           "Generated by `cad/speakerhomes.py` from core.toml [speaker_search]; do not edit. The speaker at the data "
           "sheet's maximum outline (%s), in a module with %.1f mm walls; %s." % (
               " x ".join("%.1f" % (v + ss["outline_tol_mm"]) for v in ss["outline_mm"]), ss["wall_mm"],
               ss["assumptions_status"]), "",
           "## Best home per face and mount", "",
           "| Face | Mount | Poses | Refused (why) | Speaker box (x0 y0 z0 x1 y1 z1) | Moved | Back volume (cm³) | "
           "Main mic | Ambient mic | Radio | Antenna wall | IMU | Amp (plan) | Connection | Port use |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    dfm = {d["mount"]: d for d in ss["dfm"]}
    keys = sorted({(r["face"], r["mount"]) for r in rows} | set(refused), key=lambda k: (names[k[0]]["rank"], k))
    for k in keys:
        rs = sorted([r for r in rows if (r["face"], r["mount"]) == k], key=lambda r: key(r, rated))
        why = ", ".join("%s %d" % kv for kv in sorted(refused.get(k, {}).items()))
        if not rs:
            out.append("| %s | %s | 0 | %s | none | | | | | | | | | | %s |" % (names[k[0]]["name"], k[1], why,
                                                                              names[k[0]]["note"]))
            continue
        r = rs[0]
        out.append("| %s | %s | %d | %s | %s | %s | %.2f | %.1f | %.1f | %.1f | %.1f | %.1f | %.1f | %s | %s |" % (
            names[k[0]]["name"], k[1], len(rs), why, " ".join("%.2f" % v for v in r["speaker"]),
            ", ".join(r["moved"]) or "none", r["back_cc"], r["mic"]["main"], r["mic"]["ambient"], r["radio"],
            r["antenna_wall"], r["sensitive"], r["amp_mm"], conn(r), names[k[0]]["note"]))
    out.append("| faceplate | top centre | - | last resort | not searched | | | | | | | | | faceplate interface | %s |"
               % ss["faceplate_last_resort"])
    out += ["", "## Design for manufacturing and ingress, per mount", "",
            "| Mount | Tooling, low scale | Tooling, high scale | Assembly, low scale | Assembly, high scale | Yield risk | "
            "Repair | Ingress (IP65 aimed at) |", "|---|---|---|---|---|---|---|---|"]
    for d in ss["dfm"]:
        out.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (d["mount"], d["tooling_low"], d["tooling_high"],
                                                                  d["assembly_low"], d["assembly_high"], d["yield"],
                                                                  d["repair"], d["ingress"]))
    out += ["", "## The best three distinct homes", ""]
    for i, r in enumerate(best(rows, rated), 1):
        out.append("%d. %s, %s: speaker %s, chamber %s, back volume %.2f cm³, moved %s, %s." % (
            i, names[r["face"]]["name"], r["mount"], r["speaker"], r["chamber"], r["back_cc"],
            ", ".join(r["moved"]) or "none", conn(r)))
    return "\n".join(out) + "\n", rows


if __name__ == "__main__":
    import plan
    c, e, f = plan.inputs()
    text, _ = report(c, plan.plan(c, e, f), f)
    print(text)
