# SPDX-FileCopyrightText: 2027 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""The core's interior the studies decide, written as data for the plan (case/core/interior.toml).

The floor-retention study lays out the ledges in front of the pocket floor and the pack's stops (case ADR 0008, ADR
0010); the wall-band study trims the ledges and notches the sheet for the side-key strips and carries the strips'
ribs, locks and locating pin (case ADR 0009). This tool runs them on the core's plan and writes what they decide as
plan features, so the plan, the FreeCAD writer and the checks build exactly what the studies checked.

Usage: python3 interior.py [--check]   (--check: interior.toml is current; writes nothing)

The studies read the plan, and the plan reads interior.toml: the studies leave out the features named here (their
ids start with INTERIOR_PREFIXES), so a second run writes the same file.
"""
import importlib.util
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(HERE, "..", "interior.toml")
INTERIOR_PREFIXES = ("floor-ledge-", "ledge-dot-", "stop-", "strip-", "sheet-notch-")


def _r(v):
    v = round(v + 0.0, 4)
    return 0.0 if v == 0 else v


def _study(name):
    path = os.path.join(REPO, "case", "studies", name, "run.py")
    sys.path.insert(0, os.path.dirname(path))
    spec = importlib.util.spec_from_file_location("interior_" + name.replace("-", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sys.path.pop(0)
    return mod


def _box(fid, op, b, z, **kw):
    return dict({"id": fid, "kind": "box", "op": op, "box": [_r(v) for v in b], "z": [_r(v) for v in z]}, **kw)


def features():
    fr, wb = _study("floor-retention"), _study("wall-band")
    c, fc = wb.load(), fr.load()
    with open(os.path.join(HERE, "..", "core.toml"), "rb") as fh:
        core = tomllib.load(fh)
    sk = core["side_keys"]
    _, res, _ = wb.solids(c)
    p, facts = fr.core_plan()
    r = fr.evaluate(p=p, facts=facts)
    hx, sb = fr.wall_x(p), p["pocket_floor"][0]["box"]
    out, sheet = [], []
    # the ledges in front of the sheet, trimmed against the strips (ADR 0008, ADR 0009), each with its adhesive dot's
    # pocket in its face, centred on the sheet's bearing band
    dots, overlap = fc["dots"], r["overlap"]
    n = {-1: 0, 1: 0}
    for q in res["ledges"]:
        (x0, y0, x1, y1), (z0, z1) = q["box"], q["z"]
        side = 1 if x0 + x1 > 0 else -1
        n[side] += 1
        name = "%s-%d" % ("right" if side > 0 else "left", n[side])
        out.append(_box("floor-ledge-" + name, "add", (x0, y0, x1, y1), (z0, z1)))
        edge = sb[2] if side > 0 else sb[0]
        cx, cy, h = edge - side * overlap / 2, (y0 + y1) / 2, dots["size_mm"] / 2
        out.append(_box("ledge-dot-" + name, "cut", (cx - h, cy - h, cx + h, cy + h),
                        (z0 - 0.01, z0 + dots["thickness_mm"])))
    # the pack's stops (ADR 0008, grown by ADR 0010), from the pack's face to the board's clearance
    face = r["rigid"]["face"]
    top = p["board"]["back"] - fc["stops"]["board_clearance_mm"]
    for s in r["rigid"]["stubs"]:
        out.append(_box("stop-%s-%g" % ("right" if s["side"] > 0 else "left", s["y"]), "add", s["box"], (face, top)))
    # each strip's rib on the wall (ADR 0009), deepened under each lock with the screw's slot, and the right strip's
    # locating pin
    st = c["strip"]
    z_top = st["rib_z_mm"]
    z_rib = z_top - st["rib_depth_mm"]
    z_boss = z_top - sk["lock_boss_depth_mm"]
    hb, (sl, sw) = sk["lock_boss_mm"] / 2, sk["lock_slot_mm"]
    for q in st["side"]:
        side, (y0, y1) = q["side"], q["y_mm"]
        name = "left" if side < 0 else "right"
        x_in = side * min(abs(v) for v in q["x_mm"])
        out.append(_box("strip-rib-" + name, "add", (min(x_in, side * hx), y0, max(x_in, side * hx), y1),
                        (z_rib, z_top)))
        cx = side * st["lock_x_mm"]
        for y in q["slot_y_mm"]:
            out.append(_box("strip-lock-boss-%s-%g" % (name, y), "add", (cx - hb, y - hb, cx + hb, y + hb),
                            (z_boss, z_top)))
        for y in q["slot_y_mm"]:
            out.append(_box("strip-lock-slot-%s-%g" % (name, y), "cut", (cx - sl / 2, y - sw / 2, cx + sl / 2,
                                                                            y + sw / 2), (z_boss - 0.01, z_top + 0.01)))
        for y in q.get("pin_slot_y_mm", []):
            out.append({"id": "strip-pin-%s-%g" % (name, y), "kind": "cyl", "op": "add", "at": [_r(cx), _r(y)],
                        "r": _r(sk["pin_d_mm"] / 2), "z": [_r(z_top), _r(z_top + sk["pin_height_mm"])]})
    # the sheet's notches: at each strip (wall-band) and at what stands on the walls behind it (floor-retention)
    for name, b in res["notches"]:
        sheet.append(_box("sheet-notch-" + name, "cut", b, (0, 0)))
    for q in r["notches"]:
        edge = sb[2] if q["side"] > 0 else sb[0]
        x0, x1 = sorted((edge + q["side"] * 0.01, edge - q["side"] * q["depth"]))
        sheet.append(_box("sheet-notch-" + q["id"], "cut", (x0, q["y"][0], x1, q["y"][1]), (0, 0)))
    return out, sheet


def patches():
    """The back cover's preload patches (case ADR 0010): each stop's part over the pocket grown the chosen amount each
    way, inside the pocket (floor-retention over_stops, the largest grow_mm)."""
    fr = _study("floor-retention")
    fc = fr.load()
    r = fr.evaluate()
    with open(os.path.join(HERE, "..", "core.toml"), "rb") as fh:
        pocket = tomllib.load(fh)["floor"]["pocket"]
    g = max(fc["over_stops"]["grow_mm"])
    out = []
    for q in r["rigid"]["stubs"]:
        x0, y0, x1, y1 = q["box"]
        x0, x1 = max(x0, pocket[0]), min(x1, pocket[2])
        out.append([_r(max(x0 - g, pocket[0])), _r(max(y0 - g, pocket[1])), _r(min(x1 + g, pocket[2])),
                    _r(min(y1 + g, pocket[3]))])
    return out


def _bbox(f):
    if f["kind"] == "cyl":
        (x, y), r = f["at"], f["r"]
        return [x - r, y - r, x + r, y + r]
    return f["box"]


def report(core, p, facts):
    """The interior as built, one row each, for the core's checks.md: the sheet's bearing on the ledges with the
    holes and notches the split cut in it, the caps' stops, the speaker insert's boss, the membrane's skin and the
    datum pillars' walls."""
    fr = _study("floor-retention")
    fc = fr.load()
    r = fr.evaluate()
    rows = []
    f = {x["id"]: x for x in p["features"]}
    # the sheet's bearing (ADR 0008): the floor-retention ledges, less every cut of the sheet as built
    pieces = [{"side": 1 if x["box"][0] > 0 else -1, "box": x["box"]} for x in p["features"]
              if x["id"].startswith("floor-ledge-")]
    built = dict(p, pocket_floor=[dict(x, box=_bbox(x)) for x in p["pocket_floor"]])
    lengths = fr.bearing(built, pieces, [], r["overlap"])
    area = round(sum(lengths) * r["overlap"], 3)
    stress = round(fc["load"]["force_n"] / area, 2) if area else float("inf")
    rows.append(("the sheet's bearing on the ledges, as cut", "%s mm x %.2f: %.1f mm2, %.2f MPa at %g N" % (
        ", ".join("%.2f" % v for v in lengths), r["overlap"], area, stress, fc["load"]["force_n"]),
        "<= %.2f MPa" % r["limit"], stress <= r["limit"]))
    # the caps' stops (ADR 0009 item 3): each stop's face and how far it stands proud of the wall
    hx, sk = p["inner_wall_x"], core["side_keys"]
    for c in sk["caps"]:
        lug = f["cap-%s-stop-low" % c["name"]]["box"]
        face = min(abs(lug[0]), abs(lug[2]))
        rest = p["body"][0] / 2 - sk["cap_skin_mm"] - sk["flange_mm"]       # the flange's inner face at rest
        travel = round(rest - face, 4)
        rows.append(("cap %s: its inward stop" % c["name"], "face at x ±%.3f, %.2f proud of the wall; travel %.2f" % (
            face, hx - face, travel), "travel %.2f, the stop proud of the wall" % c["free_travel_mm"],
            abs(travel - c["free_travel_mm"]) < 1e-6 and face < hx))
    # the speaker insert's boss (speaker-screw study): the hole inside the boss, the boss under the board's parts
    if "speaker-insert-boss" in f:
        b, h = f["speaker-insert-boss"], f["speaker-insert-hole"]
        rows.append(("speaker insert: boss over its hole", "boss to z %.3f, hole to z %.3f" % (b["z"][1], h["z"][1]),
                     "boss top >= hole top", b["z"][1] >= h["z"][1]))
    # the membrane's pocket (ADR 0004 item 4): the wall left under it
    if "membrane-pocket" in f:
        m = core["membrane"]
        wall = round(f["membrane-pocket"]["box"][1] + p["body"][1] / 2, 3)
        rows.append(("membrane pocket: the wall left under it", "%.2f mm (pocket %.2f deep for a %.2f stack)" % (
            wall, m["depth_mm"], m["stack_mm"]), ">= %.2f" % m["skin_min_mm"], wall >= m["skin_min_mm"] - 1e-9))
    # the datum pillars: the wall round each press hole
    for i in (1, 2):
        pil, hole = f.get("datum-pillar-%d" % i), f.get("datum-pillar-%d-hole" % i)
        if pil and hole:
            w = round(pil["r"] - hole["r"], 4)
            rows.append(("datum pillar %d at (%g, %g): wall round its pin" % (i, *pil["at"]), "%.3f mm" % w,
                         ">= 0.700", w >= 0.7 - 1e-9))
    out = ["", "## Interior from the studies", "",
           "What `cad/interior.py` writes into `interior.toml` from the floor-retention and wall-band studies, and "
           "the features beside it, as built (interior.report).", "",
           "| Check | Value | Limit | Verdict |", "|---|---|---|---|"]
    out += ["| %s | %s | %s | %s |" % (a, v, lim, "pass" if ok else "fail") for a, v, lim, ok in rows]
    return out


def _value(v):
    if isinstance(v, str):
        return '"%s"' % v
    if isinstance(v, list):
        return "[" + ", ".join(_value(x) for x in v) + "]"
    return repr(v)


def dumps(out, sheet):
    lines = ["# Generated by case/core/cad/interior.py from the floor-retention and wall-band studies; do not edit.",
             "# The features the plan builds (case/core/cad/plan.py): the ledges in front of the pocket floor and their dots' pockets,",
             "# the pack's stops, the side-key strips' ribs, locks and pin. The sheet's notches are cut from the pocket",
             "# floor (case/pocket-floor/cad/plan.py) through its thickness. Frame CASE-012, mm.", ""]
    for key, rows in (("feature", out), ("sheet_cut", sheet)):
        for f in rows:
            lines.append("[[%s]]" % key)
            lines += ["%s = %s" % (k, _value(v)) for k, v in f.items() if not (key == "sheet_cut" and k == "z")]
            lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"


def main(argv):
    text = dumps(*features())
    with open(os.path.join(REPO, "case", "back-cover", "cover.toml"), "rb") as fh:
        have = tomllib.load(fh)["preload"].get("patches")
    if have != patches():
        print("interior.py: case/back-cover/cover.toml [preload] patches are not the stops' (ADR 0010): %s" % (
            patches(),), file=sys.stderr)
        return 1
    if "--check" in argv:
        ok = os.path.isfile(OUT) and open(OUT, encoding="utf-8").read() == text
        if not ok:
            print("interior.py: case/core/interior.toml is not current: run python3 case/core/cad/interior.py",
                  file=sys.stderr)
        return 0 if ok else 1
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(text)
    with open(OUT, "rb") as fh:
        tomllib.load(fh)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
