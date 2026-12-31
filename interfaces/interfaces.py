#!/usr/bin/env python3
"""interfaces: render the tables of the interfaces the T1 owns from interfaces/<iface>/, or check that they are current.

Run from the t1 root with Python 3.11 or later:

    python3 interfaces/interfaces.py render     # rewrite the generated blocks
    python3 interfaces/interfaces.py check      # exit 1 when data and documents disagree

The faceplate interface (interfaces/faceplate/) owns the FH35C-51S contact map: contact, line and group.
Rendered from it, between <!-- generated:<block>:start --> and <!-- generated:<block>:end --> markers:

- product/docs/specs/faceplate-interface.md §1.1 (block faceplate-contacts): contact, line, group;
- board/docs/specs/pinout.md §8.2 (block faceplate-host): the same with the board net and source of
  board/hardware/pinout/faceplate-host.toml, the map the main board generator reads;
- product/docs/specs/faceplate-interface.md §2.2 (block faceplate-rails): the supply rails of
  interfaces/faceplate/power.toml, whose backlight caps are checked against §2.3, §6 and FI-E03 (faceplate_power.py).

Checked against it: the identity-core paragraph of faceplate-interface §1.1, the pairs named in the touch faceplate
flex §2.3, and the Line column of its conductor map (§4), which stays that faceplate's own table.
"""

from __future__ import annotations

import pathlib
import re
import sys
import tomllib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import faceplate_power  # noqa: E402  (the faceplate's rails and backlight caps)
import hat_mount  # noqa: E402  (the T1 HAT mount, RFC 0025)

ROOT = pathlib.Path(__file__).resolve().parent.parent
FACEPLATE = ROOT / "interfaces" / "faceplate"
HOST = ROOT / "board" / "hardware" / "pinout" / "faceplate-host.toml"
IFACE_SPEC = ROOT / "product" / "docs" / "specs" / "faceplate-interface.md"
PINOUT_SPEC = ROOT / "board" / "docs" / "specs" / "pinout.md"
FLEX_SPEC = ROOT / "faceplates" / "touch" / "docs" / "specs" / "faceplate-flex.md"
HAT_SPEC = ROOT / "board" / "docs" / "specs" / "hat-flat-cable.md"
GROUPS = ("Ground", "Display", "I2C", "SPI/DBI", "Touch", "Panel", "Interrupts", "Status LED", "Microphone",
          "Detect", "Spare GPIO", "Power", "Reserved")
FIX = "python3 interfaces/interfaces.py render"
LAST_ERRORS = []  # the errors of the last run, for the tests


# ---- data -------------------------------------------------------------------------------------------------------


def load(root=ROOT):
    """The faceplate interface as {"interface": …, "contacts": […], "host": {contact: row}}."""
    face = root / "interfaces" / "faceplate"
    iface = tomllib.loads((face / "interface.toml").read_text(encoding="utf-8"))
    contacts = tomllib.loads((face / iface["contacts"]).read_text(encoding="utf-8"))["contact"]
    host = tomllib.loads((root / iface["implementation"][0]["map"]).read_text(encoding="utf-8"))
    return {"interface": iface, "contacts": contacts, "host": {r["contact"]: r for r in host["contact"]},
            "host_doc": host}


def data_errors(model):
    """Errors in the interface data and the board's map, each as a sentence."""
    out = []
    iface, contacts, host = model["interface"], model["contacts"], model["host"]
    if iface.get("schema") != "opendap.interface/v1":
        out.append("interface.toml: schema is not opendap.interface/v1")
    n = iface["connector"]["contacts"]
    numbers = [c["contact"] for c in contacts]
    if numbers != list(range(1, n + 1)):
        out.append(f"contacts.toml: contacts are not 1..{n} in order, once each")
    for c in contacts:
        if c["group"] not in GROUPS:
            out.append(f"contacts.toml: contact {c['contact']} has unknown group {c['group']!r}")
        if (c["group"] == "Ground") != (c["line"] == "GND"):
            out.append(f"contacts.toml: contact {c['contact']}: line GND and group Ground go together")
        if (c["group"] == "Reserved") != (c["line"] == "Reserved"):
            out.append(f"contacts.toml: contact {c['contact']}: line Reserved and group Reserved go together")
    if model["host_doc"].get("interface") != iface["id"]:
        out.append("faceplate-host.toml: interface is not faceplate")
    if sorted(host) != numbers:
        out.append("faceplate-host.toml: its contacts are not the interface's")
    for c in contacts:
        h = host.get(c["contact"], {})
        net = h.get("net")
        if c["group"] == "Reserved" and net is not None:
            out.append(f"faceplate-host.toml: reserved contact {c['contact']} has a net")
        elif c["group"] == "Ground" and net != "GND":
            out.append(f"faceplate-host.toml: ground contact {c['contact']} is not on GND")
        elif c["group"] not in ("Reserved", "Ground") and (not net or net == "GND"):
            out.append(f"faceplate-host.toml: contact {c['contact']} ({c['line']}) has no signal net")
    return out


def host_nets(root=ROOT):
    """{contact: net or None} for the main board generator (None: reserved, no-connect), after the data checks."""
    model = load(root)
    errors = data_errors(model)
    if errors:
        raise SystemExit("faceplate interface data: " + "; ".join(errors))
    return {c["contact"]: model["host"][c["contact"]].get("net") for c in model["contacts"]}


# ---- render -----------------------------------------------------------------------------------------------------


def _runs(contacts, key):
    """Rows of the table: consecutive contacts with the same key collapse into one row when reserved."""
    rows = []
    for c in contacts:
        k = key(c)
        if rows and c["group"] == "Reserved" and "note" not in c and rows[-1][1] == k and rows[-1][2]:
            rows[-1][0].append(c["contact"])
        else:
            rows.append(([c["contact"]], k, c["group"] == "Reserved" and "note" not in c))
    return [(str(cs[0]) if len(cs) == 1 else f"{cs[0]}–{cs[-1]}", k) for cs, k, _ in rows]


def table_contacts(model):
    rows = _runs(model["contacts"], lambda c: (c["line"], c["group"]))
    return "\n".join(["| Contact | Line | Group |", "|---|---|---|"] + [f"| {n} | {l} | {g} |" for n, (l, g) in rows])


def table_host(model):
    host = model["host"]

    def key(c):
        h = host[c["contact"]]
        net = h.get("net")
        net = "NC" if net is None else ("GND" if net == "GND" else f"`{net}`")
        src = h.get("source") or (c["note"][0].upper() + c["note"][1:] if "note" in c else "—")
        return (c["line"], c["group"], net, src)
    rows = _runs(model["contacts"], key)
    return "\n".join(["| Contact | Line | Group | Board net | Board source |", "|---|---|---|---|---|"]
                     + [f"| {n} | {' | '.join(k)} |" for n, k in rows])


BLOCKS = (("faceplate-contacts", IFACE_SPEC, table_contacts), ("faceplate-host", PINOUT_SPEC, table_host))


def replace_block(text, name, body):
    start, end = f"<!-- generated:{name}:start -->", f"<!-- generated:{name}:end -->"
    m = re.search(re.escape(start) + r"\n.*?" + re.escape(end), text, re.S)
    if not m:
        raise SystemExit(f"interfaces: no generated:{name} markers")
    return text[:m.start()] + f"{start}\n\n{body}\n\n{end}" + text[m.end():]


# ---- document checks --------------------------------------------------------------------------------------------


def _expand(cell):
    out = []
    for part in cell.split(","):
        part = part.strip()
        if "–" in part:
            a, b = part.split("–")
            out += list(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def flex_errors(model, text):
    """The touch flex §4 Line column and §2.3 pair list against the interface."""
    out = []
    lines = {c["contact"]: c["line"] for c in model["contacts"]}
    sec = text[text.index("## 4. Conductor map"):text.index("## 5.")]
    seen = []
    for row in sec.splitlines():
        m = re.match(r"\| ([\d,– ]+) \| (.*?) \|", row)
        if not m:
            continue
        cs, cell = _expand(m.group(1)), m.group(2).strip()
        want = [lines[c] for c in cs]
        names = [x.strip() for x in cell.split(",")]
        ok = names == want or set(want) == {cell}
        if not ok and cell.endswith("±") and len(cs) == 2:
            ok = want == [cell[:-1] + "+", cell[:-1] + "−"]
        if not ok:
            out.append(f"faceplate-flex §4: contacts {m.group(1)} read {cell!r}, the interface has {', '.join(want)}")
        seen += cs
    if sorted(seen) != sorted(lines):
        out.append("faceplate-flex §4: the conductor map does not list every contact once")
    pairs = [(c["contact"], c["contact"] + 1) for c in model["contacts"]
             if c["line"].endswith("+") and lines.get(c["contact"] + 1) == c["line"][:-1] + "−"]
    m = re.search(r"Pinout v1 pairs consecutive contacts: ((?:\(\d+, \d+\)(?:, )?)+)", text)
    stated = [tuple(map(int, p)) for p in re.findall(r"\((\d+), (\d+)\)", m.group(1))] if m else None
    if stated != pairs:
        out.append(f"faceplate-flex §2.3: the pair list reads {stated}, the interface has {pairs}")
    return out


def identity_errors(model, text):
    """The identity-core paragraph of faceplate-interface §1.1 against the identity_core flags."""
    m = re.search(r"\*\*Identity core\.\*\* Contacts (.*?) and every ground", text)
    stated = sorted(int(x) for x in re.findall(r"\b(\d+)\b(?![^()]*\))", m.group(1))) if m else None
    flagged = sorted(c["contact"] for c in model["contacts"] if c.get("identity_core"))
    if stated != flagged:
        return [f"faceplate-interface §1.1: the identity core reads {stated}, contacts.toml flags {flagged}"]
    return []


# ---- commands ---------------------------------------------------------------------------------------------------


def run(mode, root=ROOT, manifest=None):
    """Render or check every interface; manifest: the libs part record (default: the release the board pins)."""
    model, hat, power = load(root), hat_mount.load(root), faceplate_power.load(root)
    hat_errors = hat_mount.data_errors(hat)
    errors = data_errors(model) + hat_errors + hat_mount.schema_errors(root)
    errors += hat_mount.part_errors(hat, hat_mount.libs_manifest() if manifest is None else manifest)
    blocks = [(n, p, lambda t=t: t(model)) for n, p, t in BLOCKS]
    blocks.append(("faceplate-rails", IFACE_SPEC, lambda: faceplate_power.table_rails(power)))
    if not hat_errors:  # its tables need a whole contact map
        blocks += [(n, HAT_SPEC, lambda t=t: t(hat)) for n, t in hat_mount.BLOCKS]
    for name, path, table in blocks:
        path = root / path.relative_to(ROOT)
        text = path.read_text(encoding="utf-8")
        new = replace_block(text, name, table())
        if new != text:
            if mode == "render":
                path.write_text(new, encoding="utf-8")
                print(f"rendered {path.relative_to(root)}")
            else:
                errors.append(f"{path.relative_to(root)}: generated:{name} is stale (fix: {FIX})")
    iface_text = (root / IFACE_SPEC.relative_to(ROOT)).read_text(encoding="utf-8")
    errors += identity_errors(model, iface_text)
    errors += faceplate_power.errors(power, model["contacts"], iface_text)
    errors += flex_errors(model, (root / FLEX_SPEC.relative_to(ROOT)).read_text(encoding="utf-8"))
    LAST_ERRORS[:] = errors
    for e in errors:
        print(f"interfaces: {e}", file=sys.stderr)
    return 1 if errors else 0


def main(argv):
    if len(argv) != 1 or argv[0] not in ("render", "check"):
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    return run(argv[0])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
