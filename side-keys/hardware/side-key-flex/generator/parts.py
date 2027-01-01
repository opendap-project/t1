"""The side-key strips' catalog: the switches (spec summary; the EVQ-P7 in libs), placed from KiCad's generic
switch symbol. Each carries its source in `src`."""

from __future__ import annotations

PANASONIC = "https://industry.panasonic.com/ac/cdn/e/control/switch/light-touch/catalog/sw_lt_eng_3529s_side.pdf"


def _sw(mpn, force):
    return dict(kind="SW", value=mpn, Footprint="panasonic:SW_Panasonic_EVQ-P7", Datasheet=PANASONIC,
                Description=f"Tactile switch, side-operational SMD, 3.5 x 2.9 mm, {force} N, Panasonic EVQ-P7",
                Manufacturer="Panasonic", MPN=mpn, spec="", src="ANCTB21E 202507 p. 1 (force), p. 2 (land)")


PARTS = {
    "EVQP7A01P": _sw("EVQP7A01P", "2.2"),     # the Action key (spec summary: 2.2 N)
    "EVQP7J01P": _sw("EVQP7J01P", "1.6"),     # Vol+, Vol-, Main (1.6 N)
}


def fields(key, block, **extra):
    """Hidden fields of a placed part (CRAFT-140), from the catalog."""
    p = PARTS[key]
    f = {k: p[k] for k in ("Footprint", "Datasheet", "Description", "Manufacturer", "MPN") if k in p}
    f["Block"] = block
    f.update(extra)
    return f


def compact(key, block, top, bottom):
    return key
