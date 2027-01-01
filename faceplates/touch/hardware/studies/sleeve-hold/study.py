#!/usr/bin/env python3
"""What holds each anchor's threaded sleeve in the touch faceplate's frame, against the loads it carries.

For each option (inputs.toml [[option]]) and each anchor: the share of the sleeve's circumference the frame's ring
holds and the joint's area; its strength pulled along z and in torsion at each scale (bonded, or knurled and
heat-set or insert-moulded); the load it must carry (T1-093's 7M3 shock split by the lever rule, and the torque the
thread passes to the sleeve when the screw strips, less what the sleeve's face takes back by friction); and the
ring's section where it meets the rest of the frame (sampled from the frame's plan just above the seat). An option
passes when every anchor passes at both scales; the first that passes, in the file's order (fewest changes), is
chosen. Writes results.md.

    python3 study.py            write results.md
    python3 study.py --check    exit 1 when results.md is not what the inputs give
"""
import copy
import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "case", "cad"))
import sheet  # noqa: E402

frame = sheet.load_module("faceplate_touch_frame_plan",
                          os.path.join(REPO, "faceplates", "touch", "case", "frame", "cad", "plan.py"))
location = sheet.load_module("case_faceplate_location_run",
                             os.path.join(REPO, "case", "studies", "faceplate-location", "run.py"))
RESULTS = os.path.join(HERE, "results.md")
NAMES = ("H1", "H2", "H3", "H4")


def load():
    with open(os.path.join(HERE, "inputs.toml"), "rb") as fh:
        return tomllib.load(fh)


def loads(c, anchors):
    """Each anchor's share of the shock (N, before the safety factor), by the lever rule along y, equal across x."""
    with open(os.path.join(REPO, c["shock"]["from"]), "rb") as fh:
        total = location.shock_force(tomllib.load(fh))
    cy = sheet.resolve(c["shock"]["centre_from"])[1]
    top = [a for a in anchors if a[1] > cy]
    bottom = [a for a in anchors if a[1] <= cy]
    yt, yb = sum(a[1] for a in top) / len(top), sum(a[1] for a in bottom) / len(bottom)
    share_top = (cy - yb) / (yt - yb)
    return total, [total * (share_top / len(top) if a in top else (1 - share_top) / len(bottom)) for a in anchors]


def joint_torque(c, sleeve_r):
    """The torque (N mm) the joint carries when the screw strips: the thread's, less the sleeve's face's friction."""
    t = c["torque"]
    f = t["strip_n"]
    thread = f * (t["pitch_mm"] / (2 * math.pi) + t["mu_thread"] * t["d2_mm"] / (2 * math.cos(math.radians(30))))
    r0, r1 = sheet.resolve(t["hole_mm_from"]) / 2, sleeve_r
    rm = 2 / 3 * (r1 ** 3 - r0 ** 3) / (r1 ** 2 - r0 ** 2)
    return max(0.0, thread - t["mu_bearing"] * f * rm), thread, t["mu_bearing"] * f * rm


def variant(o):
    """The frame's inputs and plan as the option has them."""
    i = frame.inputs()
    i = dict(i, t=copy.deepcopy(i["t"]))
    i["t"]["anchors"]["ring_full"] = o["ring"] == "full"
    if o["ring"] == "outside":
        i["ring_r"] = sheet.resolve("faceplates/touch/hardware/anchor-stack.toml#keep_out_radius_mm")
    p = frame.plan(i)
    if o["pocket"] == "float":                     # the pocket as 3bdbe0b drew it: the nominal module +-0.35
        (w, h), (x, y) = i["display"]
        g = i["t"]["display"]["outline_tol_mm"] + 0.05
        box = [x - w / 2 - g, y - h / 2 - g, x + w / 2 + g, y + h / 2 + g]
        for f in p["features"]:
            if f["id"] == "display-pocket":
                f["box"] = box
        p["facts"]["pocket"] = box
    return i, p


def inside(f, x, y):
    if f["kind"] == "box":
        b = f["box"]
        return b[0] <= x <= b[2] and b[1] <= y <= b[3]
    if f["kind"] == "cyl":
        return math.hypot(x - f["at"][0], y - f["at"][1]) <= f["r"]
    w, h, r = f["size"][0] / 2, f["size"][1] / 2, f["radius"]
    dx, dy = max(abs(x) - (w - r), 0), max(abs(y) - (h - r), 0)
    return abs(x) <= w and abs(y) <= h and math.hypot(dx, dy) <= r


def solid_at(p, x, y, z):
    """Whether the frame's plan has material at (x, y, z): the last feature that covers the point decides."""
    on = False
    for f in p["features"]:
        if f["z"][0] <= z <= f["z"][1] and inside(f, x, y):
            on = f["op"] == "add"
    return on


def held(centre, r, pocket, n=720):
    out = 0
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = centre[0] + r * math.cos(a), centre[1] + r * math.sin(a)
        out += not (pocket[0] < x < pocket[2] and pocket[1] < y < pocket[3])
    return out / n


def section(p, centre, r0, r1, z, step=0.02):
    """The ring's area (mm2) that meets the frame above the seat: ring below, frame at z just above."""
    n, area = int(r1 / step) + 1, 0.0
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, y = centre[0] + i * step, centre[1] + j * step
            if r0 < math.hypot(i * step, j * step) <= r1 and solid_at(p, x, y, z - 0.05) and solid_at(p, x, y, z + 0.05):
                area += step * step
    return area


def evaluate(c):
    rows, s = [], c["strength"]
    i0 = frame.inputs()
    total, shock = loads(c, i0["anchors"])
    sleeve_r = i0["sleeve_od"] / 2
    tj, thread, bearing = joint_torque(c, sleeve_r)
    caps = {"bonded": s["bond_mpa"], "knurl": s["frame_yield_mpa"] * s["shear_over_yield"] * s["knurl_share"]}
    for o in c["option"]:
        i, p = variant(o)
        seat, z0 = p["facts"]["seat_z"], p["facts"]["ring_z0"]
        r_ring = next(f["r"] for f in p["features"] if f["id"] == "ring-1")
        per, ok = [], "fail_why" not in o
        for n, (a, load_n) in enumerate(zip(i["anchors"], shock)):
            share = 1.0 if o["ring"] == "full" else held(a, sleeve_r, p["facts"]["pocket"])
            area = share * math.pi * 2 * sleeve_r * (seat - z0)
            r_n = next(f["r"] for f in p["features"] if f["id"] == "ring-%d" % (n + 1))
            sec = section(p, a, sleeve_r, r_n, seat)
            need_f, need_t = s["safety"] * load_n, s["safety"] * tj
            scale = {}
            for sc, kind in o["joint"].items():
                cap_f, cap_t = caps[kind] * area, caps[kind] * area * sleeve_r
                scale[sc] = (cap_f, cap_t, cap_f >= need_f and cap_t >= need_t)
            sec_ok = sec > 0 and need_f / sec <= s["frame_yield_mpa"] / s["safety"]
            ok = ok and sec_ok and all(v[2] for v in scale.values())
            per.append({"share": share, "area": area, "need_f": need_f, "need_t": need_t, "scale": scale,
                        "section": sec, "sec_ok": sec_ok, "ring_r": r_n})
        rows.append({"o": o, "per": per, "pass": ok, "ring_r": r_ring})
    chosen = next((r for r in rows if r["pass"]), None)
    return {"rows": rows, "chosen": chosen, "total": total, "shock": shock, "tj": tj, "thread": thread,
            "bearing": bearing, "caps": caps}


def report(c, r):
    s = c["strength"]
    out = ["# Sleeve hold: results", "",
           "Generated by `study.py` from `inputs.toml` and the frame's plan; do not edit.", "",
           "Loads. The shock: %.1f N (the faceplate-location tool's bound at 7M3), split by the lever rule about the "
           "display's centre: %s N, each x %.1f. The torque: when the screw strips (%d N), the thread passes %.0f N mm "
           "to the sleeve and the sleeve's face takes %.0f N mm back (the worst friction split, UNVERIFIED), so the "
           "joint carries %.0f N mm, x %.1f." % (
               r["total"], ", ".join("%s %.1f" % (n, v) for n, v in zip(NAMES, r["shock"])), s["safety"],
               c["torque"]["strip_n"], r["thread"], r["bearing"], r["tj"], s["safety"]), "",
           "Strength (UNVERIFIED, typical): bonded %.1f MPa over the held area; knurled (heat-set or insert-moulded) "
           "%.1f MPa, PC-GF10 sheared across the teeth on %.0f %% of it. The ring's section where it meets the frame "
           "above the seat, in tension, at the yield over %.1f." % (
               r["caps"]["bonded"], r["caps"]["knurl"], 100 * s["knurl_share"], s["safety"]), "",
           "| Option | Anchor | Held | Pull-out, prototype / production / needed (N) | Torque, prototype / "
           "production / needed (N mm) | Ring's section (mm²) | Verdict |", "|---|---|---|---|---|---|---|"]
    for row in r["rows"]:
        o = row["o"]
        for n, a in enumerate(row["per"]):
            pr, pd = a["scale"]["prototype"], a["scale"]["production"]
            verdict = ""
            if n == 0:
                verdict = ("**fail**: " + o["fail_why"]) if "fail_why" in o else (
                    "**pass**" if row["pass"] else "**fail**")
            out.append("| %s | %s | %.0f %% | %.0f / %.0f / %.0f | %.0f / %.0f / %.0f | %.2f%s | %s |" % (
                o["name"] if n == 0 else "", NAMES[n], 100 * a["share"], pr[0], pd[0], a["need_f"], pr[1], pd[1],
                a["need_t"], a["section"], "" if a["sec_ok"] else " (fail)", verdict))
    ch = r["chosen"]
    out += ["", "**Chosen:** %s. Its changes: %s." % (ch["o"]["name"], ch["o"]["changes"]) if ch else
            "**No option passes.**", ""]
    return "\n".join(out)


def main(argv):
    c = load()
    text = report(c, evaluate(c))
    if "--check" in argv:
        have = open(RESULTS).read() if os.path.exists(RESULTS) else ""
        if have != text:
            print("sleeve-hold: results.md is not what the inputs give: python3 %s" % __file__)
            return 1
        return 0
    with open(RESULTS, "w") as fh:
        fh.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
