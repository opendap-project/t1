# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""RK809 exposed pad: the land's conduction from the pad to the nearest ground plane, against the package.

The RK809 (U1101) sits on the back (L6); its exposed pad is ground and the nearest ground plane is L5 (stackup v3:
L5 is ground in every zone). Heat leaves the pad through the land's vias to L5. The study computes that path's
thermal resistance for the land libs draws and for added copper-filled microvias L6-L5 (the board's HDI build), and
checks it, and the land with the microvias the board places in the pad, against a limit: at most 10 % of the package's junction-to-board resistance, so the land adds no more than
a tenth to the path the datasheet characterises.

Inputs: the land from libs (kicad/generator/parts/rockchip/RK809-5.toml, the libs release the board pins), the
layer thicknesses from hardware/stackup/stackup-v3.toml, and the constants below with their sources. Conduction
through the dielectric under the pad and the resin fill of the vias is left out (both add paths in parallel, so the
result is an upper bound).

Usage: python3 run.py [--json]     one line per option (the last, "board", is the board as placed): case, vias,
                                   r_land_c_per_w, dt_at_pmax_c, limit, pass
"""
import json
import math
import os
import re
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
STACKUP = os.path.join(BOARD, "hardware", "stackup", "stackup-v3.toml")
PART = os.path.join("kicad", "generator", "parts", "rockchip", "RK809-5.toml")
PCB = os.path.join(BOARD, "hardware", "main-board", "t1-main-board.kicad_pcb")
REF = "U1101"
EP_HALF_MM = 5.49 / 2                  # the land's exposed pad, 5.49 mm square (RK809-5.toml)

# Rockchip RK809 Datasheet Rev 1.01 (2018-08-28): Table 6-1 p. 101 (2 W, θJA 21.99, θJB 12, θJC 6.58 °C/W, on a
# 4-layer 114 x 76 x 1.6 mm board at 85 °C); §3.2 p. 9 power dissipation 2 W max; §6.1 junction below 125 °C.
P_MAX_W = 2.0
THETA_JB = 12.0
LIMIT_SHARE = 0.10                     # method choice: the land adds at most 10 % of θJB
# Barrel plating: the fab's outer plating 20-30 µm (stackup.md [PW-PP]); the barrel taken at the minimum, 20 µm
# (that the barrel equals the outer plating is UNVERIFIED).
PLATING_MM = 0.020
# Copper thermal conductivity, 385 W/(m K): the commonly tabulated value for pure copper (UNVERIFIED for plated
# copper, which can be lower).
K_CU = 385.0
# Laser microvia: 0.10 mm drill (libs pcbway-hdi rule "Laser microvia drill"), copper-filled (stackup v3 build).
MICROVIA_DRILL_MM = 0.10


def layers(path=STACKUP):
    with open(path, "rb") as fh:
        return {l["name"]: l for l in tomllib.load(fh)["layer"]}


def l6_to_l5_mm(ls):
    """Via length from the middle of L6 to the middle of L5: half of each copper and the prepreg between."""
    return (ls["L6"]["thickness_um"] / 2 + ls["PP L5-L6"]["thickness_um"] + ls["L5"]["thickness_um"] / 2) / 1000.0


def barrel_r(length_mm, drill_mm, plating_mm):
    """°C/W of one plated barrel (a copper tube) along its length."""
    r = drill_mm / 2
    area = math.pi * ((r + plating_mm) ** 2 - r ** 2) * 1e-6
    return length_mm * 1e-3 / (K_CU * area)


def filled_r(length_mm, drill_mm):
    """°C/W of one copper-filled via (a solid copper cylinder)."""
    return length_mm * 1e-3 / (K_CU * math.pi * (drill_mm / 2) ** 2 * 1e-6)


def land(libs):
    with open(os.path.join(libs, PART), "rb") as fh:
        vias = tomllib.load(fh)["footprint"]["vias"]
    n = sum(v["count"][0] * v["count"][1] for v in vias)
    drills = {v["drill"] for v in vias}
    if len(drills) != 1:
        raise SystemExit("run.py: the land mixes via drills %s" % sorted(drills))
    return n, drills.pop()


def board_microvias(text, ref=REF):
    """Microvias L6-L5 (B.Cu to In4.Cu) the board places inside the part's exposed pad. The part is on the back."""
    i = text.find('"Reference" "%s"' % ref)
    if i < 0:
        raise SystemExit("run.py: %s is not on the board" % ref)
    at = re.search(r"\(at ([-\d.]+) ([-\d.]+)", text[text.rfind("(footprint ", 0, i):i])
    x, y = float(at.group(1)), float(at.group(2))
    n = 0
    for via in re.finditer(r"\n\t\(via micro\b(.*?)\n\t\)", text, re.S):
        body = via.group(1)
        a = re.search(r"\(at ([-\d.]+) ([-\d.]+)\)", body)
        lay = re.search(r"\(layers ([^)]*)\)", body).group(1)
        if '"B.Cu"' in lay and '"In4.Cu"' in lay and abs(float(a.group(1)) - x) < EP_HALF_MM \
                and abs(float(a.group(2)) - y) < EP_HALF_MM:
            n += 1
    return n


def options(libs, ls=None, placed=None):
    ls = ls or layers()
    length = l6_to_l5_mm(ls)
    n, drill = land(libs)
    g_th = n / barrel_r(length, drill, PLATING_MM)
    limit = LIMIT_SHARE * THETA_JB
    out = []
    cases = [("land", 0), ("land+16uvia", 16), ("land+24uvia", 24), ("land+40uvia", 40)]
    if placed is not None:
        cases.append(("board", placed))
    for name, micro in cases:
        g = g_th + micro / filled_r(length, MICROVIA_DRILL_MM)
        r = 1.0 / g
        out.append({"case": name, "through_vias": n, "drill_mm": drill, "microvias": micro,
                    "length_mm": round(length, 4), "r_land_c_per_w": round(r, 3),
                    "dt_at_pmax_c": round(r * P_MAX_W, 2), "limit_c_per_w": limit, "pass": r <= limit + 1e-9})
    return out


def libs_dir():
    sys.path.insert(0, os.path.join(BOARD, "hardware"))
    import libsdir
    return libsdir.libs_dir()


def main(argv):
    with open(PCB) as fh:
        placed = board_microvias(fh.read())
    rows = options(libs_dir(), placed=placed)
    for row in rows:
        if "--json" in argv:
            print(json.dumps(row))
        else:
            print("%-12s %2d TH + %2d uvia  %.2f C/W  dT %.1f C at %.0f W  limit %.2f  %s" % (
                row["case"], row["through_vias"], row["microvias"], row["r_land_c_per_w"], row["dt_at_pmax_c"],
                P_MAX_W, row["limit_c_per_w"], "PASS" if row["pass"] else "FAIL"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
