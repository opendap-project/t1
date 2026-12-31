"""The T1 speaker module board, planned from ../module.toml (plain Python).

Two spring lands on the back face under the speaker's springs (TP1 SPK_P, TP2 SPK_N), two Mill-Max spring pins on the
front face over the main board's speaker pads (J1 SPK_P, J2 SPK_N), one trace pair, one via per net and two location
holes. module.toml gives every position in the T1 device frame; the plan is in the board's own frame, KiCad's: origin
at the outline's top-left corner (x0, y1), x to the right, y down, seen from the front face (+z).
"""

from __future__ import annotations

import os
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "module.toml")
LIB = "T1_Speaker_Module"
LAND_FP = LIB + ":SpeakerSpringLand"            # drawn per board by the generator (land size from module.toml)
PIN_FP = LIB + ":MillMax_0919-0_SMT"
HOLE_FP = LIB + ":LocationHole_NPTH"

# The two-layer stack-up the build writes: PCBWay's standard 2-layer FR-4 at 0.6 mm, 1 oz, ENIG (fab-notes.toml).
STACK = {
    "thickness": 0.6, "finish": "ENIG", "copper_layers": 2,
    "layers": [
        {"name": "F.SilkS", "type": "Top Silk Screen", "color": "White"},
        {"name": "F.Paste", "type": "Top Solder Paste"},
        {"name": "F.Mask", "type": "Top Solder Mask", "color": "Green", "thickness": 0.02, "material": "LPI", "epsilon_r": 3.5},
        {"name": "F.Cu", "type": "copper", "thickness": 0.035},
        {"name": "dielectric 1", "type": "core", "thickness": 0.49, "material": "FR4", "epsilon_r": 4.6},
        {"name": "B.Cu", "type": "copper", "thickness": 0.035},
        {"name": "B.Mask", "type": "Bottom Solder Mask", "color": "Green", "thickness": 0.02, "material": "LPI", "epsilon_r": 3.5},
        {"name": "B.Paste", "type": "Bottom Solder Paste"},
        {"name": "B.SilkS", "type": "Bottom Silk Screen", "color": "White"},
    ],
}


def r4(v):
    return round(v + 0.0, 4)


def load(path=DATA):
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def to_board(data, p):
    x0, _, _, y1 = data["board"]["outline_mm"]
    return (r4(p[0] - x0), r4(y1 - p[1]))


def to_device(data, p):
    x0, _, _, y1 = data["board"]["outline_mm"]
    return (r4(p[0] + x0), r4(y1 - p[1]))


def land_box(data, sign):
    """The spring land at the speaker's +x end (sign 1, (+)) or -x end (sign -1), device frame (x0, y0, x1, y1),
    trimmed to stay inside the board."""
    sp, L = data["speaker"], data["speaker"]["lands"]
    cx, cy = sp["centre_mm"]
    a, b = sorted((cx + sign * L["along_mm"][0], cx + sign * L["along_mm"][1]))
    top = cy + sp["size_mm"][1] / 2 + L["outer_beyond_edge_mm"]
    bx0, by0, bx1, by1 = data["board"]["outline_mm"]
    t = L["trim_mm"]
    return (r4(max(a, bx0 + t)), r4(top - L["width_mm"]), r4(min(b, bx1 - t)), r4(min(top, by1 - t)))


def lands(data):
    out = []
    for ref, net, sign in (("TP201", "SPK_P", 1), ("TP202", "SPK_N", -1)):
        x0, y0, x1, y1 = land_box(data, sign)
        out.append({"ref": ref, "net": net, "centre": ((x0 + x1) / 2, (y0 + y1) / 2), "size": (r4(x1 - x0), r4(y1 - y0))})
    return out


def land_size(data):
    """One land footprint serves both: the larger of the two trimmed lands (they differ only if one is trimmed)."""
    s = [l["size"] for l in lands(data)]
    return (min(a for a, _ in s), min(b for _, b in s))


def plan(data=None, meta=None, notes=None):
    data = data or load()
    meta = meta or {"title": "OpenDAP T1 speaker module", "rev": "A", "date": "2026-12-31"}
    x0, y0, x1, y1 = data["board"]["outline_mm"]
    W, H = r4(x1 - x0), r4(y1 - y0)
    B = lambda p: to_board(data, p)  # noqa: E731
    fps = []
    for l in lands(data):
        sign = 1 if l["net"] == "SPK_P" else -1
        lx0, ly0, lx1, ly1 = land_box(data, sign)
        w, _ = land_size(data)
        cx = lx1 - w / 2 if sign < 0 else lx0 + w / 2      # the shared land size, flush with the inner end
        at = B((cx, (ly0 + ly1) / 2))
        fps.append({"ref": l["ref"], "fpid": LAND_FP, "at": at, "angle": 0, "side": "back", "value": "SpringLand",
                    "pads": {"1": l["net"]}, "exclude_from_bom": True, "ref_at": None, "ref_hidden": True})
    for i, net in enumerate(("SPK_P", "SPK_N"), 1):
        at = B(data["pins"]["at_mm"][net])
        fps.append({"ref": "J%d" % (300 + i), "fpid": PIN_FP, "at": at, "angle": 0, "value": data["pins"]["mpn"],
                    "pads": {"1": net}, "ref_at": (r4(at[0] + (-1.15 if net == "SPK_P" else -0.15)), r4(at[1] - 2.0))})
    for i, p in enumerate(data["holes"]["at_mm"], 1):
        at = B(p)
        fps.append({"ref": "H%d" % (300 + i), "fpid": HOLE_FP, "at": at, "angle": 0, "value": "LocationHole", "pads": {},
                    "exclude_from_bom": True, "ref_at": None, "ref_hidden": True})
    R = data["route"]
    w = R["width_mm"]
    (p_land, n_land) = lands(data)
    pv, nv = R["spk_p_via_mm"], R["spk_n_via_mm"]
    pin_p, pin_n = data["pins"]["at_mm"]["SPK_P"], data["pins"]["at_mm"]["SPK_N"]
    ny = R["spk_n_y_mm"]
    p_land_x = p_land["centre"][0]
    n_land_x = n_land["centre"][0]
    p_bottom = land_box(data, 1)[1]
    n_bottom = land_box(data, -1)[1]
    def path(points, layer, net):
        return [{"start": B(a), "end": B(b), "width": w, "layer": layer, "net": net}
                for a, b in zip(points, points[1:])]
    c = R["chamfer_mm"]
    # every corner 135 degrees (CRAFT-41) and every segment at a multiple of 45 degrees (CRAFT-40)
    dpx, dpy = pin_p[0] - pv[0], pin_p[1] - pv[1]
    dnx, dny = pin_n[0] - nv[0], pin_n[1] - nv[1]
    tracks = (path([(pv[0], p_bottom), pv], "B.Cu", "SPK_P")                                # the (+) land to its via
              + path([pv, (pin_p[0] - dpy, pv[1]), pin_p], "F.Cu", "SPK_P")               # the via to J301
              + path([(n_land_x, n_bottom), (n_land_x, ny + c), (n_land_x + c, ny), nv], "B.Cu", "SPK_N")
              + path([nv, (nv[0] + dnx, nv[1] + dnx), pin_n], "F.Cu", "SPK_N"))           # the via to J302
    if not (0 < dpy <= dpx and 0 < dnx <= dny):
        raise SystemExit("layout: a pin's via must sit below it, so each run is a 45 degree leg and a straight one")
    if not (land_box(data, 1)[0] <= pv[0] <= land_box(data, 1)[2]):
        raise SystemExit("layout: the SPK_P via must sit under its land's x span")
    via = R["via"]
    vias = [{"at": B(pv), "drill": via["drill_mm"], "diameter": via["diameter_mm"], "net": "SPK_P"},
            {"at": B(nv), "drill": via["drill_mm"], "diameter": via["diameter_mm"], "net": "SPK_N"}]
    lines = (meta["title"], "Rev %s  %s" % (meta["rev"], meta["date"]), "CERN-OHL-S-2.0",
             "\u00a9 %s The OpenDAP Project" % meta["date"][:4])
    texts = [{"layer": "F.SilkS", "text": t, "at": (12.0, r4(9.0 + 1.45 * i)), "size": 0.8} for i, t in enumerate(lines)]
    if notes:
        texts.append({"layer": "User.Comments", "text": notes, "at": (r4(W + 5.0), 0.0), "size": 0.8,
                      "justify": "left-top"})
    dims = [{"start": (0, H), "end": (W, H), "height": 3.0}, {"start": (0, 0), "end": (0, H), "height": 3.0}]
    return {"width": W, "height": H, "corner_radius": data["board"]["corner_radius_mm"], "footprints": fps,
            "tracks": tracks, "vias": vias, "zones": [], "areas": [], "texts": texts, "dims": dims, "seed": 35}


def _mod(name, descr, attr, pads, court, fab, side_layers):
    """A footprint's text (KiCad 10 format): its pads, a courtyard and a fab outline, both circles or rectangles."""
    def shape(layer, s, width):
        if s[0] == "circle":
            return '\t(fp_circle (center 0 0) (end %s 0) (stroke (width %s) (type solid)) (fill no) (layer "%s"))' % (
                s[1], width, layer)
        return '\t(fp_rect (start %s %s) (end %s %s) (stroke (width %s) (type solid)) (fill no) (layer "%s"))' % (
            -s[1], -s[2], s[1], s[2], width, layer)
    lines = ['(footprint "%s"' % name, '\t(version 20241229)', '\t(generator "opendap_t1_speaker_module")',
             '\t(layer "F.Cu")', '\t(descr "%s")' % descr, '\t(attr %s)' % attr,
             '\t(property "Reference" "REF**" (at 0 -2.2 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.15))))',
             '\t(property "Value" "%s" (at 0 2.2 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.15))))' % name,
             shape("F.CrtYd", court, 0.05), shape("F.Fab", fab, 0.1)]
    lines += ["\t" + p for p in pads]
    lines.append(")")
    return "\n".join(lines) + "\n"


def footprints(data):
    """The board's own lands, by name: the speaker's spring land (the shared trimmed size; no paste: the spring
    presses on the gold), the spring pin's land (soldered, paste) and the location hole."""
    w, h = land_size(data)
    d = data["pins"]["land_mm"]
    dh = data["holes"]["drill_mm"]
    return {
        "SpeakerSpringLand": _mod("SpeakerSpringLand", "CMS-20143-158S spring contact land (data sheet p. 2), %.2f x %.2f mm"
                                  % (w, h), "smd exclude_from_pos_files exclude_from_bom", ['(pad "1" smd rect (at 0 0) (size %s %s) (layers "F.Cu" "F.Mask"))'
                                                    % (r4(w), r4(h))],
                                  ("rect", r4(w / 2 + 0.25), r4(h / 2 + 0.25)), ("rect", r4(w / 2), r4(h / 2)), None),
        "MillMax_0919-0_SMT": _mod("MillMax_0919-0_SMT", "Mill-Max 0919-0 SMT spring pin, land %.2f mm (UNVERIFIED)" % d,
                                   "smd", ['(pad "1" smd circle (at 0 0) (size %s %s) (layers "F.Cu" "F.Paste" "F.Mask"))'
                                           % (d, d)], ("circle", r4(d / 2 + 0.25)), ("circle", 0.915), None),
        "LocationHole_NPTH": _mod("LocationHole_NPTH", "Location hole %.1f mm, unplated" % dh, "exclude_from_pos_files",
                                  ['(pad "" np_thru_hole circle (at 0 0) (size %s %s) (drill %s) (layers "*.Cu" "*.Mask"))'
                                   % (dh, dh, dh)], ("circle", r4(dh / 2 + 0.25)), ("circle", r4(dh / 2)), None),
    }


if __name__ == "__main__":
    import json
    import sys
    json.dump(plan(), sys.stdout, indent=1)
