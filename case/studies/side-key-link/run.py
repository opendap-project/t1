# SPDX-FileCopyrightText: 2027 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""How the side-key strips connect to the board: four options on one matrix (README).

Usage: python3 run.py [--check]   (--check: results.md is current)
"""
import importlib.util
import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RESULTS = os.path.join(HERE, "results.md")


def _r(v):
    return round(v + 0.0, 3)


def _study(name):
    path = os.path.join(REPO, "case", "studies", name, "run.py")
    sys.path.insert(0, os.path.dirname(path))
    spec = importlib.util.spec_from_file_location("study_" + name.replace("-", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load(path=os.path.join(HERE, "inputs.toml")):
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def obstacles(p, facts, fr, wb, c):
    """Everything a contact column or a driver column may not enter: the board's back parts (without the switches that
    leave), the stops, the anchor bosses and ribs, and the wall-band's strips' switches and locks."""
    items, _, _ = wb.solids(wb.load())
    keep = [s for s in items if s["body"] in ("board", "stops", "core") and s["name"] != "board"]
    keep += [s for s in items if s["body"].startswith("strip-") and not s["body"].startswith("strip-rib") and
             ("switch" in s["name"] or "lock" in s["name"])]
    return keep


def _blocks(s, box, z):
    if z[0] >= s["z"][1] or s["z"][0] >= z[1]:
        return False
    if s["kind"] == "cyl":
        cx, cy = s["at"]
        dx, dy = max(box[0] - cx, 0, cx - box[2]), max(box[1] - cy, 0, cy - box[3])
        return math.hypot(dx, dy) < s["r"]
    b = s["box"]
    return b[0] < box[2] and box[0] < b[2] and b[1] < box[3] and box[1] < b[3]


def spring_runs(c, obs, board_back):
    """Per side, the clear runs of y for a column of spring contacts along the strip's band (each land across x at the
    band's centre), and how many contacts the longest run next to the strip holds."""
    s, g = c["strip"], c["spring"]
    out = {}
    for side, name in ((-1, "left"), (1, "right")):
        cx = side * sum(s["x_mm"]) / 2
        half = g["land_mm"][1] / 2 + g["part_clearance_mm"]
        z = (s["pad_z_mm"], board_back)
        runs, cur = [], None
        y, step = -28.5, g["search_step_mm"]
        while y <= 45.8:
            box = (cx - half, y - step / 2, cx + half, y + step / 2)
            free = not any(_blocks(o, box, z) for o in obs)
            if free:
                cur = [y, y] if cur is None else [cur[0], y]
            elif cur is not None:
                runs.append((_r(cur[0]), _r(cur[1])))
                cur = None
            y = _r(y + step)
        if cur is not None:
            runs.append((_r(cur[0]), _r(cur[1])))
        y0, y1 = s["span_y_mm"][name]
        near = [r for r in runs if r[1] >= y0 - 1.0 and r[0] <= y1 + 1.0]
        best = max(near, key=lambda r: r[1] - r[0], default=None)
        length = 0.0 if best is None else _r(best[1] - best[0])
        holds = int((length + g["spacing_mm"]) // (g["land_mm"][0] + g["spacing_mm"]))
        out[name] = {"runs": near, "longest": length, "holds": holds, "needs": s["lines"][name],
                     "ok": holds >= s["lines"][name]}
    return out


def front_room(c, display, outline):
    """The x the tail's two turns take outside the display footprint, against the board's band there."""
    f = c["front"]
    turn = 2 * (f["bend_min_mm"] + f["flex_mm"])
    start = display[2] + f["display_clearance_mm"]
    need = _r(start + turn + f["edge_web_mm"])
    return {"need_x": need, "edge": outline[2], "ok": need <= outline[2] + 1e-9, "turn": _r(turn)}


def back_columns(c, p, obs, notches):
    """Each lock's driver column from the back cover's plane to the rib: clear of the core's features below the rib,
    and inside its strip's notch in the pocket floor's sheet (the sheet is in before the board)."""
    b, rows = c["back"], []
    wbc = _study("wall-band").load()
    rib_bottom = wbc["strip"]["rib_z_mm"] - wbc["strip"]["rib_depth_mm"]
    below = [f for f in p["features"] if f["op"] == "add" and f["kind"] in ("box", "cyl") and f["z"][0] < rib_bottom and
             not f["id"].startswith(("floor-ledge", "relief", "opening"))]
    for q in wbc["strip"]["side"]:
        cx = q["side"] * wbc["strip"]["lock_x_mm"]
        for y in q["slot_y_mm"]:
            box = (cx - b["column_r_mm"], y - b["column_r_mm"], cx + b["column_r_mm"], y + b["column_r_mm"])
            hit = [f["id"] for f in below if _blocks(
                {"kind": f["kind"], "box": f.get("box"), "at": f.get("at"), "r": f.get("r"), "z": f["z"]},
                box, (b["back_z_mm"], rib_bottom))]
            n = dict(notches).get(q["name"])
            if n is None or not (n[0] <= box[0] and box[2] <= n[2] and n[1] <= box[1] and box[3] <= n[3]):
                hit.append("the pocket floor's sheet")
            rows.append({"strip": q["name"], "y": y, "blocked": hit, "ok": not hit})
    return rows


def back_fit(c, board_back):
    """The back-driven lock's stack: the screw's tip, at its longest, inside the lock's envelope and under the board;
    at its shortest, enough thread in the nut."""
    b, s = c["back"], c["strip"]
    wbc = _study("wall-band").load()["strip"]
    head = wbc["rib_z_mm"] - b["boss_depth_mm"]
    nut = (s["pad_z_mm"], s["pad_z_mm"] + b["nut_height_mm"])
    tip = (_r(head + b["screw_length_mm"] - b["screw_length_tol_mm"]),
           _r(head + b["screw_length_mm"] + b["screw_length_tol_mm"]))
    env_top = _r(s["pad_z_mm"] + wbc["lock_envelope_mm"][2])
    engage = _r(min(tip[0], nut[1]) - nut[0])
    return {"head": _r(head), "tip": tip, "nut_top": _r(nut[1]), "env_top": env_top, "board_back": board_back,
            "engage": engage, "ok": engage >= b["engagement_min_mm"] - 1e-9 and tip[1] <= env_top + 1e-9 and
            env_top < board_back}


def evaluate(c=None):
    c = c or load()
    fr, wb = _study("floor-retention"), _study("wall-band")
    p, facts = fr.core_plan()
    obs = obstacles(p, facts, fr, wb, c)
    spring = spring_runs(c, obs, p["board"]["back"])
    front = front_room(c, facts["display"], p["board"]["outline"])
    cols = back_columns(c, p, obs, wb.evaluate()["res"]["notches"])
    fit = back_fit(c, p["board"]["back"])
    gap = _r(p["board"]["back"] - c["strip"]["pad_z_mm"])
    w = c["spring"]["working_mm"]
    options = [
        {"key": "back-connector-bench-mated", "name": "FH35C on the board's back, the tails mated on the bench; set and "
         "locked from the back through the ribs",
         "access": all(r["ok"] for r in cols), "board": "K1 only: two FH35C-9S on the back",
         "fit": fit["ok"], "ok": all(r["ok"] for r in cols) and fit["ok"]},
        {"key": "front-connector-slot", "name": "FH35C on the board's front, the tail up through a board slot",
         "access": True, "board": "K1 plus two slots and two front connectors", "fit": front["ok"],
         "ok": front["ok"]},
        {"key": "spring-contacts", "name": "AVX %s spring contacts on the board's back, gold pads on the strips" %
         c["spring"]["mpn"], "access": True, "board": "six contacts' lands on the back",
         "fit": all(v["ok"] for v in spring.values()) and w[0] <= gap <= w[1],
         "ok": all(v["ok"] for v in spring.values()) and w[0] <= gap <= w[1]},
        {"key": "smaller-springs", "name": "Smaller spring contacts or pogo pins", "access": True,
         "board": "not known", "fit": None, "ok": False},
    ]
    return {"spring": spring, "front": front, "cols": cols, "fit": fit, "gap": gap, "options": options}


def report(r, c=None):
    c = c or load()
    out = ["# How the side-key strips connect to the board: results", "",
           "Generated by `run.py` from `inputs.toml`, the case core's plan, the board export and the wall-band study; "
           "do not edit. Method: [README](README.md).", "", "## Spring contacts", "",
           "Gap from the strip's pad face to the board's back: %.3f mm (the contact works at %.1f to %.1f mm)." % (
               r["gap"], *c["spring"]["working_mm"]), "",
           "| Side | Contacts needed | Clear runs next to the strip (y) | Longest | Contacts it holds | Result |",
           "|---|---|---|---|---|---|"]
    for side, v in r["spring"].items():
        out.append("| %s | %d | %s | %.2f mm | %d | %s |" % (side, v["needs"], ", ".join(
            "%.2f to %.2f" % q for q in v["runs"]) or "none", v["longest"], v["holds"], "pass" if v["ok"] else "fail"))
    f = r["front"]
    out += ["", "## Front connector through a slot", "",
            "The tail's two turns at the least radius take %.2f mm of x outside the display footprint, plus the slot's "
            "web: the board's band reaches x %.2f, the turn needs x %.2f: %s. The height above the board's front "
            "outside the display footprint (the faceplate's frame) is not exported: UNVERIFIED." % (
                f["turn"], f["edge"], f["need_x"], "pass" if f["ok"] else "fail"), "",
            "## Locking from the back", "",
            "| Strip | Lock at y | Driver column from the back cover's plane to the rib, through the sheet's notch | Result |", "|---|---|---|---|"]
    for q in r["cols"]:
        out.append("| %s | %.2f | %s | %s |" % (q["strip"], q["y"], "blocked by " + ", ".join(q["blocked"]) if
                                              q["blocked"] else "clear", "pass" if q["ok"] else "fail"))
    f = r["fit"]
    out += ["", "The screw's head bears at z %.3f (the rib deepened under the lock); its tip reaches z %.3f to %.3f "
            "over the length's tolerance, the nut's top is at %.3f, the lock's envelope at %.3f and the board's back "
            "at %.3f; %.3f mm of thread in the nut at the shortest screw: %s." % (
                f["head"], f["tip"][0], f["tip"][1], f["nut_top"], f["env_top"], f["board_back"], f["engage"],
                "pass" if f["ok"] else "fail")]
    out += ["", "## Matrix", "", "| Option | Fits | Access with the board in | Board cost | Result |",
            "|---|---|---|---|---|"]
    for o in r["options"]:
        fit = "not known" if o["fit"] is None else ("yes" if o["fit"] else "no")
        res = "open: no data read" if o["fit"] is None else ("**pass**" if o["ok"] else "fail")
        out.append("| %s | %s | %s | %s | %s |" % (o["name"], fit, "yes" if o["access"] else "no", o["board"], res))
    return "\n".join(out) + "\n"


def main(argv):
    text = report(evaluate())
    if "--check" in argv:
        ok = os.path.isfile(RESULTS) and open(RESULTS, encoding="utf-8").read() == text
        if not ok:
            print("run.py: results.md is not current: run python3 run.py", file=sys.stderr)
        return 0 if ok else 1
    with open(RESULTS, "w", encoding="utf-8") as fh:
        fh.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
