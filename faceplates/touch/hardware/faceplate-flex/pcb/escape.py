"""The connector escapes of the touch faceplate flex, drawn by rule (layout.py calls them; device frame, mm).

The router routes every line at its class's width and clearance; at the FH35C tail (0.3 mm contact pitch, staggered)
and the FH12s (0.5 mm pitch) those do not fit between the pads, so each used contact gets a stub drawn here, inside
the rule area FFX_CONNECTOR where the width rules give way (product rules), and the router continues from its end:

- tail: every used finger but the DSI pairs runs straight out of the mating area at 0.1 mm (the odd fingers' tracks
  between the even fingers, FFX-05); the supplies (contacts 40 to 46) fan out westward, one after the other so
  narrow neighbours keep their clearance, and widen together to their class widths (FFX-18 to FFX-22, FFX-24) before
  they leave the area; the two FP_3V3 contacts join;
- FH12: each used pin runs toward the display, under the connector's body, at its class width up to 0.3 mm; a ground
  pin next to a DSI pin joins a ground track south of the pin row, which reaches the plane east of the pairs; the
  other ground pins drop to the plane at once.

Python 3.9 or later, standard library only.
"""

from __future__ import annotations

import math

NARROW = 0.1
CLEARANCE = 0.15         # the route profile's default clearance (pad to track, pcbway-flex 0.15 mm)
LEDA_CLEARANCE = 0.2     # FFX-24
SQ2 = math.sqrt(2.0)
STEP = 0.075             # the shortest 45-degree step: a segment of 0.1 mm (CRAFT-47)
TAIL_STUB_END = -34.1    # device y: inside FFX_TAIL (stiffener end -34.15), past the back row (-33.4)
FAN_START = -34.2
SUPPLY_W = {"MIC_1V8": 0.2, "FP_1V8": 0.3, "FP_3V3": 0.5, "FP_VCI": 0.3, "BL_LEDK": 0.3, "BL_LEDA": 0.3}
FH12_PIN_Y = 1.85        # libs FH12 land pattern: pins at local y +1.85, 0.3 x 1.3 mm
FH12_STUB_END = 0.5      # device y above the connector origin where a stub ends (under the body)
VIA_DROP = 0.95          # a ground pin's via, from the pad centre toward the display: hole 0.2 mm from the pad


def track(net, pts, w, layer="F.Cu"):
    return {"net": net, "layer": layer, "width_mm": w, "points": [tuple(round(c, 6) for c in p) for p in pts]}


def gap(a, b):
    return LEDA_CLEARANCE if "BL_LEDA" in (a, b) else CLEARANCE


def lanes(fans):
    """Lane x for each supply finger (east to west), packed westward from the eastmost at full width."""
    out, prev = [], None
    for x, net in fans:
        if prev is None:
            lane = x
        elif net == prev[1]:                 # the second contact of a net joins its lane, by a step of 0.1 mm or none
            lane = min(prev[0], x) if x - prev[0] <= 0 else (x - STEP if x - prev[0] < STEP else prev[0])
            out = [lane if (o == prev[0] and fan[1] == net) else o for o, fan in zip(out, fans)]
        else:
            lane = prev[0] - (SUPPLY_W[prev[1]] / 2 + gap(net, prev[1]) + SUPPLY_W[net] / 2)
        out.append(lane)
        prev = (lane, net)
    return out


def tail(fingers, nets, skip):
    """Stubs and the supply fan-out. fingers: {contact: (x, y)} device frame; nets: {contact: short net}."""
    tracks = []
    fans = sorted(((fingers[n][0], nets[n], n) for n in nets if nets[n] in SUPPLY_W), reverse=True)
    for n, net in sorted(nets.items()):
        if net is None or n in skip or net in SUPPLY_W:
            continue
        x, y = fingers[n]
        tracks.append(track(net, [(x, y), (x, TAIL_STUB_END)], NARROW))
    xs = lanes([(x, net) for x, net, _ in fans])
    # the westmost moves most and starts first; each finger east of it starts its 45-degree run once the gap to its
    # western neighbour has grown to what two narrow tracks at 45 degrees need, and the gap only grows after that
    starts = [0.0] * len(fans)
    for i in range(len(fans) - 1, -1, -1):
        if i == len(fans) - 1:
            starts[i] = FAN_START
            continue
        x, net, _ = fans[i]
        wx, wnet, _ = fans[i + 1]
        need = 0.0 if wnet == net else (NARROW + gap(net, wnet)) * SQ2
        starts[i] = starts[i + 1] - max(0.0, need - (x - wx))
    ends = [s0 - (f[0] - lane) for s0, f, lane in zip(starts, fans, xs)]
    widen = min(ends) - 0.15
    out_y = widen - 0.4
    wide = set()
    for (x, net, n), lane, s, e in zip(fans, xs, starts, ends):
        y = fingers[n][1]
        pts = [(x, y), (x, s)] + ([(lane, e)] if lane != x else []) + [(lane, widen)]
        tracks.append(track(net, pts, NARROW))
        if (net, lane) not in wide:
            wide.add((net, lane))
            tracks.append(track(net, [(lane, widen), (lane, out_y)], SUPPLY_W[net]))
    return tracks, out_y


GND_BUS = 0.1           # the FH12s' south ground bus: 0.3 mm from the foot's bottom edge (the copper-to-outline
                        # rule) now that the edge stands envelope_clearance off the cavity wall; logic returns only

def fh12(at, pins, nets, widths, south_gnd, via="flex"):
    """Stubs of an FH12 at rotation 0 (at: its origin, device frame); pins: {pin: x offset}; widths: {net: w}."""
    x0, y0 = at
    pad_y = y0 - FH12_PIN_Y
    tracks, vias = [], []
    bus = []
    for n, net in sorted(nets.items()):
        if net is None:
            continue
        x = x0 + pins[n]
        if net == "GND" and n in south_gnd:
            bus.append(x)
        elif net == "GND":
            v = (x, pad_y + VIA_DROP)
            tracks.append(track(net, [(x, pad_y), v], 0.2))
            vias.append({"net": net, "via": via, "at": v})
        elif widths.get(net) is not None:
            tracks.append(track(net, [(x, pad_y), (x, y0 + FH12_STUB_END)], min(0.3, widths[net])))
    if bus:
        yb = pad_y - 0.65 - CLEARANCE - GND_BUS / 2       # pad end + pad to track + half the bus
        east = max(bus) + 0.6
        tracks.append(track("GND", [(min(bus), yb), (east, yb)], GND_BUS))
        for x in bus:
            tracks.append(track("GND", [(x, pad_y), (x, yb)], GND_BUS))
        v = (east, yb + 0.5)
        tracks.append(track("GND", [(east, yb), v], GND_BUS))
        vias.append({"net": "GND", "via": via, "at": v})
    return tracks, vias
