"""The faceplate interface's supply rails and backlight caps (interfaces/faceplate/power.toml, schema
opendap.t1.faceplate-power/v1): the §2.2 table of the faceplate interface is rendered from them (block faceplate-rails),
and the caps are checked against the spec's prose (§2.2, §2.3, §6, FI-E03). Called by interfaces.py."""

from __future__ import annotations

try:
    import tomllib
except ImportError:  # KiCad 10's Python is 3.9: the tomli it ships (the board's pcbnew scripts import these)
    import tomli as tomllib

POWER = "interfaces/faceplate/power.toml"


def load(root):
    return tomllib.loads((root / POWER).read_text(encoding="utf-8"))


def _num(x):
    return f"{x:g}"


def errors(power, contacts, spec_text):
    """Each rail's contacts against the contact map, each number against its cell, the caps against the prose."""
    out = []
    lines = {}
    for c in contacts:
        lines.setdefault(c["line"], []).append(c["contact"])
    for r in power["rail"]:
        want = sorted(lines.get(r["rail"], []))
        if sorted(r["contacts"]) != want:
            out.append(f"{POWER}: {r['rail']}: contacts {r['contacts']} are not the contact map's {want}")
        if "budget_ma" in r and f"{_num(r['budget_ma'])} mA" not in r["budget"]:
            out.append(f"{POWER}: {r['rail']}: '{_num(r['budget_ma'])} mA' is not in its budget {r['budget']!r}")
        if "ceiling_a" in r and f"≤ {_num(r['ceiling_a'])} A" not in r["fault_ceiling"]:
            out.append(f"{POWER}: {r['rail']}: '≤ {_num(r['ceiling_a'])} A' is not in its ceiling {r['fault_ceiling']!r}")
    bl = power["backlight"]
    i, vf, leda = (_num(bl[k]) for k in ("current_max_ma", "string_vf_max_v", "leda_max_v"))
    rails = {r["rail"]: r for r in power["rail"]}
    leda_rail = rails.get("BL_LEDA")
    if leda_rail is None:
        out.append(f"{POWER}: no BL_LEDA rail")
    else:
        if f"≤ {leda} V" not in leda_rail["voltage"]:
            out.append(f"{POWER}: BL_LEDA: '≤ {leda} V' is not in its voltage {leda_rail['voltage']!r}")
        if f"{i} mA" not in leda_rail["budget"]:
            out.append(f"{POWER}: BL_LEDA: '{i} mA' is not in its budget {leda_rail['budget']!r}")
    for needle in (f"BL_LEDA at {leda} V in every state", f"**{vf} V**", f"({i} mA full scale", f"(≤ {i} mA)",
                   f"(≤ {vf} V)", f"VF ≤ {vf} V"):
        if needle not in spec_text:
            out.append(f"{POWER}: backlight: {needle!r} is not in the faceplate interface")
    return out


def table_rails(power):
    rows = ["| Rail | Contacts | Voltage | Faceplate budget | Fault ceiling (body) | Body source today | "
            "Capacitance on the faceplate | Notes |", "|---|---|---|---|---|---|---|---|"]
    for r in power["rail"]:
        cells = (r["rail"], ", ".join(str(c) for c in r["contacts"]), r["voltage"], r["budget"], r["fault_ceiling"],
                 r["source"], r["capacitance"], r["notes"])
        rows.append("| " + " | ".join(cells) + " |")
    return "\n".join(rows)
