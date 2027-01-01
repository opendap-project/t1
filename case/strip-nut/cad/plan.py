"""The strip nut's plan: its features, in its own frame, from nut.toml (the case core's FreeCAD writer builds them).

    plan(*inputs()) -> {"features": [...]}
"""
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DATA = os.path.join(REPO, "case", "strip-nut", "nut.toml")
sys.path.insert(0, os.path.join(REPO, "case", "cad"))
import sheet  # noqa: E402  (resolve: "file#dotted.key")


def inputs():
    with open(DATA, "rb") as fh:
        n = tomllib.load(fh)
    return n, sheet.resolve(n["plate"]["size_from"]), sheet.resolve(n["plate"]["thickness_from"])


def plan(n, size, thick):
    h = size / 2
    return {"features": [
        {"id": "plate", "op": "add", "kind": "box", "box": [-h, -h, h, h], "z": [0.0, thick]},
        {"id": "thread", "op": "cut", "kind": "cyl", "at": [0.0, 0.0], "r": n["thread"]["tap_drill_mm"] / 2,
         "z": [0.0, thick]},
    ], "size": size, "thickness": thick}
