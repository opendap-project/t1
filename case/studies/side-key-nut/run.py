# SPDX-FileCopyrightText: 2027 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""The thread the side-key strips' lock screws go into: each option placed on the strips by the wall-band study's
rules and checked there, in the order tried; the first that passes is kept (README).

Usage: python3 run.py [--check]   (--check: results.md is current)
"""
import copy
import importlib.util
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
    spec = importlib.util.spec_from_file_location("nut_" + name.replace("-", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load(path=os.path.join(HERE, "inputs.toml")):
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def place(wbc, o):
    """The wall-band inputs with option o's part on the strips: the land and hole, the lock across the strip, each
    lock moved out along the strip until its land keeps the hole-to-copper gap from the end switch's lands (never
    moved in), and each strip's end as far past its outermost lock as the land and the copper-to-edge need."""
    c = copy.deepcopy(wbc)
    s, k = c["strip"], c["land"]
    width = _r(s["side"][0]["x_mm"][1] - s["side"][0]["x_mm"][0])
    across = o["land_mm"] if o["land_across"] == "datasheet" else _r(min(o["land_mm"],
                                                                          width - 2 * k["copper_to_edge_mm"]))
    old_end = {q["name"]: (q["slot_y_mm"][0] - q["y_mm"][0], q["y_mm"][1] - q["slot_y_mm"][-1]) for q in s["side"]}
    hole = k["lock_hole_mm"] if o["hole_mm"] == "current" else o["hole_mm"]
    k.update(nut_mm=o["land_mm"], nut_across_mm=across, lock_hole_mm=hole)
    s["lock_envelope_mm"] = [o["body_mm"], o["body_mm"], max(s["lock_envelope_mm"][2], o["height_mm"])]
    if o["lock_x"] == "centre":
        s["lock_x_mm"] = _r(sum(s["side"][0]["x_mm"]) / 2)
    reach = k["pad_at_mm"][0] + k["pad_mm"][0] / 2 + k["hole_to_copper_mm"] + o["land_mm"] / 2
    for q in s["side"]:
        lo, hi = min(q["switch_y_mm"]), max(q["switch_y_mm"])
        q["slot_y_mm"] = [_r(min(q["slot_y_mm"][0], lo - reach)), _r(max(q["slot_y_mm"][1], hi + reach))]
        tail = o["land_mm"] / 2 + k["copper_to_edge_mm"]
        a, b = old_end[q["name"]]
        q["y_mm"] = [_r(q["slot_y_mm"][0] - max(a, tail)), _r(q["slot_y_mm"][1] + max(b, tail))]
    return c, across, width


def ears(wb, c, o, items):
    """A widened option: at each lock the strip's stiffener and flex reach inboard to carry the land (its half and the
    copper to edge from the lock's axis); each such ear against every body that is not a strip, at the default
    clearance; the pocket floor's sheet and the ledges are left out, as they yield to the strips (wall-band resolve).
    Rows: (strip, lock y, least clearance, between)."""
    s, k, rows = c["strip"], c["land"], []
    need = o["land_mm"] / 2 + k["copper_to_edge_mm"]
    z0, z1 = s["rib_z_mm"], _r(s["rib_z_mm"] + s["stiffener_mm"] + s["flex_mm"])
    others = [i for i in items if not i["body"].startswith("strip") and i["body"] not in ("sheet", "ledges")]
    for q in s["side"]:
        inner = q["side"] * (s["lock_x_mm"] - need)
        edge = q["side"] * min(abs(v) for v in q["x_mm"])
        for y in q["slot_y_mm"]:
            x0, x1 = sorted((inner, edge))
            ear = wb.box("%s ear y %g" % (q["name"], y), q["name"], (x0, y - need, x1, y + need), (z0, z1))
            d, who = min((wb.clearance(ear, i), i["name"]) for i in others)
            rows.append({"strip": q["name"], "y": y, "clearance": d, "between": who,
                         "ok": d >= c["clearance"]["default_mm"] - 1e-9})
    return rows


def columns(skl, wb_mod, c):
    """The side-key-link study's driver columns, with the wall-band inputs replaced by c."""
    class Patched:
        def __getattr__(self, name):
            return getattr(wb_mod, name)

        @staticmethod
        def load():
            return c

        @staticmethod
        def evaluate():
            return wb_mod.evaluate(c)

    real = skl._study
    skl._study = lambda name: Patched() if name == "wall-band" else real(name)
    try:
        fr = real("floor-retention")
        p, facts = fr.core_plan()
        return skl.back_columns(skl.load(), p, None, wb_mod.evaluate(c)["res"]["notches"])
    finally:
        skl._study = real


def evaluate(c=None):
    c = c or load()
    wb, skl = _study("wall-band"), _study("side-key-link")
    wbc = wb.load()
    out = []
    for o in c["option"]:
        v, across, width = place(wbc, o)
        r = wb.evaluate(v)
        items, _, _ = wb.solids(v)
        seat = across >= o["body_mm"] - 1e-9
        band = [q for q in r["rows"] if not q["ok"]]
        lands = [q for q in r["lands"] if not q["ok"]]
        ear = ears(wb, v, o, items) if o["widen"] else []
        if o["widen"]:                  # the ears carry the nut's land: its outline row gives way to theirs
            gap = v["land"]["hole_to_copper_mm"]
            lands = [q for q in lands if not q["hole"].endswith("nut") or q["copper"] < gap - 1e-9 or
                     q["yard"] < -1e-9]
        cols = [q for q in columns(skl, wb, v) if not q["ok"]]
        ok = seat and not band and not lands and all(e["ok"] for e in ear) and not cols and r["bearing"]["ok"]
        out.append({"option": o, "placed": v, "across": across, "width": width, "seat": seat, "band": band,
                    "lands": lands, "ears": ear, "cols": cols, "bearing": r["bearing"], "ok": ok})
    kept = next((q for q in out if q["ok"]), None)
    return {"rows": out, "kept": kept}


def _fails(q):
    out = []
    if not q["seat"]:
        out.append("its body (%.2f across) overhangs the land cut to the strip's copper (%.2f)" % (
            q["option"]["body_mm"], q["across"]))
    for e in q["ears"]:
        if not e["ok"]:
            out.append("the %s ear at y %g comes %.3f from %s" % (e["strip"], e["y"], e["clearance"], e["between"]))
    for b in q["band"]:
        out.append("%s / %s %.3f (needs %.2f)" % (b["between"][0], b["between"][1], b["clearance"], b["need"]))
    for ln in q["lands"]:
        out.append("%s %s: to copper %.3f, to the outline %.3f" % (ln["strip"], ln["hole"], ln["copper"], ln["edge"]))
    for col in q["cols"]:
        out.append("%s lock y %g: the driver's column meets %s" % (col["strip"], col["y"], ", ".join(col["blocked"])))
    if not q["bearing"]["ok"]:
        out.append("the sheet's bearing on the trimmed ledges")
    return out


def report(r):
    out = ["# The side-key strips' nut: results", "",
           "Generated by `run.py` from `inputs.toml` and the wall-band and side-key-link studies; do not edit. "
           "Method: [README](README.md).", "",
           "Each option's part placed on the strips by the wall-band study's rules (the lock across the strip, each "
           "lock moved out until its land clears the end switch's lands, the strip's ends past the outermost lock), "
           "then the wall-band checks, the widened ears against every other body, and the side-key-link study's "
           "driver columns, in the order tried:", "",
           "| Option | Part | Land (along x across) | Locks (y) | Result | Why |", "|---|---|---|---|---|---|"]
    for q in r["rows"]:
        o, v = q["option"], q["placed"]
        locks = "; ".join("%s %s" % (s["name"].split("-")[1], ", ".join("%g" % y for y in s["slot_y_mm"]))
                          for s in v["strip"]["side"])
        out.append("| %s | %s | %.2f x %.2f | %s at \\|x\\| %g | %s | %s |" % (
            o["key"], o["part"], o["land_mm"], q["across"], locks, v["strip"]["lock_x_mm"],
            "pass" if q["ok"] else "**fail**", "; ".join(_fails(q)) or o["made"]))
    k = r["kept"]
    out += ["", ("**Kept: %s** (%s)." % (k["option"]["key"], k["option"]["name"])) if k else "**None passes.**"]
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
