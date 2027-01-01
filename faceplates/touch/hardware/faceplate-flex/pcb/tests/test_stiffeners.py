# SPDX-FileCopyrightText: 2027 The OpenDAP Project
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""The flex's stiffeners against its parts (spec §6, FFX-26 to FFX-28, FFX-36): every part with pads, the tail
excepted, has its courtyard inside one stiffener shape, on either face, as far as the flex reaches (a courtyard's
corner may pass the outline's rounded corner, where no stiffener can follow); no stiffener lies under another part on its
own face; the FH12 connectors are stiffened on the opposite face over their whole courtyard (body and fitting
nails), which carries the mating force; every stiffener lies inside the foot or the head (none in the neck, the band
or the arm, which pass under the display's edge or along the anchors)."""

import math
import os
import re
import sys
import tomllib
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
import layout  # noqa: E402
import outline  # noqa: E402
import regions  # noqa: E402
BOARD = os.path.join(PROJECT, "faceplate-flex.kicad_pcb")
ROLES = {"User.11": ("F", "PI"), "User.12": ("B", "PI"), "User.13": ("F", "FR4"), "User.14": ("B", "FR4"),
         "User.15": ("F", "Steel"), "User.16": ("B", "Steel")}
EPS = 1e-4


def _block(text, start):
    depth, i = 0, start
    while True:
        c = text[i]
        depth += c == "("
        depth -= c == ")"
        i += 1
        if depth == 0:
            return text[start:i]


def _xy(s):
    return [(float(a), float(b)) for a, b in re.findall(r"\(xy ([-\d.]+) ([-\d.]+)\)", s)]


def board():
    text = open(BOARD, encoding="utf-8").read()
    stiff, parts = [], []
    for m in re.finditer(r"\n\t\(gr_poly\b", text):
        b = _block(text, m.start() + 2)
        layer = re.search(r'\(layer "([^"]+)"\)', b)[1]
        if layer in ROLES:
            stiff.append({"face": ROLES[layer][0], "kind": ROLES[layer][1], "poly": _xy(b)})
    for m in re.finditer(r"\n\t\(footprint \"", text):
        b = _block(text, m.start() + 2)
        ref = re.search(r'\(property "Reference" "([^"]+)"', b)[1]
        face = "B" if re.search(r'^\t\t\(layer "B\.Cu"\)', b, re.M) else "F"
        at = re.search(r"^\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", b, re.M)
        x, y, a = float(at[1]), float(at[2]), math.radians(float(at[3] or 0))
        pts = []
        for g in re.finditer(r"\(fp_(?:line|rect|poly)\b", b):
            item = _block(b, g.start())
            if '"F.CrtYd"' not in item and '"B.CrtYd"' not in item:
                continue
            raw = [(float(p), float(q)) for p, q in re.findall(r"\((?:start|end|xy) ([-\d.]+) ([-\d.]+)\)", item)]
            pts += [(x + u * math.cos(a) + v * math.sin(a), y - u * math.sin(a) + v * math.cos(a)) for u, v in raw]
        if pts and "(pad " in b and "FPC-Tail_" not in b[:200]:
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            parts.append({"ref": ref, "face": face, "box": (min(xs), min(ys), max(xs), max(ys))})
    return stiff, parts


def inside(p, poly):
    """p inside or on the polygon (ray casting, with the edges counted in)."""
    x, y = p
    n, hit = len(poly), False
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        if abs((bx - ax) * (y - ay) - (by - ay) * (x - ax)) < EPS and min(ax, bx) - EPS <= x <= max(ax, bx) + EPS \
                and min(ay, by) - EPS <= y <= max(ay, by) + EPS:
            return True
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            hit = not hit
    return hit


def corners(b):
    return [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]


def overlap(b, poly):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    return min(b[2], max(xs)) - max(b[0], min(xs)) > EPS and min(b[3], max(ys)) - max(b[1], min(ys)) > EPS and (
        any(inside(c, poly) for c in corners(b)) or any(b[0] < p[0] < b[2] and b[1] < p[1] < b[3] for p in poly))


def keep_outs():
    """The anchors' keep-out circles (device frame) from the faceplate interface and hardware/anchor-stack.toml."""
    root = os.path.normpath(os.path.join(PROJECT, *[os.pardir] * 4))
    iface = tomllib.load(open(os.path.join(root, "interfaces", "faceplate", "interface.toml"), "rb"))
    stack = tomllib.load(open(os.path.join(PROJECT, os.pardir, "anchor-stack.toml"), "rb"))
    return [(x, y, stack["keep_out_radius_mm"]) for x, y in iface["mechanical"]["anchors"]["at_mm"]]


def areas():
    """The foot and the head, page frame (KiCad page = (100 + x, 100 - y))."""
    p = tomllib.load(open(os.path.join(PROJECT, "flex.toml"), "rb"))["pcb"]
    return [(100 + r[0] - EPS, 100 - r[3] - EPS, 100 + r[2] + EPS, 100 - r[1] + EPS) for r in (p["foot"], p["head"])]


def flex_outline():
    """The flex's outline polygon, page frame."""
    import build
    data = layout.mating.load()
    j = build.j5301()
    tip = (j[0] - 100.0, 100.0 - (j[1] + data["pcb"]["tail_tip_from_connector"]))
    g = layout.geometry(data, tip)
    return [(100.0 + x, 100.0 - y) for x, y in outline.polygon(g)]


def on_flex(box, edge):
    """The courtyard box clipped to the flex (page frame: y down, so the box is flipped to clip in the device frame)."""
    dev = [(x - 100.0, 100.0 - y) for x, y in edge]
    d = regions.clip(dev, (box[0] - 100.0, 100.0 - box[3], box[2] - 100.0, 100.0 - box[1]))
    return [(100.0 + x, 100.0 - y) for x, y in d]


class Stiffeners(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stiff, cls.parts = board()
        cls.edge = flex_outline()

    def test_every_part_sits_inside_one_stiffener(self):
        bad = [p["ref"] for p in self.parts
               if not any(all(inside(c, s["poly"]) for c in on_flex(p["box"], self.edge)) for s in self.stiff)]
        self.assertEqual(bad, [])

    def test_no_stiffener_under_a_part_on_its_own_face(self):
        bad = [(p["ref"], s["kind"]) for p in self.parts for s in self.stiff
               if s["face"] == p["face"] and overlap(p["box"], s["poly"])]
        self.assertEqual(bad, [])

    def test_the_fh12_are_stiffened_on_the_opposite_face(self):
        for ref in ("J301", "J302"):
            p = next(q for q in self.parts if q["ref"] == ref)
            self.assertTrue(any(s["face"] != p["face"] and s["kind"] in ("FR4", "Steel")
                                and all(inside(c, s["poly"]) for c in on_flex(p["box"], self.edge))
                                for s in self.stiff), ref)

    def test_stiffeners_only_in_the_foot_and_the_head(self):
        regions = areas()
        for s in self.stiff:
            self.assertTrue(any(all(r[0] <= x <= r[2] and r[1] <= y <= r[3] for x, y in s["poly"]) for r in regions),
                            s)

    def test_no_stiffener_inside_an_anchor_keep_out(self):
        for ax, ay, r in keep_outs():
            for s in self.stiff:
                d = min(math.hypot(x - 100.0 - ax, 100.0 - y - ay) for x, y in s["poly"])
                self.assertGreater(d, r, (ax, ay, s["kind"]))


if __name__ == "__main__":
    unittest.main()
