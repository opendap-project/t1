"""Placement checks the DRC does not make (pure Python): courtyard overlaps among fixed parts,
height zones (PCB-Z-01 to Z-04, PCB-Z-10, PCB-L-05), zone membership (PCB-S-16), hole rings (PCB-H-01, H-05)
and edge clearance (PCB-B-01) for every placed part, and a flying-probe target on every rail
(PCB-T-02, `probe_targets`). Each finding names its rule."""

from __future__ import annotations

import re

import geometry as g
import zones as zmod


def _inside(r, rects, tol=1e-6):
    """True when r is covered by the union of rects (sampled on a 0.05 mm lattice of r's area)."""
    x0, y0, x1, y1 = r
    nx = max(2, int((x1 - x0) / 0.05) + 1)
    ny = max(2, int((y1 - y0) / 0.05) + 1)
    for i in range(nx):
        x = x0 + (x1 - x0) * i / (nx - 1)
        x = min(max(x, x0 + tol), x1 - tol)
        for j in range(ny):
            y = y0 + (y1 - y0) * j / (ny - 1)
            y = min(max(y, y0 + tol), y1 - tol)
            if not any(q[0] - tol <= x <= q[2] + tol and q[1] - tol <= y <= q[3] + tol for q in rects):
                return False
    return True


def height_limit(side, rect):
    """Lowest height limit over a rectangle on one side."""
    if side == "F":
        return g.H_FRONT_DISPLAY if zmod.intersect(rect, g.DISP) else g.H_FRONT_OUTSIDE
    if zmod.intersect(rect, g.POCKET):
        return g.H_BACK_POCKET
    if zmod.intersect(rect, g.SPEAKER_CHAMBER):
        return g.H_BACK_CHAMBER
    return g.H_BACK_BAND


def run(placed, heights, zone_rects, exempt_zone=(), window_parts=(), lids=()):
    """placed: ref -> dict(side, zone, rect). Returns a list of (rule, ref, detail)."""
    out = []
    by_side = {"F": [], "B": []}
    for ref, p in placed.items():
        by_side[p["side"]].append((ref, p["rect"]))
    for s, items in by_side.items():
        items.sort(key=lambda t: t[1][0])
        for i, (ra, a) in enumerate(items):
            for rb, b in items[i + 1:]:
                if b[0] >= a[2] - 1e-6:
                    break
                ov = zmod.intersect(a, b)
                if ov and (ov[2] - ov[0]) > 1e-4 and (ov[3] - ov[1]) > 1e-4:
                    out.append(("courtyard overlap", ra, "%s on %s" % (rb, s)))
    pads_by_side = {"F": [], "B": []}
    for ref, p in placed.items():
        pads_by_side[p["side"]] += [(ref, q) for q in p.get("pads", ())]
    for ref, p in placed.items():      # filled thermal vias against the other side's pads (decision 21)
        other = "B" if p["side"] == "F" else "F"
        hit = sorted({rb for v in p.get("vias", ()) for rb, q in pads_by_side[other]
                      if (lambda ov: ov and (ov[2] - ov[0]) > 1e-4 and (ov[3] - ov[1]) > 1e-4)(zmod.intersect(v, q))})
        if hit:
            out.append(("PCB-V-01 thermal via to a pad", ref, "%s on %s" % (", ".join(hit), other)))
    for ref, p in placed.items():      # through holes against the other side's courtyards
        other = "B" if p["side"] == "F" else "F"
        for hr in p.get("holes", ()):
            for rb, b in by_side[other]:
                ov = zmod.intersect(hr, b)
                if ov and (ov[2] - ov[0]) > 1e-4 and (ov[3] - ov[1]) > 1e-4:
                    out.append(("through hole under a part", ref, "%s on %s" % (rb, other)))
                    break
    for ref, p in placed.items():
        r, s, h = p["rect"], p["side"], heights[ref]
        lim = height_limit(s, r)
        if ref in window_parts and s == "B":
            lim = g.H_CONTACT_WINDOW
        lid = [mh for ls, inside, mh in lids if ls == s and "#" not in ref and zmod.intersect(r, inside)]
        if lid and h is not None and h > min(lid) + 1e-9:
            out.append(("PCB-Z-01 (shield lid)", ref, "%.2f mm under a shield lid that allows %.2f mm" % (h, min(lid))))
        if h is not None and h > lim + 1e-9:
            if s == "F":
                rule = "PCB-Z-03" if lim == g.H_FRONT_DISPLAY else "PCB-Z-04"
            elif ref in window_parts:
                rule = "PCB-L-05"
            elif zmod.intersect(r, g.POCKET):
                rule = "PCB-Z-01"
            elif zmod.intersect(r, g.SPEAKER_CHAMBER):
                rule = "PCB-Z-10"
            else:
                rule = "PCB-Z-02"
            out.append((rule, ref, "%.2f mm over a %.1f mm limit" % (h, lim)))
        if s == "F" and lim == g.H_FRONT_OUTSIDE and h > g.H_FRONT_DISPLAY:
            out.append(("PCB-Z-04 (UNVERIFIED value)", ref, "%.2f mm outside the display, on PCB-Z-04's 6.8 mm" % h))
        zs = p.get("zones") or (p["zone"],)
        if p["zone"] and ref not in exempt_zone and not _inside(r, [q for z in zs for q in zone_rects[z][s]]):
            out.append(("PCB-S-16 zone", ref, "courtyard leaves zone %s on %s" % ("/".join(zs), s)))
        for i, (hx, hy) in enumerate(g.HOLES):
            ring_add = g.H05_MLCC if ref.startswith("C") else g.h01_ring(i)
            rr = g.HOLE_D / 2 + ring_add
            dx = max(r[0] - hx, 0, hx - r[2])
            dy = max(r[1] - hy, 0, hy - r[3])
            if (dx * dx + dy * dy) ** 0.5 < rr - 1e-6:
                out.append(("PCB-H-05" if ref.startswith("C") else "PCB-H-01", ref, "courtyard within %.1f mm of the hole edge" % ring_add))
        for hx, hy in g.datum_discs():
            dx = max(r[0] - hx, 0, hx - r[2])
            dy = max(r[1] - hy, 0, hy - r[3])
            if (dx * dx + dy * dy) ** 0.5 < g.DATUM_RING[s] - 1e-6:
                out.append(("CB-09 datum", ref, "courtyard within %.2f mm of a datum hole's centre" % g.DATUM_RING[s]))
    out += edge_findings(placed)
    return out


def edge_findings(placed):
    """PCB-B-01: a courtyard keeps 0.3 mm from the rounded outline. J* and SW* sit on the edge: their courtyard
    may reach the board's box but not leave it, and its corner may cross a rounded corner's arc, which only its
    margin does (their pads keep KiCad's copper-to-edge clearance, checked by the DRC)."""
    out = []
    for ref, p in placed.items():
        r = p["rect"]
        if ref.startswith(("J", "SW")):
            if r[0] < -g.HX - 1e-6 or r[2] > g.HX + 1e-6 or r[1] < -g.HY - 1e-6 or r[3] > g.HY + 1e-6:
                out.append(("PCB-B-01", ref, "courtyard leaves the board"))
        elif not g.rect_in_outline(r, g.B01_EDGE - 1e-6):
            out.append(("PCB-B-01", ref, "courtyard within 0.3 mm of the edge"))
    return out


PROBE_PREFIXES = ("TP", "R", "C", "L", "F", "NT", "FB")   # test pads and the passives a flying probe lands on


def probe_targets(components, geom, placed, rails):
    """PCB-T-02 (as amended by ADR 0028): every rail net keeps a flying-probe target, a test pad or a
    pad of a placed resistor, capacitor, inductor, fuse, ferrite or net tie on that net. Every pad
    the footprints draw is on an outer layer (L1 or L6), where the probe lands. `components`: ref ->
    object with `pins` (pad number -> net) and `footprint`; `geom`: footprint -> {"pad_pos": ...};
    `rails`: the net names to check. Returns findings (rule, net, detail) and net -> its targets."""
    targets = {n: [] for n in rails}
    for ref, c in components.items():
        if ref not in placed or ref.rstrip("0123456789") not in PROBE_PREFIXES:
            continue
        pads = (geom.get(c.footprint) or {}).get("pad_pos") or {}
        for num, net in c.pins.items():
            if net in targets and num in pads:
                targets[net].append("%s.%s" % (ref, num))
    findings = [("PCB-T-02", n, "no test pad and no passive pad on the net") for n, t in sorted(targets.items()) if not t]
    return findings, targets


# Hand probe (PCB-T-02 as amended, ADR 0028 item 3): prototypes are brought up with a hand probe
# as well as the flying prober, so a rail keeps a test pad or a pad of a passive whose land is at
# least a 0402's. Measured on the land itself: the extent of its pads (`geom[fp]["pads"]`), long
# and short side, at least those of the smallest 0402 land on the board: Murata's GRM15 land
# (pcb/makerlands.py, decision 23) is 1.29 x 0.55 mm, KiCad's stock R 0402 1.56 x 0.64 mm; the
# 0201 lands are 1.10 x 0.40 mm (KiCad R) and 0.80 x 0.32 mm (Murata GRM03), below the bound.
HAND_PREFIXES = ("TP", "R", "C", "L", "F", "FB")
HAND_MIN_LAND = (1.25, 0.5)


def _land(fp_geom):
    """Long and short side in mm of the extent of a land's pads, or None."""
    b = (fp_geom or {}).get("pads")
    if not b:
        return None
    w, h = b[2] - b[0], b[3] - b[1]
    return max(w, h), min(w, h)


def hand_probe_targets(components, geom, placed, rails, lids=()):
    """Every rail net reaches a test pad or a pad of a placed passive whose land is at least a
    0402's (HAND_MIN_LAND), on an outer layer (every pad the board's footprints draw is).
    `placed`: ref -> object with x, y, side; `lids`: (side, (x0, y0, x1, y1)) of each shield
    frame's inside, under its removable lid. Returns findings (rule, net, detail) and
    net -> its chosen target {"pad", "footprint", "side", "under_lid"} or None: a test pad first,
    then a pad outside a lid, the larger land, the front side, the lower reference."""
    cands = {n: [] for n in rails}
    for ref, c in components.items():
        p = placed.get(ref) if hasattr(placed, "get") else None
        land = _land(geom.get(c.footprint))
        if p is None or ref.rstrip("0123456789") not in HAND_PREFIXES or land is None:
            continue
        if not ref.startswith("TP") and (land[0] < HAND_MIN_LAND[0] or land[1] < HAND_MIN_LAND[1]):
            continue
        lid = any(s == p.side and r[0] <= p.x <= r[2] and r[1] <= p.y <= r[3] for s, r in lids)
        for num, net in sorted(c.pins.items()):
            if net in cands:
                key = (not ref.startswith("TP"), lid, -land[0] * land[1], p.side != "F", ref, num)
                cands[net].append((key, {"pad": "%s.%s" % (ref, num), "footprint": c.footprint.split(":")[-1],
                                         "side": p.side, "under_lid": lid}))
    chosen = {n: (min(c, key=lambda t: t[0])[1] if c else None) for n, c in cands.items()}
    findings = [("PCB-T-02", n, "no test pad and no pad of a passive with a land of 0402 or larger (hand probe)")
                for n, t in sorted(chosen.items()) if t is None]
    return findings, chosen
