"""The touch faceplate flex's nets: each tail contact's net from the faceplate interface's contact map
(interfaces/faceplate/contacts.toml, contact n carries line n) and the flex's net names (flex.toml [nets]). Tail
contact n meets the board's contact n (pcb/tests/test_mating.py, from the geometry). Python 3.9 compatible."""

from __future__ import annotations

import os

try:
    import tomllib
except ImportError:                       # KiCad's Python 3.9
    import tomli as tomllib               # type: ignore

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
REPO = os.path.normpath(os.path.join(PROJECT, *[os.pardir] * 4))
CONTACTS = os.path.join(REPO, "interfaces", "faceplate", "contacts.toml")


def load(path=None):
    with open(path or os.path.join(PROJECT, "flex.toml"), "rb") as fh:
        return tomllib.load(fh)


def contacts(path=CONTACTS):
    """{contact: interface line}."""
    with open(path, "rb") as fh:
        return {c["contact"]: c["line"] for c in tomllib.load(fh)["contact"]}


def tail_nets(data, path=CONTACTS):
    """{tail contact: net, or None for a contact with no conductor}."""
    lines = contacts(path)
    unknown = sorted(set(data["nets"]) - set(lines.values()))
    if unknown:
        raise ValueError("flex.toml [nets]: not interface lines: " + ", ".join(unknown))
    return {c: data["nets"].get(line) for c, line in sorted(lines.items())}
