"""The pocket floor as data (case ADR 0007): the aluminium sheet's solid and holes, and what the case core builds for
it (ledges along the side walls, a rib from each datum pillar to its wall). Plain Python (3.9 and later).

split(core_feats, planes, hx, board_back) takes the case core's features with its PC floor and returns the core's
features without it (plus ledges and ribs) and the sheet's features: the sheet's box, then a cut for every core cut
through the floor (reliefs, the cover-detect hole; the battery contacts' reliefs grown to the metal clearance), and a
hole around every core solid that passes through it (bosses, ribs, pillars), each grown by the hole clearance.
"""
import os

ND = 4
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "floor.toml")


def _r(v):
    v = round(v, ND)
    return 0.0 if v == 0 else v


def load(path=DATA):
    try:
        import tomllib
    except ImportError:
        import tomli as tomllib  # noqa: F401
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def levels(data, planes, board_back=None):
    """The liner's face at the layer's front face, or lower where the clearances under the tallest back parts ask
    it; the sheet under it."""
    top = planes["pocket-floor"][0]
    if board_back is not None:
        s, li = data["sheet"], data["liner"]
        low = board_back - s["back_parts_mm"]
        top = min(top, low - li["clearance_mm"], low - s["clearance_mm"] + li["thickness_mm"])
    sheet_top = _r(top - data["liner"]["thickness_mm"])
    return {"liner_top": top, "sheet_top": sheet_top, "sheet_bot": _r(sheet_top - data["sheet"]["thickness_mm"]),
            "layer_bot": planes["pocket-floor"][1]}


def _bbox(f):
    if f["kind"] == "box":
        return list(f["box"])
    if f["kind"] == "cyl":
        (x, y), r = f["at"], f["r"]
        return [x - r, y - r, x + r, y + r]
    return None


def _crosses(f, z0, z1):
    return f["z"][0] < z1 and z0 < f["z"][1]


def _overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _grow(b, d):
    return [_r(b[0] - d), _r(b[1] - d), _r(b[2] + d), _r(b[3] + d)]


def split(core_feats, planes, hx, board_back, data=None):
    data = data or load()
    lv = levels(data, planes, board_back)
    s, k = data["sheet"], data["core"]
    floor = next(f for f in core_feats if f["id"] == "floor")
    fb = floor["box"]
    z0, z1 = lv["sheet_bot"], lv["sheet_top"]
    core = []
    for f in core_feats:
        if f["id"] == "floor":
            continue
        if f["id"].startswith("datum-pillar-") and f["op"] == "add" and not f["id"].endswith("hole"):
            f = dict(f, z=[lv["layer_bot"], f["z"][1]])
            (x, y), t = f["at"], k["pillar_rib_mm"] / 2
            wall = hx if x > 0 else -hx
            core.append(f)
            core.append({"id": f["id"] + "-rib", "kind": "box", "op": "add",
                         "box": [_r(min(x, wall)), _r(y - t), _r(max(x, wall)), _r(y + t)],
                         "z": [lv["layer_bot"], f["z"][1]]})
            continue
        core.append(f)
    reliefs = [_bbox(f) for f in core if f["op"] == "cut" and f["id"].startswith("relief-")]
    for side in (-1, 1):
        x_wall = side * hx
        x_in = x_wall - side * k["ledge_width_mm"]
        lx0, lx1 = min(x_wall, x_in), max(x_wall, x_in)
        # the ledge stops at every relief it meets (the side buttons reach below the floor)
        gaps = sorted((b[1], b[3]) for b in reliefs if b[0] < lx1 and lx0 < b[2])
        y, n = fb[1], 0
        for g0, g1 in gaps + [(fb[3], fb[3])]:
            if g0 - y > 1.0:
                n += 1
                core.append({"id": "floor-ledge-%s-%d" % ("right" if side > 0 else "left", n), "kind": "box",
                             "op": "add", "box": [_r(lx0), _r(y), _r(lx1), _r(min(g0, fb[3]))],
                             "z": [_r(z0 - k["ledge_depth_mm"]), z0]})
            y = max(y, g1)
    e = s["edge_clearance_mm"]
    sheet = [{"id": "sheet", "kind": "box", "op": "add", "box": [_r(fb[0] + e), fb[1], _r(fb[2] - e), fb[3]],
              "z": [z0, z1]}]
    for f in core:
        b = _bbox(f)
        if (b is None or not _crosses(f, z0, z1) or not _overlap(b, fb) or f["id"].startswith(("floor-ledge",
                                                                                                  "opening-"))):
            continue
        if f["op"] == "cut":
            grow = 0.0
            if f.get("part") in s["contacts"]:
                grow = s["contact_clearance_mm"] - 0.3        # the core's reliefs carry 0.3 mm already
            if f["kind"] == "cyl" and not grow:
                sheet.append({"id": "sheet-" + f["id"], "kind": "cyl", "op": "cut", "at": list(f["at"]),
                              "r": f["r"], "z": [_r(z0 - 0.01), _r(z1 + 0.01)]})
            else:
                sheet.append({"id": "sheet-" + f["id"], "kind": "box", "op": "cut", "box": _grow(b, grow),
                              "z": [_r(z0 - 0.01), _r(z1 + 0.01)]})
        elif f["op"] == "add" and f["id"] not in ("shell",):
            if f["kind"] == "cyl":
                sheet.append({"id": "sheet-hole-" + f["id"], "kind": "cyl", "op": "cut", "at": list(f["at"]),
                              "r": _r(f["r"] + s["hole_clearance_mm"]), "z": [_r(z0 - 0.01), _r(z1 + 0.01)]})
            else:
                sheet.append({"id": "sheet-hole-" + f["id"], "kind": "box", "op": "cut",
                              "box": _grow(b, s["hole_clearance_mm"]), "z": [_r(z0 - 0.01), _r(z1 + 0.01)]})
    # a cut that stops short of the sheet's edge by less than the narrowest web the sheet can hold runs through it
    sb, web = sheet[0]["box"], s["min_web_mm"]
    for f in sheet[1:]:
        if f["kind"] != "box":
            continue
        b = f["box"]
        if 0 < b[0] - sb[0] < web:
            b[0] = _r(sb[0] - 0.01)
        if 0 < sb[2] - b[2] < web:
            b[2] = _r(sb[2] + 0.01)
        if 0 < b[1] - sb[1] < web:
            b[1] = _r(sb[1] - 0.01)
        if 0 < sb[3] - b[3] < web:
            b[3] = _r(sb[3] + 0.01)
    sheet = [sheet[0]] + notch_clusters(sheet[1:], sb, web)
    return core, sheet, lv


def _gap(a, b):
    """The larger of the two axis gaps between two boxes (0 or less when they overlap)."""
    return max(a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3])


def notch_clusters(cuts, sb, web):
    """Holes that reach the sheet's edge, with every hole within the minimum web of them, become one notch (their
    bounding box): the metal between them would be islands or webs too narrow to hold. Holes inside the sheet stay."""
    def box(f):
        return f["box"] if f["kind"] == "box" else _bbox(f)

    def at_edge(b):
        return b[0] - sb[0] < web or sb[2] - b[2] < web or b[1] - sb[1] < web or sb[3] - b[3] < web

    groups = [[f] for f in cuts]
    merged = True
    while merged:
        merged = False
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                gi, gj = groups[i], groups[j]
                bi = _union([box(f) for f in gi])
                bj = _union([box(f) for f in gj])
                if (at_edge(bi) or at_edge(bj)) and _gap(bi, bj) < web and \
                        any(_gap(box(a), box(b)) < web for a in gi for b in gj):
                    groups[i] = gi + gj
                    del groups[j]
                    merged = True
                    break
            if merged:
                break
    out = []
    for g in groups:
        if len(g) == 1:
            out.append(g[0])
            continue
        b = _union([box(f) for f in g])
        out.append({"id": "sheet-notch-" + "+".join(f["id"].replace("sheet-hole-", "").replace("sheet-", "")
                                                   for f in g), "kind": "box", "op": "cut", "box": b,
                    "z": g[0]["z"], "members": [f["id"] for f in g]})
    return out


def _union(bs):
    return [_r(min(b[0] for b in bs)), _r(min(b[1] for b in bs)), _r(max(b[2] for b in bs)), _r(max(b[3] for b in bs))]
