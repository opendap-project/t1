"""Where the HAT flat cable's board receptacle can go, and in what cable shape: the candidates of board hat-flat-cable
§15 as one evaluation matrix. Plain Python, on the board facts and the case plan.

A candidate is a receptacle pose on the board's back (centre, and the direction the cable leaves it), a cable width and
a bend radius. The route is the one hatroute.py models: the header mated on the receptacle, a straight run of
STRAIGHT mm (HFC-21: stiffener edge 1.0 mm from a bend zone), then the cable folds 180 degrees about an axis across its
run and comes back under itself to the device-side receptacle on the back cover's plane, under the board's. Three
volumes are tested:

- the receptacle's courtyard on the board (what is under it must move: the moved set);
- the fold, from the header's edge to r + t past the straight run, between the two legs (z1 + t/2 down to z2 - t/2);
- the device-side piece under the header: the header's span, from the back cover's inner face up to leg 2.

What a volume meets is graded. Hard: the battery (the pocket's outline from the floor's back face to the back cover;
the receptacle is 1.6 mm and PCB-Z-05 keeps it in the bands, so the pocket is no place for it either), the walls, the
speaker with the shelf that carries it (CB-05, the approved board-area layout) and its contact pads, and the edge connectors and switches (their places are PCB-M-05's).
Soft: every other board part, which a placement change can move; the soft set is the candidate's cost. The fold
radius is r = (z1 - z2 - t) / 2 for one fold; two 90-degree bends at a given radius take r + t along the run instead.
"""
import hatroute

STRAIGHT = 1.0          # mm, HFC-21: a stiffener edge stays 1.0 mm from a bend zone
EXITS = {"-y": (0, -1), "+y": (0, 1), "-x": (-1, 0), "+x": (1, 0)}


def _hits(a, az, b, bz):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3] and az[0] < bz[1] and bz[0] < az[1]


def _box(cx, cy, w, h):
    return [round(cx - w / 2, 4), round(cy - h / 2, 4), round(cx + w / 2, 4), round(cy + h / 2, 4)]


def setting(core, p, facts, speaker="hard"):
    """What every candidate shares: the receptacle's size, the cable's planes, the obstacles and their grade."""
    h = core["hat_cable"]
    rec = next(q for q in facts["parts"] if q["ref"] == h["board_receptacle"])
    ri = hatroute.route_inputs(core, p, facts)
    front = p["board"]["front"]
    fl = core["floor"]["pocket"]
    floor_top, floor_bot = p["planes"]["pocket-floor"]
    cover = p["planes"]["back-cover"][0]
    sp = core["shelf"]["footprint"]
    speaker_pads = {q["ref"] for q in facts["parts"] if q["ref"] in core["shelf"]["pad_refs"]}
    obstacles = [("battery", "hard", list(fl), [cover, floor_bot]),
                 ("speaker", speaker, list(sp), [round(floor_bot - h["speaker_height_mm"], 4), floor_top])]
    for q in facts["parts"]:
        if q["side"] != "back" or q["z"] is None or q["ref"] == rec["ref"] or q["height"] in (None, 0):
            continue
        grade = "hard" if q["edges"] and q["ref"][:1] in "JS" else ("soft" if q["ref"] not in speaker_pads else speaker)
        obstacles.append((q["ref"], grade, q["box"], [round(front + q["z"][0], 4), round(front + q["z"][1], 4)]))
    hx, hy = p["body"][0] / 2 - 1.2, p["body"][1] / 2 - 1.2
    size = (rec["box"][2] - rec["box"][0], rec["box"][3] - rec["box"][1])
    return {"rec": rec, "size": size, "t": ri["t"], "z1": ri["z1"], "z2": ri["z2"], "r_fold": ri["r"],
            "cover": cover, "mated": round(h["mated_stack_mm"] + ri["t"] + h["stiffener_mm"], 4), "board_back": p["board"]["back"], "obstacles": obstacles, "inner": (hx, hy)}


def volumes(s, cx, cy, exit, width, bend):
    """The three volumes of one candidate (plan boxes and z ranges), or None when the cable cannot cover the header."""
    ux, uy = EXITS[exit]
    L, W = s["size"]                                  # the receptacle's long side lies across the exit
    t = s["t"]
    r = s["r_fold"] if bend is None else bend
    if width < L:                                      # the stiffened end spans the header: narrower is a taper
        return None
    rw, rh = (L, W) if uy else (W, L)
    rec = _box(cx, cy, rw, rh)
    reach = STRAIGHT + r + t
    cw = width
    if uy:
        edge = cy + uy * W / 2
        fold = [cx - cw / 2, min(edge, edge + uy * reach), cx + cw / 2, max(edge, edge + uy * reach)]
        dev = [cx - cw / 2, cy - W / 2, cx + cw / 2, cy + W / 2]
    else:
        edge = cx + ux * W / 2
        fold = [min(edge, edge + ux * reach), cy - cw / 2, max(edge, edge + ux * reach), cy + cw / 2]
        dev = [cx - W / 2, cy - cw / 2, cx + W / 2, cy + cw / 2]
    fz = [round(s["z2"] - t / 2, 4), round(s["z1"] + t / 2, 4)]
    dz = [s["cover"], round(s["z2"] + t / 2, 4)]
    rz = [round(s["board_back"] - s["mated"], 4), s["board_back"]]   # receptacle, header, cable and stiffener
    return {"receptacle": (rec, rz), "fold": ([round(v, 4) for v in fold], fz), "device": ([round(v, 4) for v in dev], dz),
            "r": round(r, 4)}


def any_hard(s, vol):
    """Whether a candidate meets anything hard: the search's quick refusal (most of the face is over the battery)."""
    hx, hy = s["inner"]
    for name in ("receptacle", "fold", "device"):
        b, z = vol[name]
        if b[0] < -hx or b[2] > hx or b[1] < -hy or b[3] > hy:
            return True
        if any(g == "hard" and _hits(b, z, ob, oz) for _, g, ob, oz in s["obstacles"]):
            return True
    return False


def grade(s, vol):
    hard, soft = set(), set()
    hx, hy = s["inner"]
    for name in ("receptacle", "fold", "device"):
        b, z = vol[name]
        if b[0] < -hx or b[2] > hx or b[1] < -hy or b[3] > hy:
            hard.add("wall")
        for ref, g, ob, oz in s["obstacles"]:
            if _hits(b, z, ob, oz):
                (hard if g == "hard" else soft).add(ref)
    return sorted(hard), sorted(soft)


def evaluate(core, p, facts, cx, cy, exit, width, bend=None, s=None):
    s = s or setting(core, p, facts)
    vol = volumes(s, cx, cy, exit, width, bend)
    if vol is None:
        return {"at": [cx, cy], "exit": exit, "width": width, "r": None, "hard": ["cable narrower than the header"],
                "soft": []}
    hard, soft = grade(s, vol)
    return {"at": [round(cx, 3), round(cy, 3)], "exit": exit, "width": width, "r": vol["r"], "hard": hard, "soft": soft}


def search(core, p, facts, width, bend=None, step=1.0, speaker="hard"):
    """Every receptacle centre on the back face (step mm) and every exit: the candidates with no hard collision,
    fewest moved parts first."""
    s = setting(core, p, facts, speaker)
    hx, hy = s["inner"]
    out = []
    y = -hy
    while y <= hy + 1e-9:
        x = -hx
        while x <= hx + 1e-9:
            for exit in EXITS:
                vol = volumes(s, x, y, exit, width, bend)
                if vol is None or any_hard(s, vol):
                    continue
                e = evaluate(core, p, facts, x, y, exit, width, bend, s)
                if not e["hard"]:
                    out.append(e)
            x += step
        y += step
    b = s["rec"]["box"]
    c = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)        # nearest the present receptacle first among equals
    return sorted(out, key=lambda e: (len(e["soft"]), round(abs(e["at"][0] - c[0]) + abs(e["at"][1] - c[1]), 4),
                                      e["exit"]))


def table(rows, limit=5):
    out = ["| Receptacle centre (mm) | Cable leaves | Width (mm) | Inside radius (mm) | Moved set | Moved |",
           "|---|---|---|---|---|---|"]
    for e in rows[:limit]:
        out.append("| %.2f, %.2f | %s | %.1f | %.2f | %s | %d |" % (e["at"][0], e["at"][1], e["exit"], e["width"], e["r"],
                                                               ", ".join(e["soft"]) or "-", len(e["soft"])))
    if not rows:
        out.append("| none | | | | | |")
    return out


def speaker_homes(core, p, facts, cand, step=0.5):
    """For a candidate that moves the speaker (option a): every pose of the speaker and its shelf in the bottom band
    (its 15 x 11 mm outline, either way round), clear of the hard obstacles and of the candidate's cable volumes.
    Rows: pose, the board parts under it that reach the shelf (to move), distance to the bottom wall and to the right
    wall (T1-016: the speaker at the bottom edge, on the right)."""
    s = setting(core, p, facts, speaker="soft")
    vol = volumes(s, cand["at"][0], cand["at"][1], cand["exit"], cand["width"], cand["r"])
    sp = core["shelf"]["footprint"]
    w0, h0 = sp[2] - sp[0], sp[3] - sp[1]
    floor_top, floor_bot = p["planes"]["pocket-floor"]
    z = [round(floor_bot - core["hat_cable"]["speaker_height_mm"], 4), floor_top]
    hx, hy = s["inner"]
    band = core["floor"]["pocket"][1]
    out = []
    for w, h in ((w0, h0), (h0, w0)):
        y = -hy
        while y + h <= band + 1e-9:
            x = -hx
            while x + w <= hx + 1e-9:
                b = [round(x, 4), round(y, 4), round(x + w, 4), round(y + h, 4)]
                bad = any(_hits(b, z, v[0], v[1]) for k, v in vol.items() if k != "r")
                hard = bad or any(g == "hard" and _hits(b, z, ob, oz) for ref, g, ob, oz in s["obstacles"]
                                  if ref != "speaker")
                if not hard:
                    soft = sorted(ref for ref, g, ob, oz in s["obstacles"]
                                  if g == "soft" and ref != "speaker" and _hits(b, z, ob, oz))
                    out.append({"box": b, "under": soft, "bottom_gap": round(y + hy, 3), "right_gap": round(hx - b[2], 3)})
                x += step
            y += step
    return sorted(out, key=lambda e: (len(e["under"]), e["bottom_gap"], e["right_gap"]))
