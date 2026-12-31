"""Which board contact each tail finger meets at the FH35C, from the geometry (spec §2.3, contact numbering).

The tail's fingers are the libs tail footprint's (`FPC-Tail_Hirose_FH35C-51S_P0.3mm`, generator data
`kicad/generator/tails/hirose/FPC-Tail_Hirose_FH35C-51S_P0.3mm.toml`): seen from the contact face, tip at y = 0 and
the tail running toward +y, the 26 odd fingers nearest the tip from x = +7.5 and the 25 even fingers behind them from
x = +7.2, 0.6 mm apart within a row. The board's contacts are the J5301 pads the main board's PCB holds (the libs land
pattern: odd contacts on the 26-land row, contact 1 at its +x end; UNVERIFIED until Hirose's drawing for approval).

The tail enters the connector from its fitting side (flex.toml) with its contact face toward the display or toward the
board. Seen from the display (the board's front view, KiCad's frame), a tail facing the display is drawn as its
footprint, one facing the board mirrored. Python 3.9 or later, standard library only.
"""

from __future__ import annotations

import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)

PITCH = 0.6
FRONT = (7.5, 0.475)        # contact 1: x of the first odd finger, y of the odd row's centre (libs tail data)
BACK = (7.2, 1.475)         # contact 2: the even row


def load(path=None):
    try:
        import tomllib  # noqa: PLC0415
    except ImportError:                       # KiCad's Python 3.9
        import tomli as tomllib  # noqa: PLC0415
    with open(path or os.path.join(PROJECT, "flex.toml"), "rb") as fh:
        return tomllib.load(fh)


def tail_fingers():
    """{contact: (x, y)} of the libs tail footprint, seen from its contact face."""
    out = {}
    for n in range(1, 52):
        x0, y = FRONT if n % 2 else BACK
        out[n] = (round(x0 - PITCH * ((n - 1) // 2), 4), y)
    return out


def board_pads(pcb_text, ref):
    """{contact: (x, y)} of a front-side footprint's numbered pads, absolute, as the PCB stores them."""
    at = pcb_text.find('"Reference" "%s"' % ref)
    if at < 0:
        raise ValueError("%s is not on the board" % ref)
    start = pcb_text.rfind("\n\t(footprint ", 0, at)
    end = pcb_text.find("\n\t(footprint ", at)
    block = pcb_text[start:end if end > 0 else len(pcb_text)]
    if '(layer "F.Cu")' not in block[:400]:
        raise ValueError("%s is not on the front face" % ref)
    fx, fy = (float(v) for v in re.search(r"\n\t\t\(at ([-\d.]+) ([-\d.]+)", block).groups())
    pads = {}
    for m in re.finditer(r'\(pad "(\w*)" \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+)', block):
        key = int(m.group(1)) if m.group(1).isdigit() else "MP"
        pads.setdefault(key, []).append((float(m.group(2)), float(m.group(3))))
    rot = re.search(r"\n\t\t\(at [-\d.]+ [-\d.]+ ([-\d.]+)\)", block)
    if rot and float(rot.group(1)) % 360:
        raise ValueError("%s is rotated: the mating here assumes rotation 0" % ref)
    return {k: [(fx + x, fy + y) for x, y in v] for k, v in pads.items()}


def fitting_side(pcb_text, data):
    """+1 or -1: the side (KiCad y) of the connector's body centre where its metal fittings sit."""
    pads = board_pads(pcb_text, data["connector"]["board_ref"])
    cy = sum(p[0][1] for k, p in pads.items() if k != "MP") / 51
    fy = sum(y for _, y in pads["MP"]) / len(pads["MP"])
    return 1 if fy > cy else -1


def board_mating(pcb_text, data):
    """{tail contact: board contact} with the tail entering as flex.toml says."""
    c = data["connector"]
    pads = {k: v[0] for k, v in board_pads(pcb_text, c["board_ref"]).items() if k != "MP"}
    cx = sum(x for x, _ in pads.values()) / len(pads)
    mirror = -1 if c["contacts_face"] == "board" else 1
    if c["entry_toward_kicad_y"] < 0:              # entering from -y: the tail turned 180 degrees
        mirror = -mirror
    rows = {}                                       # board contacts by row (odd / even), by x
    for k, (x, _) in pads.items():
        rows.setdefault(k % 2, []).append((x, k))
    out = {}
    for n, (x, _) in tail_fingers().items():
        bx = cx + mirror * x
        x_, k = min(rows[n % 2], key=lambda r: abs(r[0] - bx))
        if abs(x_ - bx) > 0.05:
            raise ValueError("tail contact %d meets no board contact (%.3f)" % (n, bx))
        out[n] = k
    return out
