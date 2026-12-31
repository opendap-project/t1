"""PRIV_IND (faceplate interface v3.0 §2.1, contact 38): the worst cases of its electrical claims, from
interfaces/faceplate/priv-ind.toml (BRD-027, RFC 0027).

- On: a faceplate with an indicator ties PRIV_IND to its indicator's supply through its series resistor; the body's
  pull-down makes a divider, and the lowest level it gives reaches the switch's VIH.
- Off: with no faceplate resistor, PRIV_IND sits at 0 V; and the expander, driving its pin high through the
  read-back resistor (the case software could try), stays under the switch's VIL.
- Read-back: the expander still reads a high PRIV_IND as high, its input current through the read-back resistor
  included.

Python 3.9 or later, standard library (KiCad's Python imports interfaces).
"""
from __future__ import annotations

import pathlib

try:
    import tomllib
except ImportError:  # KiCad 10's Python is 3.9: the tomli it ships
    import tomli as tomllib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(root=ROOT):
    return tomllib.loads((root / "interfaces" / "faceplate" / "priv-ind.toml").read_text(encoding="utf-8"))


def cases(d):
    """{case: (value, limit, holds)} for every claim, at the worst end of the supply and resistor tolerances."""
    s, r, sw, ex = d["supply"], d["resistors"], d["switch"], d["expander"]
    t = r["tolerance"]
    rs_max = r["faceplate_series_ohm"] * (1 + t)
    rpd_min, rpd_max = r["body_pulldown_ohm"] * (1 - t), r["body_pulldown_ohm"] * (1 + t)
    rrb_min = r["body_readback_ohm"] * (1 - t)
    rrb_max = r["body_readback_ohm"] * (1 + t)
    # On, lowest: lowest supply, largest series resistor, smallest pull-down, the switch's ON current drawn too
    on_min = s["min_v"] * rpd_min / (rpd_min + rs_max) - sw["ion_max_a"] * (rs_max * rpd_min / (rs_max + rpd_min))
    # Expander forcing it high, highest: highest VCCP, largest pull-down, smallest read-back resistor
    forced = s["max_v"] * ex["voh_max_of_vccp"] * rpd_max / (rpd_max + rrb_min)
    # Read-back, lowest at the expander's pin: the on level less its input current across the read-back resistor
    read_min = on_min - ex["iih_max_a"] * rrb_max
    read_vih = ex["vih_of_vccp"] * s["max_v"]
    return {
        "on: PRIV_IND reaches the switch's VIH": (on_min, sw["vih_min_v"], on_min >= sw["vih_min_v"]),
        "off: the expander cannot drive it over VIL": (forced, sw["vil_max_v"], forced <= sw["vil_max_v"]),
        "read-back: the expander reads it high": (read_min, read_vih, read_min >= read_vih),
    }


def errors(d):
    return [f"priv-ind.toml: {name}: {v:.3f} V against {lim:.3f} V" for name, (v, lim, ok) in cases(d).items()
            if not ok]
