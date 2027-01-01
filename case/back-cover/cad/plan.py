"""The T1 basic back cover as data: the plate, its snap hooks, and the core's recesses, seat ledges and pry scallop,
from cover.toml and the case core's data. Plain Python (3.9 and later: freecadcmd runs it too).

Frame (CASE-012): origin at the device centre, +x across, +y toward the top wall, +z toward the faceplate, mm.

A feature is {id, kind, op, z: [z0, z1], ...}: kind "box" (box [x0, y0, x1, y1]) or "rrect" (centre (0, 0), size,
radius); op "add" or "cut", applied in order.
"""
import json
import math
import os

ND = 4
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WALLS = {"left": (-1, 0), "right": (1, 0), "bottom": (0, -1), "top": (0, 1)}


def _r(v):
    v = round(v, ND)
    return 0.0 if v == 0 else v


def load_toml(path):
    try:
        import tomllib
    except ImportError:
        import tomli as tomllib  # noqa: F401
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def inputs(path=os.path.join(HERE, "..", "cover.toml"), repo=REPO):
    cover = load_toml(path)
    core = load_toml(os.path.join(repo, cover["sources"]["core"]))
    env = load_toml(os.path.join(repo, core["sources"]["envelope"]))
    return cover, core, env


def frame(core, env):
    """The cavity's half sizes, its corner radius and the back-cover layer's z."""
    body = env["body"]
    w = 1.2                                                      # CB-02: walls 1.2 mm
    case = env.get("case", {})
    ro = case.get("corner_radius_mm", 5.0)
    z = body["thickness_mm"] / 2
    planes = {}
    for layer in env["layer"]:
        planes[layer["id"]] = (_r(z), _r(z - layer["thickness_mm"]))
        z -= layer["thickness_mm"]
    return {"hx": _r(body["width_mm"] / 2 - w), "hy": _r(body["height_mm"] / 2 - w), "ri": _r(ro - w),
            "cover": planes["back-cover"], "back": _r(planes["back-cover"][1]), "planes": planes}


def board_back(cover, fr):
    """Datum A: the board's back face, its front face at the board layer's top less its thickness."""
    return _r(fr["planes"]["board"][0] - cover["detect"]["board_thickness_mm"])


def post_top(cover, fr):
    """The cover-detect post's top: the pill's nominal compression against the board's back face."""
    p = cover["detect"]["pill_mm"]
    return _r(board_back(cover, fr) - p["height"] + p["compression"])


def wall_box(fr, wall, at, along, depth, inset):
    """A box against a wall's inner face: `along` wide centred on `at`, from `inset` inside the face to `depth`
    further in (negative inset: into the wall)."""
    nx, ny = WALLS[wall]
    if nx:
        f = nx * fr["hx"]
        a, b = f - nx * inset, f - nx * (inset + depth)
        return [_r(min(a, b)), _r(at - along / 2), _r(max(a, b)), _r(at + along / 2)]
    f = ny * fr["hy"]
    a, b = f - ny * inset, f - ny * (inset + depth)
    return [_r(at - along / 2), _r(min(a, b)), _r(at + along / 2), _r(max(a, b))]


def feat(fid, op, box, z0, z1, **kw):
    return dict({"id": fid, "kind": "box", "op": op, "box": box, "z": [_r(z0), _r(z1)]}, **kw)


def nose_lower(cover, fr):
    """The recess's lower face: the free hook's nose face (plate inner face + length - nose height) raised by the
    interference, which the hook takes in tension and the 60 degree retention face takes up: the hooks hold the plate
    on its seats with no play."""
    h = cover["hook"]
    return fr["cover"][0] + h["length_mm"] - h["nose_height_mm"] + h["interference_mm"]


def cover_features(cover, fr, assembled=False):
    """The cover's solids. Free (the fab part, its STEP): each nose's retention face at the hook's length less the nose
    from the plate's inner face. Assembled (the device, for the checks and the interference): each hook stretched by
    the interference, its nose's face on the recess's lower face."""
    p, h = cover["plate"], cover["hook"]
    c = p["clearance_mm"]
    z1, z0 = fr["cover"]
    out = [{"id": "plate", "kind": "rrect", "op": "add", "size": [_r(2 * (fr["hx"] - c)), _r(2 * (fr["hy"] - c))],
            "radius": _r(fr["ri"] - c), "z": [z0, z1]}]
    lower = nose_lower(cover, fr) - (0.0 if assembled else h["interference_mm"])
    top = lower + h["nose_height_mm"]
    g, t = h["gap_to_wall_mm"], h["thickness_mm"]
    for i, s in enumerate(h["sites"], 1):
        beam = wall_box(fr, s["wall"], s["at"], h["width_mm"], t, g)
        nose = wall_box(fr, s["wall"], s["at"], h["width_mm"], h["nose_depth_mm"] + g + 0.01, -h["nose_depth_mm"])
        out.append(feat("hook-%d" % i, "add", beam, z1 - 0.01, top, wall=s["wall"], at=s["at"]))
        out.append(feat("hook-%d-nose" % i, "add", nose, lower, top))
    if "detect" in cover:
        out.append(feat("detect-post", "add", list(cover["detect"]["post"]), z1 - 0.01, post_top(cover, fr)))
    return out


def core_features(cover, fr):
    """The core's recesses (cuts into the walls), seat ledges (adds) and pry scallop (a cut in the back rim)."""
    h, k = cover["hook"], cover["core"]
    z1 = fr["cover"][0]
    lower = nose_lower(cover, fr)
    top = lower + h["nose_height_mm"]
    out = []
    for i, s in enumerate(h["sites"], 1):
        d = h["nose_depth_mm"] + k["recess_clearance_mm"]
        rb = wall_box(fr, s["wall"], s["at"], h["width_mm"] + 0.4, d + 0.01, -d)
        out.append(feat("cover-recess-%d" % i, "cut", rb, lower, top + k["recess_overrun_mm"]))
        st = k["seat"]
        sb = wall_box(fr, s["wall"], s["at"] + s.get("seat_side", 1) * (st["offset_mm"] + (h["width_mm"] - st["length_mm"]) / 2),
                      st["length_mm"], st["depth_mm"] + 0.01, -0.01)
        out.append(feat("cover-seat-%d" % i, "add", sb, z1, z1 + st["height_mm"]))
    pr = k["pry"]
    pb = wall_box(fr, pr["wall"], pr["at"], pr["width_mm"], pr["depth_mm"] + 0.01, -pr["depth_mm"])
    out.append(feat("cover-pry", "cut", pb, fr["back"] - 0.01, fr["back"] + pr["depth_mm"]))
    if "detect" in cover:
        c = cover["detect"]["floor_hole_clearance_mm"]
        x0, y0, x1, y1 = cover["detect"]["post"]
        fz = fr["planes"]["pocket-floor"]
        out.append(feat("cover-detect-hole", "cut", [_r(x0 - c), _r(y0 - c), _r(x1 + c), _r(y1 + c)],
                        fz[1] - 0.01, fz[0] + 0.01))
    return out


def plan(cover, core, env):
    fr = frame(core, env)
    return {"frame": fr, "features": cover_features(cover, fr), "assembled": cover_features(cover, fr, True),
            "core_features": core_features(cover, fr)}


def hook_mechanics(cover):
    """One hook as a cantilever of constant section: strain at full deflection, the deflection force, the insertion
    force through the lead angle and the pull it takes to release it through the retention angle (snap-fit design
    equations; friction mu). A release force of None: the retention face self-locks (pry to release)."""
    h, m = cover["hook"], cover["material"]
    t, b, y = h["thickness_mm"], h["width_mm"], h["nose_depth_mm"]
    L = h["length_mm"] - h["nose_height_mm"] / 2       # to the nose's middle
    strain = 1.5 * t * y / L ** 2
    p = b * t ** 3 * m["e_mpa"] * y / (4 * L ** 3)
    mu = m["mu"]

    def through(angle):
        a = math.radians(angle)
        den = 1 - mu * math.tan(a)
        return None if den <= 0 else p * (mu + math.tan(a)) / den
    return {"strain": strain, "deflect_n": p, "insert_n": through(h["lead_angle_deg"]),
            "release_n": through(h["retention_angle_deg"]), "arm_mm": L}


def dumps(p):
    return json.dumps(p, indent=1, sort_keys=True)


if __name__ == "__main__":
    c, k, e = inputs()
    print(dumps(plan(c, k, e)))
    print(hook_mechanics(c))
