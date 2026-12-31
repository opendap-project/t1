"""The back cover's checks, plain Python: the hooks' strain and forces, every hook, recess, seat and the pry scallop
on a straight stretch of its wall, and their clearance to the battery, the HAT cable's volumes, the speaker box with
its mount, the board's low parts and the core's openings. Each returns rows (check, value, limit, verdict, note).
"""
import importlib.util
import os
import sys

import plan as planner

HERE = os.path.dirname(os.path.abspath(__file__))
BOX_CAD = os.path.join(HERE, "..", "..", "speaker-box", "cad")


def row(check, value, limit, ok, note):
    return (check, value, limit, "pass" if ok else "fail", note)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def mechanics(cover):
    m = planner.hook_mechanics(cover)
    n = len(cover["hook"]["sites"])
    allowed = cover["material"]["strain_allowed"]
    rel = m["release_n"]
    out = [row("hook strain at full deflection", "%.2f %%" % (100 * m["strain"]), "<= %.1f %%" % (100 * allowed),
               m["strain"] <= allowed + 1e-12, "cantilever %.2f mm to the nose's middle" % m["arm_mm"]),
           row("insertion force", "%.1f N per hook, %.0f N for all %d" % (m["insert_n"], n * m["insert_n"], n),
               "less than the release force", rel is None or m["insert_n"] < rel,
               "lead angle %d degrees, friction %.1f" % (cover["hook"]["lead_angle_deg"], cover["material"]["mu"])),
           row("release force", "self-locking: pry to release" if rel is None else "%.1f N per hook" % rel,
               "more than the insertion force", rel is None or rel > m["insert_n"],
               "retention angle %d degrees; a spudger in the pry scallop lifts the bottom hook first" %
               cover["hook"]["retention_angle_deg"])]
    return out


def straight(fr, wall, at, half):
    """True when [at - half, at + half] lies on the wall's straight stretch, clear of the corner radii."""
    lim = (fr["hy"] if wall in ("left", "right") else fr["hx"]) - fr["ri"]
    return -lim <= at - half and at + half <= lim


def placement(cover, p):
    fr = p["frame"]
    h, k = cover["hook"], cover["core"]
    out = []
    for s in h["sites"]:
        st = k["seat"]
        lo = min(s["at"] - h["width_mm"] / 2 - 0.2, s["at"] + s.get("seat_side", 1) * (st["offset_mm"] + (h["width_mm"] - st["length_mm"]) / 2)
                 - st["length_mm"] / 2)
        hi = max(s["at"] + h["width_mm"] / 2 + 0.2, s["at"] + s.get("seat_side", 1) * (st["offset_mm"] + (h["width_mm"] - st["length_mm"]) / 2)
                 + st["length_mm"] / 2)
        ok = straight(fr, s["wall"], (lo + hi) / 2, (hi - lo) / 2)
        out.append(row("hook and seat on the %s wall at %.1f: straight stretch" % (s["wall"], s["at"]),
                       "%.2f to %.2f" % (lo, hi), "within the corners", ok, ""))
    pr = k["pry"]
    out.append(row("pry scallop on the %s wall at %.1f: straight stretch" % (pr["wall"], pr["at"]),
                   "%.2f to %.2f" % (pr["at"] - pr["width_mm"] / 2, pr["at"] + pr["width_mm"] / 2), "within the corners",
                   straight(fr, pr["wall"], pr["at"], pr["width_mm"] / 2), ""))
    return out


def _gap(a, b):
    d = [max(a[i] - b[i + 3], b[i] - a[i + 3]) for i in range(3)]
    return max(d)


def things(cover):
    """The battery, the HAT cable's volumes and the board's parts (the case core's speaker search setting), the speaker
    box's solids with the module board and its screw head, and the core's own features inside the cavity."""
    sb_plan = _load("speaker_box_plan", os.path.join(BOX_CAD, "plan.py"))
    saved = sys.modules.get("plan")
    sys.modules["plan"] = sb_plan
    try:
        sb_check = _load("speaker_box_check", os.path.join(BOX_CAD, "check.py"))
    finally:
        sys.modules["plan"] = saved
    box, core, facts = sb_plan.inputs()
    bp = sb_plan.plan(box, core, facts)
    core_plan, sh = sb_check._core()
    sys.modules["plan"] = saved
    ccore, env, cfacts = core_plan.inputs()
    cp = core_plan.plan(ccore, env, cfacts)
    st = sh.setting(ccore, cp, cfacts)
    out = [(r, b) for r, b in st["hard"] + st["soft"] if r != "speaker" and not r.startswith("cover-")]
    out += [("speaker box " + n, b) for n, b in sb_check.solids(bp)]
    for f in cp["features"]:
        if f["op"] == "add" and f["kind"] in ("box", "cyl") and (f["id"].startswith(("speaker-lug", "boss", "rib",
                                                                                      "datum-pillar"))):
            if f["kind"] == "box":
                b = f["box"]
            else:
                (x, y), r = f["at"], f["r"]
                b = [x - r, y - r, x + r, y + r]
            out.append(("core " + f["id"], [b[0], b[1], f["z"][0], b[2], b[3], f["z"][1]]))
    openings = [(f["id"], [f["box"][0], f["box"][1], f["z"][0], f["box"][2], f["box"][3], f["z"][1]])
                for f in cp["features"] if f["op"] == "cut" and f["id"].startswith(("opening", "speaker-slit"))]
    return out, openings


def clearance(cover, p, min_gap=0.2):
    obs, openings = things(cover)
    h = cover["hook"]
    out = []
    worst = None
    for f in p["features"]:
        if not f["id"].startswith("hook-") or f["id"].endswith("nose"):
            continue
        b = list(f["box"])
        nx, ny = planner.WALLS[f["wall"]]
        y = h["nose_depth_mm"] + 0.1                          # the beam's deflection away from the wall
        if nx > 0:
            b[0] -= y
        elif nx < 0:
            b[2] += y
        elif ny > 0:
            b[1] -= y
        else:
            b[3] += y
        sweep = [b[0], b[1], f["z"][0], b[2], b[3], f["z"][1]]
        for name, t in obs:
            g = _gap(sweep, t)
            if worst is None or g < worst[0]:
                worst = (g, f["id"], name)
            if g < min_gap - 1e-9:
                out.append(row("%s (swept) to %s" % (f["id"], name), "%.3f" % g, ">= %.3f" % min_gap, False, ""))
    for f in p["core_features"]:
        b = [f["box"][0], f["box"][1], f["z"][0], f["box"][2], f["box"][3], f["z"][1]]
        for name, t in openings:
            g = _gap(b, t)
            if g < 0.5 - 1e-9 and f["id"] != "cover-pry":
                out.append(row("%s to %s" % (f["id"], name), "%.3f" % g, ">= 0.500", False, "wall left between them"))
        if f["op"] == "add":
            for name, t in obs:
                g = _gap(b, t)
                if g < min_gap - 1e-9:
                    out.append(row("%s to %s" % (f["id"], name), "%.3f" % g, ">= %.3f" % min_gap, False, ""))
    out.append(row("nearest thing to a hook's swept volume", "%.3f" % worst[0], ">= %.3f" % min_gap,
                   worst[0] >= min_gap - 1e-9, "%s to %s" % (worst[1], worst[2])))
    return out


def wall_left(cover):
    d = cover["hook"]["nose_depth_mm"] + cover["core"]["recess_clearance_mm"]
    return [row("wall behind a recess", "%.2f" % (1.2 - d), ">= 0.80", 1.2 - d >= 0.8 - 1e-9, "walls 1.2 mm (CB-02)")]


def all_rows(cover, p):
    return mechanics(cover) + placement(cover, p) + wall_left(cover) + clearance(cover, p)
