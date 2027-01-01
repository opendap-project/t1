#!/usr/bin/env python3
"""The T1 main board's test coverage: tools' `odw pcb probe` on `../probe.toml`, from the tools the board pins.

Usage:
    python3 hardware/main-board/pcb/probe.py [--check]

Runs `electronics/bin/odw-pcb probe --json` of the tools checkout at board/component.toml's tag
(hardware/consumes.py) and writes `t1-main-board-probe.csv`: one row per net, covered by the assembled board's
flying probe (its targets) or by the functional bring-up test (why the probe has no target on it: the
BGA-to-BGA and connector signals, ADR 0028). `--check` writes nothing and fails when the file is not current
(the pre-commit hook), so a net that loses its probe target, or a new one without it, shows in the diff.
Exit status: 0 current or written, 1 stale, 2 the probe did not run.
"""

from __future__ import annotations

import csv
import io
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.dirname(HERE)
CONFIG = os.path.join(BOARD, "probe.toml")
PCB = os.path.join(BOARD, "t1-main-board.kicad_pcb")
OUT = os.path.join(BOARD, "t1-main-board-probe.csv")
sys.path.insert(0, os.path.join(HERE, "..", ".."))


def command(tools):
    """odw pcb probe's command line on the board with probe.toml."""
    return [os.path.join(tools, "electronics", "bin", "odw-pcb"), "probe", "--json", "--config", CONFIG, PCB]


def table(result):
    """The coverage CSV from odw pcb probe's JSON: net, coverage (probe | functional), targets or why."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["net", "coverage", "targets", "why"])
    for r in sorted(result["rows"], key=lambda r: r["net"]):
        if r["state"] == "pass":
            w.writerow([r["net"], "probe", " ".join(r["targets"]), ""])
        else:
            w.writerow([r["net"], "functional", "", r["why"]])
    return buf.getvalue()


def main(argv):
    import consumes  # board/hardware: the pinned checkouts
    r = subprocess.run(command(consumes.dir("tools")), capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode not in (0, 1) or not r.stdout.strip():
        sys.stderr.write(r.stderr)
        return 2
    text = table(json.loads(r.stdout))
    old = open(OUT, encoding="utf-8").read() if os.path.isfile(OUT) else ""
    if "--check" in argv:
        if text != old:
            sys.stderr.write("probe: %s is not current (run python3 board/hardware/main-board/pcb/probe.py)\n" % OUT)
            return 1
        return 0
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
