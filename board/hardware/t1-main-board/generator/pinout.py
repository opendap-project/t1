"""The RK3566 ball-to-net map from pinout v1 (hardware/pinout/pinout-v1.csv) and the I/O expander's port map
(interfaces/soc-balls/expander.toml)."""

from __future__ import annotations

import csv
import os
import tomllib

HW = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))   # board/hardware

CSV = os.path.join(HW, "pinout", "pinout-v1.csv")
EXPANDER = os.path.join(HW, "..", "interfaces", "soc-balls", "expander.toml")
EXPANDER_SCHEMA = "opendap.t1.expander/v1"


def load():
    """ball -> dict(net, block, function, notes); net None for balls left unconnected (NC, RSVD_*, and
    the spares pinout v1 leaves without a pad)."""
    out = {}
    with open(CSV, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            net = row["net"]
            net = None if net == "NC" or net.startswith("RSVD_") else net   # reserved: no-connect
            if net and net.startswith("SPARE_") and "left unconnected" in row["notes"]:
                net = None          # a spare the pinout leaves without a pad (no stub beside I2S1, FSPI)
            out[row["ball"]] = dict(net=net, block=row["block"], function=row["function"], notes=row["notes"],
                                    domain=row["domain"])
    return out


def expander(path=EXPANDER):
    """The expander file: its supplies and bus, and `ports`, port -> net (None for a spare), in file order.
    Refused unless every port P00-P07 and P10-P17 is listed once and each has a net or `spare = true`."""
    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    ports = [p["port"] for p in data.get("port", [])]
    want = [f"P{b}{i}" for b in (0, 1) for i in range(8)]
    errs = [] if data.get("schema") == EXPANDER_SCHEMA else [f"schema is not {EXPANDER_SCHEMA}"]
    if sorted(ports) != want:
        errs.append(f"ports are {ports}, not P00-P07 and P10-P17 once each")
    errs += [f"{p['port']} needs either a net or spare = true" for p in data.get("port", [])
             if ("net" in p) == bool(p.get("spare"))]
    if errs:
        raise SystemExit(f"{os.path.relpath(path)}: " + "; ".join(errs))
    data["ports"] = {p["port"]: p.get("net") for p in data["port"]}
    return data
