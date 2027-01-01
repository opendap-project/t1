# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""The T1's thermal network, built from the envelope record, the case core's data and model.toml, for tools'
steady-state engine (sim/thermal.py, at the tools release board/component.toml pins).

Nodes (face and part averages): the board; the display stack's back face ("display") and the lens's outer face
("front"); the pocket floor; the battery pack; the back cover; the core's walls ("shell"); the ambient.

Paths:
- board to display: the display-to-board air gap (conduction and radiation);
- board to pocket floor: the back components' air gap, and the four PC bosses;
- board to shell: the air between the board's edge and the walls;
- display to front: through the display stack;
- pocket floor to battery: an air film over the pocket; floor to shell: along the 0.4 mm PC floor;
- battery to back cover: the foam preload pad over the pack; battery to shell: the air beside the pack;
- front, back cover and shell to the ambient: natural convection and radiation from their outer faces.

Two poses: "held" (every face vertical in still air) and "table" (lying on its back cover on an insulating surface,
the front facing up; the back cover's outer face neither convects nor radiates).
"""
import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
REPO = os.path.dirname(BOARD)
ENVELOPE = os.path.join(REPO, "product", "records", "envelope.toml")
CORE = os.path.join(REPO, "case", "core", "core.toml")
MODEL = os.path.join(HERE, "model.toml")
MM = 1e-3
MM2 = 1e-6


def engine():
    """tools' sim/thermal.py at the pinned release (hardware/consumes.py)."""
    sys.path.insert(0, os.path.join(BOARD, "hardware"))
    import consumes
    sys.path.insert(0, os.path.join(consumes.dir("tools"), "sim"))
    import thermal
    return thermal


def load(path):
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def inputs():
    return load(ENVELOPE), load(CORE), load(MODEL)


def rrect_area(w, h, r):
    return w * h - (4 - math.pi) * r * r


def rrect_perimeter(w, h, r):
    return 2 * (w + h) - (8 - 2 * math.pi) * r


def geometry(env, core, model):
    """Areas (mm2), lengths (mm) and gaps (mm) from the envelope and the case core."""
    g = model["geometry"]
    body = env["body"]
    w, h, t = body["width_mm"], body["height_mm"], body["thickness_mm"]
    ro = env.get("case", {}).get("corner_radius_mm", 5.0)
    wall = g["wall_mm"]
    cw, ch, cr = w - 2 * wall, h - 2 * wall, ro - wall
    bw, bh = cw - 2 * g["board_clearance_mm"], ch - 2 * g["board_clearance_mm"]
    z = t / 2
    planes = {}
    for layer in env["layer"]:
        planes[layer["id"]] = (z, z - layer["thickness_mm"])
        z -= layer["thickness_mm"]
    board_front = planes["board"][0]                     # the board's front face at the layer's top
    board_back = board_front - g["board_thickness_mm"]     # its back face: datum A, z 3.748 (case core spec §7; ADR 0038)
    px0, py0, px1, py1 = core["floor"]["pocket"]
    pw, ph = px1 - px0, py1 - py0
    bat = planes["battery"]
    return {
        "outer_front": rrect_area(cw, ch, cr), "outer_back": rrect_area(cw, ch, cr),
        "outer_sides": rrect_perimeter(w, h, ro) * t, "rims": 2 * (rrect_area(w, h, ro) - rrect_area(cw, ch, cr)),
        "board": rrect_area(bw, bh, cr - g["board_clearance_mm"]),
        "board_perimeter": rrect_perimeter(bw, bh, cr - g["board_clearance_mm"]),
        "gap_front": planes["display"][1] - board_front,
        "gap_back": board_back - planes["pocket-floor"][0],
        "floor_t": g.get("floor_mm", planes["pocket-floor"][0] - planes["pocket-floor"][1]),
        "pocket": pw * ph, "pocket_perimeter": 2 * (pw + ph),
        "pack_side_gap": min(cw / 2 - px1, px0 + cw / 2),
        "pack_t": bat[0] - bat[1] - g["foam_mm"],
        "cover_t": planes["back-cover"][0] - planes["back-cover"][1],
        "width": w, "height": h, "thickness": t, "cavity_w": cw, "cavity_h": ch,
        "boss_area": 4 * math.pi * ((core["board_mount"]["boss_od_mm"] / 2) ** 2 - 1.2 ** 2),
    }


def network(env, core, model, scenario, pose="held"):
    gm = geometry(env, core, model)
    g, m = model["geometry"], model["material"]
    eps = m["emissivity"]
    k_pc = m["pc_k_w_mk"]
    vertical_l = gm["height"] * MM
    nodes = [{"id": n} for n in ("board", "display", "front", "floor", "battery", "cover", "shell")]
    nodes.append({"id": "ambient", "fixed_c": model["ambient"]["t_c"]})
    links = [
        {"id": "board-display", "a": "board", "b": "display", "kind": "gap", "area_m2": gm["board"] * MM2,
         "thickness_m": gm["gap_front"] * MM, "emissivity": [eps, eps]},
        {"id": "board-floor", "a": "board", "b": "floor", "kind": "gap", "area_m2": (gm["board"] - gm["boss_area"])
         * MM2, "thickness_m": gm["gap_back"] * MM, "emissivity": [eps, eps]},
        {"id": "board-bosses", "a": "board", "b": "floor", "kind": "slab", "k_w_mk": k_pc,
         "area_m2": gm["boss_area"] * MM2, "thickness_m": gm["gap_back"] * MM},
        {"id": "board-edge", "a": "board", "b": "shell", "kind": "gap",
         "area_m2": gm["board_perimeter"] * g["board_thickness_mm"] * MM2,
         "thickness_m": g["board_clearance_mm"] * MM, "emissivity": [eps, eps]},
        {"id": "display-front", "a": "display", "b": "front", "kind": "slab", "k_w_mk": m["display_k_w_mk"],
         "area_m2": gm["outer_front"] * MM2, "thickness_m": g["display_stack_mm"] * MM},
        {"id": "floor-battery", "a": "floor", "b": "battery", "kind": "gap", "area_m2": gm["pocket"] * MM2,
         "thickness_m": g["floor_contact_gap_mm"] * MM, "emissivity": [eps, eps]},
        {"id": "floor-shell", "a": "floor", "b": "shell", "kind": "slab", "k_w_mk": m.get("floor_k_w_mk", k_pc),
         "area_m2": 2 * gm["pocket"] / gm["cavity_w"] * gm["floor_t"] * MM2 + 2 * gm["cavity_w"] * gm["floor_t"]
         * MM2, "thickness_m": gm["pack_side_gap"] * MM},
        {"id": "battery-cover", "a": "battery", "b": "cover", "kind": "slab", "k_w_mk": m["foam_k_w_mk"],
         "area_m2": gm["pocket"] * MM2, "thickness_m": g["foam_mm"] * MM},
        {"id": "battery-shell", "a": "battery", "b": "shell", "kind": "gap",
         "area_m2": gm["pocket_perimeter"] * gm["pack_t"] * MM2, "thickness_m": gm["pack_side_gap"] * MM,
         "emissivity": [eps, eps]},
        {"id": "front-out", "a": "front", "b": "ambient", "kind": "surface", "area_m2": gm["outer_front"] * MM2,
         "orientation": "vertical" if pose == "held" else "up",
         "length_m": vertical_l if pose == "held" else gm["outer_front"] / (2 * (gm["cavity_w"] + gm["cavity_h"]))
         * MM, "emissivity": eps},
        {"id": "shell-out", "a": "shell", "b": "ambient", "kind": "surface",
         "area_m2": (gm["outer_sides"] + gm["rims"] / (1 if pose == "held" else 2)) * MM2,
         "orientation": "vertical", "length_m": vertical_l if pose == "held" else gm["thickness"] * MM,
         "emissivity": eps},
    ]
    if pose == "held":
        links.append({"id": "cover-out", "a": "cover", "b": "ambient", "kind": "surface",
                      "area_m2": gm["outer_back"] * MM2, "orientation": "vertical", "length_m": vertical_l,
                      "emissivity": eps})
    # the back cover's edge meets the walls at the seam and the hooks: conduction along the 1.5 mm PC plate to the rim
    links.append({"id": "cover-shell", "a": "cover", "b": "shell", "kind": "slab", "k_w_mk": k_pc,
                  "area_m2": rrect_perimeter(gm["cavity_w"], gm["cavity_h"], 3.8) * gm["cover_t"] * MM2,
                  "thickness_m": gm["pack_side_gap"] * MM})
    sources = [{"node": n, "w": float(scenario.get(n, 0.0))} for n in ("board", "battery", "display")]
    return {"nodes": nodes, "links": links, "sources": sources}, gm
