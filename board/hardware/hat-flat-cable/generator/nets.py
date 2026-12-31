"""The cable's data and its contact-to-net map, shared by the schematic plugin and the PCB planner.

Reads ../cable.toml and the T1 HAT mount's contact map (interfaces/hat-mount/contacts.toml, after its checks in
interfaces/hat_mount.py). Python 3.11 or later, standard library only."""

from __future__ import annotations

import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
CABLE = os.path.normpath(os.path.join(HERE, "..", "cable.toml"))
T1 = os.path.normpath(os.path.join(HERE, *[os.pardir] * 4))
sys.path.insert(0, os.path.join(T1, "interfaces"))
import hat_mount  # noqa: E402  (t1 interfaces/hat_mount.py)

SCHEMA = "opendap.t1.flat-cable/v1"
UNWIRED = ("metal fitting", "spare")


def load(path=CABLE):
    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    if data.get("schema") != SCHEMA:
        raise SystemExit(f"{path}: schema is not {SCHEMA}")
    return data


def contact_nets(data, root=hat_mount.ROOT):
    """{contact: cable net or None}, contacts 1 to 50, from the HAT mount's contact map."""
    model = hat_mount.load(root)
    errors = hat_mount.data_errors(model)
    if errors:
        raise SystemExit("hat-mount interface data: " + "; ".join(errors))
    out = {}
    for c in model["contacts"]:
        line = c["line"]
        if line in UNWIRED:
            out[c["contact"]] = None
        elif line in data["nets"]:
            out[c["contact"]] = data["nets"][line]
        else:
            raise SystemExit(f"cable.toml [nets] names no net for the HAT mount line {line!r}")
    return dict(sorted(out.items()))
