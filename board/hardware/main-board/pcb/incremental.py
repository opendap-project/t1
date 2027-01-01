"""Incremental placement: an engineering change places only the parts it touches (pure Python, 3.9+).

The plan's fixed parts (shield frames, plan.FIXED, battery contacts) are placed as in a full run.
Every other part keeps the position the last placement-result.json gives it, with these exceptions:

- a part whose signature (footprint, height, courtyard, holes; signatures()) changed is checked
  where it stands: kept if its side, zone, height area and room still take it, else placed again by
  the search into the free space of its legal zones;
- a part named in `move` is placed again (BGA decoupling under its ball field, as in a full run);
- a part new to the schematic is placed; a part gone from it is dropped.

A part placed again that finds no room stops the run with NoRoom, naming for each such part the
smallest set of placed parts it would have to move and the spot that set frees (blockers()); a
result written before signatures were recorded cannot tell which of two crossing parts changed, so
that stops the run with Conflict. Nothing else is ever placed again: the caller runs every check
on the result as after a full run.
"""

from __future__ import annotations

import hashlib
import json

import placement
import plan

RADII = (4.0, 8.0, 16.0)      # blockers(): search rings around the target, mm
STEP = 0.25                   # blockers(): candidate pitch, mm


class NoRoom(SystemExit):
    def __init__(self, parts: dict):
        self.parts = parts
        lines = ["incremental placement: no room for %d part(s); nothing was placed again silently" % len(parts)]
        for ref, need in sorted(parts.items()):
            if need["move"] is None:
                lines.append("  %s: no legal spot within %.0f mm of its target even with parts moved (%s)"
                             % (ref, RADII[-1], need["reason"]))
            else:
                x, y, rot, side = need["at"]
                lines.append("  %s: needs %s moved, to stand at (%.2f, %.2f) rot %d side %s (%s)"
                             % (ref, ", ".join(need["move"]), x, y, rot, side, need["reason"]))
        super().__init__("\n".join(lines))


class Conflict(SystemExit):
    def __init__(self, pairs: list):
        self.pairs = pairs
        super().__init__("incremental placement: the kept positions cross, and the last result records no "
                         "signatures to tell which part changed; name the part to place again (--move): "
                         + "; ".join("%s and %s" % p for p in pairs))

    def pairs_refs(self) -> list:
        return sorted({r for p in self.pairs for r in p})


def _r(v):
    return [round(float(x), 4) for x in v]


def signature(placer, ref) -> list:
    loc = placer.local(ref)
    return [placer.nl.components[ref].footprint, round(float(placer.h[ref]), 3), _r(loc["courtyard"]),
            [_r(h) for h in loc.get("holes", [])]]


def _digest(sig) -> str:
    return hashlib.sha256(json.dumps(sig, separators=(",", ":")).encode()).hexdigest()[:16]


def signatures(placer) -> dict:
    """ref -> a short digest of its signature, as placement-result.json records it."""
    return {r: _digest(signature(placer, r)) for r in sorted(placer.nl.components)}


def _cross(a, b) -> bool:
    """Open rectangles overlap: touching edges do not."""
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _legal_where_it_stands(placer, ref, x, y, rot, side) -> str:
    """'' if the part may stand there now, else why not."""
    if side not in placer.allowed_sides(ref):
        return "side %s no longer allowed (h %.2f mm)" % (side, placer.h[ref])
    m = placer.mask(placer.zones_of(ref), side, placer.h[ref], ref.startswith(plan.EDGE_OK), ref.startswith("C"))
    span = placer.occ[side].cells(placer.rect_at(ref, x, y, side, rot))
    if span is None or not m.all_set(span):
        return "outside its zone or height area"
    if not placer.room_at(ref, x, y, side, rot):
        hit = _crossing(placer, ref, x, y, rot, side)
        return "crosses %s (--move %s keeps it in place)" % (", ".join(hit), ",".join(hit)) if hit else \
            "meets a reserved area"
    return ""


def _cells_cross(grid, a, b) -> bool:
    """The rectangles share a cell of the occupancy grid (what Placer.fits sees)."""
    sa, sb = grid.cells(a), grid.cells(b)
    if sa is None or sb is None:
        return _cross(a, b)
    return sa[0] < sb[1] and sb[0] < sa[1] and sa[2] < sb[3] and sb[2] < sa[3]


def _crossing(placer, ref, x, y, rot, side) -> list:
    """Placed parts the part would meet at that spot (courtyards on its side, holes across), on the
    occupancy grid's cells."""
    rect = placer.rect_at(ref, x, y, side, rot)
    holes = placer.holes_at(ref, x, y, side, rot)
    vias, pads = placer.vias_at(ref, x, y, side, rot), placer.pads_at(ref, x, y, side, rot)
    other = "B" if side == "F" else "F"
    out = []
    for o, q in placer.placed.items():
        rects = [q.rect]
        if o in placer.frames:
            rects = placement.frame_ring(placer.frames[o])
        if q.side == side:
            if any(_cells_cross(placer.occ[side], rect, r) for r in rects):
                out.append(o)
            continue
        g_o, g_s = placer.occ[other], placer.occ[side]
        if any(_cells_cross(g_o, h, r) for h in holes for r in rects) or any(
                _cells_cross(g_s, h, rect) for h in placer.holes_at(o, q.x, q.y, q.side, q.rot)) or any(
                _cells_cross(g_o, v, pr) for v in vias for pr in placer.pads_at(o, q.x, q.y, q.side, q.rot)) or any(
                _cells_cross(g_s, v, pr) for v in placer.vias_at(o, q.x, q.y, q.side, q.rot) for pr in pads):
            out.append(o)
    return sorted(out)


def blockers(placer, ref, immovable: set):
    """(parts to move, (x, y, rot, side)): the smallest set of movable placed parts whose removal lets
    the part stand at a legal spot near its target (nearest on a tie), checked with fits(); None if no
    spot within RADII[-1] works."""
    tx, ty = placer.target_of(ref)
    zones = placer.zones_of(ref)
    best = None
    for radius in RADII:
        n = int(radius / STEP)
        pts = sorted(((i * STEP) ** 2 + (j * STEP) ** 2, i, j) for i in range(-n, n + 1) for j in range(-n, n + 1)
                     if (i * STEP) ** 2 + (j * STEP) ** 2 <= radius ** 2)
        for side in placer.allowed_sides(ref):
            m = placer.mask(zones, side, placer.h[ref], ref.startswith(plan.EDGE_OK), ref.startswith("C"))
            for rot in (0, 90, 180, 270):
                for d2, i, j in pts:
                    x, y = round(tx + i * STEP, 2), round(ty + j * STEP, 2)
                    span = placer.occ[side].cells(placer.rect_at(ref, x, y, side, rot))
                    if span is None or not m.all_set(span):
                        continue
                    hit = _crossing(placer, ref, x, y, rot, side)
                    if set(hit) & immovable:
                        continue
                    key = (len(hit), d2)
                    if best is not None and key >= best[0]:
                        continue
                    saved = [placer.uncommit(o) for o in hit]
                    ok = placer.fits(ref, x, y, side, rot, m)
                    for q in saved:
                        placer.commit(q.ref, q.x, q.y, q.rot, q.side, q.zone, q.zones)
                    if ok:
                        best = (key, hit, (x, y, rot, side))
        if best is not None:
            return best[1], best[2]
    return None


def run(placer, kept: dict, edge_rot, move=()) -> dict:
    """Place incrementally on a fresh placement.Placer from kept (placement-result.json)."""
    placer.place_fixed(edge_rot)
    placer.reserve()
    immovable = set(placer.placed)
    comps = placer.nl.components
    pos = kept["positions"]
    old = kept.get("signatures")
    removed = sorted(r for r in pos if r not in comps)
    new = sorted(r for r in comps if r not in pos and r not in immovable)
    move = set(move)
    unknown = old is None
    changed = sorted(r for r in comps if r in pos and r not in immovable
                     and (unknown or old.get(r) != _digest(signature(placer, r))))
    again = {r: "named to move" for r in sorted(move) if r in comps and r not in immovable}
    # unchanged parts first: their place was legal and nothing about them changed
    for r in sorted(r for r in pos if r in comps and r not in immovable and r not in changed and r not in again):
        x, y, rot, side, zone = pos[r]
        placer.commit(r, x, y, rot, side, zone, placer.zones_of(r))
    pairs = []
    for r in changed:
        if r in again:
            continue
        x, y, rot, side, zone = pos[r]
        why = _legal_where_it_stands(placer, r, x, y, rot, side)
        if why.startswith("crosses ") and unknown:
            pairs += [(o, r) for o in _crossing(placer, r, x, y, rot, side) if o not in immovable]
            continue
        if why:
            again[r] = why
        else:
            placer.commit(r, x, y, rot, side, placer._zone_at(x, y, side, placer.zones_of(r)), placer.zones_of(r))
    if pairs:
        raise Conflict(sorted(set(pairs)))
    # parts the plan targets first, as in a full run, so the parts that follow their pads find them placed
    todo = sorted(set(again) | set(new), key=lambda r: (r not in plan.PART_TARGET, not r.startswith("U"),
                                                         r.startswith("C"), r))
    # BGA decoupling placed again goes under its ball field as in a full run
    placer.place_under_bga(only=set(todo))
    noroom = {}
    for r in todo:
        tgt = plan.PART_TARGET.get(r)       # a part the plan targets goes back to its target, as in a full run
        if r in placer.placed or (placer.place_part(r, target=tgt[0], sides=(tgt[1],)) if tgt else placer.place_part(r)):
            continue
        reason = again.get(r, "new part")
        placer.failed.pop(r, None)
        b = blockers(placer, r, immovable)
        noroom[r] = {"reason": reason, "move": b[0] if b else None, "at": b[1] if b else None}
    if noroom:
        raise NoRoom(noroom)
    return {"kept": len(placer.placed) - len(todo), "changed": changed, "placed_again": again, "new": new,
            "removed": removed}

