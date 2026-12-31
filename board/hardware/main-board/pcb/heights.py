"""Part heights above the board, from each footprint's 3D model (STEP), pure Python.

The height of a model is the largest z of its STEP points, after the footprint's model offset and
scale (models rotated about x or y take their largest extent). Models are the library's (libs kicad/
or KiCad's stock models) and stand for the part's maximum body; a model's height is checked against
the data sheet when the height decides a zone (`OVERRIDES` records every value set by hand, with its
source).
"""

from __future__ import annotations

import os
import re

import libtable
import silklands

_POINT = re.compile(r"CARTESIAN_POINT\s*\(\s*'[^']*'\s*,\s*\(\s*([-+0-9.Ee]+)\s*,\s*([-+0-9.Ee]+)\s*,\s*([-+0-9.Ee]+)\s*\)")
_UNIT = re.compile(r"SI_UNIT\s*\(\s*\.MILLI\.\s*,\s*\.METRE\.\s*\)|CONVERSION_BASED_UNIT\s*\(\s*'INCH'")

# Heights (mm) set by hand: footprints without a model, or where the data sheet's maximum is
# the value that decides a height zone. Source in the comment of each row.
OVERRIDES = {
    "NetTie:NetTie-2_SMD_Pad0.5mm": (0.04, "copper only"),
    "TestPoint:TestPoint_Pad_D1.0mm": (0.04, "copper only"),
    "opendap-generic:TestPoint_Pad_D0.8mm": (0.04, "copper only"),
    "opendap-generic:TestPoint_Pad_1.2x1.2mm": (0.04, "copper only"),
    "TestPoint:TestPoint_Pad_2.0x2.0mm": (0.04, "copper only"),
    "murata:L_Murata_DFE252012F": (1.2, "Murata DFE252012F: 2.5 x 2.0 x 1.2 mm max (part number code F = 1.2 mm)"),
    "murata:L_Murata_DFE201610E": (1.0, "Murata DFE201610E: 2.0 x 1.6 x 1.0 mm max (code E = 1.0 mm)"),
    "abracon:L_Abracon_AOTA-B201610": (1.0, "Abracon AOTA-B201610: 2.0 x 1.6 x 1.0 mm (series code 201610), UNVERIFIED"),
    "coilcraft:L_Coilcraft_XFL3012": (1.3, "Coilcraft XFL3012: 3.0 x 3.0 x 1.3 mm max (Document 747-1)"),
    "vishay:R_Vishay_WSL1206_2m-5m9": (0.89, "Vishay WSL1206: H 0.025 +- 0.010 in (doc 30100 p. 2), the maximum"),
    "vishay:R_Vishay_WSL1206_6m-200m": (0.89, "Vishay WSL1206: H 0.025 +- 0.010 in (doc 30100 p. 2), the maximum"),
    "vishay:R_Vishay_WSL2010_7m-500m": (0.89, "Vishay WSL2010: H 0.025 +- 0.010 in (doc 30100 p. 2), the maximum"),
    "vishay:R_Vishay_WSL2512_7m-500m": (0.89, "Vishay WSL2512: H 0.025 +- 0.010 in (doc 30100 p. 2), the maximum"),
    "ck:SW_CK_PTS815": (2.7, "C&K PTS815: 2.5 +-0.2 mm (PTS 815 data sheet, 8 Apr 21, p. B-44), the maximum"),
    "Inductor_SMD:L_Coilcraft_XxL4020": (2.1, "Coilcraft XAL4020/XGL4020: 2.1 mm max (PCB-Z-05)"),
    "hirose:Hirose_DF40C-50DS-0.4V_2x25_P0.4mm_Vertical": (1.6, "DF40C-50DS: 1.45 +- 0.15 mm (PCB-Z-05, RFC 0015)"),
    "Fuse:Fuse_Littelfuse-NANO2-451_453": (2.69, "Littelfuse NANO2 451/453 body 6.10 x 2.69 x 2.69 mm, UNVERIFIED (catalog figure, no KiCad model)"),
    "Package_TO_SOT_SMD:SOT-523": (0.8, "SOT-523 (SC-89) outline 0.8 mm maximum, no KiCad model; UNVERIFIED against each part's sheet"),
    "hirose:Hirose_FH35C-51S-0.3SHW_1x51-1MP_P0.3mm_Horizontal": (1.0, "FH35C: 0.9 +- 0.1 mm (PCB-Z-03, ADR 0016)"),
}


# Heights (mm) by part number, where one footprint carries parts of several heights (the XxL4020
# land takes the 2.1, 1.5 and 1.2 mm Coilcraft lines). Source in each row.
BY_MPN = {
    "XGL4012-221MEC": (1.2, "Coilcraft XGL4012: 1.2 mm max (Document 1718 drawing)"),
    "XEL4012-920NEC": (1.2, "Coilcraft XEL4012-920: 1.20 mm max, mounted (Document 1105-2, revised 05/04/26, p. 2)"),
    "GRM188R60J476ME15D": (1.0, "Murata SimSurfing product list: 1.0 mm max (2026-10-28)"),
    "XGL4015-102MEC": (1.5, "Coilcraft XGL4015: 1.5 mm max (Document 1660 drawing)"),
    "XGL4015-471MEC": (1.5, "Coilcraft XGL4015: 1.5 mm max (Document 1660 drawing)"),
    "GRM21BR61E226ME44L": (1.45, "Murata SimSurfing product list: 1.45 mm max (2026-10-27)"),
    "GRM219R61C226ME15L": (1.0, "Murata SimSurfing product list: 1.0 mm max (2026-10-27)"),
    "GRM21BZ71E475KE15L": (1.45, "Murata SimSurfing product list: 1.45 mm max (2026-12-31)"),
    "GRM21BZ71H475KE15L": (1.45, "Murata SimSurfing product list: 1.45 mm max (2026-12-31)"),
    "GRM21BR71C475KE51L": (1.4, "Murata SimSurfing product list: 1.4 mm max (2026-12-31)"),
    "GRM31CZ71C226ME15L": (1.9, "Murata SimSurfing product list: 1.9 mm max (2026-12-31)"),
    # the parts under the SOC shield lid, at their maximum (the libs STEP models draw the nominal)
    "RK3566": (0.904, "Rockchip RK3566 datasheet p. 22, Fig. 2-5: A max 0.904 mm (libs bga/rockchip/RK3566.toml)"),
    "MT53E1G32D2FW-046 IT:C": (1.10, "Micron z42n package code FW: 10 x 14.5 x 1.10 mm max (data sheet p. 4; libs "
                                     "bga/micron/MT53E1G32D2FW-046.toml)"),
}


def _expand(path: str) -> str:
    return libtable.expand(path)


_cache = {}


def step_extent(path: str):
    """(zmin, zmax, xymax) of a STEP file's points in mm, or None if unreadable."""
    if path in _cache:
        return _cache[path]
    res = None
    if os.path.exists(path):
        with open(path, encoding="latin-1") as fh:
            text = fh.read()
        scale = 25.4 if "'INCH'" in text and "MILLI" not in text else 1.0
        zs, xy = [], 0.0
        for m in _POINT.finditer(text):
            x, y, z = (float(v) * scale for v in m.groups())
            zs.append(z)
            xy = max(xy, abs(x), abs(y))
        if zs:
            res = (min(zs), max(zs), xy)
    _cache[path] = res
    return res


def height(fpid: str, geom: dict, mpn: str = ""):
    """(height mm, source) of a footprint's part (its part number first, where BY_MPN has it)."""
    if mpn in BY_MPN:
        return BY_MPN[mpn]
    if ":Shield_Frame_" in fpid:          # a shield frame: its height with the lid (../shields.toml)
        import shields
        for f in shields.frames():
            if fpid.endswith(":" + f["footprint"]):
                return f["height"], "shields.toml: frame with lid"
    if silklands.stock_of(fpid) in OVERRIDES:
        return OVERRIDES[silklands.stock_of(fpid)]
    best = None
    for m in (geom or {}).get("models", []):
        ext = step_extent(_expand(m["file"]))
        if ext is None:
            continue
        zmin, zmax, xy = ext
        if abs(m.get("rot_x", 0)) > 1 or abs(m.get("rot_y", 0)) > 1:
            h = max(zmax, xy)
        else:
            h = zmax * m.get("scale_z", 1.0) + m.get("offset_z", 0.0)
        best = h if best is None else max(best, h)
    if best is None:
        return None, "no model"
    return round(best, 3), "3D model"
