# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""The pocket floor's material: an evaluation matrix over options.toml (README).

Columns: the thermal budget (the device thermal model, board/studies/thermal/device, with the floor's conductivity
and thickness; held and on a table), the pack's protection (the sheet's tensile strength times its thickness, a
puncture and tear resistance per unit width), stiffness (the plate's bending stiffness E t^3 / 12 (1 - nu^2), nu 0.3
for every option, relative to PC), RF (the metal's nearest edge to the top wall's radiator against PCB-R-07's 5 mm),
the thickness stack (what the floor and its liner leave to the pack in the 0.4 mm layer), the mass over the pocket,
and the board ADR 0020 window: whether the contact window and the cover-detect hole need an insulated edge.

Usage: python3 run.py [--json]
"""
import copy
import json
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
DEVICE = os.path.join(REPO, "board", "studies", "thermal", "device")
sys.path.insert(0, DEVICE)

import network  # noqa: E402


def _device():
    """The device model's run.py, loaded by path: it shares this module's name."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("device_run", os.path.join(DEVICE, "run.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


device = _device()

POCKET_MM2 = 51.3 * 67.1                    # CB-04: x -25.65 to 25.65, y -28.55 to 38.55


def load():
    with open(os.path.join(HERE, "options.toml"), "rb") as fh:
        return tomllib.load(fh)


def rows(opts=None):
    opts = opts or load()
    thermal = network.engine()
    env, core, model = network.inputs()
    pc = next(o for o in opts["option"] if not o["metal"])
    d_pc = pc["e_gpa"] * pc["thickness_mm"] ** 3
    out = []
    for o in opts["option"]:
        m = copy.deepcopy(model)
        m["material"]["floor_k_w_mk"] = o["k_w_mk"]
        m["geometry"]["floor_mm"] = o["thickness_mm"]
        b = {pose: device.budget(thermal, env, core, m, pose) for pose in device.POSES}
        liner = opts["liner"]["thickness_mm"] if o["metal"] else 0.0
        rf = opts["rf"]
        edge = rf["top_wall_y"] - rf["floor_top_y"]
        out.append({
            "option": o["id"], "label": o["label"],
            "budget_held_w": b["held"]["w"], "budget_table_w": b["table"]["w"],
            "air_rk809_table_c": b["table"]["air_rk809_c"],
            "puncture_n_per_mm": round(o["tensile_mpa"] * o["thickness_mm"], 1),
            "stiffness_rel": round(o["e_gpa"] * o["thickness_mm"] ** 3 / d_pc, 1),
            "rf_edge_mm": round(edge, 2) if o["metal"] else None,
            "rf_pass": (not o["metal"]) or edge >= rf["radiator_min_mm"],
            "left_to_pack_mm": round(opts["layer"]["thickness_mm"] - o["thickness_mm"] - liner, 3),
            "stack_pass": o["thickness_mm"] + liner <= opts["layer"]["thickness_mm"] + 1e-9,
            "mass_g": round(o["density_g_cm3"] * o["thickness_mm"] * POCKET_MM2 / 1000, 2),
            "insulated_edges": o["metal"],
        })
    return out


def main(argv):
    for r in rows():
        if "--json" in argv:
            print(json.dumps(r, sort_keys=True))
        else:
            print("%-11s budget %.2f W held, %.2f W table, air %.1f C | puncture %5.1f N/mm | stiffness x%5.1f | RF %s |"
                  " to the pack +%.2f mm | %.1f g | insulated edges %s" % (
                      r["option"], r["budget_held_w"], r["budget_table_w"], r["air_rk809_table_c"],
                      r["puncture_n_per_mm"], r["stiffness_rel"],
                      "n/a" if r["rf_edge_mm"] is None else "%.2f mm %s" % (r["rf_edge_mm"], "pass" if r["rf_pass"] else
                                                                           "FAIL"),
                      r["left_to_pack_mm"], r["mass_g"], "yes" if r["insulated_edges"] else "no"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
