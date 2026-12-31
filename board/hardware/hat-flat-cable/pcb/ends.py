"""One end of the HAT flat cable: the header's fan-out from its lands to the body (spec §5 fan-out zone, §8 HFC-12,
§9 HFC-16), for layout.py.

Both headers sit at rotation 0, so the fan-out is drawn once in the frame of the receptacle contacts the lands meet
(x along the rows, yf across them: row A, the odd contacts, at -1.355 mm, row B at +1.355 mm), mirrored across the
rows onto the lands when the header meets the receptacle row-swapped (§3, the T1 HAT mount [mating], interfaces/df40.py: header land n meets
receptacle contact n + 1 or n - 1), and only its L2 lines turn toward the body: +y at the board end, -y at the
device-side end. In that frame:

- every pair land takes an L1 stub from the land's inner end to one line of vias on the header's centre line,
  between the rows, under the mated receptacle's body (rule area <ref>_ESCAPE: the stubs follow the land pitch, not
  the 45-degree grid); pair members sit side by side there (HFC-07), and the pairs turn on L2 to their lanes;
- the power lands (VBUS 3-31 on row A, GND 4-32 on row B) each take one via outside their row (HFC-16), on two
  staggered lines, the track to the outer line passing between two vias of the inner one;
- the pair grounds (33, 39, 42, 45, 48) take their own via outside their row (HFC-12), clear of the lanes: 45 and
  48 turn past the band's end to vias beyond the last lane;
- CC takes one via outside row B and runs on L2 to the body over the power band (HFC-04), passing the centre line
  0.4 mm clear of the first pair via where the body lies past row A.
"""

from __future__ import annotations

import layout as lay

SIGNAL_W = 0.10                     # L1 stub of a signal or ground land (land 0.23 mm wide)
POWER_W = 0.15                      # L1 stub of a power land (0.3 A, HFC-16)
CENTRE = ("SSTX_P", "SSTX_N", "SSRX_P", "SSRX_N", "D_P", "D_N")   # the centre line, in x order
KNEE = 1.9                          # past a land's outer end (1.685) by the SMD-to-track gap and half a track
OUTER_GND = {33: (2.0, 1), 39: (2.8, 0), 42: (3.2, 0), 45: (5.75, None), 48: (5.75, None)}
# contact: (via x, via line index; None: where the row faces the body, 45 degrees from KNEE to the via x past the
# last lane, else straight out to the first line)
PAIR_GAP = 0.133                    # the pair-gap minimum of the product rules (HFC-02), between a pair's vias too
TURN = 0.3                          # straight L2 run off a centre via before the 45-degree turn
HOLE_TO_COPPER = 0.2                # pcbway-flex v2 (provisional)


def lines(pl):
    """The via lines' distances from the header's centre: the land's end, the SMD-to-track gap, the via's radius;
    then one via and a track's room further out."""
    first = lay.PAD_ROW_Y + lay.PAD_LEN / 2 + lay.SMD_TO_TRACK + pl.via_d / 2
    step = pl.via_d + 0.2
    return [lay.r4(first + i * step) for i in range(3)]


def centre_x(pl):
    """x of each centre-line via: the pitch keeps the fab's hole-to-copper gap (0.01 mm over it); the first via sits
    0.4 mm (HFC-04) plus its radius and CC's half width clear of CC, which crosses the centre line at the device-side
    end."""
    cc = lay.contact_x(34)
    first = cc + pl.cc_w / 2 + pl.data["cc"]["from_pairs_mm"] + pl.via_d / 2 + 0.01
    pitch = max(pl.via_d + 0.0762, pl.via_d / 2 + pl.via_drill / 2 + HOLE_TO_COPPER) + 0.01
    in_pair = max(pitch, pl.via_d + PAIR_GAP + 0.01)
    out, x = {}, first
    for i, k in enumerate(CENTRE):
        out[k] = lay.r4(x)
        x += in_pair if i % 2 == 0 else pitch
    return out


def fan_out(pl, ref, xc, yc, d):
    """Draw one end; returns {ref, yc, body_from, cc_x, cc_from, pour}. d is +1 when the body lies toward +y."""
    contacts = pl.contacts
    m = pl.mirror                                  # -1: the lands meet the receptacle's contacts row-swapped
    d_cable, d = d, d * m                          # the body's side in the cable's frame, in the contacts' frame
    by_net = {}
    for c, net in contacts.items():
        by_net.setdefault(net, []).append(c)
    L = lines(pl)

    def G(x, yf):                                  # the contacts' frame to the cable's frame
        return (xc + x, yc + m * yf)

    def row_y(c):
        return lay.contact_row(c) * lay.PAD_ROW_Y

    # power lands: one via each, outside the row, on two staggered lines
    for c, net in contacts.items():
        if net in ("VBUS", "GND") and c <= 32:
            s = lay.contact_row(c)
            line = L[((c - 3) // 2 if net == "VBUS" else (c - 4) // 2) % 2]
            x = lay.contact_x(c)
            pl.track([G(x, row_y(c)), G(x, s * line)], POWER_W, lay.L1, net)
            pl.via(*G(x, s * line), net)
    # pair grounds outside their rows
    for c, (vx, li) in OUTER_GND.items():
        s = lay.contact_row(c)
        x = lay.contact_x(c)
        if li is None and s != d:                  # the row faces the cable's end: nothing to clear there
            vx, li = x, 0
        vy = s * (L[li] if li is not None else KNEE + abs(vx - x))
        if li is None:
            pts = [G(x, row_y(c)), G(x, s * KNEE), G(vx, vy)]
        elif abs(vx - x) < 1e-6:
            pts = [G(x, row_y(c)), G(x, vy)]
        else:                                      # straight out past the inner via line, then 45 degrees
            knee = vy - s * abs(vx - x)
            pts = [G(x, row_y(c)), G(x, knee), G(vx, vy)]
        pl.track(pts, SIGNAL_W, lay.L1, "GND")
        pl.via(*G(vx, vy), "GND")
    # the centre line: the pair signals
    cx = centre_x(pl)
    inner = lay.PAD_ROW_Y - lay.PAD_LEN / 2
    ends = []
    for key, vx in cx.items():
        c = by_net[key][0]
        net = contacts[c]
        s = lay.contact_row(c)
        x = lay.contact_x(c)
        pl.track([G(x, row_y(c)), G(x, s * inner), G(vx, 0)], SIGNAL_W, lay.L1, net)
        pl.via(*G(vx, 0), net)
        lane = pl.lanes[net] - xc                  # then turns on L2 toward the body, to its lane
        ends.append((net, vx, lane, TURN + abs(lane - vx)))
    body_u = lay.r4(max(r for *_, r in ends) + 0.1)
    w = pl.data["pairs"]["width_mm"]
    for net, vx, lane, run in ends:
        pl.track([G(vx, 0), G(vx, d * TURN), G(lane, d * run), G(lane, d * body_u)], w, lay.L2, net)
    # CC: a via outside row B, then L2 to the body
    cc = by_net["CC"][0]
    cc_x = lay.contact_x(cc)
    cc_vy = lay.contact_row(cc) * L[1]
    pl.track([G(cc_x, row_y(cc)), G(cc_x, cc_vy)], SIGNAL_W, lay.L1, "CC")
    pl.via(*G(cc_x, cc_vy), "CC")
    # the end's regions: header rule area, stiffener, pour
    end_y = 0.0 if d_cable > 0 else pl.length
    st = pl.data["stiffener"]
    stiff_to = yc + d_cable * (lay.COURTYARD[3] + st["fanout_mm"] + st["margin_mm"])
    y0, y1 = sorted((end_y, yc + d_cable * (L[2] + 1.2)))
    pl.area("HFC_CONNECTOR", lay.rect(0, y0, pl.w, y1))
    cy = lay.COURTYARD
    pl.area(ref + "_ESCAPE", lay.rect(xc + cy[0], yc + cy[1], xc + cy[2], yc + cy[3]))
    s0, s1 = sorted((end_y + d_cable * lay.STIFF_EDGE, stiff_to))
    pl.rect_shape("User.16", lay.STIFF_EDGE, s0, pl.w - lay.STIFF_EDGE, s1)
    pl.text("User.16", "t=%g" % st["thickness_mm"], pl.w / 2 - 6.0, (s0 + s1) / 2, 0.8)
    xa = xc + 1.4                                  # the pour under the header reaches the power vias, no further
    pour_u = max(body_u, L[1] + 0.4)
    yo = end_y + d_cable * lay.EDGE_CLEAR
    pour = [(pl.pour_x[0], yo), (xa, yo), (xa, yc + d_cable * pour_u), (pl.pour_x[1], yc + d_cable * pour_u)]
    return {"ref": ref, "yc": yc, "body_from": lay.r4(yc + d_cable * body_u), "cc_x": xc + cc_x,
            "cc_from": lay.r4(yc + m * cc_vy), "pour": pour}
