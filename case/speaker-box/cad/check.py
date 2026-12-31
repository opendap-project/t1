"""The speaker box's checks, plain Python: the springs' window and the spring pins' working height (z stack-ups),
the box's in-plane fit at the spring pins, its clearance to the board's parts, the HAT cable and the core's cavity,
the duct against the core's slit, the back volume, and the module board's hole webs. Each returns rows
(check, value, limit, verdict, note) for checks.md.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CORE_CAD = os.path.join(HERE, "..", "..", "core", "cad")


def _core():
    """The core's planner and speaker search, loaded from the core's folder (its plan.py shares this one's name)."""
    import importlib.util
    mods = {}
    saved = sys.modules.get("plan")
    sys.path.insert(0, CORE_CAD)
    try:
        for name in ("plan", "hatposes", "speakerhomes"):
            spec = importlib.util.spec_from_file_location(name, os.path.join(CORE_CAD, name + ".py"))
            mod = importlib.util.module_from_spec(spec)
            sys.modules[name] = mod
            spec.loader.exec_module(mod)
            mods[name] = mod
    finally:
        sys.path.remove(CORE_CAD)
        if saved is not None:
            sys.modules["plan"] = saved
    return mods["plan"], mods["speakerhomes"]


def row(check, value, limit, ok, note):
    return (check, value, limit, "pass" if ok else "fail", note)


def window(box, lv):
    """The speaker's springs: the module board's underside to the speaker's front face, 4.1 to 4.25 mm (board ADR
    0035). Between them: one critical dimension (the walls' tops to the rim's top) and two adhesive layers."""
    b = box["body"]
    nominal = lv["board_under"] - box["speaker"]["front_z_mm"]
    out = []
    for scale in ("low", "high"):
        t = b["critical_tol_mm"][scale] + 2 * b["psa_tol_mm"]
        lo, hi = nominal - t, nominal + t
        out.append(row("springs' window, %s scale" % scale, "%.3f to %.3f" % (lo, hi), "4.100 to 4.250",
                       lo >= 4.1 - 1e-9 and hi <= 4.25 + 1e-9,
                       "the walls' tops to the rim's top +-%.3f, two adhesive layers +-%.3f" % (
                           b["critical_tol_mm"][scale], b["psa_tol_mm"])))
    return out


def pins_height(box, lv, board_back):
    h = board_back - lv["board_top"]
    return [row("spring pins' working height", "%.3f" % h, "7.450 nominal (board ADR 0035)", abs(h - 7.45) < 0.01,
                "the module board's top to the main board's back face")]


def in_plane(box, p):
    """The box located by its dowels: a round hole and a slot along the line between them. Worst case at the spring
    pins' midpoint: the round hole's clearance, the box's hole positions, the slot's clearance and positions turned
    into a rotation about the round dowel. The core's dowel positions are the board datum's case_position (case core
    checks.md)."""
    m = box["mount"]["dowel"]
    pins = box["tower"]["at_mm"]
    rd, sd = p["sites"]["dowel_round"], p["sites"]["dowel_slot"]
    span = math.hypot(rd[0] - sd[0], rd[1] - sd[1])
    arm = math.hypot(pins[0] - rd[0], pins[1] - rd[1])
    dowel_min = m["d_mm"] - 0.006                       # ISO 286-2: 1 h6 is 0 / -0.006
    hole_max = m["hole_mm"] + 0.010                     # ISO 286-2: 1 H7 is +0.010 / 0
    clear = hole_max - dowel_min
    out = []
    budget = 0.10                                       # board ADR 0035: the box in the core
    for scale in ("low", "high"):
        pos = box["body"]["critical_tol_mm"][scale]
        e = clear / 2 + pos + (clear + 2 * pos) / span * arm
        out.append(row("box at the spring pins, %s scale" % scale, "%.3f" % e, "%.2f (board ADR 0035)" % budget,
                       e <= budget + 1e-9, "dowels %.1f mm apart, the pins %.1f mm from the round one; hole positions "
                       "+-%.3f" % (span, arm, pos)))
    return out


def _gap(a, b):
    """Gap between two boxes (x0 y0 z0 x1 y1 z1); negative when they overlap (the smallest depth)."""
    d = [max(a[i] - b[i + 3], b[i] - a[i + 3]) for i in range(3)]
    return max(d) if max(d) > 0 else max(d)


def solids(p):
    """Every add feature as a box, the module board, the stake heads and the screw's head."""
    out = []
    for f in p["features"]:
        if f["op"] != "add":
            continue
        if f["kind"] == "box":
            b = f["box"]
            out.append((f["id"], [b[0], b[1], f["z"][0], b[2], b[3], f["z"][1]]))
        else:
            (x, y), r = f["at"], f["r"]
            out.append((f["id"], [x - r, y - r, f["z"][0], x + r, y + r, f["z"][1]]))
    out.append(("module board", p["parts"]["board"]))
    out += [("stake head %d" % (i + 1), h) for i, h in enumerate(p["parts"]["stake_heads"])]
    return out


def clearance(box, p, core, facts):
    """Every solid of the box against the board's parts, the HAT cable's volumes (hard) and the core's cavity."""
    core_plan, sh = _core()
    ccore, env, cfacts = core_plan.inputs()
    cp = core_plan.plan(ccore, env, cfacts)
    st = sh.setting(ccore, cp, cfacts)
    things = [(r, b) for r, b in st["hard"] + st["soft"] if r != "speaker"]
    sol = solids(p)
    sc = box["mount"]
    head = sc["screw_head_mm"]
    sx, sy = p["sites"]["screw"]
    ear_bottom = sc["ear_mm"]["top_z"] - sc["ear_mm"]["height"]
    sol.append(("screw head", [sx - head[0] / 2, sy - head[0] / 2, ear_bottom - head[1], sx + head[0] / 2,
                               sy + head[0] / 2, ear_bottom]))
    out = []
    worst = None
    for name, b in sol:
        for ref, t in things:
            g = _gap(b, t)
            if worst is None or g < worst[0]:
                worst = (g, name, ref)
            if g < 0.2 - 1e-9:
                out.append(row("%s to %s" % (name, ref), "%.3f" % g, ">= 0.200", g >= 0.2 - 1e-9, "gap"))
    hx, hy = st["hx"], st["hy"]
    for name, b in sol:
        inside = -hx <= b[0] and b[3] <= hx and -hy <= b[1] and b[4] <= hy and b[2] >= st["cover"] - 1e-9
        if not inside:
            out.append(row("%s in the core's cavity" % name, "outside", "inside", False, "x %.2f to %.2f, y %.2f to "
                           "%.2f, z from %.2f" % (b[0], b[3], b[1], b[4], b[2])))
    # the rounded corner at the bottom left: the body's corner inside the cavity's corner radius
    ri = st["ri"]
    x0, y0 = box["body"]["outline_mm"][:2]
    rc = box["body"]["corner_radius_mm"]
    cx, cy = -hx + ri, -hy + ri
    d = math.hypot((x0 + rc) - cx, (y0 + rc) - cy) + rc
    out.append(row("body's corner in the cavity's corner", "%.3f" % (ri - d), ">= 0.000", d <= ri + 1e-9,
                   "cavity corner radius %.1f, body corner radius %.1f" % (ri, rc)))
    out.append(row("nearest thing", "%.3f" % worst[0], ">= 0.200", worst[0] >= 0.2 - 1e-9,
                   "%s to %s" % (worst[1], worst[2])))
    return out


def duct(box, core):
    sl = core["speaker"]["slit"]
    st = box["seat"]
    g = box["gasket"]
    land = st["duct_z_mm"][0] - box["body"]["bottom_z_mm"]
    out = [row("duct x against the core's slit", "%s" % st["duct_x_mm"], "%s" % sl["x"], st["duct_x_mm"] == sl["x"],
               "the gasket's window is the slit"),
           row("duct z against the core's slit", "%s" % st["duct_z_mm"], "%s" % sl["z"], st["duct_z_mm"] == sl["z"],
               ""),
           row("gasket land below the duct", "%.2f" % land, ">= %.2f" % g["land_mm"], land >= g["land_mm"] - 1e-9,
               "on the body's -y face"),
           row("bridge over the duct", "%.2f" % (st["duct_z_mm"][0] * 0 + (box["speaker"]["front_z_mm"] -
                                                   box["body"]["psa_mm"]) - st["duct_z_mm"][1]), ">= 0.40",
               (box["speaker"]["front_z_mm"] - box["body"]["psa_mm"]) - st["duct_z_mm"][1] >= 0.4 - 1e-9,
               "%d ribs across the duct" % st["duct_ribs"])]
    return out


def volume(box, p, measured=None):
    t = box["extension"]["back_volume_target_cc"]
    out = [row("back volume (boxes)", "%.3f cm3" % (p["back_volume_mm3"] / 1000), ">= %.2f cm3" % t,
               p["back_volume_mm3"] / 1000 >= t - 1e-9, "the extension's end at x %.2f found by the tool" % p["x_end"])]
    if measured is not None:
        out.append(row("back volume (the solid)", "%.3f cm3" % (measured / 1000), ">= %.2f cm3" % t,
                       measured / 1000 >= t - 1e-9, "FreeCAD: the cavities less the body, the speaker, the front volume and the duct"))
    return out


def webs(box, p):
    """The module board's holes: the web to the board's edge, 0.4 mm or more."""
    pg = box["pegs"]
    x0, y0, _, x1, y1, _ = p["parts"]["board"]
    out = []
    for at in pg["locate"] + pg["stake"]:
        w = min(at[0] - x0, x1 - at[0], at[1] - y0, y1 - at[1]) - pg["board_hole_mm"] / 2
        out.append(row("module board hole at (%.2f, %.2f): web to the edge" % tuple(at), "%.2f" % w, ">= 0.40",
                       w >= 0.4 - 1e-9, ""))
    return out


def all_rows(box, core, facts, p, board_back, measured=None):
    lv = p["levels"]
    return (window(box, lv) + pins_height(box, lv, board_back) + in_plane(box, p) + clearance(box, p, core, facts) +
            duct(box, core) + volume(box, p, measured) + webs(box, p))
