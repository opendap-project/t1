"""The case core as data: every feature the FreeCAD writer builds and the checks measure, computed from the envelope
record, the board export's facts and core.toml. Plain Python (3.9 and later: freecadcmd runs it too).

Frame (CASE-012): origin at the device centre, +x across, +y towards the top wall, +z towards the faceplate, mm.
The thickness stack (envelope.toml, front to back) sets the planes; the board facts' z = 0 is the board's front face,
which sits at the bottom of the display gap, so a board z maps to board_front + z.

A feature is {id, kind, op, z: [z0, z1], ...}: kind "rrect" (centre (0, 0), size, radius), "box" (box [x0, y0, x1, y1])
or "cyl" (at [x, y], r); op "add" (material) or "cut" (removed from the adds it overlaps). Positions are rounded to
ND decimals so the plan is byte-stable.
"""
import json
import os
import re

ND = 4
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))


def _r(v):
    v = round(v, ND)
    return 0.0 if v == 0 else v


def load_toml(path):
    try:
        import tomllib
    except ImportError:          # freecadcmd's Python may predate 3.11
        import tomli as tomllib  # noqa: F401
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def inputs(core_path=os.path.join(HERE, "..", "core.toml"), repo=REPO):
    core = load_toml(core_path)
    env = load_toml(os.path.join(repo, core["sources"]["envelope"]))
    with open(os.path.join(repo, core["sources"]["board_facts"])) as fh:
        facts = json.load(fh)
    d = load_toml(os.path.join(repo, core["sources"]["faceplate_interface"]))["mechanical"]["display"]
    (w, h), (cx, cy) = d["size_mm"], d["centre_mm"]
    facts = dict(facts, display=[_r(cx - w / 2), _r(cy - h / 2), _r(cx + w / 2), _r(cy + h / 2)])
    al = load_toml(os.path.join(repo, core["sources"]["faceplate_interface"]))["mechanical"].get("alignment")
    if al:
        facts = dict(facts, faceplate_alignment=al)
    return core, env, facts


def alignment_grooves(al, hx, hy, top):
    """The faceplate's locating grooves (faceplate interface [mechanical] alignment): a cut per groove in its wall's
    inner face, its width along the wall and its depth into it, from its z range's bottom to the wall's front rim."""
    (w, d), z, out = al["groove_mm"], [_r(al["groove_z_mm"][0]), _r(top + 0.01)], []
    for g in al["grooves"]:
        (x, y), s = g["at_mm"], {"top": 1, "bottom": -1, "right": 1, "left": -1}[g["wall"]]
        box = (_box(x - w / 2, min(s * hy - 0.01 * s, s * (hy + d)), x + w / 2, max(s * hy - 0.01 * s, s * (hy + d)))
               if g["wall"] in ("top", "bottom") else
               _box(min(s * hx - 0.01 * s, s * (hx + d)), y - w / 2, max(s * hx - 0.01 * s, s * (hx + d)), y + w / 2))
        out.append({"id": "faceplate-groove-" + g["wall"], "kind": "box", "op": "cut", "box": box, "z": z,
                    "sets": g["sets"]})
    return out


def planes(env):
    """z of each layer's front and back face, front to back from +thickness/2."""
    z = env["body"]["thickness_mm"] / 2
    out = {}
    for layer in env["layer"]:
        out[layer["id"]] = (_r(z), _r(z - layer["thickness_mm"]))
        z -= layer["thickness_mm"]
    out["back"] = _r(z)
    return out


def _box(x0, y0, x1, y1):
    return [_r(x0), _r(y0), _r(x1), _r(y1)]


def _grow(b, d):
    return _box(b[0] - d, b[1] - d, b[2] + d, b[3] + d)


def _overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def speaker_box_plan(core, facts):
    """The speaker box's plan (case/speaker-box/cad/plan.py, loaded by path: it shares this module's name)."""
    import importlib.util
    path = os.path.join(REPO, "case", "speaker-box", "cad", "plan.py")
    spec = importlib.util.spec_from_file_location("speaker_box_plan", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    box = mod.load_toml(os.path.join(REPO, core["sources"]["speaker_box"]))
    return box, mod.plan(box, core, facts)


def speaker_mount(core, facts, board_front):
    box, bp = speaker_box_plan(core, facts)
    m = box["mount"]
    dw = m["dowel"]
    out = []
    for lug in bp["lugs"]:
        out.append({"id": lug["id"], "kind": "box", "op": "add", "box": lug["box"], "z": lug["z"]})
    for key, lug in (("dowel_slot", bp["lugs"][0]), ("dowel_round", bp["lugs"][1])):
        out.append({"id": "speaker-%s" % key.replace("_", "-"), "kind": "cyl", "op": "cut", "at": bp["sites"][key],
                    "r": _r(dw["d_mm"] / 2), "z": [_r(lug["z"][0] - 0.01), _r(lug["z"][0] + dw["press_mm"])]})
    lug, ins = bp["lugs"][1], m["insert"]
    (x, y), r = bp["sites"]["screw"], ins["boss_mm"] / 2
    # the insert's boss (case/studies/speaker-screw, heat-set-boss): grown from the lug toward the board, its top
    # the insert's clearance under the lowest back part over it
    over = [board_front + q["z"][0] for q in facts["parts"] if q["side"] == "back" and q.get("z") and
            _overlap(q["box"], [x - r, y - r, x + r, y + r])]
    top = _r(min(over) - ins["boss_top_clearance_mm"]) if over else lug["z"][1]
    out.append({"id": "speaker-insert-boss", "kind": "cyl", "op": "add", "at": [x, y], "r": _r(r),
                "z": [lug["z"][0], max(top, lug["z"][1])]})
    out.append({"id": "speaker-insert-hole", "kind": "cyl", "op": "cut", "at": [x, y],
                "r": _r(ins["hole_mm"] / 2), "z": [_r(lug["z"][0] - 0.01), _r(lug["z"][0] + ins["hole_depth_mm"])]})
    return out


def back_cover_catches(core):
    """The back cover's core features (case/back-cover/cad/plan.py, loaded by path: it shares this module's name)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("back_cover_plan",
                                                  os.path.join(REPO, "case", "back-cover", "cad", "plan.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    cover, _, env = mod.inputs()
    return mod.plan(cover, core, env)["core_features"]


def pocket_floor_split(feats, P, hx, board_back, hy=None):
    """The pocket floor's split (case/pocket-floor/cad/plan.py, loaded by path: it shares this module's name)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("pocket_floor_plan",
                                                  os.path.join(REPO, "case", "pocket-floor", "cad", "plan.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.split(feats, P, hx, board_back, hy=hy)


def mounting_holes(core, facts):
    """The board's screw holes: every hole but the in-plane datum's (core.toml [board_datum] datum_refs)."""
    skip = set(core.get("board_datum", {}).get("datum_refs", []))
    return [h for h in facts["holes"] if h["ref"] not in skip]


def side_key_caps(core, hx, W):
    """The side keys' caps (case ADR 0009 item 3): per cap, its opening through the wall's skin, its flange's
    counterbore in the wall's inner face, and a stop lug on the inner face at each end of the flange."""
    sk = core["side_keys"]
    zc, fl, ov = sk["cap_axis_z_mm"], sk["flange_mm"], sk["stop_overlap_mm"]
    depth = _r(W / 2 - hx - sk["cap_skin_mm"])
    out = []
    for c in sk["caps"]:
        s, n = c["side"], c["name"]
        y0, y1 = c["y_mm"] - c["length_mm"] / 2, c["y_mm"] + c["length_mm"] / 2
        z0, z1 = zc - c["height_mm"] / 2, zc + c["height_mm"] / 2
        inner, outer = s * (hx - 0.01), s * (W / 2 + 1)
        rnd = c.get("round", "both")
        out.append({"id": "cap-%s-opening" % n, "kind": "box", "op": "cut", "box": _box(min(inner, outer), y0,
                    max(inner, outer), y1), "z": [_r(z0), _r(z1)], "radius_yz": c["radius_mm"], "round": rnd})
        cb0, cb1, cb = y0 - fl, y1 + fl, s * (hx + depth)
        out.append({"id": "cap-%s-counterbore" % n, "kind": "box", "op": "cut",
                    "box": _box(min(inner, cb), cb0, max(inner, cb), cb1), "z": [_r(z0 - fl), _r(z1 + fl)],
                    "radius_yz": _r(c["radius_mm"] + fl), "round": rnd})
        # the stop's face: the flange's inner face at rest (the counterbore's floor less the flange) less the travel
        face = _r(hx + depth - fl - c["free_travel_mm"])
        # each lug runs on past the counterbore's end into the wall (key) and into the wall's face (0.1), so it is
        # rooted in solid wall, not touching it along an edge; the flange at rest stays 0.1 clear of the root
        k, root = sk["stop_key_mm"], s * (hx + 0.1)
        for end, (a, b) in (("low", (y0 - fl - k, y0 - fl + ov)), ("high", (y1 + fl - ov, y1 + fl + k))):
            out.append({"id": "cap-%s-stop-%s" % (n, end), "kind": "box", "op": "add",
                        "box": _box(min(s * face, root), a, max(s * face, root), b), "z": list(sk["stop_z_mm"])})
    return out


def membrane_pocket(core, hy):
    """The acoustic membrane's pocket in the bottom wall's inner face round the slit (case ADR 0004 item 4)."""
    sl, land, m = core["speaker"]["slit"], core["speaker"]["membrane_land_mm"], core["membrane"]
    return [{"id": "membrane-pocket", "kind": "box", "op": "cut",
             "box": _box(sl["x"][0] - land, -hy - m["depth_mm"], sl["x"][1] + land, -hy + 0.01),
             "z": [_r(sl["z"][0] - land), _r(sl["z"][1] + land)]}]


def interior_features(core, repo=REPO):
    """What the studies decide inside the core (cad/interior.py writes it): plan features and the sheet's cuts."""
    path = os.path.join(repo, core["side_keys"]["interior"])
    if not os.path.exists(path):
        return [], []
    d = load_toml(path)
    sheet = [dict(f, z=None) for f in d.get("sheet_cut", [])]
    return list(d.get("feature", [])), sheet


def plan(core, env, facts, interior=True):
    """The core's plan. interior=False leaves out what cad/interior.py generates from the studies (the studies read
    the plan without it, so their layout does not depend on itself)."""
    P = planes(env)
    W, H = env["body"]["width_mm"], env["body"]["height_mm"]
    wall = env["case"]["wall_mm"]
    hx, hy = W / 2 - wall, H / 2 - wall                     # inner wall faces
    board_front = P["display-gap"][1]
    tb = facts["board"]["thickness"]
    board_back = _r(board_front - tb)
    floor_top, floor_bot = P["pocket-floor"]
    seat = P["display-gap"][0]                              # the faceplate's back plane: the display's back face
    walls_z = [P["back-cover"][1], P["lens-oca"][0]]        # walls from the back cover's outer face to the front
    sh = core["shell"]
    R = env["case"]["corner_radius_mm"]                     # the envelope record carries it (provisional there)

    def zb(z):
        return _r(board_front + z)

    feats = [
        {"id": "shell", "kind": "rrect", "op": "add", "size": [W, H], "radius": R, "z": walls_z},
        {"id": "cavity", "kind": "rrect", "op": "cut", "size": [_r(2 * hx), _r(2 * hy)], "radius": _r(R - wall),
         "z": walls_z},
    ]

    # the walls relieved in the board's band (board ADR 0036's datum option): the cavity 0.1 larger from the board's
    # back to its front, concentric, so the located board's edges keep off the walls
    rl = core["board_mount"].get("wall_relief_mm", 0)
    if rl:
        feats.append({"id": "wall-relief-board-band", "kind": "rrect", "op": "cut",
                      "size": [_r(2 * (hx + rl)), _r(2 * (hy + rl))], "radius": _r(R - wall + rl),
                      "z": [board_back, _r(board_front)]})

    # pocket floor over the pocket's y range (CB-04), full cavity width, fused to the side walls
    pocket = core["floor"]["pocket"]
    feats.append({"id": "floor", "kind": "box", "op": "add", "box": _box(-hx, pocket[1], hx, pocket[3]),
                  "z": [floor_bot, floor_top]})
    s = core["shelf"]
    if s.get("built", True):                            # the S9 shelf (CB-05 before board ADR 0035)
        fp = s["footprint"]
        feats.append({"id": "shelf", "kind": "box", "op": "add", "box": _box(fp[0], -hy, fp[2], fp[3]),
                      "z": [floor_bot, floor_top]})
        for i, p in enumerate(s["pads"]):
            feats.append({"id": "shelf-pad-%d" % (i + 1), "kind": "cyl", "op": "cut", "at": [_r(p[0]), _r(p[1])],
                          "r": _r(s["pad_window_mm"] / 2), "z": [floor_bot, floor_top]})
    if "speaker" in core:                               # board ADR 0035: the speaker box's port through the bottom wall
        sl = core["speaker"]["slit"]
        feats.append({"id": "speaker-slit", "kind": "box", "op": "cut",
                      "box": [_r(sl["x"][0]), _r(-hy - 1.21), _r(sl["x"][1]), _r(-hy + 0.01)], "z": list(sl["z"])})

    # the speaker box's mount (case ADR 0004): a lug from the left wall over its fin and one from the bottom wall over
    # its ear, their undersides its seats; a dowel's blind hole in each (pressed from below) and the screw's tap hole
    if "speaker_box" in core.get("sources", {}):
        feats += speaker_mount(core, facts, board_front)
    if "membrane" in core:
        feats += membrane_pocket(core, hy)

    # the back cover's catches (case ADR 0005): a recess in a wall's inner face per snap hook, a seat ledge beside
    # each, and a pry scallop in the back rim
    if "back_cover" in core.get("sources", {}):
        feats += back_cover_catches(core)

    # the board's in-plane datum (board ADR 0035): a pillar per locating pin, from the floor's top to the board's back
    # face, with the dowel's reamed hole through it and the floor
    bd = core.get("board_datum")
    if bd and bd.get("chosen") == "pins":
        dw = bd["dowel"]
        n = len(bd["pin_sites_mm"])
        press = bd.get("pin_press_d_mm", [dw["d_mm"]] * n)
        pillar = bd.get("pin_pillar_by_pin_mm", [bd["pin_pillar_mm"]] * n)
        for i, (x, y) in enumerate(bd["pin_sites_mm"], 1):
            feats.append({"id": "datum-pillar-%d" % i, "kind": "cyl", "op": "add", "at": [x, y],
                          "r": _r(pillar[i - 1] / 2), "z": [floor_top, board_back]})
            feats.append({"id": "datum-pillar-%d-hole" % i, "kind": "cyl", "op": "cut", "at": [x, y],
                          "r": _r(press[i - 1] / 2), "z": [_r(board_back - dw["press_mm"]), board_back]})

    # board bosses (CB-09) from the floor's back face to the board's back face, each tied to its nearest walls
    bm = core["board_mount"]
    cb_floor = _r(floor_bot + bm.get("counterbore_depth_mm", 0.0))
    seats = []
    for h in mounting_holes(core, facts):
        x, y = h["at"]
        od = bm.get("boss_od_by_hole_mm", {}).get(h["ref"], bm["boss_od_mm"])
        hs = head_seat(bm, h, od, facts, zb, cb_floor)
        seats.append(hs)
        bot = cb_floor if hs["form"] == "open" else floor_bot
        feats.append({"id": "boss-" + h["ref"], "kind": "cyl", "op": "add", "at": [x, y], "r": _r(od / 2),
                      "z": [bot, board_back], "hole": h["ref"]})
        if hs["form"] == "collar":                    # the counterbore's band thickened to a mouldable wall
            feats.append({"id": "boss-%s-collar" % h["ref"], "kind": "cyl", "op": "add", "at": [x, y],
                          "r": _r(hs["od"] / 2), "z": [floor_bot, cb_floor], "hole": h["ref"]})
        t = bm["rib_mm"] / 2
        sx = hx if x > 0 else -hx
        sy = hy if y > 0 else -hy
        feats.append({"id": "rib-%s-side" % h["ref"], "kind": "box", "op": "add",
                      "box": _box(min(x, sx), y - t, max(x, sx), y + t), "z": [floor_bot, board_back], "hole": h["ref"]})
        if not pocket[1] <= y <= pocket[3]:          # outside the floor: a second rib to the end wall
            feats.append({"id": "rib-%s-end" % h["ref"], "kind": "box", "op": "add",
                          "box": _box(x - t, min(y, sy), x + t, max(y, sy)), "z": [floor_bot, board_back],
                          "hole": h["ref"]})
        # the cuts after every add, so no rib refills the bore or the counterbore
        feats.append({"id": "boss-%s-hole" % h["ref"], "kind": "cyl", "op": "cut", "at": [x, y],
                      "r": _r(bm["bore_mm"] / 2), "z": [floor_bot, board_back], "hole": h["ref"]})
        if bm.get("counterbore_depth_mm"):                  # the screw head's seat sunk into the boss
            feats.append({"id": "boss-%s-counterbore" % h["ref"], "kind": "cyl", "op": "cut", "at": [x, y],
                          "r": _r(bm["counterbore_od_mm"] / 2),
                          "z": [floor_bot, _r(floor_bot + bm["counterbore_depth_mm"])], "hole": h["ref"]})

    # faceplate columns at the corners, from the floor's back face to the faceplate seat, with a screw bore
    fm = core["faceplate_mount"]
    cr = fm["column_od_mm"] / 2
    search = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            name = ("T" if sy > 0 else "B") + ("R" if sx > 0 else "L")
            if name not in fm["column_candidates"]:
                continue
            at, rows = place_column(sx, sy, hx, hy, R - wall, cr, fm, facts)
            search.append({"column": "column-" + name, "chosen": at, "candidates": rows})
            if at is None or name not in fm["columns"]:
                continue
            feats.append({"id": "column-" + name, "kind": "cyl", "op": "add", "at": at, "r": _r(cr),
                          "z": [floor_bot, seat]})
            feats.append({"id": "column-%s-bore" % name, "kind": "cyl", "op": "cut", "at": at,
                          "r": _r(screw_clearance(fm["screw"]) / 2), "z": [floor_bot, seat]})

    # the faceplate's in-plane locators: grooves in the walls, open to the front, each taking a tab on its edge
    if facts.get("faceplate_alignment", {}).get("kind") == "wall-grooves":
        feats += alignment_grooves(facts["faceplate_alignment"], hx, hy, walls_z[1])

    # the faceplate's anchors: its standoff envelope on the board's front at each hole (an interface volume the
    # faceplate keeps within; not case material)
    anchors = []
    if fm.get("anchors") == "board_holes":
        for h in mounting_holes(core, facts):
            anchors.append({"hole": h["ref"], "at": h["at"], "od": fm["standoff_od_mm"], "z": [board_front, seat],
                            "screw": fm["screw"], "screw_from": "back"})

    # floor reliefs: every back part whose body reaches below the floor's front face, over the floor or shelf
    rc = core["floor"]["relief_clearance_mm"]
    plates = [f for f in feats if f["id"] in ("floor", "shelf")]
    leaving = set(core.get("side_keys", {}).get("leaving", []))
    for p in facts["parts"]:
        if p["side"] != "back" or p["z"] is None or p["ref"] in leaving:
            continue
        if zb(p["z"][0]) >= floor_top:
            continue
        if any(_overlap(p["box"], pl["box"]) for pl in plates):
            feats.append({"id": "relief-" + p["ref"], "kind": "box", "op": "cut", "box": _grow(p["box"], rc),
                          "z": [floor_bot, floor_top], "part": p["ref"]})

    # wall openings for the edge parts reached from outside: connectors and switches at an edge
    oc = core["openings"]["clearance_mm"]
    for p in facts["edge_parts"]:
        if not re.match(r"^(J|SW)\d", p["ref"]) or p["ref"] in leaving:
            continue
        for edge, d in sorted(p["edges"].items()):
            if d > 0.1:
                continue
            b = _grow(p["box"], oc)
            z = [_r(zb(p["z"][0]) - oc), _r(zb(p["z"][1]) + oc)]
            ob = {"left": _box(-W / 2 - 1, b[1], -hx + 0.01, b[3]), "right": _box(hx - 0.01, b[1], W / 2 + 1, b[3]),
                  "bottom": _box(b[0], -H / 2 - 1, b[2], -hy + 0.01), "top": _box(b[0], hy - 0.01, b[2], H / 2 + 1)}[edge]
            feats.append({"id": "opening-%s-%s" % (p["ref"], edge), "kind": "box", "op": "cut", "box": ob, "z": z,
                          "part": p["ref"], "edge": edge})

    # the pocket floor (case ADR 0007): an aluminium sheet, its own part; the core keeps the ledges it rests on and a
    # rib from each datum pillar to its wall
    # the side keys' caps (case ADR 0009) and what the studies decide inside the core (cad/interior.py)
    sheet_cuts = []
    if "side_keys" in core:
        feats += side_key_caps(core, hx, W)
        if interior:
            adds, sheet_cuts = interior_features(core)
            feats += adds

    sheet, sheet_levels = [], None
    if "pocket_floor" in core.get("sources", {}):
        feats, sheet, sheet_levels = pocket_floor_split(feats, P, hx, board_back, hy)
        for f in sheet_cuts:
            sheet.append(dict(f, z=[_r(sheet_levels["sheet_bot"] - 0.01), _r(sheet_levels["sheet_top"] + 0.01)]))

    return {
        "schema": "opendap.case-core-plan/v1",
        "pocket_floor": sheet,
        "pocket_floor_levels": sheet_levels,
        "inner_wall_x": _r(hx),
        "leaving": sorted(leaving),
        "frame": "CASE-012: origin at the device centre, +y towards the top wall, +z towards the faceplate; mm",
        "body": [W, H, env["body"]["thickness_mm"]],
        "planes": P,
        "board": {"front": board_front, "back": board_back, "outline": facts["board"]["outline"]},
        "features": feats,
        "board_corner_relief": corner_relief(feats, facts, fm),
        "board_outline": board_outline(facts, R - wall, feats, env["case"]["board_clearance_mm"]),
        "column_search": search,
        "faceplate_anchors": anchors,
        "head_seats": seats,
        "datum_refs": list(core.get("board_datum", {}).get("datum_refs", [])),
    }


def head_seat(bm, h, od, facts, zb, cb_floor):
    """The wall round the screw head's counterbore. It reaches the target where the back parts that come down into
    the counterbore's band leave room (a collar over that band only); a wall that cannot reach the mouldable minimum
    is not made: the boss starts at the counterbore's floor and the head's seat is its end ("open")."""
    cbo = bm.get("counterbore_od_mm", 0.0)
    if not bm.get("counterbore_depth_mm"):
        return {"hole": h["ref"], "form": "none", "wall": None, "od": od, "by": ""}
    room, by = bm["counterbore_wall_mm"], ""
    for p in facts["parts"]:
        if p["side"] != "back" or p["z"] is None or p["ref"].startswith("H") or zb(p["z"][0]) >= cb_floor:
            continue
        g = circle_box_gap(h["at"], cbo / 2, p["box"])
        if g < room:
            room, by = g, p["ref"]
    wall = max((od - cbo) / 2, min(room, bm["counterbore_wall_mm"]))
    if od <= cbo or wall < bm["counterbore_wall_min_mm"] - 1e-9:
        return {"hole": h["ref"], "form": "open", "wall": 0.0, "od": od, "by": by, "room": _r(max(room, 0.0))}
    form = "collar" if cbo + 2 * wall > od + 1e-9 else "boss"
    return {"hole": h["ref"], "form": form, "wall": _r(wall), "od": _r(max(od, cbo + 2 * wall)), "by": by}


def circle_box_gap(c, r, b):
    """Gap (mm) between a circle and a box; negative when they overlap (the depth, approximately)."""
    dx = max(b[0] - c[0], 0.0, c[0] - b[2])
    dy = max(b[1] - c[1], 0.0, c[1] - b[3])
    if dx == 0 and dy == 0:
        return -min(c[0] - b[0], b[2] - c[0], c[1] - b[1], b[3] - c[1]) - r
    return (dx * dx + dy * dy) ** 0.5 - r


def place_column(sx, sy, hx, hy, rin, r, fm, facts):
    """A faceplate column's centre: from its corner, slid along its end wall towards the centre in search steps, the
    first position whose circle clears the display footprint (the faceplate's boss stands over it), every board part
    (the column crosses both sides of the board) and stays inside the cavity's rounded corner. Returns the centre (or
    None) and every candidate with what it met."""
    disp = facts["display"]
    ins = fm["column_inset_mm"]
    dc, pc = fm["display_clearance_mm"], fm["part_clearance_mm"]
    if sy > 0:
        y = max(disp[3] + dc + r, hy - ins)
    else:
        y = min(disp[1] - dc - r, -(hy - ins))
    y = min(y, hy) if sy > 0 else max(y, -hy)
    rows = []
    steps = int(round(fm["search_slide_mm"] / fm["search_step_mm"]))
    for i in range(steps + 1):
        x = sx * (hx - ins - i * fm["search_step_mm"])
        c = [_r(x), _r(y)]
        met = []
        if circle_box_gap(c, r, disp) < dc - 1e-6:
            met.append("display")
        ax, ay = abs(c[0]), abs(c[1])
        if ax > hx - rin and ay > hy - rin and ((ax - (hx - rin)) ** 2 + (ay - (hy - rin)) ** 2) ** 0.5 > rin:
            met.append("cavity corner")
        for p in facts["parts"]:
            if p["z"] is None:
                continue
            if circle_box_gap(c, r, p["box"]) < pc - 1e-6:
                met.append(p["ref"])
        rows.append({"at": c, "met": met})
        if not met:
            return c, rows
    return None, rows


def screw_clearance(screw):
    """ISO 273 medium-series clearance hole diameter (mm)."""
    return {"M1.6": 1.8, "M2": 2.4}[screw]


def corner_relief(feats, facts, fm):
    """The board corner relief each faceplate column needs: a circle about the column, its radius the column's plus
    the board's 0.5 mm clearance (CB-03), where the board outline reaches into it."""
    ob = facts["board"]["outline"]
    out = []
    for f in feats:
        if f["id"].startswith("column-") and not f["id"].endswith("-bore"):
            x, y = f["at"]
            r = _r(f["r"] + 0.5)
            cx = min(max(x, ob[0]), ob[2])
            cy = min(max(y, ob[1]), ob[3])
            inside = (cx - x) ** 2 + (cy - y) ** 2 < r * r
            out.append({"column": f["id"], "at": f["at"], "radius": r, "board_reaches": inside})
    return out


def board_outline(facts, rin, feats, clearance=0.5):
    """The board outline the case gives the board: the facts' rectangle with its corners rounded concentric with the
    cavity's (the cavity's inner radius less the board's 0.5 mm clearance, CB-03), less a notch at each column the
    outline reaches (corner_relief). The board's owner applies it; until then the check measures against it."""
    o = facts["board"]["outline"]
    notches = [{"at": c["at"], "radius": c["radius"]} for c in corner_relief(feats, facts, None) if c["board_reaches"]]
    return {"rect": o, "corner_radius": _r(rin - clearance), "notches": notches}


def dumps(p):
    return json.dumps(p, indent=1, sort_keys=True) + "\n"


if __name__ == "__main__":
    import sys
    sys.stdout.write(dumps(plan(*inputs())))
