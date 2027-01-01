# SPDX-FileCopyrightText: 2027 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""How the pocket floor is held: ledges in front of the sheet, laid out from the case core's plan and the board
export, and their checks (README).

Usage: python3 run.py [--check]   (--check: results.md is current)
"""
import importlib.util
import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CORE_CAD = os.path.join(REPO, "case", "core", "cad")
RESULTS = os.path.join(HERE, "results.md")
sys.path.insert(0, HERE)
import stops  # noqa: E402


def load(path=os.path.join(HERE, "inputs.toml")):
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def core_plan():
    """The case core's plan and the board facts it reads, as case/pocket-floor/cad/build.py takes them."""
    sys.path.insert(0, CORE_CAD)
    spec = importlib.util.spec_from_file_location("core_plan", os.path.join(CORE_CAD, "plan.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    c, e, f = mod.inputs()
    return mod.plan(c, e, f, interior=False), f


def _r(v):
    return round(v + 0.0, 3)


def _overlap(a0, a1, b0, b1):
    return a0 < b1 and b0 < a1


def _merge(spans):
    out = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def wall_x(p):
    """The side walls' inner faces: where the ledges and the pillar ribs meet them."""
    return p["inner_wall_x"]


def back_parts(p, facts):
    """Every back part with its box and its lowest z in the case frame, but those leaving the board (the side keys'
    switches, core.toml [side_keys] leaving)."""
    front, gone = p["board"]["front"], set(p.get("leaving", []))
    return [{"ref": q["ref"], "box": q["box"], "bottom": _r(front + q["z"][0])}
            for q in facts["parts"] if q["side"] == "back" and q.get("z") and q["ref"] not in gone]


def ledges(p, facts, c):
    """The ledge pieces along each side wall, and what stopped them."""
    lv, sheet, k = p["pocket_floor_levels"], p["pocket_floor"][0]["box"], c["ledge"]
    hx, cl = wall_x(p), k["part_clearance_mm"]
    z0 = lv["liner_top"]
    z1 = _r(z0 + k["thickness_mm"])
    pieces, stops = [], []
    for side in (-1, 1):
        x0, x1 = sorted((side * hx, side * (hx - k["width_mm"])))
        blocked = []
        for q in back_parts(p, facts):
            b = q["box"]
            if q["bottom"] < z1 + cl and _overlap(b[0] - cl, b[2] + cl, x0, x1):
                blocked.append((b[1] - cl, b[3] + cl))
                stops.append((side, q["ref"], "back part, its bottom at z %.3f" % q["bottom"]))
        for f in p["features"]:
            if f["id"].startswith("opening-SW") and f["op"] == "cut":
                b = f["box"]
                if _overlap(b[0], b[2], x0 - 1.5, x1 + 1.5):
                    m = k["button_margin_mm"]
                    blocked.append((b[1] - m, b[3] + m))
                    stops.append((side, f["id"].replace("opening-", ""), "side button's cap flange"))
        y = sheet[1]
        for a, b in _merge(blocked) + [[sheet[3], sheet[3]]]:
            a, b = max(a, sheet[1]), min(b, sheet[3])
            if a - y >= k["min_length_mm"]:
                pieces.append({"side": side, "box": [_r(x0), _r(y), _r(x1), _r(a)], "z": [z0, z1]})
            y = max(y, b)
    return pieces, stops, (z0, z1)


def seat_notches(p, c):
    """Notches in the sheet's side edges for what stands on the walls behind it (the back cover's seats)."""
    lv, sheet, cl = p["pocket_floor_levels"], p["pocket_floor"][0]["box"], c["seat"]["clearance_mm"]
    out = []
    for f in p["features"]:
        b = f.get("box")
        if f["op"] != "add" or not b or f["z"][1] > lv["sheet_bot"] or not _overlap(b[1], b[3], sheet[1], sheet[3]):
            continue
        if f["id"].startswith(("datum-pillar", "boss", "floor-ledge")):
            continue                      # through the sheet's own holes; the old ledges behind it go
        side = 1 if b[0] + b[2] > 0 else -1
        edge = sheet[2] if side > 0 else sheet[0]
        reach = (edge - b[0]) if side > 0 else (b[2] - edge)
        if reach > -cl:
            out.append({"id": f["id"], "y": [_r(b[1] - cl), _r(b[3] + cl)], "depth": _r(reach + cl), "side": side})
    return out


def bearing(p, pieces, notches, overlap):
    """Each ledge piece's length where the sheet lies over it: less the sheet's own cuts (its holes and notches, as
    the pocket-floor plan cuts them) and the seat notches, wherever they reach the sheet's bearing band."""
    sheet = p["pocket_floor"][0]["box"]
    rows = []
    for q in pieces:
        edge = sheet[2] if q["side"] > 0 else sheet[0]
        band = sorted((edge, edge - q["side"] * overlap))
        gaps = [(f["box"][1], f["box"][3]) for f in p["pocket_floor"]
                if f["op"] == "cut" and _overlap(f["box"][0], f["box"][2], band[0], band[1])]
        gaps += [tuple(n["y"]) for n in notches if n["side"] == q["side"]]
        cut = sum(max(0.0, min(q["box"][3], b) - max(q["box"][1], a)) for a, b in _merge(gaps))
        rows.append(_r(q["box"][3] - q["box"][1] - cut))
    return rows


def evaluate(c=None, p=None, facts=None):
    c = c or load()
    if p is None:
        p, facts = core_plan()
    lv, sheet, k = p["pocket_floor_levels"], p["pocket_floor"][0]["box"], c["ledge"]
    hx = wall_x(p)
    pieces, stops_, (z0, z1) = ledges(p, facts, c)
    notches = seat_notches(p, c)
    overlap = _r(k["width_mm"] - (hx - sheet[2]) - c["ledge"]["sheet_position_mm"])
    lengths = bearing(p, pieces, notches, overlap)
    area = _r(sum(lengths) * overlap)
    stress = _r(c["load"]["force_n"] / area) if area else math.inf
    limit = _r(c["material"]["pc_yield_mpa"] / c["material"]["margin"])
    nearest = min((q for q in back_parts(p, facts)
                   if any(_overlap(q["box"][0] - k["part_clearance_mm"], q["box"][2] + k["part_clearance_mm"],
                                   e["box"][0], e["box"][2]) and
                          _overlap(q["box"][1] - k["part_clearance_mm"], q["box"][3] + k["part_clearance_mm"],
                                   e["box"][1], e["box"][3]) for e in pieces)),
                  key=lambda q: q["bottom"], default=None)
    g = c["bending"]
    span = _r(2 * (abs(sheet[2]) - overlap))
    ei = g["e_gpa"] * 1000 * g["strip_mm"] * g["thickness_mm"] ** 3 / 12
    close = (_r(g["clearance_mm"] * 48 * ei / span ** 3), _r(g["clearance_mm"] * 384 * ei / (5 * span ** 3)))
    s = c["screws"]
    holes = {f["id"]: f for f in p["features"] if f["id"] in ("boss-H3", "boss-H4")}
    reach = []
    for hid, f in sorted(holes.items()):
        inside = _overlap(f["at"][1] - 1, f["at"][1] + 1, sheet[1], sheet[3])
        ok = s["m2_head_seat_z_mm"] <= lv["sheet_bot"] + 1e-9
        reach.append((hid.replace("boss-", "M2 at "), "head seat z %.3f, behind the sheet (z %.3f)" % (
            s["m2_head_seat_z_mm"], lv["sheet_bot"]) if inside else "off the sheet", ok or not inside))
    sx, sy = s["speaker_screw_at"]
    off = not (sheet[1] <= sy <= sheet[3])
    reach.append(("M1.6 speaker screw", "y %.1f, %s the sheet's y %.2f to %.2f" % (
        sy, "off" if off else "on", sheet[1], sheet[3]), off))
    checks = [
        ("the sheet's least bearing width on a ledge", "%.3f mm" % overlap, ">= %.3f" % k["min_overlap_mm"],
         overlap >= k["min_overlap_mm"] - 1e-9),
        ("bearing stress at the hooks' %g N" % c["load"]["force_n"], "%.2f MPa over %.1f mm2" % (stress, area),
         "<= %.2f MPa (PC %g / %g)" % (limit, c["material"]["pc_yield_mpa"], c["material"]["margin"]),
         stress <= limit + 1e-9),
        ("the ledges' top to the board's back face", "%.3f mm" % _r(p["board"]["back"] - z1),
         ">= %.3f" % k["board_clearance_mm"], p["board"]["back"] - z1 >= k["board_clearance_mm"] - 1e-9),
        ("the nearest back part over a ledge", "none" if nearest is None else "%s at z %.3f" % (
            nearest["ref"], nearest["bottom"]), "its bottom >= %.3f" % _r(z1 + k["part_clearance_mm"]),
         nearest is None or nearest["bottom"] >= z1 + k["part_clearance_mm"] - 1e-9),
        ("the liner's face (the T1-031 stack)", "z %.3f" % lv["liner_top"], "unchanged: z %.3f" % lv["liner_top"],
         True),
        ("a ledge on each side", "%d left, %d right" % (sum(q["side"] < 0 for q in pieces),
                                                         sum(q["side"] > 0 for q in pieces)), ">= 1 each",
         all(any(q["side"] == s_ for q in pieces) for s_ in (-1, 1))),
    ] + [("reach: " + n, d, "from the back", ok) for n, d, ok in reach]
    bend = [("net preload on the sheet that closes its %.1f mm to the board's back parts" % g["clearance_mm"],
             "%.2f to %.2f N (span %.1f mm, a %.0f mm strip)" % (close[0], close[1], span, g["strip_mm"]),
             "above %d x the contacts' force (ADR 0006)" % g["excess_contacts"], False)]
    with open(os.path.join(REPO, "case", "core", "core.toml"), "rb") as fh:
        pocket = tomllib.load(fh)["floor"]["pocket"]
    rigid = stops.evaluate(p, back_parts(p, facts), c, hx, lv, [q["box"] for q in p["pocket_floor"][1:]], pocket)
    rigid["terminal"] = stops.terminal_stubs(p, back_parts(p, facts), c, pocket)
    rigid["margins"] = (c["stops"]["proud_mm"], c["stops"]["proud_mm"] + c["pack"]["sheet_clearance_mm"])
    return {"rigid": rigid, "pieces": pieces, "lengths": lengths, "stops": stops_, "notches": notches, "z": (z0, z1),
            "overlap": overlap, "area": area, "stress": stress, "limit": limit, "checks": checks,
            "verdict": all(ok for *_, ok in checks), "bend": bend, "bend_ok": all(ok for *_, ok in bend)}


def report(r):
    out = ["# How the pocket floor is held: results", "",
           "Generated by `run.py` from `inputs.toml`, the case core's plan and the board export; do not edit. "
           "Method: [README](README.md).", "",
           "## Ledges in front of the sheet", "",
           "z %.3f to %.3f (the liner's face and %.1f mm toward the board). Bearing width %.3f mm." % (
               r["z"][0], r["z"][1], r["z"][1] - r["z"][0], r["overlap"]), "",
           "| Side | x | y | Length | Bearing length (where the sheet lies over it) |", "|---|---|---|---|---|"]
    for q, n in zip(r["pieces"], r["lengths"]):
        b = q["box"]
        out.append("| %s | %.3f to %.3f | %.3f to %.3f | %.3f | %.3f |" % (
            "left" if q["side"] < 0 else "right", b[0], b[2], b[1], b[3], b[3] - b[1], n))
    out += ["", "## What stops them", "", "| Side | Obstacle | Why |", "|---|---|---|"]
    seen = set()
    for side, ref, why in r["stops"]:
        if (side, ref) not in seen:
            seen.add((side, ref))
            out.append("| %s | %s | %s |" % ("left" if side < 0 else "right", ref, why))
    out += ["", "## Notches in the sheet's edges", "",
            "For what stands on the walls behind the sheet, which it passes on its way in from the back.", "",
            "| Feature | Side | y | Depth |", "|---|---|---|---|"]
    for n in r["notches"]:
        out.append("| %s | %s | %.3f to %.3f | %.3f |" % (n["id"], "left" if n["side"] < 0 else "right",
                                                          n["y"][0], n["y"][1], n["depth"]))
    out += ["", "## Checks", "", "| Check | Value | Limit | Result |", "|---|---|---|---|"]
    for name, val, lim, ok in r["checks"]:
        out.append("| %s | %s | %s | %s |" % (name, val, lim, "pass" if ok else "fail"))
    out += ["", "**Retention: %s.**" % ("pass" if r["verdict"] else "fail"), "",
            "## The sheet under the preload", "",
            "Not a question of how the sheet is held: whatever holds it, a 0.3 mm sheet spanning the pocket carries "
            "almost no load in bending.", "", "| Check | Value | Limit | Result |", "|---|---|---|---|"]
    for name, val, lim, ok in r["bend"]:
        out.append("| %s | %s | %s | %s |" % (name, val, lim, "pass" if ok else "fail"))
    out += ["", "**The sheet alone: %s.**" % ("pass" if r["bend_ok"] else "fail: the preload's excess over the "
                                                     "contacts would reach the board's back parts through it, so "
                                                     "the pack bottoms on rigid stops instead")]
    g = r["rigid"]
    out += ["", "## Rigid stops", "",
            "Stubs of the core, the full height of the board-side gap (%.3f mm), from the side walls over the "
            "pocket's edge; their face toward the pack at z %.3f. Each stands at the middle of a run of y where no "
            "back part comes below its top." % (g["height"], g["face"]), "",
            "| Side | Clear run of y | Stub at y | Box | In a cut of the sheet already |", "|---|---|---|---|---|"]
    for s in g["stubs"]:
        b = s["box"]
        out.append("| %s | %.2f to %.2f | %.3f | x %.3f to %.3f, y %.3f to %.3f | %s |" % (
            "left" if s["side"] < 0 else "right", s["run"][0], s["run"][1], s["y"], b[0], b[2], b[1], b[3],
            "yes" if s["in_cut"] else "no: a new notch"))
    out += ["", "The stops' polygon under the pack: " + ", ".join("(%.2f, %.2f)" % q for q in g["poly"]) + ".",
            "A stub bends %.4f mm per newton at its tip as a cantilever from the wall alone (the corner stubs also "
            "join their boss ribs)." % g["per_n"], "", "| Check | Value | Limit | Result |", "|---|---|---|---|"]
    for name, val, lim, ok in g["checks"]:
        out.append("| %s | %s | %s | %s |" % (name, val, lim, "pass" if ok else "fail"))
    out += ["", "**Rigid stops: %s.**" % ("pass" if g["ok"] else "fail")]
    s = g["span"]
    out += ["", "## The pack between the stops", "",
            "A rigid pack rests on the stops alone. A pack that bends spans %.2f mm between the two bottom-corner "
            "stubs, the net preload %.2f mm from the left one; along the left edge it runs %.2f mm unsupported beyond "
            "the left stub. The stiffness it needs, in N mm2 per newton of one contact's force (UNVERIFIED), for its "
            "face to stay within each margin:" % (s["span"], s["load_x"], s["left_free"]), "",
            "| Patch force | Ratio to the contacts | Net push (contact forces) | Stiffness: off the sheet (%.2f mm) | "
            "Stiffness: the sheet off the back parts (%.2f mm) |" % g["margins"],
            "|---|---|---|---|---|"]
    for name, ratio, net, ei1, ei2 in s["rows"]:
        out.append("| %s | %g | %g | %.0f | %.0f |" % (name, ratio, net, ei1, ei2))
    q = s["seat_inputs"]
    e = q["e_gpa"] * 1000
    w = q["plate_width_mm"]

    def plate(ei):
        return (12 * ei / (e * w)) ** (1 / 3)
    out += ["", "Seating (case ADR 0010): the least net push is the pack's mass times %g m/s2 (ETSI EN 300 019-2-7 "
            "class 7M3 shock, T1-093) times %g. Per newton of net push the pack needs %.0f N mm2 (off the sheet) or %.0f "
            "(the sheet off the back parts). The patch's total adds the six contacts' force (%.1f N each here, "
            "UNVERIFIED) and stays within the hooks' %g N. The equivalent plate is aluminium (%g GPa), %g mm wide:" % (
                q["acceleration_m_s2"], q["margin"], s["per_net"][0], s["per_net"][1], q["contact_force_n"],
                q["hooks_n"], q["e_gpa"], w), "",
            "| Pack mass (g, UNVERIFIED) | Net push (N) | Stiffness: off the sheet | Equivalent plate (mm) | "
            "Stiffness: the sheet off the back parts | Equivalent plate (mm) | Patch total (N) |",
            "|---|---|---|---|---|---|---|"]
    for m, n, ei1, ei2, total in s["seating"]:
        out.append("| %g | %.1f | %.0f | %.2f | %.0f | %.2f | %.1f |" % (m, n, ei1, plate(ei1), ei2, plate(ei2),
                                                                           total))
    ov = s["over"]
    out += ["", "**Patches over the stops (case ADR 0010).** With a preload patch over each of the %d stops, the net push "
            "goes straight through the pack into the stubs and bends nothing. The pack carries only the six contacts' "
            "%.1f N (UNVERIFIED) between the bottom-corner stubs, within the contacts' %.3f mm of headroom to their "
            "largest working height: %.0f N mm2, an aluminium plate %.2f mm thick and %g mm wide. The stubs bear on "
            "%.1f mm2 of the pack's face in all; the foam's pressure per patch size, each patch the stub's part over "
            "the pocket grown each way by:" % (ov["patches"], ov["load"], ov["room"], ov["ei"], plate(ov["ei"]), w,
                                              ov["bearing"]), "",
            "| Pack mass (g, UNVERIFIED) | Net push (N) | Patches' total (N) | Bearing on the stubs (MPa) | " +
            " | ".join("Foam, %g mm (MPa)" % g_ for g_ in ov["grow"]) + " |",
            "|---|---|---|---|" + "---|" * len(ov["grow"])]
    for m, n, total, brg, foams in ov["rows"]:
        out.append("| %g | %.1f | %.1f | %.2f | %s |" % (m, n, total, brg, " | ".join("%.3f" % f_ for f_ in foams)))
    out += ["", "Every total stays within the hooks' %g N: %s. Not checked here, UNVERIFIED: a foam that gives that "
            "pressure at its least compression (the thinnest pack, below), the pack face's bearing at the stubs, and the pack's bending under its "
            "own mass during a shock (the dynamic case)." % (
                q["hooks_n"], "pass" if ov["hooks_ok"] else "fail")]
    out += ["", "What pushes at each stop, over the pack's thickness tolerance (the gap from the cover to the pack %.2f to "
            "%.2f mm):" % ov["gap"], "", "| Element | At the thickest and the thinnest pack | Limit | Result |",
            "|---|---|---|---|"]
    lim = c_lim(s)
    for fo in ov["foams"]:
        out.append("| Foam, %d layer%s of 1.0 mm free | %.0f %% to %.0f %% compression | at most %.0f %% (UNVERIFIED, "
                   "typical PU foam) | %s |" % (fo["layers"], "" if fo["layers"] == 1 else "s", 100 * fo["compression"][0],
                                              100 * fo["compression"][1], 100 * lim, "pass" if fo["ok"] else "fail"))
    sp = ov["spring"]
    out.append("| A formed stainless leaf spring per stop | %.1f to %.1f N per stop at the thinnest pack, for 40 to 100 g | "
               "the hooks' share %.1f N at the thickest: rate at most %.0f N/mm | %s |" % (
                   sp["need"][0], sp["need"][1], sp["share"], sp["rate_max"], "pass" if sp["ok"] else "fail"))
    tr = g["terminal"]
    out += ["", "A third stop at the terminal end (a stub from the core at the pocket's bottom edge, rooted %.1f mm below "
            "it): clear centre runs %s; blocked by %s." % (c_root(s), ", ".join("x %.2f to %.2f" % r for r in tr["runs"])
                                                        or "none", ", ".join(tr["blockers"]) or "nothing")]
    return "\n".join(out) + "\n"


def c_lim(s):
    return s["seat_inputs"]["foam_max_compression"]


def c_root(s):
    return s["seat_inputs"]["terminal_root_mm"]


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
