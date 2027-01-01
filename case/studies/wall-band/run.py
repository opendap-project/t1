# SPDX-FileCopyrightText: 2027 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""The wall band under the board: every pair of bodies that shares it keeps its clearance (README).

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
CORE_GROUP = ("core", "ledges", "stops", "strip-rib-left", "strip-rib-right", "datum-pillar")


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


def box(name, body, b, z):
    return {"name": name, "body": body, "kind": "box", "box": tuple(b), "z": tuple(z)}


def cyl(name, body, at, r, z):
    return {"name": name, "body": body, "kind": "cyl", "at": tuple(at), "r": r, "z": tuple(z)}


def strips(c):
    s, out = c["strip"], []
    z0 = s["rib_z_mm"]
    z1, z2 = _r(z0 + s["stiffener_mm"]), _r(z0 + s["stiffener_mm"] + s["flex_mm"])
    ly, lx, h = s["switch_mm"]
    for q in s["side"]:
        (x0, x1), (y0, y1), n = sorted(q["side"] * v for v in q["x_mm"]), q["y_mm"], q["name"]
        out += [box(n + " stiffener", n, (x0, y0, x1, y1), (z0, z1)), box(n + " flex", n, (x0, y0, x1, y1), (z1, z2))]
        sx = q["side"] * s["switch_x_mm"]
        for y in q["switch_y_mm"]:
            out.append(box("%s switch y %g" % (n, y), n, (sx - lx / 2, y - ly / 2, sx + lx / 2, y + ly / 2),
                           (z2, _r(z2 + h))))
        ex, ey, eh = s["lock_envelope_mm"]
        cx = q["side"] * s["lock_x_mm"]
        for y in q["slot_y_mm"]:
            out.append(box("%s lock y %g" % (n, y), n, (cx - ex / 2, y - ey / 2, cx + ex / 2, y + ey / 2),
                           (z2, _r(z2 + eh))))
        rib = "strip-rib-" + ("left" if q["side"] < 0 else "right")
        out.append(box(rib, rib, (x0, y0, x1, y1), (_r(z0 - s["rib_depth_mm"]), z0)))
    return out


def solids(c):
    fr = _study("floor-retention")
    p, facts = fr.core_plan()
    r = fr.evaluate(p=p, facts=facts)
    with open(os.path.join(REPO, "case", "core", "core.toml"), "rb") as fh:
        pocket = tomllib.load(fh)["floor"]["pocket"]
    out = []
    for f in p["features"]:
        keep = f["op"] == "add" and f["id"].startswith(("boss-H", "rib-H", "datum-pillar-1", "cap-"))
        pillar = f["op"] == "add" and f["id"].startswith("datum-pillar-2")
        if not (keep or pillar):
            continue
        body = "datum-pillar" if pillar else "core"
        out.append(cyl(f["id"], body, f["at"], f["r"], f["z"]) if f["kind"] == "cyl" else
                   box(f["id"], body, f["box"], f["z"]))
    ledges_ = [box("ledge %d" % (i + 1), "ledges", q["box"], q["z"]) for i, q in enumerate(r["pieces"])]
    face, top = r["rigid"]["face"], p["board"]["back"] - 0.2
    for s in r["rigid"]["stubs"]:
        out.append(box("stop y %g" % s["y"], "stops", s["box"], (face, top)))
    lv = p["pocket_floor_levels"]
    sheet = box("sheet", "sheet", p["pocket_floor"][0]["box"], (lv["sheet_bot"], lv["liner_top"]))
    out.append(box("pack", "pack", pocket, c["pack"]["z_mm"]))
    for q in fr.back_parts(p, facts):
        if q["ref"] not in c["clearance"]["leaving"]:
            out.append(box(q["ref"], "board", q["box"], (q["bottom"], p["board"]["back"])))
    out.append(box("board", "board", p["board"]["outline"], (p["board"]["back"], p["board"]["front"])))
    st = strips(c)
    res = resolve(c, ledges_, sheet, st)
    ctx = {"overlap": r["overlap"], "lengths": r["lengths"], "force": r["area"] * r["stress"], "limit": r["limit"],
           "pieces": r["pieces"]}
    return out + res["ledges"] + res["sheet"] + st, res, ctx


def resolve(c, ledges_, sheet, st):
    """The core yields to the strips: each ledge piece is trimmed in y to keep the default clearance from every strip
    solid it would meet in x and z; the sheet is notched to the pocket's side of each strip over its y span."""
    cl = c["clearance"]["default_mm"]
    parts = [s for s in st if s["body"].startswith("strip-") and not s["body"].startswith("strip-rib")]
    trimmed, trims = [], []
    for q in ledges_:
        (x0, y0, x1, y1), (z0, z1) = q["box"], q["z"]
        for s in parts:
            sx0, sy0, sx1, sy1 = s["box"]
            near_x = sx0 - cl < x1 and x0 < sx1 + cl
            near_z = s["z"][0] - cl < z1 and z0 < s["z"][1] + cl
            if not (near_x and near_z and sy0 - cl < y1 and y0 < sy1 + cl):
                continue
            # keep the longer side of the piece; the gap to the strip solid closes in x or z, else in y
            dx = max(sx0 - x1, x0 - sx1)
            dz = max(s["z"][0] - z1, z0 - s["z"][1])
            need = math.sqrt(max(cl ** 2 - max(dx, 0) ** 2 - max(dz, 0) ** 2, 0)) if max(dx, dz) > 0 else cl
            if (sy0 + sy1) / 2 > (y0 + y1) / 2:
                ny1 = min(y1, _r(sy0 - need))
                trims.append((q["name"], "end", y1, ny1))
                y1 = ny1
            else:
                ny0 = max(y0, _r(sy1 + need))
                trims.append((q["name"], "start", y0, ny0))
                y0 = ny0
        trimmed.append(box(q["name"], "ledges", (x0, y0, x1, y1), (z0, z1)))
    (ax0, ay0, ax1, ay1), notches = sheet["box"], []
    pieces = [sheet["box"]]
    for q in c["strip"]["side"]:
        ex = q["side"] * min(abs(v) for v in q["x_mm"]) - q["side"] * cl
        ny0, ny1 = _r(q["y_mm"][0] - cl), _r(q["y_mm"][1] + cl)
        notch = (ex, ny0, ax1, ny1) if q["side"] > 0 else (ax0, ny0, ex, ny1)
        notches.append((q["name"], tuple(_r(v) for v in notch)))
        nxt = []
        for b in pieces:
            if not (notch[0] < b[2] and b[0] < notch[2] and notch[1] < b[3] and b[1] < notch[3]):
                nxt.append(b)
                continue
            for cut in ((b[0], b[1], b[2], notch[1]), (b[0], notch[3], b[2], b[3]),
                        (b[0], max(b[1], notch[1]), notch[0], min(b[3], notch[3])),
                        (notch[2], max(b[1], notch[1]), b[2], min(b[3], notch[3]))):
                if cut[2] - cut[0] > 1e-9 and cut[3] - cut[1] > 1e-9:
                    nxt.append(cut)
        pieces = nxt
    sheets = [box("sheet", "sheet", b, sheet["z"]) for b in pieces]
    return {"ledges": trimmed, "sheet": sheets, "trims": trims, "notches": notches}


def _plan(a, b):
    """Plan distance (negative: the depth of overlap) between two solids."""
    if a["kind"] == "cyl" and b["kind"] == "cyl":
        return math.hypot(a["at"][0] - b["at"][0], a["at"][1] - b["at"][1]) - a["r"] - b["r"]
    if a["kind"] == "cyl":
        a, b = b, a
    if b["kind"] == "cyl":
        x0, y0, x1, y1 = a["box"]
        cx, cy = b["at"]
        dx, dy = max(x0 - cx, 0, cx - x1), max(y0 - cy, 0, cy - y1)
        if dx == 0 and dy == 0:
            return -(b["r"] + min(cx - x0, x1 - cx, cy - y0, y1 - cy))
        return math.hypot(dx, dy) - b["r"]
    (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = a["box"], b["box"]
    dx, dy = max(bx0 - ax1, ax0 - bx1), max(by0 - ay1, ay0 - by1)
    if dx <= 0 and dy <= 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0), max(dy, 0))


def clearance(a, b):
    dp = _plan(a, b)
    dz = max(b["z"][0] - a["z"][1], a["z"][0] - b["z"][1])
    if dp > 0 and dz > 0:
        return _r(math.hypot(dp, dz))
    return _r(max(dp, dz))


def required(c, a, b):
    for q in c["clearance"]["designed"]:
        if {q["a"], q["b"]} == {a, b}:
            return q["mm"], q["why"]
    return c["clearance"]["default_mm"], "default"


def check(c, items):
    worst = {}
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            if a["body"] == b["body"] or (a["body"] in CORE_GROUP and b["body"] in CORE_GROUP):
                continue
            if "strip" not in a["body"] + b["body"] and "datum-pillar" not in (a["body"], b["body"]):
                continue
            key = tuple(sorted((a["body"], b["body"])))
            d = clearance(a, b)
            if key not in worst or d < worst[key][0]:
                worst[key] = (d, a["name"], b["name"])
    rows = []
    for key, (d, an, bn) in sorted(worst.items()):
        need, why = required(c, *key)
        ok = d >= need - 1e-9 if need > 0 else abs(d) <= 1e-9 or d >= 0
        rows.append({"bodies": key, "clearance": d, "between": (an, bn), "need": need, "why": why, "ok": ok})
    return rows


def bearing(ctx, res):
    """The floor-retention bearing check on the trimmed ledges: each piece shortened by its trims."""
    lost = sum(abs(new - old) for _, _, old, new in res["trims"])
    length = _r(sum(ctx["lengths"]) - lost)
    stress = _r(ctx["force"] / (length * ctx["overlap"]))
    return {"lost": _r(lost), "length": length, "stress": stress, "limit": ctx["limit"],
            "ok": stress <= ctx["limit"] + 1e-9}


def _gap(a, b):
    """The least distance between two boxes in plan (negative: overlap depth)."""
    dx, dy = max(a[0] - b[2], b[0] - a[2]), max(a[1] - b[3], b[1] - a[3])
    return math.hypot(dx, dy) if dx > 0 and dy > 0 else max(dx, dy)


def lands(c):
    """Each strip's holes against the EVQ-P7's lands and courtyard, and against the strip's outline: each lock's hole
    and its nut's land. One row per hole: its least gap to copper, to a courtyard, to the edge."""
    s, k = c["strip"], c["land"]
    (pl, pw), (ax, ay), (cl, cw) = k["pad_mm"], k["pad_at_mm"], k["courtyard_mm"]
    rows = []
    for q in s["side"]:
        sx = q["side"] * s["switch_x_mm"]
        pads, yards = [], []
        for y in q["switch_y_mm"]:        # the footprint's x along the strip's y, its y along the press axis
            for u in (-ax, ax):
                for v in (-ay, ay):
                    pads.append((sx + v - pw / 2, y + u - pl / 2, sx + v + pw / 2, y + u + pl / 2))
            yards.append((sx - cw / 2, y - cl / 2, sx + cw / 2, y + cl / 2))
        (x0, x1), (y0, y1) = sorted(q["side"] * v for v in q["x_mm"]), q["y_mm"]
        cx = q["side"] * s["lock_x_mm"]
        holes = [("lock y %g: hole" % y, (cx - k["lock_hole_mm"] / 2, y - k["lock_hole_mm"] / 2,
                                          cx + k["lock_hole_mm"] / 2, y + k["lock_hole_mm"] / 2)) for y in q["slot_y_mm"]]
        nx = k.get("nut_across_mm", k["nut_mm"])     # a land cut across to the strip's copper (side-key-nut study)
        holes += [("lock y %g: nut" % y, (cx - nx / 2, y - k["nut_mm"] / 2, cx + nx / 2,
                                          y + k["nut_mm"] / 2)) for y in q["slot_y_mm"]]
        for name, h in holes:
            copper = _r(min(_gap(h, p) for p in pads))
            yard = _r(min(_gap(h, y_) for y_ in yards))
            edge = _r(min(h[1] - y0, y1 - h[3], h[0] - x0, x1 - h[2]))
            web = k["copper_to_edge_mm"] if name.endswith("nut") else k["edge_web_mm"]
            rows.append({"strip": q["name"], "hole": name, "copper": copper, "yard": yard, "edge": edge,
                         "web": web, "ok": copper >= k["hole_to_copper_mm"] - 1e-9 and yard >= -1e-9 and
                         edge >= web - 1e-9})
    return rows


def evaluate(c=None):
    c = c or load()
    items, res, ctx = solids(c)
    rows = check(c, items)
    b = bearing(ctx, res)
    ln = lands(c)
    return {"rows": rows, "ok": all(r["ok"] for r in rows) and b["ok"] and all(q["ok"] for q in ln),
            "n": len(items), "res": res, "bearing": b, "lands": ln}


def report(r):
    out = ["# The wall band under the board: results", "",
           "Generated by `run.py` from `inputs.toml`, the case core's plan, the floor-retention study and the board "
           "export; do not edit. Method: [README](README.md).", "",
           "%d solids. For each pair of bodies that involves a side-key strip or the diagonal datum's pillar, the "
           "least clearance between any two of their solids (negative: overlap), in mm:" % r["n"], "",
           "| Bodies | Least clearance | Between | Required | Result |", "|---|---|---|---|---|"]
    for q in r["rows"]:
        out.append("| %s and %s | %.3f | %s / %s | %.2f (%s) | %s |" % (
            q["bodies"][0], q["bodies"][1], q["clearance"], q["between"][0], q["between"][1], q["need"], q["why"],
            "pass" if q["ok"] else "**fail**"))
    res, b = r["res"], r["bearing"]
    out += ["", "## What the core yields to the strips", "",
            "Ledge trims (the piece's end or start moved, y): " + ("; ".join(
                "%s %s %.3f to %.3f" % t for t in res["trims"]) or "none") + ".", "",
            "Sheet notches, to the pocket's side of each strip over its span: " + "; ".join(
                "%s x %.3f to %.3f, y %.3f to %.3f" % ((n,) + (q[0], q[2], q[1], q[3])) for n, q in res["notches"]) +
            ".", "",
            "The sheet's bearing on the trimmed ledges (floor-retention's check): %.3f mm of ledge length lost, %.3f "
            "left; %.2f MPa against %.2f: %s." % (b["lost"], b["length"], b["stress"], b["limit"],
                                                   "pass" if b["ok"] else "fail"), "",
            "## The strips' holes against the switches' lands", "",
            "Each lock's hole and its nut's envelope against the EVQ-P7's lands (hole to copper), its courtyard and "
            "the strip's outline (the edge web for a hole, copper to edge for the nut), in mm:", "",
            "| Strip | Hole | To copper | To a courtyard | To the outline | Result |", "|---|---|---|---|---|---|"]
    out += ["| %s | %s | %.3f | %.3f | %.3f | %s |" % (q["strip"], q["hole"], q["copper"], q["yard"], q["edge"],
                                                      "pass" if q["ok"] else "**fail**") for q in r["lands"]]
    out += ["", "**Wall band: %s.**" % ("pass" if r["ok"] else "fail")]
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
