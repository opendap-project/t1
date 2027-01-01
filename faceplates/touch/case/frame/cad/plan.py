"""The touch faceplate frame's plan: its features in the CASE-012 frame, from frame.toml and the data it cites (the
case core's FreeCAD writer builds them, in order: an "add" fuses, a "cut" removes).

    plan(inputs()) -> {"features": [...], "facts": {...}}
"""
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
DATA = os.path.join(REPO, "faceplates", "touch", "case", "frame", "frame.toml")
sys.path.insert(0, os.path.join(REPO, "case", "cad"))
import sheet  # noqa: E402  (resolve: "file#dotted.key")

R = sheet.resolve
NORMAL = {"left": (0, -1), "right": (0, 1), "bottom": (1, -1), "top": (1, 1)}   # (axis of the normal, its sign)


def inputs():
    with open(DATA, "rb") as fh:
        t = tomllib.load(fh)
    al = R(t["location"]["alignment_from"])
    z0, seat = R(t["z"]["anchors_from"])
    return {"t": t, "cavity": R(t["cavity"]["rect_from"]), "cavity_r": R(t["cavity"]["radius_from"]),
            "board_z": z0, "seat": seat, "display_t": R(t["z"]["display_from"]), "lens_t": R(t["z"]["lens_from"]),
            "display": (R(t["display"]["size_from"]), R(t["display"]["centre_from"])),
            "anchors": R(t["anchors"]["at_from"]), "sleeve_od": R(t["anchors"]["sleeve_od_from"]),
            "ring_r": R(t["anchors"]["ring_r_from"]), "alignment": al,
            "flex": [R(ref) for ref in t["flex"]["regions_from"]], "pcb": R(t["flex"]["corners_from"]["pcb"]),
            "flex_stack": sum(x["mm"] for x in R(t["flex"]["stack_from"]) if x["where"] == "beside")}


def _box(x0, y0, x1, y1):
    return [round(min(x0, x1), 4), round(min(y0, y1), 4), round(max(x0, x1), 4), round(max(y0, y1), 4)]


def _nt(axis, n0, n1, t0, t1):
    """A box from its extent along a wall's normal (n) and along the wall (t)."""
    return _box(t0, n0, t1, n1) if axis == 1 else _box(n0, t0, n1, t1)


def lands(i, edge):
    """Each pad's compliant land: the bump (add) and the cuts that free its beam (the slot behind it, the slit at
    its free end, the relief under it and the slit above it)."""
    t, al = i["t"]["location"], i["alignment"]
    length, thick, slot = al["land_mm"]
    (pad_l, pad_h), (pz0, pz1) = al["pad_mm"], al["pad_z_mm"]
    half = [(i["cavity"][2] - i["cavity"][0]) / 2, (i["cavity"][3] - i["cavity"][1]) / 2]
    reach, slit, out = pad_l / 2 + t["bump_extra_mm"], t["slit_mm"], []
    for n, (pad, side) in enumerate(zip(al["pads"], t["root_side"]), 1):
        axis, sgn = NORMAL[pad["wall"]]
        p = pad["at_mm"][1 - axis]                       # the pad's centre along its wall
        e, face = edge[axis], half[axis] - pad_h - al["fit_mm"] / 2
        root, free = p + side * length, p - side * reach
        tip = free - side * slit                          # the end slit's far side

        def nb(a, b):                                     # a range along the normal, inward a, outward b, signed
            return sgn * a, sgn * b
        beam_t = (min(root, tip), max(root, tip))
        out += [
            {"id": "land-slot-%d" % n, "kind": "box", "op": "cut", "z": [pz0, pz1],
             "box": _nt(axis, *nb(e - thick - slot, e - thick), *beam_t)},
            {"id": "land-end-%d" % n, "kind": "box", "op": "cut", "z": [pz0, pz1],
             "box": _nt(axis, *nb(e - thick - slot, e + 0.5), free, tip)},
            {"id": "land-relief-%d" % n, "kind": "box", "op": "cut", "z": [i["seat"] - 0.01, pz0],
             "box": _nt(axis, *nb(e - thick - slot, e + 0.5), *beam_t)},
            {"id": "land-slit-%d" % n, "kind": "box", "op": "cut", "z": [pz1, pz1 + slit],
             "box": _nt(axis, *nb(e - thick - slot, e + 0.5), *beam_t)},
            {"id": "land-%d" % n, "kind": "box", "op": "add", "z": [pz0, pz1],
             "box": _nt(axis, *nb(e - 0.01, face), p - reach, p + reach)}]
    return out


def display_pocket(i):
    """The display's pocket: its datum walls at the nominal module's edges, its far walls clearing the largest one."""
    d = i["t"]["display"]
    (dw, dh), (dx, dy) = i["display"]
    span = [dw + d["outline_tol_mm"] + d["clearance_mm"], dh + d["outline_tol_mm"] + d["clearance_mm"]]
    x0 = dx - dw / 2 if "left" in d["datum"] else dx + dw / 2 - span[0]
    y1 = dy + dh / 2 if "top" in d["datum"] else dy - dh / 2 + span[1]
    return _box(x0, y1 - span[1], x0 + span[0], y1)


def display_envelope(i):
    """The display module's envelope: its largest outline (the nominal size plus the general tolerance) pushed into the
    datum corner, from the seat through the display's layer. The module itself is not modelled; this box stands for it
    in every interference check and figure."""
    d = i["t"]["display"]
    (dw, dh), (dx, dy) = i["display"]
    w, h = dw + d["outline_tol_mm"], dh + d["outline_tol_mm"]
    x0 = dx - dw / 2 if "left" in d["datum"] else dx + dw / 2 - w
    y1 = dy + dh / 2 if "top" in d["datum"] else dy - dh / 2 + h
    return {"id": "display-envelope", "kind": "box", "op": "add", "box": _box(x0, y1 - h, x0 + w, y1),
            "z": [i["seat"], round(i["seat"] + i["display_t"], 4)]}


def fingers(i, pocket):
    """The fingers on the pocket's far walls: each bump (add) and the cuts that free its beam, as the lands'."""
    d = i["t"]["display"]
    fg, (dw, dh) = d["fingers"], i["display"][0]
    length, thick, slot = fg["beam_mm"]
    z0, z1 = fg["z_mm"]
    reach, slit, out = fg["bump_mm"] / 2, 0.2, []
    for n, (f, side) in enumerate(zip(fg["at"], fg["root_side"]), 1):
        axis, sgn = NORMAL[f["wall"]]
        size = (dw, dh)[axis] - d["outline_tol_mm"]
        pw = pocket[2 + axis] if sgn > 0 else pocket[axis]            # the far wall
        datum = pocket[axis] if sgn > 0 else pocket[2 + axis]
        face = datum + sgn * (size - fg["press_min_mm"])              # presses the smallest module
        p = f["at"]
        root, free = p + side * length, p - side * reach
        tip = free - side * slit
        beam_t = (min(root, tip), max(root, tip))
        back = (pw - sgn * 0.01, pw + sgn * (thick + slot))
        out += [
            {"id": "finger-slot-%d" % n, "kind": "box", "op": "cut", "z": [z0, z1],
             "box": _nt(axis, pw + sgn * thick, pw + sgn * (thick + slot), *beam_t)},
            {"id": "finger-end-%d" % n, "kind": "box", "op": "cut", "z": [z0, z1], "box": _nt(axis, *back, free, tip)},
            {"id": "finger-relief-%d" % n, "kind": "box", "op": "cut", "z": [z0 - slit, z0],
             "box": _nt(axis, *back, *beam_t)},
            {"id": "finger-slit-%d" % n, "kind": "box", "op": "cut", "z": [z1, z1 + slit],
             "box": _nt(axis, *back, *beam_t)},
            {"id": "finger-%d" % n, "kind": "box", "op": "add", "z": [z0, z1],
             "box": _nt(axis, face, pw + sgn * 0.01, p - reach, p + reach)}]
    return out


def plan(i):
    t = i["t"]
    cx0, cy0, cx1, cy1 = i["cavity"]
    gap = t["edge"]["gap_mm"]
    edge = [(cx1 - cx0) / 2 - gap, (cy1 - cy0) / 2 - gap]
    radius = i["cavity_r"] - gap
    seat, front = i["seat"], i["seat"] + i["display_t"]
    top = front + i["lens_t"]
    pocket = display_pocket(i)
    rim, lc = t["lens"]["rim_mm"], t["lens"]["clearance_mm"]
    ring_z0 = i["board_z"] + t["anchors"]["ring_above_board_mm"]
    f = [{"id": "frame-body", "kind": "rrect", "op": "add", "size": [2 * edge[0], 2 * edge[1]], "radius": radius,
          "z": [seat, top]}]
    face = t["flex"].get("foot_face_z_mm")                  # the foot in the gap: no channel over it, a shelf
    g = t["flex"]["grow_mm"]
    if face is not None:                # before the rings, so its cuts never reach them
        foot = i["flex"][0]
        f += [{"id": "foot-shelf", "kind": "rrect", "op": "add", "size": [2 * edge[0], 2 * edge[1]], "radius": radius,
               "z": [face, seat]},
              {"id": "foot-shelf-north", "kind": "box", "op": "cut", "box": _box(-edge[0] - 1, pocket[1], edge[0] + 1,
                                                                              edge[1] + 1), "z": [face - 0.01, seat]},
              {"id": "foot-shelf-west", "kind": "box", "op": "cut", "box": _box(-edge[0] - 1, -edge[1] - 1,
                                                                             foot[0] - g, pocket[1]),
               "z": [face - 0.01, seat]},
              {"id": "foot-shelf-east", "kind": "box", "op": "cut", "box": _box(foot[2] + g, -edge[1] - 1,
                                                                             edge[0] + 1, pocket[1]),
               "z": [face - 0.01, seat]}]
    for n, (x, y) in enumerate(i["anchors"], 1):
        r = min(i["ring_r"], edge[0] - abs(x), edge[1] - abs(y))
        f.append({"id": "ring-%d" % n, "kind": "cyl", "op": "add", "at": [x, y], "r": round(r, 4),
                  "z": [ring_z0, seat]})
    below = seat if t["anchors"].get("ring_full") else ring_z0 - 0.01    # a full ring stays under the display
    f += [{"id": "display-pocket", "kind": "box", "op": "cut", "box": pocket, "z": [below, front]},
          {"id": "lens-pocket", "kind": "rrect", "op": "cut", "size": [2 * (edge[0] - rim), 2 * (edge[1] - rim)],
           "radius": round(radius - rim, 4), "z": [front, top + 0.01]}]
    bore = i["sleeve_od"] / 2 - t["anchors"].get("knurl_depth_mm", 0.0)    # the knurl's root
    f += [{"id": "sleeve-bore-%d" % n, "kind": "cyl", "op": "cut", "at": [x, y], "r": round(bore, 4),
           "z": [ring_z0 - 0.01, seat + 0.01]} for n, (x, y) in enumerate(i["anchors"], 1)]
    f += [{"id": "flex-channel-%s" % name, "kind": "box", "op": "cut", "z": [seat, round(seat + i["flex_stack"], 4)],
           "box": _box(b[0] - g, b[1] - g, b[2] + g, b[3] + g)}
          for name, b in zip(("foot", "arm", "head"), i["flex"]) if not (face is not None and name == "foot")]
    foot, arm, head = i["flex"]
    pcb, ch = i["pcb"], round(seat + i["flex_stack"], 4)
    (bx, by), ir = pcb["bend_centre"], pcb["inner_radius"]
    corner_y = pcb.get("neck", {}).get("y_band", foot[3])    # the arm's inside corner: the neck's band where it has one
    f += [{"id": "flex-channel-h1-arc", "kind": "box", "op": "cut", "z": [seat, ch],
           "box": _box(arm[2], by, bx, head[1] + g)},
          {"id": "flex-channel-foot-corner", "kind": "box", "op": "cut", "z": [seat, ch],
           "box": _box(arm[2], foot[3], arm[2] + ir + g, corner_y + ir + g)}]
    floor = seat if face is None else face
    assert floor <= seat
    f += [{"id": "flex-pocket-%s" % p["name"], "kind": "box", "op": "cut", "box": p["box"],
           "z": [round(floor - 0.01, 4) if p["name"].startswith("foot") and face is not None else seat, p["top_z"]]}
          for p in t["flex"]["pockets"]]
    lp = t["lens"].get("port")
    if lp:                              # the microphone's bore, from its pocket's ceiling (the gasket) to the ledge
        ceiling = next(q["top_z"] for q in t["flex"]["pockets"] if q["name"] == lp["bore_from_pocket"])
        f.append({"id": "mic-bore", "kind": "cyl", "op": "cut", "at": list(lp["at_mm"]), "r": lp["bore_mm"] / 2,
                  "z": [ceiling - 0.01, front + 0.01]})
    f += lands(i, edge)
    f += fingers(i, pocket)
    lens = [round(2 * (edge[0] - rim - lc), 3), round(2 * (edge[1] - rim - lc), 3)]
    port = lens_port(t["lens"].get("port"), lens, i["lens_t"], pocket)
    return {"features": f, "facts": {"edge": [round(v, 4) for v in edge], "radius": round(radius, 4),
                                     "pocket": pocket, "lens": lens, "ledge_z": round(front, 4),
                                     "top_z": round(top, 4), "seat_z": seat, "ring_z0": round(ring_z0, 4),
                                     "port": port, "display_envelope": display_envelope(i)}}


def lens_port(p, lens, t, pocket):
    """The microphone's port through the lens's border, against the glass rules at the glass's thickness bound t: each
    row (name, value, limit, pass) at the worst position; None when the frame has no port."""
    if not p:
        return None
    (x, y), d, tol = p["at_mm"], p["diameter_mm"], p["position_tol_mm"]
    r = d / 2 + p["diameter_tol_mm"] / 2
    edge = min(lens[0] / 2 - abs(x), lens[1] / 2 - abs(y)) - r - tol
    display = min(abs(y) - abs(pocket[1]), 1e9) - r - tol if y < 0 else y - pocket[3] - r - tol
    rows = [("diameter over the thickness", round((d - p["diameter_tol_mm"]) / t, 3), p["dia_over_t_min"]),
            ("rim to the glass's edge over the thickness", round(edge / t, 3), p["edge_over_t_min"]),
            ("rim to the display's pocket (mm)", round(display, 3), p["ink_clearance_mm"])]
    return {"at": list(p["at_mm"]), "diameter": d, "rows": [(n, v, lim, v >= lim) for n, v, lim in rows]}

