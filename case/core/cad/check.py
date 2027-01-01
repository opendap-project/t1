"""Checks of the case core plan against the board export's facts, as an evaluation matrix. Plain Python.

The plan's features are an ordered CSG: a point is material when the last feature containing it is an "add" (the
FreeCAD writer builds them in the same order). Against that material the check measures:

- every board part (its placed courtyard box and its z range from heights.py) and the board itself (its outline, its
  thickness, less its mounting holes): the volume of material inside it, sampled on a STEP mm grid; any volume fails,
  except a mounting hole's part, which the boss and screw are for;
- every part a wall opening is for: the part's box inside the opening (its projection on the wall, both ways).

Rows: (object, feature, volume mm3, verdict, why); against the walls the number is the distance (mm) past the cavity's
rounded outline instead. The checks are conservative where the board facts are: a box is
the courtyard, larger than the body, so a "fail" is a place to look at with the STEP, and a "pass" holds.
"""
import math

STEP = 0.1


def contains(f, x, y, z):
    if not f["z"][0] <= z <= f["z"][1]:
        return False
    k = f["kind"]
    if k == "box":
        b = f["box"]
        return b[0] <= x <= b[2] and b[1] <= y <= b[3]
    if k == "cyl":
        return (x - f["at"][0]) ** 2 + (y - f["at"][1]) ** 2 <= f["r"] ** 2
    if k == "rrect":
        hx, hy = f["size"][0] / 2, f["size"][1] / 2
        r = f["radius"]
        ax, ay = abs(x), abs(y)
        if ax > hx or ay > hy:
            return False
        cx, cy = hx - r, hy - r
        if ax <= cx or ay <= cy:
            return True
        return (ax - cx) ** 2 + (ay - cy) ** 2 <= r * r
    raise ValueError(k)


def bounds(f):
    k = f["kind"]
    if k == "box":
        return f["box"]
    if k == "cyl":
        x, y, r = f["at"][0], f["at"][1], f["r"]
        return [x - r, y - r, x + r, y + r]
    hx, hy = f["size"][0] / 2, f["size"][1] / 2
    return [-hx, -hy, hx, hy]


def material(feats, x, y, z):
    state = False
    for f in feats:
        if contains(f, x, y, z):
            state = f["op"] == "add"
    return state


def overlap_volume(feats, adder, box, z, holes=(), board=None):
    """Material volume inside box x z, sampled where it meets one add feature (cell centres on a STEP grid). Only the
    features whose bounds meet that region take part in the material test."""
    b = bounds(adder)
    x0, x1 = max(box[0], b[0]), min(box[2], b[2])
    y0, y1 = max(box[1], b[1]), min(box[3], b[3])
    z0, z1 = max(z[0], adder["z"][0]), min(z[1], adder["z"][1])
    if x0 >= x1 or y0 >= y1 or z0 >= z1:
        return 0.0
    region = [x0, y0, x1, y1]
    feats = [f for f in feats if f["kind"] == "rrect" or (_meets(bounds(f), region) and f["z"][0] < z1 and z0 < f["z"][1])]
    n = 0
    nx, ny, nz = (max(1, int(math.ceil((v1 - v0) / STEP))) for v0, v1 in ((x0, x1), (y0, y1), (z0, z1)))
    dx, dy, dz = (x1 - x0) / nx, (y1 - y0) / ny, (z1 - z0) / nz
    for i in range(nx):
        x = x0 + (i + 0.5) * dx
        for j in range(ny):
            y = y0 + (j + 0.5) * dy
            if any((x - hx) ** 2 + (y - hy) ** 2 <= hr * hr for hx, hy, hr in holes):
                continue
            if board is not None and not in_board(board, x, y):
                continue
            for k in range(nz):
                zz = z0 + (k + 0.5) * dz
                if contains(adder, x, y, zz) and material(feats, x, y, zz):
                    n += 1
    return round(n * dx * dy * dz, 3)


def _meets(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def outside_cavity(plan, box):
    """How far the box's farthest corner lies outside the cavity's rounded rectangle (mm, 0 when inside): the walls,
    measured analytically instead of sampled."""
    cav = next(f for f in plan["features"] if f["id"] == "cavity")
    hx, hy, r = cav["size"][0] / 2, cav["size"][1] / 2, cav["radius"]
    worst = 0.0
    for x, y in ((box[0], box[1]), (box[2], box[1]), (box[0], box[3]), (box[2], box[3])):
        ax, ay = abs(x), abs(y)
        cx, cy = hx - r, hy - r
        if ax > cx and ay > cy:
            d = math.hypot(ax - cx, ay - cy) - r
        else:
            d = max(ax - hx, ay - hy)
        worst = max(worst, d)
    return round(worst, 4)


def in_board(plan, x, y):
    """Inside the board outline the case gives (plan board_outline): its rounded rectangle less its notches."""
    bo = plan["board_outline"]
    o, r = bo["rect"], bo["corner_radius"]
    if not (o[0] <= x <= o[2] and o[1] <= y <= o[3]):
        return False
    cx, cy = (o[2] - o[0]) / 2 - r, (o[3] - o[1]) / 2 - r
    ax, ay = abs(x - (o[0] + o[2]) / 2), abs(y - (o[1] + o[3]) / 2)
    if ax > cx and ay > cy and (ax - cx) ** 2 + (ay - cy) ** 2 > r * r:
        return False
    return not any((x - n["at"][0]) ** 2 + (y - n["at"][1]) ** 2 < n["radius"] ** 2 for n in bo["notches"])


def outline_rows(plan, facts):
    """Each board part whose courtyard box leaves the outline the case gives (sampled on its edges)."""
    rows = []
    for p in facts["parts"]:
        b = p["box"]
        pts = []
        n = 8
        for i in range(n + 1):
            t = i / n
            pts += [(b[0] + t * (b[2] - b[0]), b[1]), (b[0] + t * (b[2] - b[0]), b[3]),
                    (b[0], b[1] + t * (b[3] - b[1])), (b[2], b[1] + t * (b[3] - b[1]))]
        out = [q for q in pts if not in_board(plan, *q)]
        if out and not p["ref"].startswith(("J", "SW")):
            rows.append((p["ref"], "board outline", 0.0, "fail", "its courtyard leaves the outline the case gives"))
    if not rows:
        rows.append(("parts", "board outline", 0.0, "pass", "every courtyard inside the outline the case gives "
                                                             "(edge connectors and switches reach the edge by design)"))
    return rows


def board_in_cavity(plan):
    """Gap (mm) from the board's rounded corner to the cavity's (negative: the board reaches past it)."""
    cav = next(f for f in plan["features"] if f["id"] == "cavity")
    bo = plan["board_outline"]
    o, rb = bo["rect"], bo["corner_radius"]
    hx, hy, rin = cav["size"][0] / 2, cav["size"][1] / 2, cav["radius"]
    bx, by = (o[2] - o[0]) / 2, (o[3] - o[1]) / 2
    d = math.hypot((hx - rin) - (bx - rb), (hy - rin) - (by - rb))
    side = min(hx - bx, hy - by)
    return round(min(rin - (d + rb), side), 4)


def _circle_gap(c, r, b):
    dx = max(b[0] - c[0], 0.0, c[0] - b[2])
    dy = max(b[1] - c[1], 0.0, c[1] - b[3])
    return math.hypot(dx, dy) - r


def anchor_rows(plan, facts, access_r):
    """The faceplate's anchors: its standoff envelope against the front parts it stands among (z within the display
    gap), and the screwdriver's path from the back to each boss against the back parts that reach below the boss."""
    rows = []
    front = plan["board"]["front"]
    boss_bottom = plan["planes"]["pocket-floor"][1]
    for a in plan["faceplate_anchors"]:
        r = a["od"] / 2
        near = []
        for p in facts["parts"]:
            if p["z"] is None or p["ref"].startswith("H") or p["ref"] in plan.get("datum_refs", []):
                continue                            # holes, not parts: the datum holes' overlap is in datums.py
            if p["side"] == "front" and _circle_gap(a["at"], r, p["box"]) < 0:
                near.append(p["ref"])
        rows.append((a["hole"], "faceplate standoff", 0.0, "fail" if near else "pass",
                     ("meets " + ", ".join(near)) if near else "clear of every front courtyard"))
        hit = []
        for p in facts["parts"]:
            if p["z"] is None or p["side"] != "back":
                continue
            if front + p["z"][0] < boss_bottom and _circle_gap(a["at"], access_r, p["box"]) < 0:
                hit.append(p["ref"])
        rows.append((a["hole"], "screw access from the back", 0.0, "fail" if hit else "pass",
                     ("blocked by " + ", ".join(hit)) if hit else "no back part in the path"))
    return rows


def battery_rows(plan, facts, pocket, contacts, reliefs=()):
    """Back parts over the pocket that reach past the floor's back face into the battery layer, except the battery
    contacts (PCB-L-05): each with the depth it reaches in."""
    rows = []
    front = plan["board"]["front"]
    floor_back = plan["planes"]["pocket-floor"][1]
    for p in facts["parts"]:
        if p["z"] is None or p["side"] != "back" or p["ref"] in contacts:
            continue
        b = p["box"]
        if not (b[0] < pocket[2] and pocket[0] < b[2] and b[1] < pocket[3] and pocket[1] < b[3]):
            continue
        depth = round(floor_back - (front + p["z"][0]), 4)
        if depth > 0 and p["ref"] in reliefs:
            rows.append((p["ref"], "battery layer", depth, "pass",
                         "a pack relief (CB-06): the pack keeps out of %.3f mm of the battery layer here" % depth))
        elif depth > 0:
            rows.append((p["ref"], "battery layer", depth, "fail",
                         "reaches %.3f mm past the floor into the battery layer (%s, %s mm)" % (
                             depth, p.get("height_source", "height"), p["height"])))
    if not [r for r in rows if r[3] == "fail"]:
        rows.append(("parts", "battery layer", 0.0, "pass", "no back part over the pocket reaches the battery layer, "
                                                             "the battery contacts aside"))
    return rows


def check(plan, facts, access_r=2.2, pocket=None, contacts=(), reliefs=(), leaving=()):
    """Every board part and the board itself against the plan's material. A part in leaving (the side keys' switches,
    which leave with the board's side-key delta) gets one row saying so and is not measured."""
    feats = plan["features"]
    front = plan["board"]["front"]
    adds = [f for f in feats if f["op"] == "add" and f["kind"] != "rrect"]
    rows = []

    def objects():
        for p in facts["parts"]:
            if p["z"] is None:
                continue
            if p["ref"] in leaving:
                rows.append((p["ref"], "-", 0.0, "leaving", "leaves with the board's side-key delta: not measured"))
                continue
            yield p["ref"], p["box"], [round(front + p["z"][0], 4), round(front + p["z"][1], 4)], (), p
        holes = [(h["at"][0], h["at"][1], h["drill"] / 2) for h in facts["holes"]]
        yield "board", facts["board"]["outline"], [plan["board"]["back"], front], holes, None

    for name, box, z, holes, part in objects():
        hit = False
        out = outside_cavity(plan, box) if part is not None else 0.0
        if out > 0:
            hit = True
            opened = part is not None and any(f["id"].startswith("opening-%s-" % name) for f in feats)
            rows.append((name, "walls", out, "pass" if opened else "fail",
                         "reaches %.3f mm past the cavity: %s" % (out, "through its opening" if opened else
                                                                  "into the wall or its corner radius")))
        for f in adds:
            v = overlap_volume(feats, f, box, z, holes, plan if part is None else None)
            if v <= 0:
                continue
            hit = True
            if part is not None and part["ref"].startswith("H") and f["id"].startswith(("boss-", "rib-")):
                rows.append((name, f["id"], v, "pass", "mounting hole: the boss and screw are its part"))
            else:
                rows.append((name, f["id"], v, "fail", "material inside the %s" % ("board" if part is None else
                                                                              "part's courtyard box and height")))
        if not hit and part is None:
            rows.append((name, "-", 0.0, "pass", "no material inside the board"))

    g = board_in_cavity(plan)
    rows.append(("board", "walls", g, "pass" if g >= 0.5 - 1e-6 else "fail",
                 "the outline the case gives keeps %.3f mm from the cavity (CB-03 asks 0.5)" % g))
    rows += outline_rows(plan, facts)
    rows += anchor_rows(plan, facts, access_r)
    for s in plan.get("head_seats", []):
        if s["form"] == "open":
            rows.append((s["hole"], "head seat", 0.0, "pass", "no wall round the counterbore: the boss starts at its "
                         "floor%s" % (" (%s leaves %.2f mm)" % (s["by"], s["room"]) if s["by"] else "")))
        elif s["form"] != "none":
            rows.append((s["hole"], "head seat", s["wall"], "pass", "a %.2f mm wall round the counterbore (%s)%s" % (
                s["wall"], s["form"], ", bounded by " + s["by"] if s["by"] else "")))
    if pocket:
        rows += battery_rows(plan, facts, pocket, contacts, reliefs)

    for f in feats:
        if not f["id"].startswith("opening-"):
            continue
        p = next(q for q in facts["parts"] if q["ref"] == f["part"])
        pz = [front + p["z"][0], front + p["z"][1]]
        along = (0, 2) if f["edge"] in ("top", "bottom") else (1, 3)
        ok = (f["box"][along[0]] <= p["box"][along[0]] and p["box"][along[1]] <= f["box"][along[1]]
              and f["z"][0] <= pz[0] and pz[1] <= f["z"][1])
        rows.append((p["ref"], f["id"], 0.0, "pass" if ok else "fail",
                     "the part's box within the opening" if ok else "the part's box outside the opening"))
    return rows


def table(rows):
    out = ["| Object | Feature | Volume (mm³) | Verdict | Why |", "|---|---|---|---|---|"]
    out += ["| %s | %s | %.3f | %s | %s |" % r for r in rows]
    return "\n".join(out) + "\n"
