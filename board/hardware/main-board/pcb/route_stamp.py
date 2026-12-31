#!/usr/bin/env python3
"""Stamp route/route.json with the placement it was routed against, part by part (route_scope.py).

    route_stamp.py [BOARD]

Reads every footprint of BOARD (default: the main board) with KiCad's Python and writes route.json's
placement_scope: each part within reach of the route's copper with its signature. The build (build.py) checks the
board against it, so a placement change away from the route keeps the route and one under it stops the build.
Run it after writing route data (the escape transplant, an odw route run or merge), on the board routed against.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import kicadcli  # noqa: E402  board/hardware: KiCad.app
import route_scope  # noqa: E402

PROJECT = os.path.abspath(os.path.join(HERE, ".."))
PCB = os.path.join(PROJECT, "t1-main-board.kicad_pcb")
ROUTE = os.path.join(PROJECT, "route", "route.json")
KICAD_PY = os.environ.get("KICAD_PY", kicadcli.app() + "/Contents/Frameworks/Python.framework/Versions/Current/bin/python3")


def read_parts(board):
    """Every footprint of board as route_scope parts (route_scope_read.py with KiCad's Python)."""
    fd, path = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    try:
        subprocess.run([KICAD_PY, os.path.join(HERE, "route_scope_read.py"), board, path], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return route_scope.load_parts(path)
    finally:
        os.remove(path)


def main():
    board = sys.argv[1] if len(sys.argv) > 1 else PCB
    with open(ROUTE) as fh:
        route = json.load(fh)
    route.pop("placement_digest", None)
    route["placement_scope"] = route_scope.scope(read_parts(board), route)
    with open(ROUTE, "w") as fh:
        json.dump(route, fh, indent=1)
        fh.write("\n")
    print("route data stamped: %d parts within %.1f mm of the route" % (
        len(route["placement_scope"]["parts"]), route["placement_scope"]["margin_mm"]))


if __name__ == "__main__":
    main()
