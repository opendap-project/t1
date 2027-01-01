#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check the board's SoC-to-LPDDR4X connection against the reference map (reference.toml).

Run with any Python 3.11 or later:

    python3 studies/layout/ddr-ballmap/check.py [board.kicad_pcb]

It reads the board's pads (ball and net of the SoC and the memory), names each ball from the libs symbols the board
pins (hardware/libsdir.py), and lists every net whose SoC function and memory pin are not a reference row, every
reference row the board lacks, and the second-rank rows left unused. Exit 1 when there is a mismatch or a missing
row.
"""

import os
import re
import sys
import tomllib
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD_DIR = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
BOARD = os.path.join(BOARD_DIR, "hardware", "main-board", "t1-main-board.kicad_pcb")
SOC = ("U1301", "rockchip.kicad_sym", "RK3566")
DRAM = ("U2101", "micron.kicad_sym", "MT53E1G32D2FW")


def symbol_pins(text, name):
    """Pin number to pin name of one symbol in a .kicad_sym text."""
    i = text.find('(symbol "%s' % name)
    if i < 0:
        raise SystemExit("ddr-ballmap: symbol %s not found" % name)
    j = text.find('\n\t(symbol "', i + 10)
    body = text[i:j if j > 0 else None]
    return {num: nm for nm, num in re.findall(r'\(pin \S+ \S+[\s\S]*?\(name "([^"]*)"[\s\S]*?\(number "([^"]*)"',
                                             body)}


def board_pads(text, refs):
    """{ref: {ball: net}} for the footprints named."""
    out = {r: {} for r in refs}
    for fp in re.split(r"\n\t\(footprint ", text)[1:]:
        ref = re.search(r'\(property "Reference" "([^"]+)"', fp)
        if not ref or ref.group(1) not in refs:
            continue
        for m in re.finditer(r'\(pad "([^"]+)"([\s\S]*?)(?=\n\t\t\(pad |\n\t\t\(model |\Z)', fp):
            net = re.search(r'\(net (?:\d+ )?"([^"]*)"\)', m.group(2))
            if net and net.group(1):
                out[ref.group(1)][m.group(1)] = net.group(1)
    return out


def soc_function(name):
    """The LPDDR4 function of an RK3566 pin name (its 'LPDDR4_' alternative, prefix dropped), else None."""
    for alt in name.split("/"):
        if alt.startswith("LPDDR4_"):
            return alt[len("LPDDR4_"):]
    return None


def compare(pads, soc_pins, dram_pins, ref):
    """Rows of (net, soc function, memory pin, verdict) and the reference rows the board lacks."""
    want = {r["soc"]: r["memory"].upper() for r in ref["row"]}
    soc, dram = SOC[0], DRAM[0]
    by_net = defaultdict(lambda: {"soc": [], "mem": []})
    for ball, net in pads[soc].items():
        f = soc_function(soc_pins.get(ball, ""))
        if f:
            by_net[net]["soc"].append(f)
    for ball, net in pads[dram].items():
        by_net[net]["mem"].append(dram_pins.get(ball, "?").upper())
    rows, seen = [], set()
    for net, d in sorted(by_net.items()):
        if not d["soc"] or not d["mem"]:
            continue
        for f in d["soc"]:
            seen.add(f)
            exp = want.get(f)
            got = sorted(set(d["mem"]))
            verdict = "match" if exp in got and len(got) == 1 else "mismatch"
            rows.append((net, f, "/".join(got), exp, verdict))
    missing = [f for f in want if f not in seen]
    unused = [f for f in missing if f in ref.get("second_rank", [])]
    return rows, [f for f in missing if f not in unused], unused


def run(board=BOARD, libs=None):
    if libs is None:
        sys.path.insert(0, os.path.join(BOARD_DIR, "hardware"))
        import libsdir
        libs = libsdir.kicad_dir()
    sym = os.path.join(libs, "symbols")
    with open(os.path.join(sym, SOC[1])) as f:
        soc_pins = symbol_pins(f.read(), SOC[2])
    with open(os.path.join(sym, DRAM[1])) as f:
        dram_pins = symbol_pins(f.read(), DRAM[2])
    with open(board) as f:
        pads = board_pads(f.read(), (SOC[0], DRAM[0]))
    with open(os.path.join(HERE, "reference.toml"), "rb") as f:
        ref = tomllib.load(f)
    return compare(pads, soc_pins, dram_pins, ref)


def main(argv):
    rows, missing, unused = run(argv[0] if argv else BOARD)
    bad = [r for r in rows if r[4] != "match"]
    print("ddr-ballmap: %d nets checked, %d match, %d mismatch, %d reference rows missing, %d second-rank unused (%s)"
          % (len(rows), len(rows) - len(bad), len(bad), len(missing), len(unused), ", ".join(unused) or "-"))
    for net, f, got, exp, _ in bad:
        print("  mismatch: %s: SoC %s goes to %s, reference %s" % (net, f, got, exp))
    for f in missing:
        print("  missing: SoC %s is not connected to the memory" % f)
    return 1 if bad or missing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
