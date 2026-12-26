"""The engine's drawing helpers for the block modules (api.drawparts, api.drawtables, api.layout), and the
board's own practices on top: measurement links (BOM line 137) and test pads (PCB-T-02, ADR 0028)."""

from __future__ import annotations

import eng
import library
from parts import PARTS, fields
from powerdata import POWER_PADS, RAILS
from sch import CHAR, G, snap  # noqa: F401  (re-exported for the block modules)

for _m in (eng.api.drawparts, eng.api.drawtables, eng.api.layout):
    globals().update({k: v for k, v in vars(_m).items() if not k.startswith("__") and k not in ("config", "cat")})
net_text, _justify_right = eng.api.drawparts.net_text, eng.api.drawparts._justify_right


def link(sheet, key, x, y, net_src, net_load, variants, tp_names=None, flag=True, title=None):
    """A measurement link (BOM line 137) in its own titled group. A flying probe lands on the link's
    two pads, so they are its Kelvin points and the rail's probe target (PCB-T-02, ADR 0028): no
    test pad is drawn beside it. The rail on the load side leaves the group to the right; a rail
    fed through the link takes its PWR_FLAG there, on a branch outside the group (CRAFT-85, -174)."""
    p = PARTS[key]
    rsym = library.load("Device", "R")
    ref = sheet.next_ref("R")
    f = fields(key, sheet.block)
    f["Constraints"] = "PCB-T-02"
    pl = sheet.place(rsym, ref, x, y, angle=90, fields=f, shown={"Spec": p["spec"]}, value=p["value"],
                     variants=variants, ref_at=(x - 2.54, y - 3.81), val_at=(x - 2.54, y + 2.54))
    labels = tp_names or (net_src or "Kelvin", net_load or "Kelvin")
    p1, p2 = pl.pos(pl.pin("1")), pl.pos(pl.pin("2"))
    bx0 = snap(min(p1[0] - 7.62, p1[0] - 2.54 - 1.27 - len(labels[0]) * CHAR) - 2.54)
    bx1 = snap(max(p2[0] + 7.62, p2[0] + 2.54 + 1.27 + len(labels[1]) * CHAR) + 2.54)
    if title:
        bx1 = max(bx1, snap(bx0 + len(title) * 2.3 + 2.54))
        sheet.group_box(title, bx0, y - 12.7, bx1 - bx0, 20.32)
    sheet.last_box = (bx0 - 2.54 - net_text(net_src) if net_src else bx0, y - 15.24,
                      bx1 + 12.7 + net_text(net_load), y + 10.16)
    ends = []
    for key_, net, sgn in (("1", net_src, -1), ("2", net_load, 1)):
        pin = pl.pin(key_)
        px, py = pl.pos(pin)
        ex = px + sgn * 7.62
        if title and (sgn > 0 or net is not None):
            ex = bx0 - 2.54 if sgn < 0 else bx1 + 12.7
        sheet.wire((px, py), (ex, py))
        if net is not None:
            sheet.attach(net, ex, py, "left" if sgn < 0 else "right", "pas")
        if flag and sgn > 0 and net is not None:
            # rail or local net: the flag hangs from the load-side wire, outside the group (CRAFT-85)
            if title:
                sheet.flag_at(bx1 + 7.62, py, "down", 2.54)   # its text clear of the outline
            elif net in RAILS:
                sheet.flag_net(net, ex, py)
            else:
                sheet.flag_at(px + 5.08, py, "down", 2.54)    # between the link and the label
        ends.append((ex, py))
    return ref, ends


def link_variants(key, variant_files):
    """KiCad variant overrides for a measurement link, from the variant files' instrumentation."""
    p = PARTS[key]
    out = {}
    for name, v in variant_files.items():
        if v.get("instrumentation", {}).get("links") == "zero-ohm" and p.get("production"):
            out[name] = {"fields": dict(p["production"])}
    return out


def tp(sheet, x, y, net_label=None, text="right", key=None):
    """A test pad whose pin is at (x, y) (BOM v1 line 86); value = the net it probes. A signal net's
    pad is 0.8 mm, ground's 1.0 mm (PCB-D-06); KEY overrides (contact pads). A power net takes no
    pad: its flying-probe target is a passive's pad on the net (PCB-T-02 as amended, ADR 0028)."""
    if key is None and (net_label in RAILS or net_label in POWER_PADS) and net_label != "GND":
        raise SystemExit(f"generator: {sheet.name}: no test pad on the power net {net_label} (PCB-T-02, ADR 0028)")
    tsym = library.load("Connector", "TestPoint")
    ref = sheet.next_ref("TP")
    tx = x + 1.27 if text == "right" else x - 1.27
    if key is None:
        key = "TP" if net_label is None or net_label == "GND" else "TP_SIG"
    sheet.place(tsym, ref, x, y, fields=fields(key, sheet.block), value=net_label or "TP", in_bom=False,
                ref_at=(tx, y - 5.08), val_at=(tx, y - 2.54))
    if text == "left":
        _justify_right(sheet)
    return ref
