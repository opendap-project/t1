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
import df40  # noqa: E402  (t1 interfaces/df40.py: the DF40 face-to-face mating)

SCHEMA = "opendap.t1.flat-cable/v1"
UNWIRED = ("metal fitting", "spare")
HEADER_BODY_ROW = ("B", "A")             # J201, J301: the row each header's body leaves past (pcb/layout.py)


def load(path=CABLE):
    """A project's cable.toml. A coupon's file names the cable it varies with `extends` (a path relative to it) and
    gives only what differs: each table it carries replaces that table's keys, each array of tables replaces the
    array."""
    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    if data.get("schema") != SCHEMA:
        raise SystemExit(f"{path}: schema is not {SCHEMA}")
    base = data.pop("extends", None)
    if base is None:
        return data
    out = load(os.path.normpath(os.path.join(os.path.dirname(path), base)))
    for key, value in data.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = {**out[key], **value}
        else:
            out[key] = value
    return out


def project_cable(project_dir):
    """The cable.toml of a project folder (the cable's or a coupon's)."""
    return os.path.join(project_dir, "cable.toml")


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


def mating_ends(root=hat_mount.ROOT):
    """The T1 HAT mount's [mating] ends (body, device-side piece), checked against the cable's headers: each end's
    header body row is the one pcb/layout.py draws."""
    ends = hat_mount.load(root)["interface"]["mating"]["end"]
    if tuple(e["header_body_row"] for e in ends) != HEADER_BODY_ROW:
        raise SystemExit("hat-mount [mating]: the header body rows are not the cable's (J201 past row B, J301 past A)")
    return ends


def board_mating(data=None, root=hat_mount.ROOT):
    """{header contact: receptacle contact} at the board end (the T1 HAT mount's [mating], interfaces/df40.py)."""
    return df40.mate(HEADER_BODY_ROW[0], mating_ends(root)[0]["cable_leaves_over"])


def device_receptacle_row(data=None, root=hat_mount.ROOT):
    """The row of the device-side piece's receptacle the cable leaves over (the T1 HAT mount's [mating])."""
    return mating_ends(root)[1]["cable_leaves_over"]


def pad_nets(data, root=hat_mount.ROOT):
    """{header land: cable net or None}: each land carries the line of the board receptacle contact it meets."""
    by_contact = contact_nets(data, root)
    m = board_mating(data)
    return {p: by_contact[m[p]] for p in sorted(m)}
