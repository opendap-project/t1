"""Extra candidate stacks from a TOML file (ESCAPE_STACKS=<file>), merged into config.STACKS.

Each `[stack.<name>]` table gives a stack in the engine's keys (see config.py): `roles` per study layer from the
SoC side (SIG, GND, PWR), `signals` (escape layers after the SoC's own), `core` and `sys` (the plane layer of each
rail group), and the optional switches `front_joins`, `decap`, `front_feed`, `plane_joins` and `plane_join_set`;
`note` is free text. A name the study already has, an unknown key or a layer whose role does not fit is refused, so
a variant runs on the same engine as the study's own stacks. Pure Python: no KiCad needed. It runs under KiCad's
Python (3.9 in KiCad 10, no tomllib: tomli, which KiCad ships, is read instead), and reads TOML only when
ESCAPE_STACKS is set.
"""


def _toml():
    try:
        import tomllib
    except ImportError:  # Python < 3.11 (KiCad's)
        import tomli as tomllib
    return tomllib

REQUIRED = ("roles", "signals", "core", "sys")
OPTIONAL = ("front_joins", "decap", "front_feed", "plane_joins", "plane_join_set")
ROLES = ("SIG", "GND", "PWR")


def _errors(name, s):
    out = [f"{name}: missing {k}" for k in REQUIRED if k not in s]
    out += [f"{name}: unknown key {k}" for k in s if k not in REQUIRED + OPTIONAL + ("note",)]
    if out:
        return out
    roles = s["roles"]
    out += [f"{name}: role {r} (one of {', '.join(ROLES)})" for r in roles if r not in ROLES]
    for key in ("core", "sys"):
        k = s[key]
        if not 0 <= k < len(roles) or roles[k] != "PWR":
            out.append(f"{name}: {key} layer {k} is {roles[k] if 0 <= k < len(roles) else 'outside the stack'}, not PWR")
    for k in s["signals"]:
        if not 0 < k < len(roles) or roles[k] != "SIG":
            out.append(f"{name}: signal layer {k} is {roles[k] if 0 <= k < len(roles) else 'outside the stack'}, not SIG")
    if s.get("plane_join_set", "all") not in ("all", "sys"):
        out.append(f"{name}: plane_join_set is all or sys")
    return out


def load(path):
    """{name: stack dict} from the file, without notes; SystemExit naming every problem."""
    with open(path, "rb") as f:
        doc = _toml().load(f)
    found = doc.get("stack", {})
    errors = [e for name, s in found.items() for e in _errors(name, s)]
    if errors:
        raise SystemExit(f"escape: {path}:\n  " + "\n  ".join(errors))
    return {name: {k: v for k, v in s.items() if k != "note"} for name, s in found.items()}


def merge(base, extra):
    """The study's stacks with the extra ones added; a name the study has is refused."""
    clash = sorted(set(base) & set(extra))
    if clash:
        raise SystemExit(f"escape: {', '.join(clash)} is already a stack of the study")
    return {**base, **extra}


def from_env(environ):
    """The stacks of the file ESCAPE_STACKS names, or none."""
    path = environ.get("ESCAPE_STACKS")
    return load(path) if path else {}
