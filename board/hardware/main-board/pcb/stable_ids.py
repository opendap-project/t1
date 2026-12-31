# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later
"""Stable UUIDs for the items kicad_write.py creates.

KiCad saves a board sorted by UUID. KiCad's seeded generator hands out UUIDs in creation order, so one
item added early (a rule area, created before the footprints) shifts the UUID of every item created
after it, and the saved file is reordered end to end. Here each item takes a uuid5 of what it is:

- a footprint: of its reference, in the board namespace;
- a footprint's pads, fields and drawings: of the reference, the kind, the pad number or field name,
  and the ordinal among siblings with the same key;
- a board-level shape, text or zone: of its content (kind, name, layers, geometry) and the ordinal among
  items with the same content.

`assign(board)` runs on the finished board, before it is saved. The key functions need no pcbnew.
"""

import uuid

NS = uuid.UUID("5d0b1f6e-7c2a-4e8b-9a41-3f6c2d8e1b07")   # the T1 main board's namespace


def footprint_uuid(ref):
    return str(uuid.uuid5(NS, "fp|" + ref))


def child_uuid(ref, kind, key, ordinal):
    return str(uuid.uuid5(NS, "fp|%s|%s|%s|%d" % (ref, kind, key, ordinal)))


def board_uuid(signature, ordinal):
    return str(uuid.uuid5(NS, "board|%r|%d" % (signature, ordinal)))


def _counted(seen, key):
    n = seen.get(key, 0)
    seen[key] = n + 1
    return n


def _pts(poly):
    return tuple((p.x, p.y) for p in poly)


def _shape_sig(s):
    return ("shape", s.GetClass(), int(s.GetShape()), s.GetLayer(), (s.GetStart().x, s.GetStart().y),
            (s.GetEnd().x, s.GetEnd().y), s.GetWidth())


def _zone_sig(z):
    o = z.Outline()
    pts = tuple(_pts(o.COutline(i).CPoints()) for i in range(o.OutlineCount()))
    return ("zone", z.GetZoneName(), tuple(sorted(z.GetLayerSet().Seq())), pts)


def _text_sig(t):
    return ("text", t.GetText(), t.GetLayer(), (t.GetPosition().x, t.GetPosition().y))


def assign(board):
    """Give every footprint, footprint child, drawing and zone of the board a stable UUID."""
    import pcbnew

    def kiid(s):
        return pcbnew.KIID(s)

    for fp in board.GetFootprints():
        ref = fp.GetReference()
        fp.SetUuid(kiid(footprint_uuid(ref)))     # footprints keep their KIID through SetUuid (KiCad 9+)
        seen = {}
        for pd in fp.Pads():
            num = pd.GetNumber()
            pd.SetUuid(kiid(child_uuid(ref, "pad", num, _counted(seen, ("pad", num)))))
        for fd in fp.GetFields():
            name = fd.GetName()
            fd.SetUuid(kiid(child_uuid(ref, "field", name, _counted(seen, ("field", name)))))
        for gi in fp.GraphicalItems():
            k = "%s|%d" % (gi.GetClass(), gi.GetLayer())
            gi.SetUuid(kiid(child_uuid(ref, "item", k, _counted(seen, ("item", k)))))
        for z in fp.Zones():
            k = z.GetZoneName()
            z.SetUuid(kiid(child_uuid(ref, "zone", k, _counted(seen, ("zone", k)))))
    seen = {}
    for d in board.GetDrawings():
        sig = _text_sig(d) if d.GetClass() in ("PCB_TEXT", "PCB_TEXTBOX") else _shape_sig(d)
        d.SetUuid(kiid(board_uuid(sig, _counted(seen, sig))))
    for z in board.Zones():
        sig = _zone_sig(z)
        z.SetUuid(kiid(board_uuid(sig, _counted(seen, sig))))
