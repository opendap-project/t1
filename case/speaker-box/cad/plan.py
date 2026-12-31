"""The T1 speaker box as data: the body's features in build order, the parts it holds (speaker, module board, stake
heads), its back chamber, its mount into the core and the core's lugs, all from box.toml, the core's data and the
board export's facts. Plain Python (3.9 and later: freecadcmd runs it too).

Frame (CASE-012): origin at the device centre, +x across, +y toward the top wall, +z toward the faceplate, mm.

A feature is {id, kind, op, z: [z0, z1], ...}: kind "box" (box [x0, y0, x1, y1], optional radius for its vertical
edges) or "cyl" (at [x, y], r); op "add" or "cut", applied in order. A feature with "air": true is a region of the
back chamber; the chamber is the union of those regions less the body, the speaker and the features marked "front"
(the front volume and the duct) (freecad_write.py).
"""
import json
import math
import os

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


def inputs(box_path=os.path.join(HERE, "..", "box.toml"), repo=REPO):
    box = load_toml(box_path)
    core = load_toml(os.path.join(repo, box["sources"]["core"]))
    with open(os.path.join(repo, core["sources"]["board_facts"])) as fh:
        facts = json.load(fh)
    return box, core, facts


def _b(x0, y0, x1, y1):
    return [_r(x0), _r(y0), _r(x1), _r(y1)]


def feat(fid, op, x0, y0, x1, y1, z0, z1, **kw):
    return dict({"id": fid, "kind": "box", "op": op, "box": _b(x0, y0, x1, y1), "z": [_r(z0), _r(z1)]}, **kw)


def cyl(fid, op, at, r, z0, z1, **kw):
    return dict({"id": fid, "kind": "cyl", "op": op, "at": [_r(at[0]), _r(at[1])], "r": _r(r), "z": [_r(z0), _r(z1)]},
                **kw)


def speaker_box(box):
    """The speaker's nominal box and its pocket (nominal + tolerance + clearance), x0 y0 z0 x1 y1 z1."""
    s, b = box["speaker"], box["body"]
    (w, d, t), (tw, td, _) = s["size_mm"], s["size_tol_mm"]
    c = s["clearance_mm"]
    y0 = b["outline_mm"][1] + b["wall_mm"] + td + c
    x0 = s["centre_x_mm"] - w / 2
    z0 = s["front_z_mm"]
    nominal = [_r(x0), _r(y0), _r(z0), _r(x0 + w), _r(y0 + d), _r(z0 + t)]
    pocket = [_r(x0 - tw - c), _r(y0 - td - c), _r(x0 + w + tw + c), _r(y0 + d + td + c)]
    return nominal, pocket


def levels(box):
    """The z levels: the board's underside and top, the walls' and the rim's tops, the floor's top."""
    b, s = box["body"], box["speaker"]
    module = load_toml(os.path.join(REPO, box["sources"]["module"]))
    t = module["board"]["thickness_mm"]
    under = -4.3                                     # board ADR 0035: the module board's underside, the pins' height
    return {"board_under": under, "board_top": _r(under + t), "wall_top": _r(under - b["psa_mm"]),
            "rim_top": _r(s["front_z_mm"] - b["psa_mm"]), "floor_top": _r(b["bottom_z_mm"] + b["floor_mm"]),
            "bottom": b["bottom_z_mm"], "board_t": t}


def main_features(box, lv):
    b = box["body"]
    x0, y0, x1, y1 = b["outline_mm"]
    w, rc = b["wall_mm"], b["corner_radius_mm"]
    fs = [feat("main", "add", x0, y0, x1, y1, lv["bottom"], lv["wall_top"], radius=rc),
          feat("main-cavity", "cut", x0 + w, y0 + w, x1 - w, y1 - w, lv["floor_top"], lv["board_under"],
               radius=rc, air=True)]
    return fs


def extension_features(box, lv, x_end):
    """The extension to x_end (its outer end), the opening through the main body's right wall under a lintel, and the
    ear beyond it."""
    b, e, m = box["body"], box["extension"], box["mount"]
    w = b["wall_mm"]
    x1 = b["outline_mm"][2]
    (ey0, ey1), top = e["y_mm"], e["top_z_mm"]
    ear = m["ear_mm"]
    return [feat("extension", "add", x1, ey0, x_end, ey1, lv["bottom"], top),
            feat("extension-cavity", "cut", x1, ey0 + w, x_end - w, ey1 - w, lv["floor_top"], top - w, air=True),
            feat("extension-opening", "cut", x1 - w - 0.01, ey0 + w, x1 + 0.01, ey1 - w, lv["floor_top"],
                 lv["wall_top"] - 0.4, air=True),
            feat("ear", "add", x_end, ey0, x_end + ear["length"], ey1, ear["top_z"] - ear["height"], ear["top_z"])]


def seat_features(box, lv, nominal, pocket):
    st = box["seat"]
    rim = st["rim_mm"]
    out = [feat("seat", "add", pocket[0], pocket[1], pocket[2], pocket[3], lv["floor_top"] - 0.01, lv["rim_top"]),
           feat("front-volume", "cut", nominal[0] + rim, nominal[1] + rim, nominal[3] - rim, nominal[4] - rim,
                st["front_floor_z_mm"], lv["rim_top"] + 0.01, front=True)]
    (dx0, dx1), (dz0, dz1) = st["duct_x_mm"], st["duct_z_mm"]
    y0 = box["body"]["outline_mm"][1]
    out.append(feat("duct", "cut", dx0, y0 - 0.01, dx1, nominal[1] + rim + 0.01, dz0, dz1, front=True))
    n, rw = st["duct_ribs"], st["duct_rib_mm"]
    pitch = (dx1 - dx0) / (n + 1)
    for i in range(n):
        cx = dx0 + pitch * (i + 1)
        out.append(feat("duct-rib-%d" % (i + 1), "add", cx - rw / 2, y0, cx + rw / 2, nominal[1] + rim, dz0, dz1))
    lo = st["locator"]
    top = lv["rim_top"] + lo["height_mm"]
    cy, cx = (nominal[1] + nominal[4]) / 2, (nominal[0] + nominal[3]) / 2
    hw = lo["width_mm"] / 2
    base = lv["floor_top"] - 0.01                   # the locators stand on the floor, beside the seat
    out += [feat("locator-right", "add", pocket[2], cy - hw, pocket[2] + lo["thick_mm"], cy + hw, base, top),
            feat("locator-top-1", "add", cx - 5 - hw, pocket[3], cx - 5 + hw, pocket[3] + lo["thick_mm"], base, top),
            feat("locator-top-2", "add", cx + 5 - hw, pocket[3], cx + 5 + hw, pocket[3] + lo["thick_mm"], base, top)]
    return out


def post_features(box, lv):
    t, p = box["tower"], box["pegs"]
    out = [cyl("tower", "add", t["at_mm"], t["diameter_mm"] / 2, lv["floor_top"] - 0.01, lv["board_under"] - 0.02)]
    peg_top = lv["board_top"] + p["stake_height_mm"]
    for i, at in enumerate(p["locate"]):
        out.append(cyl("peg-post-%d" % (i + 1), "add", at, p["locate_post_mm"] / 2, lv["floor_top"] - 0.01,
                       lv["wall_top"]))
        out.append(cyl("peg-%d" % (i + 1), "add", at, p["diameter_mm"] / 2, lv["wall_top"] - 0.01, peg_top))
    for i, at in enumerate(p["stake"]):
        out.append(cyl("stake-post-%d" % (i + 1), "add", at, p["stake_post_mm"] / 2, lv["floor_top"] - 0.01,
                       lv["wall_top"]))
        out.append(cyl("stake-%d" % (i + 1), "add", at, p["diameter_mm"] / 2, lv["wall_top"] - 0.01, peg_top))
    return out


def mount_features(box, x_end):
    """The fin on the left end, the holes for the dowels (round in the ear, a slot in the fin) and the screw."""
    m = box["mount"]
    f, ear, dw = m["fin_mm"], m["ear_mm"], m["dowel"]
    x0 = box["body"]["outline_mm"][0]
    out = [feat("fin", "add", f["x0"], f["y"][0], x0 + 0.01, f["y"][1], f["top_z"] - f["height"], f["top_z"])]
    fx = (f["x0"] + x0) / 2
    sl, sw = dw["slot_mm"][1], dw["slot_mm"][0]
    out.append(feat("fin-slot", "cut", fx - sl / 2 + sw / 2, dw["at_y_mm"] - sw / 2, fx + sl / 2 - sw / 2,
                    dw["at_y_mm"] + sw / 2, f["top_z"] - f["height"] - 0.01, f["top_z"] + 0.01))
    for dx in (-1, 1):
        out.append(cyl("fin-slot-end-%d" % (dx + 2), "cut", [fx + dx * (sl - sw) / 2, dw["at_y_mm"]], sw / 2,
                       f["top_z"] - f["height"] - 0.01, f["top_z"] + 0.01))
    ex = x_end + ear["length"] / 2
    z0, z1 = ear["top_z"] - ear["height"] - 0.01, ear["top_z"] + 0.01
    out.append(cyl("ear-dowel-hole", "cut", [ex, dw["at_y_mm"]], dw["hole_mm"] / 2, z0, z1))
    out.append(cyl("ear-screw-hole", "cut", [ex, m["screw_at_y_mm"]], m["screw_clearance_mm"] / 2, z0, z1))
    return out


def sites(box, x_end):
    """The core's dowels and the screw: x, y in the device frame."""
    m = box["mount"]
    f = m["fin_mm"]
    x0 = box["body"]["outline_mm"][0]
    ex = x_end + m["ear_mm"]["length"] / 2
    return {"dowel_round": [_r(ex), m["dowel"]["at_y_mm"]], "dowel_slot": [_r((f["x0"] + x0) / 2), m["dowel"]["at_y_mm"]],
            "screw": [_r(ex), m["screw_at_y_mm"]]}


def lugs(box, core, x_end):
    """The core's two lugs: blocks from its walls over the fin and the ear, their undersides the box's seats."""
    m = box["mount"]
    f, ear = m["fin_mm"], m["ear_mm"]
    hx = core_half_cavity(core)
    e = box["extension"]
    h = m["lug_height_mm"]
    return [{"id": "speaker-lug-left", "box": _b(-hx[0] - 0.01, f["y"][0], box["body"]["outline_mm"][0] - 0.2, f["y"][1]),
             "z": [f["top_z"], _r(f["top_z"] + h)]},
            {"id": "speaker-lug-right", "box": _b(x_end, -hx[1] - 0.01, x_end + ear["length"], e["y_mm"][1]),
             "z": [ear["top_z"], _r(ear["top_z"] + h)]}]


def core_half_cavity(core):
    """The core cavity's half width and half height (its shell less the walls)."""
    env = load_toml(os.path.join(REPO, core["sources"]["envelope"]))["body"]
    w = core["walls"]["thickness_mm"] if "walls" in core and "thickness_mm" in core["walls"] else 1.2
    return [_r(env["width_mm"] / 2 - w), _r(env["height_mm"] / 2 - w)]


def parts(box, lv, nominal):
    """What the box holds, as boxes for the checks: the speaker, the module board, the stake heads."""
    b, p = box["body"], box["pegs"]
    x0, y0, x1, y1 = b["outline_mm"]
    i = 0.05
    heads = [[_r(at[0] - p["stake_head_mm"]["diameter"] / 2), _r(at[1] - p["stake_head_mm"]["diameter"] / 2),
              lv["board_top"], _r(at[0] + p["stake_head_mm"]["diameter"] / 2),
              _r(at[1] + p["stake_head_mm"]["diameter"] / 2), _r(lv["board_top"] + p["stake_head_mm"]["height"])]
             for at in p["locate"] + p["stake"]]
    return {"speaker": nominal, "board": [_r(x0 + i), _r(y0 + i), lv["board_under"], _r(x1 - i), _r(y1 - i),
                                          lv["board_top"]], "stake_heads": heads}


def back_volume(box, lv, x_end, nominal, pocket):
    """The back chamber's volume (mm3) by boxes: the cavities less the seat, the speaker, the locators and posts."""
    b, e, st, p, t = box["body"], box["extension"], box["seat"], box["pegs"], box["tower"]
    x0, y0, x1, y1 = b["outline_mm"]
    w = b["wall_mm"]
    h = lv["wall_top"] - lv["floor_top"]
    v = (x1 - x0 - 2 * w) * (y1 - y0 - 2 * w) * (lv["board_under"] - lv["floor_top"])
    ey = (e["y_mm"][1] - w) - (e["y_mm"][0] + w)
    v += (x_end - w - x1) * ey * (e["top_z_mm"] - w - lv["floor_top"])
    v += w * ey * (lv["wall_top"] - 0.4 - lv["floor_top"])
    v -= (pocket[2] - pocket[0]) * (pocket[3] - pocket[1]) * (lv["rim_top"] - lv["floor_top"])
    v -= (nominal[3] - nominal[0]) * (nominal[4] - nominal[1]) * (nominal[5] - nominal[2])
    lo = st["locator"]
    v -= 3 * lo["width_mm"] * lo["thick_mm"] * (lv["rim_top"] + lo["height_mm"] - lv["floor_top"])
    v -= math.pi * (t["diameter_mm"] / 2) ** 2 * h
    v -= len(p["locate"]) * math.pi * (p["locate_post_mm"] / 2) ** 2 * h
    v -= len(p["stake"]) * math.pi * (p["stake_post_mm"] / 2) ** 2 * h
    v -= (lv["board_under"] - lv["wall_top"]) * 0                                 # the adhesive frame is on the walls
    return v


def extension_end(box, lv, nominal, pocket):
    """The shortest extension (outer end x, on its step) whose back volume reaches the target."""
    e = box["extension"]
    x = box["body"]["outline_mm"][2] + box["body"]["wall_mm"]
    target = e["back_volume_target_cc"] * 1000
    while back_volume(box, lv, x, nominal, pocket) < target:
        x += e["x_step_mm"]
    return _r(x)


def plan(box, core, facts):
    lv = levels(box)
    nominal, pocket = speaker_box(box)
    x_end = extension_end(box, lv, nominal, pocket)
    feats = main_features(box, lv) + extension_features(box, lv, x_end) + seat_features(box, lv, nominal, pocket) + \
        post_features(box, lv) + mount_features(box, x_end)
    return {"features": feats, "levels": lv, "speaker_pocket": pocket, "x_end": x_end, "parts": parts(box, lv, nominal),
            "back_volume_mm3": round(back_volume(box, lv, x_end, nominal, pocket), 1), "sites": sites(box, x_end),
            "lugs": lugs(box, core, x_end)}


if __name__ == "__main__":
    b, c, f = inputs()
    print(json.dumps(plan(b, c, f), indent=1))
