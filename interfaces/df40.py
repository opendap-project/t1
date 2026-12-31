"""Which receptacle contact each header land meets, from the DF40 land patterns' geometry (the T1 HAT mount's
[mating], HAT flat cable spec §2 and §3).

The DF40 is not polarized (catalog Jan. 2025 p. 10 note 5), and Hirose's drawings number no contacts (catalog pp. 4, 10;
drawing EDC3-311351-00): the numbers are the libs land patterns', both with contact 1 at (-4.8, -row) in their own top
view, the odd contacts on row A at -y. A header and a receptacle meet face to face, so each sees the other mirrored:
with that numbering, header contact n never meets receptacle contact n. Which contact it meets follows from which row
of each part the cable body leaves over; a header land therefore carries the line of the receptacle contact it meets.

Rows: "A" (odd contacts, -y in the land pattern's own frame) or "B" (even, +y). Python 3.9 or later, standard library.
"""

from __future__ import annotations

PITCH = 0.4
FIRST_X = -4.8                      # contacts 1 and 2 (libs land patterns, DF40 catalog pp. 4, 10)
SIDE = {"A": -1, "B": 1}


def land(n):
    """(x, row sign) of contact n in its land pattern's own top view."""
    return round(FIRST_X + PITCH * ((n - 1) // 2), 4), (-1 if n % 2 else 1)


def contact_at(x, sign):
    col = round((x - FIRST_X) / PITCH)
    if not 0 <= col <= 24:
        raise ValueError(f"no DF40-50 land at x = {x}")
    return 2 * col + (1 if sign < 0 else 2)


def mate(header_body_row, receptacle_body_row, positions=50):
    """{header contact: receptacle contact} for a mated pair whose cable body leaves the header over
    header_body_row and the receptacle over receptacle_body_row (each in its own land pattern's frame)."""
    out = {}
    for n in range(1, positions + 1):
        x, s = land(n)
        x, s = -x, s                                   # seen from the receptacle: mirrored across the rows' axis
        if SIDE[header_body_row] != SIDE[receptacle_body_row]:
            x, s = -x, -s                              # turned 180 degrees so the body leaves over the given row
        out[n] = contact_at(x, s)
    return out


def named(map_name, positions=50):
    """The map a name in the interface data stands for: "row-swapped" (n + 1 for odd n, n - 1 for even n) or
    "end-swapped" (the other end of the same row)."""
    if map_name == "row-swapped":
        return {n: n + 1 if n % 2 else n - 1 for n in range(1, positions + 1)}
    if map_name == "end-swapped":
        return {n: positions + 1 - n - (1 if n % 2 else -1) for n in range(1, positions + 1)}
    raise ValueError(f"unknown mating map {map_name!r}")


def receptacle_row_for(header_body_row, wanted):
    """The receptacle row the cable must leave over so that the header meets the receptacle as `wanted`
    ({header contact: receptacle contact}); None if no orientation does."""
    for row in ("A", "B"):
        if mate(header_body_row, row) == wanted:
            return row
    return None


def board_end_from_pcb(pcb_text, ref, exit_toward_kicad_y):
    """The mating at a receptacle drawn on a board's back face, computed in the board's own front view from the
    pads KiCad stores for it (absolute, already flipped), for a header on the cable's L1 facing that back face.

    The header's top view looks the same way as the board's front view, so the header is drawn unmirrored there:
    rotation 0 when its body (+y in the header's frame) runs toward +y in KiCad's frame, 180 degrees otherwise.
    Returns ({header contact: receptacle contact}, the receptacle row the body leaves over)."""
    import re  # noqa: PLC0415

    at = pcb_text.find(f'"Reference" "{ref}"')
    if at < 0:
        raise ValueError(f"{ref} is not on the board")
    start = pcb_text.rfind("\n\t(footprint ", 0, at)
    end = pcb_text.find("\n\t(footprint ", at)
    block = pcb_text[start:end if end > 0 else len(pcb_text)]
    if '(layer "B.Cu")' not in block[:400]:
        raise ValueError(f"{ref} is not on the back face")
    pads = {int(m.group(1)): (float(m.group(2)), float(m.group(3)))
            for m in re.finditer(r'\(pad "(\d+)" \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+)\)', block)}
    rot = 1 if exit_toward_kicad_y > 0 else -1
    out = {}
    for n in range(1, 51):
        x, s = land(n)
        hx, hy = rot * x, rot * s * 1.355
        out[n] = min(pads, key=lambda k: (pads[k][0] - hx) ** 2 + (pads[k][1] - hy) ** 2)
    row_a_y = sum(pads[n][1] for n in range(3, 49, 2)) / 23
    body_row = "A" if (row_a_y > 0) == (exit_toward_kicad_y > 0) else "B"
    return out, body_row


def pcb_pad_nets(pcb_text, ref):
    """{contact: net name} of a footprint in a .kicad_pcb's text."""
    import re  # noqa: PLC0415

    at = pcb_text.find(f'"Reference" "{ref}"')
    if at < 0:
        raise ValueError(f"{ref} is not on the board")
    block = pcb_text[pcb_text.rfind("\n\t(footprint ", 0, at):]
    end = block.find("\n\t(footprint ", 1)
    block = block[:end if end > 0 else len(block)]
    out = {}
    for m in re.finditer(r'\(pad "(\d+)" .*?\n\t\t\)', block, re.S):
        net = re.search(r'\(net (?:\d+ )?"([^"]*)"', m.group(0))
        out[int(m.group(1))] = net.group(1) if net else ""
    return out
