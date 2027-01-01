#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""How much a small metal part near the T1's antenna detunes it and costs it efficiency (NEC-2, PyNEC).

    uv run --project board/studies/rf/antenna-metal python board/studies/rf/antenna-metal/study.py [--check]

For each band of inputs.toml it tunes a half-wave strip dipole to resonance at the band centre (the stand-in for
the antenna, inputs.toml), then places the anchor screw and its captive nut at each gap and position of the sweep
and reports the resonance shift, the radiation efficiency, the mismatch against the unperturbed match and the
total efficiency change, with a verdict against the criteria. It prints the matrix and writes results/matrix.md
(ignored by git).
"""

import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "matrix.md")
MM = 1e-3


def load():
    with open(os.path.join(HERE, "inputs.toml"), "rb") as f:
        return tomllib.load(f)


def metal_wires(inp, gap_mm, x_mm):
    """The screw (a wire along z) and the nut (a square loop round it, flats on x/y) as NEC wires:
    [(x1, y1, z1, x2, y2, z2, radius, segments)] in metres. The antenna lies on y = 0; the metal sits on y < 0."""
    m = inp["metal"]
    rs = m["screw_diameter_mm"] / 2
    yc = -(gap_mm + rs)                                   # screw axis
    h = m["screw_length_mm"]
    wires = [(x_mm, yc, -h / 2, x_mm, yc, h / 2, rs, 3)]
    half = m["nut_across_flats_mm"] / 2                   # outer flat, 1 mm beyond the screw's surface for M2
    rn = m["nut_height_mm"] / 2
    c = half - rn                                          # loop centre line, so its outer face is the flat
    z = h / 2 - rn
    corners = [(x_mm - c, yc - c), (x_mm + c, yc - c), (x_mm + c, yc + c), (x_mm - c, yc + c)]
    for (xa, ya), (xb, yb) in zip(corners, corners[1:] + corners[:1]):
        wires.append((xa, ya, z, xb, yb, z, rn, 2))
    return [tuple(v * MM if i < 7 else v for i, v in enumerate(w)) for w in wires]


def polyline_arm(points, sign):
    """One arm of a symmetric antenna: the polyline (x, z) in mm mirrored to x < 0 when sign is -1."""
    return [(sign * x, z) for x, z in points]


def antenna_paths(kind, p, inp):
    """The antenna as polylines in the y = 0 plane (x along the wall, z across it), mm; p is the tuning parameter:
    the full length of a straight dipole, or the tooth height of a meander dipole in the Molex footprint."""
    a = inp["antenna"]
    g = a["feed_gap_mm"] / 2
    if kind == "dipole":
        arm = [(g, 0.0), (p / 2, 0.0)]
    else:
        ext, start, n = a["footprint_length_mm"] / 2, a["meander_start_mm"], a["meander_teeth"]
        pitch = (ext - start) / (2 * n)
        arm = [(g, 0.0), (start, 0.0)]
        x = start
        for _ in range(n):
            arm += [(x, p / 2), (x + pitch, p / 2), (x + pitch, -p / 2), (x + 2 * pitch, -p / 2)]
            x += 2 * pitch
        arm += [(ext, 0.0)]
    return [polyline_arm(arm, 1), polyline_arm(arm, -1)]


def half_extent(kind, p, inp):
    return p / 2 if kind == "dipole" else inp["antenna"]["footprint_length_mm"] / 2


def solve(freq_mhz, kind, p, inp, metal=(), pattern=False):
    """Input impedance at the antenna's feed (and the radiation efficiency with pattern=True)."""
    from PyNEC import nec_context
    a = inp["antenna"]
    r = a["strip_width_mm"] / 4 * MM
    dl = a["segment_mm"]
    c = nec_context()
    c.set_extended_thin_wire_kernel(True)
    geo = c.get_geometry()
    g = a["feed_gap_mm"] / 2
    geo.wire(1, 1, -g * MM, 0, 0, g * MM, 0, 0, r, 1.0, 1.0)        # the feed segment
    tag = 2
    for path in antenna_paths(kind, p, inp):
        for (x1, z1), (x2, z2) in zip(path, path[1:]):
            n = max(1, round(math.hypot(x2 - x1, z2 - z1) / dl))
            if math.hypot(x2 - x1, z2 - z1) > 1e-9:
                geo.wire(tag, n, x1 * MM, 0, z1 * MM, x2 * MM, 0, z2 * MM, r, 1.0, 1.0)
                tag += 1
    first_metal = tag
    for (x1, y1, z1, x2, y2, z2, rm, n) in metal:
        geo.wire(tag, n, x1, y1, z1, x2, y2, z2, rm, 1.0, 1.0)
        tag += 1
    c.geometry_complete(0)
    for k in range(first_metal, tag):
        c.ld_card(5, k, 0, 0, inp["metal"]["conductivity_s_per_m"], 0, 0)
    c.ex_card(0, 1, 1, 0, 1.0, 0, 0, 0, 0, 0)
    c.fr_card(0, 1, freq_mhz, 0)
    c.xq_card(0)
    z = c.get_input_parameters(0).get_impedance()[0]
    if not pattern:
        return z, None
    # radiation efficiency from the power budget: the metal's ohmic loss (the skin-effect resistance per unit length
    # NEC's LD 5 applies to a round wire) against the input power; the antenna itself is lossless, so the change is
    # the metal's
    sc = c.get_structure_currents(0)
    radius = {k: w[6] for k, w in enumerate(metal, start=first_metal)}
    rs = math.sqrt(math.pi * freq_mhz * 1e6 * 4e-7 * math.pi / inp["metal"]["conductivity_s_per_m"])
    loss = sum(0.5 * abs(i) ** 2 * rs / (2 * math.pi * radius[t]) * d
               for i, t, d in zip(sc.get_current(), sc.get_current_segment_tag(), sc.get_current_segment_length())
               if t in radius)
    p_in = 0.5 * (1.0 / z).real                              # 1 V source: P = |V|^2 Re(Y) / 2
    return z, 1 - loss / p_in


def resonance(kind, p, inp, metal, f0, span=0.12, steps=48):
    """The frequency where the input reactance crosses zero upward near f0 (linear interpolation), MHz."""
    fs = [f0 * (1 - span + 2 * span * k / steps) for k in range(steps + 1)]
    xs = [solve(f, kind, p, inp, metal)[0].imag for f in fs]
    for (fa, xa), (fb, xb) in zip(zip(fs, xs), zip(fs[1:], xs[1:])):
        if xa <= 0 <= xb:
            return fa + (fb - fa) * (0 - xa) / (xb - xa)
    return None


def tune(kind, inp, f0):
    """The tuning parameter (mm) that puts the antenna's first resonance at f0, by bisection on the reactance: the
    reactance at f0 rises with the electrical length."""
    if kind == "dipole":
        lo, hi = 0.40 * 299792.458 / f0, 0.52 * 299792.458 / f0
    else:
        lo, hi = 0.0, inp["antenna"]["footprint_height_mm"] - inp["antenna"]["strip_width_mm"]
    if (solve(f0, kind, lo, inp)[0].imag > 0) or (solve(f0, kind, hi, inp)[0].imag < 0):
        raise SystemExit(f"{kind} cannot resonate at {f0} MHz in its range")
    for _ in range(40):
        mid = (lo + hi) / 2
        if solve(f0, kind, mid, inp)[0].imag > 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def q_factor(kind, p, inp, f0):
    """The antenna's radiation Q at resonance from its reactance slope, Q = f0 / (2 R) dX/df (Yaghjian and Best)."""
    df = f0 * 1e-3
    za, zb = solve(f0 - df, kind, p, inp)[0], solve(f0 + df, kind, p, inp)[0]
    r = solve(f0, kind, p, inp)[0].real
    return f0 / (2 * r) * (zb.imag - za.imag) / (2 * df)


def mismatch_db(z, zref):
    """The mismatch loss (dB, >= 0) of load z from a source conjugate-matched to zref (source impedance zref*):
    |G| = |z - zref| / |z + zref*|."""
    g = abs((z - zref) / (z + zref.conjugate()))
    return -10 * math.log10(max(1e-12, 1 - g * g))


def q_max(band, vswr):
    """The highest Q a single-resonance antenna can have and still cover the band within vswr (Yaghjian and Best:
    fractional bandwidth = (s - 1) / (Q sqrt(s))): the upper bound on the real antenna's Q."""
    return band["centre_mhz"] * (vswr - 1) / (2 * band["half_width_mhz"] * math.sqrt(vswr))


def scaled(shift_mhz, q, f0, q_assumed):
    """The shift scaled to an antenna of Q q_assumed (a small disturbance moves the resonance in proportion to Q) and
    the mismatch loss (dB) it costs without retuning, for a series-resonant antenna: x = 2 Q df / f0,
    loss = 10 log10(1 + x^2 / 4)."""
    s = shift_mhz * q_assumed / q
    x = 2 * q_assumed * s / f0
    return s, 10 * math.log10(1 + x * x / 4)


def verdict(shift_mhz, half_width_mhz, drop_db, crit):
    ok = abs(shift_mhz) <= crit["max_shift_of_half_width"] * half_width_mhz and drop_db <= crit["max_efficiency_drop_db"]
    return "negligible" if ok else "significant"


def run(inp):
    rows = []
    for band in inp["band"]:
        f0 = band["centre_mhz"]
        for kind in band["standins"]:
            p = tune(kind, inp, f0)
            z0, e0 = solve(f0, kind, p, inp, pattern=True)
            ext = half_extent(kind, p, inp)
            q = q_factor(kind, p, inp, f0)
            qm = q_max(band, inp["criteria"]["vswr"])
            for gap in inp["sweep"]["gap_mm"]:
                worst = None
                for t in inp["sweep"]["along"]:
                    metal = metal_wires(inp, gap, t * ext)
                    fr = resonance(kind, p, inp, metal, f0)
                    z, e = solve(f0, kind, p, inp, metal, pattern=True)
                    shift = (fr - f0) if fr else float("inf")
                    mis = mismatch_db(z, z0)
                    drop = 10 * math.log10(e0 / e) + mis
                    s_q, loss_q = scaled(shift, q, f0, qm)
                    cand = {"s_q": s_q, "loss_q": loss_q, "qm": qm, "band": band["name"], "kind": kind, "p": p, "q": q, "gap": gap, "along": t, "shift": shift,
                            "eff_db": 10 * math.log10(e / e0), "mismatch": mis, "drop": drop,
                            "verdict": verdict(shift, band["half_width_mhz"], drop, inp["criteria"])}
                    score = abs(cand["shift"]) / band["half_width_mhz"] + cand["drop"]
                    if worst is None or score > worst[0]:
                        worst = (score, cand)
                rows.append(worst[1])
    return rows


def limit(rows, band):
    """The smallest gap from which every larger gap in the sweep is negligible for band, or None."""
    gaps = sorted((r["gap"], r["verdict"]) for r in rows if r["band"] == band and r["verdict"] != "skip")
    gaps = [(g, "negligible" if all(v == "negligible" for gg, v in gaps if gg == g) else "significant")
            for g in sorted({g for g, _ in gaps})]
    ok = None
    for gap, v in reversed(gaps):
        if v != "negligible":
            break
        ok = gap
    return ok


def render(inp, rows):
    crit = inp["criteria"]
    out = ["<!-- @generated by study.py; do not edit -->", "", "# Metal near the antenna: results", "",
           "Worst position along the antenna for each gap (screw surface to the antenna's plane; the nut is 1 mm "
           "closer). Criteria: resonance shift within %.0f %% of the band's half width and total efficiency drop "
           "within %.1f dB (inputs.toml, UNVERIFIED design choices). Stand-in antenna: a resonant half-wave strip "
           "dipole per band, a lower bound on the real antenna's detuning." % (crit["max_shift_of_half_width"] * 100,
                                                                              crit["max_efficiency_drop_db"]), "",
           "| Band | Stand-in | Screw gap (mm) | Nut gap (mm) | Worst position | Resonance shift (MHz) | "
           "Radiation efficiency (dB) | Mismatch (dB) | Total drop (dB) | Verdict | At the band's highest Q: Q, shift (MHz), loss untuned (dB) |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        standin = ("dipole, %.1f mm long" % r["p"]) if r["kind"] == "dipole" else ("meander, teeth %.2f mm" % r["p"])
        standin += ", Q %.1f" % r["q"]
        out.append("| %s | %s | %.1f | %.1f | %.0f %% of the half length | %+.1f | %+.2f | %.2f | %.2f | %s | %.1f, %+.0f, %.2f |" % (
            r["band"], standin, r["gap"], r["gap"] - 1.0, r["along"] * 100, r["shift"], r["eff_db"],
            r["mismatch"], r["drop"], r["verdict"], r["qm"], r["s_q"], r["loss_q"]))
    out.append("")
    for band in inp["band"]:
        g = limit(rows, band["name"])
        out.append("- **%s:** negligible from a screw gap of %s." % (
            band["name"], "%.1f mm (nut %.1f mm)" % (g, g - 1.0) if g is not None else "none in the sweep"))
    return "\n".join(out) + "\n"


def main(argv):
    inp = load()
    text = render(inp, run(inp))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        f.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
