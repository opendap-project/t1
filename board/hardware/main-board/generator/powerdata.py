"""The board's rails and the RK809-5 output map, read from power/rails.toml (the power tree as data).

sch.RAILS (every power symbol names one), the overview sheet's rail table and the PMIC sheet's buck and
LDO rows all come from here; the file is checked against the power tree and the schematic by
power/tests/test_rails.py.
"""

from __future__ import annotations

import os
import tomllib

PATH = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..",
                                     "power", "rails.toml"))
SCHEMA = "opendap.t1.rails/v1"
TABLE_FIELDS = ("voltage", "source", "enable", "loads", "net_class", "measure")


def load(path=PATH):
    """The parsed file, refused unless it holds its schema: unique rail names, table rows 1..n with
    every table field, PMIC outputs that name a rail or a *_SRC / *_FB net."""
    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    errs = []
    if data.get("schema") != SCHEMA:
        errs.append(f"schema is {data.get('schema')!r}, not {SCHEMA!r}")
    rails = data.get("rail", [])
    names = [r.get("name") for r in rails]
    errs += [f"rail {n!r} is listed twice" for n in sorted({n for n in names if names.count(n) > 1})]
    rows = sorted(r["table"] for r in rails if "table" in r)
    if rows != list(range(1, len(rows) + 1)):
        errs.append(f"table rows are {rows}, not 1..{len(rows)}")
    for r in rails:
        missing = [f for f in TABLE_FIELDS if "table" in r and f not in r]
        if missing:
            errs.append(f"rail {r.get('name')!r} is a table row without {', '.join(missing)}")
    pmic = data.get("pmic", {})
    for b in pmic.get("buck", []):
        for net in (b["output"], b["feedback"]):
            if net not in names and not net.endswith(("_SRC", "_FB")):
                errs.append(f"BUCK{b['number']} names {net!r}, which is no rail")
    for ldo in pmic.get("ldo", []):
        if ("rail" in ldo) == bool(ldo.get("unused")):
            errs.append(f"RK809 pin {ldo['pin']} needs either a rail or unused = true")
        elif "rail" in ldo and ldo["rail"] not in names:
            errs.append(f"RK809 pin {ldo['pin']} names {ldo['rail']!r}, which is no rail")
    if errs:
        raise SystemExit(f"{os.path.relpath(path)}: " + "; ".join(errs))
    return data


DATA = load()
RAILS = [r["name"] for r in DATA["rail"]]
RAIL_ROWS = [[r["name"]] + [r[f] for f in TABLE_FIELDS]
             for r in sorted((r for r in DATA["rail"] if "table" in r), key=lambda r: r["table"])]
BUCKS = [(b["number"], b["sw_pin"], b["fb_pin"], b["output"], b["feedback"], list(b["output_caps"]))
         for b in DATA["pmic"]["buck"]]
LDOS = {ldo["pin"]: ldo.get("rail") for ldo in DATA["pmic"]["ldo"]}

# Power-path nets besides the rails (PCB-L-09: the pack side of the fuse and BAT): no test pad on them, and
# pcb/build.py asks a probe target on each (PCB-T-02, ADR 0028)
POWER_PADS = {"BAT_P", "BAT_F", "VBAT", "BAT_N"}
