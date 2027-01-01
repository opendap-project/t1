#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""Where on the top wall the T1's antenna keeps its bandwidth and efficiency next to the large metal around it
(the board's ground, the display's frame, the battery), with NEC-2 (PyNEC).

    uv run --project board/studies/rf/antenna-placement python board/studies/rf/antenna-placement/placement.py

For each band and stand-in antenna (../antenna-metal) and each position and board-ground pullback of the sweep, it
retunes the stand-in to resonate at the band centre in place, then reports its radiation resistance, its Q, the
metal's ohmic loss and whether it still covers the band (Q at most the band's highest Q). It prints the matrix and
writes results/matrix.md (ignored by git). Single-threaded; run it niced.
"""

import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "antenna-metal"))
import study as stand  # noqa: E402  the stand-in antennas, the bands and q_max

OUT = os.path.join(HERE, "results", "matrix.md")
MM = 1e-3


def load():
    with open(os.path.join(HERE, "inputs.toml"), "rb") as f:
        return tomllib.load(f), stand.load()


def rect_segments(a, u, v, s):
    """Unit segments of a wire grid over a rectangle: corner a, edge vectors u and v (3-tuples, mm), cell about s."""
    nu = max(1, round(math.hypot(*u) / s))
    nv = max(1, round(math.hypot(*v) / s))

    def pt(i, j):
        return tuple(round(a[k] + u[k] * i / nu + v[k] * j / nv, 6) for k in range(3))

    segs = set()
    for j in range(nv + 1):
        for i in range(nu):
            segs.add(tuple(sorted((pt(i, j), pt(i + 1, j)))))
    for i in range(nu + 1):
        for j in range(nv):
            segs.add(tuple(sorted((pt(i, j), pt(i, j + 1)))))
    return segs


def metal_segments(inp, pullback_mm):
    """Every plate and box as [(segments, conductivity, wire radius)], segments unique so shared edges appear once."""
    out = []
    for p in inp.get("plate", []):
        (x0, x1), (y0, y1), z = p["x_mm"], p["y_mm"], p["z_mm"]
        if p.get("pullback"):
            y1 -= pullback_mm
        s = p["spacing_mm"]
        out.append((rect_segments((x0, y0, z), (x1 - x0, 0, 0), (0, y1 - y0, 0), s),
                    p["conductivity_s_per_m"], s / (2 * math.pi)))
    for b in inp.get("box", []):
        (x0, x1), (y0, y1), (z0, z1) = b["x_mm"], b["y_mm"], b["z_mm"]
        s = b["spacing_mm"]
        dx, dy, dz = (x1 - x0, 0, 0), (0, y1 - y0, 0), (0, 0, z1 - z0)
        segs = set()
        for a, u, v in [((x0, y0, z0), dx, dy), ((x0, y0, z1), dx, dy), ((x0, y0, z0), dx, dz),
                        ((x0, y1, z0), dx, dz), ((x0, y0, z0), dy, dz), ((x1, y0, z0), dy, dz)]:
            segs |= rect_segments(a, u, v, s)
        out.append((segs, b["conductivity_s_per_m"], s / (2 * math.pi)))
    return out


def antenna_segments(kind, p, pos, inp, ainp):
    """The stand-in antenna on the wall at pos (x, z centre): its feed segment and its wires, [(p1, p2, n)] in mm."""
    xc, zc = pos
    y = inp["antenna"]["plane_y_mm"]
    g = ainp["antenna"]["feed_gap_mm"] / 2
    dl = ainp["antenna"]["segment_mm"]
    wires = [((xc - g, y, zc), (xc + g, y, zc), 1)]
    for path in stand.antenna_paths(kind, p, ainp):
        for (xa, za), (xb, zb) in zip(path, path[1:]):
            n = round(math.hypot(xb - xa, zb - za) / dl)
            if n:
                wires.append(((xc + xa, y, zc + za), (xc + xb, y, zc + zb), n))
    return wires


def solve(f, kind, p, pos, pullback, inp, ainp, metal=True, pattern=False):
    """Input impedance (and the ohmic efficiency with pattern=True: the antenna itself is lossless)."""
    from PyNEC import nec_context
    c = nec_context()
    c.set_extended_thin_wire_kernel(True)
    geo = c.get_geometry()
    r = ainp["antenna"]["strip_width_mm"] / 4 * MM
    tag, seg = 1, 0
    for a, b, n in antenna_segments(kind, p, pos, inp, ainp):
        geo.wire(tag, n, *(v * MM for v in a), *(v * MM for v in b), r, 1.0, 1.0)
        tag, seg = tag + 1, seg + n
    loads, radii = [], []
    if metal:
        for segs, sigma, rw in metal_segments(inp, pullback):
            radii.append(rw)
            first = seg + 1
            for a, b in sorted(segs):
                geo.wire(tag, 1, *(v * MM for v in a), *(v * MM for v in b), rw * MM, 1.0, 1.0)
                tag, seg = tag + 1, seg + 1
            loads.append((first, seg, sigma))
    c.geometry_complete(0)
    for first, last, sigma in loads:
        c.ld_card(5, 0, first, last, sigma, 0, 0)          # LD 5 over absolute segments first to last
    c.ex_card(0, 1, 1, 0, 1.0, 0, 0, 0, 0, 0)
    c.fr_card(0, 1, f, 0)
    c.xq_card(0)
    z = c.get_input_parameters(0).get_impedance()[0]
    if not pattern:
        return z, None
    # ohmic efficiency from the power budget: each lossy segment's skin-effect resistance per unit length for a round
    # wire (as LD 5 applies it) times its current; the grids' equal-area radius makes this an estimate
    sc = c.get_structure_currents(0)
    cur, length = sc.get_current(), sc.get_current_segment_length()
    loss = 0.0
    for (first, last, sigma), rw in zip(loads, radii):
        rs = math.sqrt(math.pi * f * 1e6 * 4e-7 * math.pi / sigma)
        loss += sum(0.5 * abs(cur[k - 1]) ** 2 * rs / (2 * math.pi * rw * MM) * length[k - 1]
                    for k in range(first, last + 1))
    return z, 1 - loss / (0.5 * (1.0 / z).real)


def tune(kind, pos, pullback, f0, inp, ainp, metal=True, iterations=16):
    """The stand-in's parameter that resonates at f0 in place (reactance zero, rising with length), or None."""
    lam = 299792.458 / f0
    lo, hi = (0.15 * lam, 0.60 * lam) if kind == "dipole" else (0.0, ainp["antenna"]["footprint_height_mm"]
                                                                  - ainp["antenna"]["strip_width_mm"])

    def x(p):
        return solve(f0, kind, p, pos, pullback, inp, ainp, metal)[0].imag

    if x(lo) > 0 or x(hi) < 0:
        return None
    for _ in range(iterations):
        mid = (lo + hi) / 2
        if x(mid) > 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def measure(kind, p, pos, pullback, f0, inp, ainp, metal=True):
    """Radiation resistance, Q (reactance slope, Yaghjian and Best) and total efficiency at f0."""
    df = f0 * 1e-3
    za = solve(f0 - df, kind, p, pos, pullback, inp, ainp, metal)[0]
    zb = solve(f0 + df, kind, p, pos, pullback, inp, ainp, metal)[0]
    z, eff = solve(f0, kind, p, pos, pullback, inp, ainp, metal, pattern=True)
    q = f0 / (2 * z.real) * (zb.imag - za.imag) / (2 * df)
    return z.real, q, eff


def board_distance(pos, pullback, kind, p, inp, ainp):
    """The distance (mm) from the antenna's edge nearest the board to the board ground's top edge."""
    plate = next(pl for pl in inp["plate"] if pl.get("pullback"))
    half = (p / 2 if kind == "meander" else 0.0) + ainp["antenna"]["strip_width_mm"] / 2
    dy = inp["antenna"]["plane_y_mm"] - (plate["y_mm"][1] - pullback)
    dz = plate["z_mm"] - (pos[1] + half)
    return math.hypot(dy, dz)


def run(inp, ainp, log=print):
    rows = []
    for band in ainp["band"]:
        f0 = band["centre_mhz"]
        qm = stand.q_max(band, inp["criteria"]["vswr"])
        q3 = stand.q_max(band, inp["criteria"]["reference_vswr"])
        for kind in band["standins"]:
            p0 = stand.tune(kind, ainp, f0)
            r0, q0, e0 = measure(kind, p0, (0.0, 0.0), 0.0, f0, inp, ainp, metal=False)
            rows.append({"band": band["name"], "kind": kind, "pos": None, "pullback": None, "p": p0, "r": r0,
                         "q": q0, "eff": e0, "qm": qm, "q3": q3, "q0": q0, "d": None, "verdict": "free space"})
            for zc in inp["sweep"]["z_centre_mm"]:
                for xc in inp["sweep"]["x_centre_mm"]:
                    for pb in inp["sweep"]["pullback_mm"]:
                        rows.append(dict(one(inp, ainp, band, kind, (xc, zc), pb, qm, p0), q3=q3, q0=q0))
                        log(fmt_row(rows[-1]))
    return rows


def one(inp, ainp, band, kind, pos, pb, qm, p0):
    f0 = band["centre_mhz"]
    p = tune(kind, pos, pb, f0, inp, ainp)
    row = {"band": band["name"], "kind": kind, "pos": pos, "pullback": pb, "p": p, "qm": qm}
    if p is None:
        row.update(r=None, q=None, eff=None, d=board_distance(pos, pb, kind, p0, inp, ainp), verdict="untunable")
        return row
    r, q, eff = measure(kind, p, pos, pb, f0, inp, ainp)
    loss = -10 * math.log10(max(eff, 1e-9))
    ok = q <= qm and loss <= inp["criteria"]["max_loss_db"]
    row.update(r=r, q=q, eff=eff, d=board_distance(pos, pb, kind, p, inp, ainp),
               verdict="covers the band" if ok else ("too narrow" if q > qm else "lossy"))
    return row


def fmt_row(r):
    where = "free space" if r["pos"] is None else "x %.1f, z %.1f, pullback %.1f" % (r["pos"][0], r["pos"][1],
                                                                                   r["pullback"])
    if r["p"] is None:
        standin = r["kind"]
    else:
        standin = ("dipole %.1f mm" % r["p"]) if r["kind"] == "dipole" else ("meander, teeth %.2f mm" % r["p"])
    d = "—" if r["d"] is None else "%.1f" % r["d"]
    if r["r"] is None:
        return "| %s | %s | %s | %s | — | — | — | — | %.1f / %.1f | %s |" % (r["band"], standin, where, d, r["qm"],
                                                                         r["q3"], r["verdict"])
    return "| %s | %s | %s | %s | %.1f | %.1f | x%.1f | %.2f | %.1f / %.1f | %s |" % (
        r["band"], standin, where, d, r["r"], r["q"], r["q"] / r["q0"], -10 * math.log10(max(r["eff"], 1e-9)),
        r["qm"], r["q3"], r["verdict"])


def render(inp, rows):
    out = ["<!-- @generated by placement.py; do not edit -->", "", "# Antenna placement on the top wall: results", "",
           "Each stand-in retuned to resonate at the band centre in place. Distance: the antenna's edge nearest the "
           "board to the board ground's top edge. Criteria (inputs.toml, UNVERIFIED design choices): Q in place at "
           "most the band's highest Q (VSWR %.1f; VSWR %.1f shown for reference) and ohmic loss within %.1f dB. The "
           "loss is an upper estimate (the 4 mm grid overestimates it; the Q converges)." % (
               inp["criteria"]["vswr"], inp["criteria"]["reference_vswr"], inp["criteria"]["max_loss_db"]), "",
           "| Band | Stand-in (tuned) | Position | Distance to the board ground (mm) | R (ohm) | Q | Q against free space "
           "| Loss (dB) | Band's highest Q (VSWR 2 / 3) | Verdict |", "|---|---|---|---|---|---|---|---|---|---|"]
    out += [fmt_row(r) for r in rows]
    return "\n".join(out) + "\n"


def main(argv):
    inp, ainp = load()
    rows = run(inp, ainp, log=lambda s: print(s, flush=True))
    text = render(inp, rows)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        f.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
