"""The T1 HAT mount (interfaces/hat-mount/, RFC 0025): its data, its checks and the blocks rendered from it.

The mount carries the HAT USB port of hats standard/ interface v2 from the main board to the device-side piece over
the DF40C-50 flat cable. Data: interface.toml, contacts.toml (contact, line, group), power.toml (the T1's power on
the port); board/hardware/pinout/hat-mount-host.toml gives the board net of each line. Rendered from it, in
board/docs/specs/hat-flat-cable.md: §3 (blocks hat-mount-contacts and hat-mount-mating) and §9.1 (block
hat-mount-power). The main board generator reads the receptacle's map from nets(). interface.toml [mating] says how
the cable meets each receptacle; mating_errors() checks it with df40.py, and board_errors() against the main board's
PCB.
"""

from __future__ import annotations

import json
import pathlib
import sys
try:
    import tomllib
except ImportError:  # KiCad 10's Python is 3.9: the tomli it ships (the board's pcbnew scripts import these)
    import tomli as tomllib

GROUPS = ("Fitting", "Power", "Ground", "Pair", "Low-speed", "Spare")
SCHEMAS = (("interfaces/faceplate/interface.toml", "interface"), ("interfaces/faceplate/power.toml", "faceplate-power"), ("interfaces/faceplate/contacts.toml", "interface-contacts"),
           ("interfaces/hat-mount/interface.toml", "interface"), ("interfaces/hat-mount/contacts.toml", "interface-contacts"),
           ("interfaces/hat-mount/power.toml", "hat-port-power"),
           ("board/hardware/pinout/hat-mount-host.toml", "hat-mount-host"))
ROOT = pathlib.Path(__file__).resolve().parent.parent
MAIN_BOARD_PCB = "board/hardware/main-board/t1-main-board.kicad_pcb"
EXIT_KICAD_Y = {"-y": 1, "+y": -1}    # device frame (PCB-M-04, +y toward the top wall) to KiCad's (y down)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import df40  # noqa: E402  (beside this file)
CONTINUOUS, FAULT = 0.70, 1.00  # BRD-049: of a contact's rating, in continuous use and at the fault ceiling


def _toml(path):
    return tomllib.loads(path.read_text(encoding="utf-8"))


def load(root):
    """The mount as {"interface", "contacts", "power", "host"}."""
    d = root / "interfaces" / "hat-mount"
    iface = _toml(d / "interface.toml")
    host = next(i["map"] for i in iface["implementation"] if i.get("map"))
    return {"interface": iface, "contacts": _toml(d / iface["contacts"])["contact"],
            "power": _toml(d / iface["power"]), "host": _toml(root / host)}


def power_counts(model):
    """Contacts per power rail: VBUS, and the ground contacts that are not pair grounds."""
    cs = model["contacts"]
    return (sum(c["group"] == "Power" for c in cs),
            sum(c["group"] == "Ground" and c.get("role") != "pair ground" for c in cs))


def margins(model):
    """(case, current per contact, share of the rating) for each power case, at the per-rail contact count."""
    c, n = model["power"]["contact"], min(power_counts(model))
    cases = [("Interface rating, continuous", c["interface_rating_a"], CONTINUOUS),
             ("Interface fault ceiling", c["fault_ceiling_a"], FAULT)]
    cases += [(t["what"], t["max_a"], CONTINUOUS) for t in model["power"]["trip"]]
    return [(what, amps, amps / n, amps / n / c["rating_a"], limit) for what, amps, limit in cases]


def data_errors(model):
    out = []
    iface, cs, nets = model["interface"], model["contacts"], model["host"]["nets"]
    n = iface["connector"]["contacts"]
    if [c["contact"] for c in cs] != list(range(1, n + 1)):
        out.append(f"hat-mount contacts.toml: contacts are not 1..{n} in order, once each")
    for c in cs:
        if c["group"] not in GROUPS:
            out.append(f"hat-mount contacts.toml: contact {c['contact']} has unknown group {c['group']!r}")
        elif c["group"] in ("Fitting", "Spare"):
            if c["line"] in nets:
                out.append(f"hat-mount-host.toml: {c['group'].lower()} contact {c['contact']} has a net")
        elif c["line"] not in nets:
            out.append(f"hat-mount-host.toml: line {c['line']} (contact {c['contact']}) has no board net")
    lines = {c["line"] for c in cs}
    out += [f"hat-mount-host.toml: line {k} is not on the mount" for k in nets if k not in lines]
    vbus, gnd = power_counts(model)
    if vbus != gnd:
        out.append(f"hat-mount contacts.toml: {vbus} VBUS contacts face {gnd} power grounds")
    for what, _, _, share, limit in margins(model):
        if share > limit + 1e-9:
            out.append(f"hat-mount power.toml: {what}: {share:.0%} of the contact rating, over {limit:.0%} (BRD-049)")
    return out


def mating_errors(model):
    """[mating]: every end meets by the named map, so contact n at one end reaches contact n at the other."""
    m = model["interface"].get("mating")
    if m is None:
        return ["hat-mount interface.toml: no [mating]"]
    out, want = [], df40.named(m["header_meets"])
    for e in m["end"]:
        got = df40.mate(e["header_body_row"], e["cable_leaves_over"])
        if got != want:
            out.append(f"hat-mount interface.toml: the {e['side']} end meets {got[3]} at header contact 3, not "
                       f"{want[3]} ({m['header_meets']}): the cable leaving over row {e['cable_leaves_over']} is the "
                       f"other orientation")
    return out


def board_errors(model, pcb_text):
    """The body end against the main board's PCB: its receptacle where [mating] says, on the back face, the cable
    leaving it over the row the data names, and each contact's board net the line contacts.toml gives it."""
    m = model["interface"].get("mating") or {}
    out = []
    for e in m.get("end", []):
        if "receptacle" not in e:
            continue
        try:
            got, row = df40.board_end_from_pcb(pcb_text, e["receptacle"], EXIT_KICAD_Y[e["cable_exit"]])
        except (ValueError, KeyError) as err:
            out.append(f"hat-mount interface.toml: {e['side']} end: {err}")
            continue
        if row != e["cable_leaves_over"]:
            out.append(f"hat-mount interface.toml: the cable leaves {e['receptacle']} over row {row} on the main "
                       f"board, not {e['cable_leaves_over']}")
        if got != df40.named(m["header_meets"]):
            out.append(f"hat-mount interface.toml: on the main board the header meets {e['receptacle']} "
                       f"otherwise than {m['header_meets']}")
        pads = df40.pcb_pad_nets(pcb_text, e["receptacle"])
        nets = model["host"]["nets"]
        for c in model["contacts"]:
            want, have = nets.get(c["line"]), pads.get(c["contact"], "")
            if want is None:
                if have and not have.startswith("unconnected"):
                    out.append(f"{e['receptacle']} contact {c['contact']}: net {have}, the mount gives none")
            elif have.rsplit("/", 1)[-1] != want.rsplit("/", 1)[-1]:
                out.append(f"{e['receptacle']} contact {c['contact']}: net {have}, the mount gives {want}")
    return out


def part_errors(model, manifest):
    """Every datasheet id in the libs part record, under the maker key of the part key it backs."""
    out, ids = [], {f["id"] for f in manifest.get("file", [])}
    p, c = model["power"], model["interface"]["connector"]
    refs = [(c["body"], c["datasheet"])] + [(r["part"], r["datasheet"]) for r in
                                             p["limit"] + p["trip"] + [p["contact"]]]
    for part, ds in refs:
        if ds not in ids:
            out.append(f"hat-mount: datasheet {ds} is not in the libs part record")
        elif ds.split("/")[0] != part.split("/")[0]:
            out.append(f"hat-mount: datasheet {ds} is not under the maker key of {part}")
    return out


def schema_errors(root):
    """The interface data against interfaces/schemas/ (jsonschema, imported here only: the generator never needs it)."""
    import jsonschema
    out = []
    for rel, name in SCHEMAS:
        schema = json.loads((root / "interfaces" / "schemas" / f"{name}.schema.json").read_text(encoding="utf-8"))
        for e in jsonschema.Draft202012Validator(schema).iter_errors(_toml(root / rel)):
            out.append(f"{rel}: {'/'.join(map(str, e.path)) or '(root)'}: {e.message}")
    return out


def libs_manifest():
    """The libs part record of the release the board pins (this checkout's board/hardware/consumes.py)."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "board" / "hardware"))
    try:
        import consumes
    finally:
        sys.path.pop(0)
    return _toml(pathlib.Path(consumes.dir("libs")) / "parts" / "manifest.toml")


def nets(root=ROOT):
    """{contact: board net or None} for the main board generator, after the data checks."""
    model = load(root)
    errors = data_errors(model)
    if errors:
        raise SystemExit("hat-mount interface data: " + "; ".join(errors))
    return {c["contact"]: model["host"]["nets"].get(c["line"]) for c in model["contacts"]}


# ---- render -----------------------------------------------------------------------------------------------------


def _label(line, count):
    return f"{line} ×{count}" if count > 1 else line


def table_contacts(model):
    classes = next(i["classes"] for i in model["interface"]["implementation"] if i.get("classes"))
    by = {c["contact"]: c for c in model["contacts"]}
    rows = []                       # [first A, last A, A contact, B contact]: equal consecutive rows collapse
    for a in range(1, len(by), 2):
        ca, cb = by[a], by[a + 1]
        if rows and (rows[-1][2]["line"], rows[-1][3]["line"]) == (ca["line"], cb["line"]) and rows[-1][1] == a - 2:
            rows[-1][1] = a
        else:
            rows.append([a, a, ca, cb])
    out = ["| Row A | Net | Class, cable layer | Row B | Net | Class, cable layer |", "|---|---|---|---|---|---|"]
    for first, last, ca, cb in rows:
        k = (last - first) // 2 + 1
        na, nb = (f"{first}–{last} (odd)", f"{first + 1}–{last + 1} (even)") if k > 1 else (first, first + 1)
        out.append(f"| {na} | {_label(ca['line'], k)} | {classes[ca['group']]} "
                   f"| {nb} | {_label(cb['line'], k)} | {classes[cb['group']]} |")
    vbus, gnd = power_counts(model)
    groups = [c["group"] for c in model["contacts"]]
    pair_gnd = sum(c.get("role") == "pair ground" for c in model["contacts"])
    used = sum(g not in ("Fitting", "Spare") for g in groups)
    out += ["", f"Count, from the interface data: {used} conductors (`VBUS` {vbus}, `GND` {gnd} + {pair_gnd} pair "
            f"grounds, {groups.count('Pair') // 2} pairs, `CC`), {groups.count('Spare')} spare positions, "
            f"{groups.count('Fitting')} metal fittings."]
    return "\n".join(out)


def _amps(x):
    t = f"{x:.3f}".rstrip("0")
    return t + "0" if t.endswith(".") else t


def _pct(x):
    return f"{x:.0%}".replace("%", " %")


def table_power(model):
    p = model["power"]
    src, sink, c = p["source"], p["sink"], p["contact"]
    out = [f"- **Source:** {src['voltage']} at {' and '.join(src['levels'])}. {src['note']}",
           f"- **Sink:** {', '.join(sink['voltages'])} only, up to {sink['max_a']:.1f} A. {sink['note']}",
           "", "Why 5 V only: the HAT `VBUS` input path is rated for 5 V.", "",
           "| Part of the input path | Part | Limit | Datasheet |", "|---|---|---|---|"]
    out += [f"| {r['what']} | `{r['part']}` | {r['value']} | `{r['datasheet']}` |" for r in p["limit"]]
    vbus, _ = power_counts(model)
    out += ["", f"Contact margin (BRD-049): {c['name']} {c['rating_a']} A per contact ({c['source']}, "
            f"`{c['datasheet']}`), {vbus} contacts per power rail.", "",
            "| Case | Current | Per contact | Of the rating | Limit |", "|---|---|---|---|---|"]
    out += [f"| {what} | {_amps(amps)} A | {per:.3f} A | {_pct(share)} | ≤ {_pct(limit)} |"
            for what, amps, per, share, limit in margins(model)]
    return "\n".join(out)


def table_mating(model):
    m = model["interface"]["mating"]
    rule = {"row-swapped": "*n* + 1 for odd *n*, *n* − 1 for even *n* (the other row)",
            "end-swapped": "the same row at the other end"}[m["header_meets"]]
    out = ["| End | The cable leaves the receptacle over | Header contact *n* meets receptacle contact |",
           "|---|---|---|"]
    for e in m["end"]:
        where = f"{e['side']} ({e['receptacle']})" if "receptacle" in e else e["side"]
        out.append(f"| {where[0].upper() + where[1:]} | Row {e['cable_leaves_over']} | {rule} |")
    return "\n".join(out)


BLOCKS = (("hat-mount-contacts", table_contacts), ("hat-mount-mating", table_mating), ("hat-mount-power", table_power))
