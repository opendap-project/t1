#!/usr/bin/env python3
"""records: render the tables of the product specs that are records (RFC 0024), or check that they are current.

Run from the t1 root with Python 3.11 or later and jsonschema:

    python3 product/records/records.py render    # rewrite the generated blocks and the reference
    python3 product/records/records.py check     # exit 1 when a record, a spec or the reference disagrees

The records, each validated by its schema in product/records/schemas/:

- experience-budgets.toml (opendap.experience-budgets/v1): every table of product/docs/specs/experience-budgets.md,
  one block per section;
- controls-and-status-led.toml (opendap.controls-and-status-led/v1): the press, combination, pattern and base-set
  tables of product/docs/specs/controls-and-status-led.md;
- envelope.toml (opendap.envelope/v1): the body envelope, case walls and thickness stack, the stack table of
  product/docs/specs/case-board-interface.md.

The export, product/export/ (export.py): the records and their schemas, with component.yaml listing them in the
component export contract's records domain; render writes it and check fails while it differs.

A generated table sits between `<!-- BEGIN GENERATED product/records/records.py <record>:<block> -->` and
`<!-- END GENERATED -->` (RFC 0018 §4); the text outside the markers stays hand-written. The whole reference of both
schemas is generated into product/docs/reference/records.md.
"""

from __future__ import annotations

import json
import pathlib
import re
import sys
import tomllib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import export  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOL = "product/records/records.py"
RECORDS = "product/records"
REFERENCE = "product/docs/reference/records.md"
FIX = f"python3 {TOOL} render"
NAMES = ("experience-budgets", "controls-and-status-led", "envelope")
BLOCK = re.compile(r"<!-- BEGIN GENERATED (\S+) (\S+):(\S+) -->\n(.*?)<!-- END GENERATED -->", re.S)


# ---- data -------------------------------------------------------------------------------------------------------


def load(root=ROOT):
    """{name: record} for every record."""
    return {n: tomllib.loads((root / RECORDS / f"{n}.toml").read_text(encoding="utf-8")) for n in NAMES}


def schemas(root=ROOT):
    """{name: JSON schema} for every record."""
    return {n: json.loads((root / RECORDS / "schemas" / f"{n}.schema.json").read_text(encoding="utf-8")) for n in NAMES}


def schema_errors(doc, schema, label):
    """The JSON-schema errors of one record, each as a sentence."""
    import jsonschema  # noqa: PLC0415 (only the check needs it)

    validator = jsonschema.Draft202012Validator(schema)
    out = []
    for e in sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path)):
        where = "/".join(str(p) for p in e.absolute_path) or "(top)"
        out.append(f"{label}: {where}: {e.message}")
    return out


def _num(x):
    return f"{x:g}" if isinstance(x, float) else str(x)


def _unique(items, label, out):
    seen = set()
    for it in items:
        if it["id"] in seen:
            out.append(f"{label}: id {it['id']} appears twice")
        seen.add(it["id"])


MEASURE_OPS = {"lower": ("≤", ">", ">"), "higher": ("≥", "<", "<")}


def budget_errors(doc, label="experience-budgets.toml"):
    """Consistency of the budgets beyond the schema: ids, sections, courses and measures."""
    out = []
    _unique(doc["section"], label, out)
    _unique(doc["metric"], label, out)
    order = [s["id"] for s in doc["section"]]
    seen = []
    for m in doc["metric"]:
        sec = m["section"]
        if sec not in order:
            out.append(f"{label}: {m['id']}: section {sec} is not declared")
            continue
        if not m["id"].startswith(sec + "."):
            out.append(f"{label}: {m['id']}: the id does not start with its section, {sec}.")
        if seen and seen[-1] != sec and sec in seen:
            out.append(f"{label}: {m['id']}: the metrics of section {sec} are not together")
        if not seen or seen[-1] != sec:
            seen.append(sec)
        course = m.get("course")
        if course and not m["metric"].endswith(f"({course})"):
            out.append(f"{label}: {m['id']}: course {course} is not the one the metric's text names")
        if not course and re.search(r"\((LOS|W1|W2|BODY|COEX)\)$", m["metric"]):
            out.append(f"{label}: {m['id']}: the metric's text names a course and the entry has none")
        meas = m.get("measure")
        if meas:
            for key, op in zip(("ideal", "warning", "hard"), MEASURE_OPS[meas["better"]]):
                want = f"{op} {_num(meas[key])} {meas['unit']}"
                if not m[key].startswith(want):
                    out.append(f"{label}: {m['id']}: measure {key} is {want!r}, the text says {m[key]!r}")
    if [s for s in order if s not in seen]:
        out.append(f"{label}: sections without metrics: {', '.join(s for s in order if s not in seen)}")
    return out


def _has(text, needle, label, what, out):
    if needle not in text:
        out.append(f"{label}: {what}: {needle!r} is not in its text {text!r}")


def controls_errors(doc, label="controls-and-status-led.toml"):
    """Consistency of the controls and status LED beyond the schema: each number matches its text."""
    out = []
    for key in ("press", "combination", "pattern", "state"):
        _unique(doc[key], label, out)
    for p in doc["press"]:
        if "threshold_ms" in p:
            ms = p["threshold_ms"]
            _has(p["duration"], f"{ms} ms" if ms < 1000 else f"{ms / 1000:g} s", label, f"press {p['id']}", out)
    for c in doc["combination"]:
        if not c["id"].startswith(c["device"] + "."):
            out.append(f"{label}: combination {c['id']}: the id does not start with its device state, {c['device']}.")
    doubles = [c for c in doc["combination"] if "double" in c["combination"]]
    if not doubles:
        out.append(f"{label}: no combination gives a double press for double_press_ms")
    for c in doubles:
        _has(c["result"], f"within {doc['double_press_ms']} ms", label, f"combination {c['id']}", out)
    patterns = {p["id"]: p for p in doc["pattern"]}
    for p in doc["pattern"]:
        period, on = p.get("period_ms"), p.get("on_ms")
        if period and on:
            _has(p["definition"], f"{1000 / period:g} Hz, {100 * on / period:g} % duty", label, f"pattern {p['id']}", out)
        elif period:
            _has(p["definition"], f"{period / 1000:g} s period", label, f"pattern {p['id']}", out)
        elif on:
            _has(p["definition"], f"{on} ms", label, f"pattern {p['id']}", out)
    ranked = [s for s in doc["state"] if "priority" in s]
    if [s["priority"] for s in ranked] != list(range(1, len(ranked) + 1)):
        out.append(f"{label}: the priorities are not 1..{len(ranked)} in order, once each")
    if len(doc["state"]) - len(ranked) > 1:
        out.append(f"{label}: more than one state without a priority")
    if not 1 <= doc["protected_priority"] < len(ranked):
        out.append(f"{label}: protected_priority {doc['protected_priority']} is not a priority below the lowest")
    for s in doc["state"]:
        pid = s.get("pattern_id")
        if pid and pid not in patterns:
            out.append(f"{label}: state {s['id']}: pattern_id {pid} is not a pattern")
        elif pid:
            _has(s["pattern"], patterns[pid]["pattern"], label, f"state {s['id']}", out)
        if "every_ms" in s:
            _has(s["pattern"], f"every {s['every_ms'] / 1000:g} s", label, f"state {s['id']}", out)
    if doc["battery_critical_percent"] >= doc["battery_low_percent"]:
        out.append(f"{label}: battery_critical_percent is not below battery_low_percent")
    texts = " ".join(s["state"] for s in doc["state"])
    for key in ("battery_low_percent", "battery_critical_percent"):
        _has(texts, f"({doc[key]} % or less", label, key, out)
    return out


def body_text(body):
    """The body's dimensions as the specs write them: 62.5 × 95.0 × 25.0 mm."""
    return " × ".join(f"{body[k]:.1f}" for k in ("width_mm", "height_mm", "thickness_mm")) + " mm"


def envelope_errors(doc, label="envelope.toml", root=ROOT):
    """Consistency of the envelope beyond the schema: ids, the stack against the body, the body against the spec."""
    out = []
    _unique(doc["layer"], label, out)
    total = round(sum(x["thickness_mm"] for x in doc["layer"]), 6)
    if abs(total - doc["body"]["thickness_mm"]) > 1e-6:
        out.append(f"{label}: the layers add up to {total:g} mm, the body is {doc['body']['thickness_mm']:g} mm thick")
    spec = root / doc["spec"]
    if spec.exists():
        _has(spec.read_text(encoding="utf-8"), body_text(doc["body"]), label, "body", out)
    return out


def data_errors(root=ROOT):
    """Every error in the records: schema first, then consistency."""
    recs, sch = load(root), schemas(root)
    out = []
    for n in NAMES:
        out += schema_errors(recs[n], sch[n], f"{n}.toml")
    if out:
        return out
    return (budget_errors(recs["experience-budgets"]) + controls_errors(recs["controls-and-status-led"])
            + envelope_errors(recs["envelope"], root=root))


# ---- rendering --------------------------------------------------------------------------------------------------


def table(header, rows):
    """A Markdown table, cells as given."""
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    return "\n".join(lines + ["| " + " | ".join(r) + " |" for r in rows]) + "\n"


def blocks(recs):
    """{(record, block): table} for every generated table."""
    out = {}
    b = recs["experience-budgets"]
    for s in b["section"]:
        rows = [(m["metric"], m["ideal"], m["warning"], m["hard"], m["basis"]) for m in b["metric"] if m["section"] == s["id"]]
        out[("experience-budgets", s["id"])] = table(("Metric", "Ideal", "Warning", "Hard limit", "Basis"), rows)
    c = recs["controls-and-status-led"]
    out[("controls-and-status-led", "press")] = table(
        ("Press", "Duration", "Reference"), [(p["press"], p["duration"], p["reference"]) for p in c["press"]])
    for dev in ("off", "on"):
        out[("controls-and-status-led", f"device-{dev}")] = table(
            ("Combination", "Result", "Reference"),
            [(x["combination"], x["result"], x["reference"]) for x in c["combination"] if x["device"] == dev])
    out[("controls-and-status-led", "pattern")] = table(
        ("Pattern", "Definition (proposed)"), [(p["pattern"], p["definition"]) for p in c["pattern"]])
    out[("controls-and-status-led", "state")] = table(
        ("Priority", "State", "Colour", "Pattern", "IEC 60073 meaning"),
        [(str(s.get("priority", "—")), s["state"], s["colour"], s["pattern"], s["meaning"]) for s in c["state"]])
    e = recs["envelope"]
    rows = [(x["layer"], _num(x["thickness_mm"]), x["source"]) for x in e["layer"]]
    rows.append(("**Body**", f"**{_num(e['body']['thickness_mm'])}**", e["body"]["source"]))
    out[("envelope", "stack")] = table(("Layer, front to back", "Thickness (mm)", "Source"), rows)
    return out


def _type(prop):
    if "const" in prop:
        return f"`{json.dumps(prop['const'])}`"
    if "enum" in prop:
        return " or ".join(f"`{json.dumps(v)}`" for v in prop["enum"])
    t = prop.get("type", "")
    if t == "array":
        return "array of tables"
    return t


def reference(sch):
    """The whole generated reference of every schema."""
    src = f"{RECORDS}/schemas/"
    lines = [f"<!-- @generated by {TOOL} from {src}; do not edit -->", "", "# Product records", "",
             "The schemas of the product records (RFC 0024), from `product/records/schemas/`. Each record is a TOML "
             "file in `product/records/` whose first key, `schema`, names its schema; the specs' tables are rendered "
             f"from it (`{FIX}`).", ""]
    for n in NAMES:
        s = sch[n]
        lines += [f"## `{s['properties']['schema']['const']}`", "", s["title"].split(": ", 1)[1].capitalize() + ".",
                  "", f"Record: `{RECORDS}/{n}.toml`. Schema: `{src}{n}.schema.json`.", ""]
        lines += _fields(s, "Key").splitlines() + [""]
        for key, prop in s["properties"].items():
            if prop.get("type") == "array":
                lines += [f"### `[[{key}]]`", ""]
                if prop.get("description"):
                    lines += [prop["description"], ""]
                lines += _fields(prop["items"], "Key").splitlines() + [""]
            elif prop.get("type") == "object" and "properties" in prop:
                lines += [f"### `{key}`", ""] + _fields(prop, "Key").splitlines() + [""]
        for key, prop in s["properties"].get("metric", {}).get("items", {}).get("properties", {}).items():
            if prop.get("type") == "object":
                lines += [f"### `[[metric]].{key}`", "", prop["description"], ""]
                lines += _fields(prop, "Key").splitlines() + [""]
    return "\n".join(lines).rstrip("\n") + "\n"


def _fields(obj, head):
    req = set(obj.get("required", []))
    rows = []
    for key, prop in obj["properties"].items():
        rows.append((f"`{key}`", _type(prop), "yes" if key in req else "no", prop.get("description", "")))
    return table((head, "Type", "Required", "Meaning"), rows)


def spec_text(text, gen, name):
    """The spec text with its blocks of record `name` re-rendered, and the blocks found."""
    found = set()

    def sub(m):
        tool, rec, blk = m.group(1), m.group(2), m.group(3)
        if tool != TOOL or rec != f"{RECORDS}/{name}.toml":
            return m.group(0)
        found.add(blk)
        body = gen.get((name, blk))
        if body is None:
            return m.group(0)
        return f"<!-- BEGIN GENERATED {tool} {rec}:{blk} -->\n\n{body}\n<!-- END GENERATED -->"

    return BLOCK.sub(sub, text), found


def run(mode, root=ROOT):
    """Render or check; returns the process exit status."""
    errs = data_errors(root)
    if errs:
        print("\n".join(errs), file=sys.stderr)
        return 1
    recs, sch = load(root), schemas(root)
    gen = blocks(recs)
    stale = []
    for n in NAMES:
        path = root / recs[n]["spec"]
        old = path.read_text(encoding="utf-8")
        new, found = spec_text(old, gen, n)
        missing = sorted(b for (r, b) in gen if r == n and b not in found)
        unknown = sorted(b for b in found if (n, b) not in gen)
        if missing or unknown:
            print(f"{recs[n]['spec']}: blocks missing {missing}, unknown {unknown}", file=sys.stderr)
            return 1
        if new != old:
            stale.append((path, new))
    ref = root / REFERENCE
    want = reference(sch)
    if not ref.exists() or ref.read_text(encoding="utf-8") != want:
        stale.append((ref, want))
    stale += [(p, d) for p, d in export.stale(root)]
    if mode == "render":
        for path, text in stale:
            if text is None:
                path.unlink()
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
        return 0
    for path, _ in stale:
        print(f"{path.relative_to(root)}: not current; run {FIX}", file=sys.stderr)
    return 1 if stale else 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv not in (["render"], ["check"]):
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    return run(argv[0])


if __name__ == "__main__":
    sys.exit(main())
