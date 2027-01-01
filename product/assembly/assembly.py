#!/usr/bin/env python3
"""The T1's mechanical BOM and assembly sequence, per device, from the components' exports.

Usage:
    python3 product/assembly/assembly.py [--check]

Reads product/assembly/assembly.toml (the parts the case does not list, and the order), the case's export
case/export/t1-case-parts.toml (its parts and the operations that fit them) and interfaces/. Every `facts` value is
compared with the file and key it cites ("path#dotted.key", "len:path#dotted.key"); a reference may only name a
components' export/ folder or interfaces/ (product CLAUDE.md: the integration reads exports, never sources). Writes
product/assembly/t1-mech-bom.md and t1-assembly-sequence.md. With --check it writes nothing and fails when a fact
differs, a part is fitted other than once, or an output is not current. Exit status: 0 current or written, 1 a
difference, 2 a reference cannot be read or names a source.
"""

from __future__ import annotations

import os
import re
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
DATA = os.path.join(HERE, "assembly.toml")
CASE = os.path.join(REPO, "case", "export", "t1-case-parts.toml")
BOM = os.path.join(HERE, "t1-mech-bom.md")
SEQUENCE = os.path.join(HERE, "t1-assembly-sequence.md")
SCHEMA = "opendap.t1-assembly/v1"
CASE_SCHEMA = "opendap.t1-case-parts/v1"
NO_TOOL = {"by hand", "none stated"}
ALLOWED = re.compile(r"^(interfaces/|[A-Za-z0-9_./-]*export/)")


class RefError(Exception):
    pass


def resolve(ref, repo=REPO):
    """The value a reference names; only exports and interfaces."""
    mode = "value"
    if ref.startswith("len:"):
        mode, ref = "len", ref[4:]
    path, _, key = ref.partition("#")
    if not ALLOWED.match(path) or ".." in path.split("/"):
        raise RefError("%s: the integration reads only export/ folders and interfaces/" % ref)
    full = os.path.join(repo, path)
    if not key or not os.path.isfile(full):
        raise RefError("%s: no such file or no key" % ref)
    with open(full, "rb") as fh:
        v = tomllib.load(fh)
    for k in key.split("."):
        try:
            v = v[int(k)] if isinstance(v, list) else v[k]
        except (KeyError, IndexError, ValueError, TypeError):
            raise RefError("%s: no key %r" % (ref, k)) from None
    return len(v) if mode == "len" else v


def load(path, schema):
    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    if data.get("schema") != schema:
        raise RefError("%s: schema %r, expected %s" % (path, data.get("schema"), schema))
    return data


def device(data, case):
    """(parts, steps): every part per device (the case's and this file's, each with the step that fits it) and the
    steps in order, a case operation expanded into its title, action, tool, force and check."""
    ops = {o["id"]: o for o in case["operation"]}
    parts = {p["id"]: dict(p, owner="case") for p in case["part"]}
    parts.update({i["id"]: dict(i, owner="product") for i in data["item"]})
    steps = []
    for n, s in enumerate(data["step"], 1):
        if "case" in s:
            if s["case"] not in ops:
                raise RefError("step %d: the case exports no operation %r" % (n, s["case"]))
            o = ops[s["case"]]
            # `with` names what another component brings; the items that bring it replace it
            keys = ("title", "action", "tool", "torque", "force", "check", "source") + (() if s.get("items") else ("with",))
            step = {k: o[k] for k in keys if k in o}
            step["parts"] = list(o["parts"]) + s.get("items", [])
        else:
            step = {k: s[k] for k in ("title", "action", "tool", "torque", "check", "source") if k in s}
            step["parts"] = list(s.get("items", []))
        step.update(n=n, basis=s["basis"])
        steps.append(step)
    return parts, steps


def errors(data, parts, steps, repo=REPO):
    """Facts that differ, files that are missing, parts fitted other than once."""
    out = []
    for e in data["item"] + data["step"]:
        for f in e.get("facts", []):
            got = resolve(f["from"], repo)
            if got != f["value"]:
                out.append("%s: %s is %r, recorded %r" % (e.get("id", e.get("title", e.get("case"))), f["from"], got,
                                                           f["value"]))
        if "file" in e and not os.path.isfile(os.path.join(repo, e["file"])):
            out.append("%s: no %s" % (e["id"], e["file"]))
    fitted = [p for s in steps for p in s["parts"]]
    for p in fitted:
        if p not in parts:
            out.append("a step fits an unknown part %r" % p)
    for p in parts:
        if fitted.count(p) != 1:
            out.append("%s: fitted at %d steps, expected one" % (p, fitted.count(p)))
    return out


def _cell(s):
    return str(s).replace("|", "\\|")


def render_bom(parts, steps):
    at = {p: s["n"] for s in steps for p in s["parts"]}
    rows = sorted(parts.values(), key=lambda p: (at[p["id"]], p["id"]))
    out = ["# OpenDAP T1 mechanical BOM", "",
           "Generated by `product/assembly/assembly.py` from `assembly.toml` and the case's export "
           "(`case/export/t1-case-parts.toml`); do not edit. Per device, with the plain back cover (CASE-025). "
           "The HAT case configuration (CASE-024) is not covered: its device-side piece is not designed yet.", "",
           "Status: **defined** decided and specified; **provisional** decided, values may move; **UNVERIFIED** "
           "typical values, the part not chosen; **open** not designed or not specified.", "",
           "| Part | Qty | Kind | Specification | Status | Source | Step |", "|---|---|---|---|---|---|---|"]
    for p in rows:
        out.append("| %s | %d | %s | %s | %s | %s | %d |" % (_cell(p["name"]), p["qty"], p["kind"], _cell(p["spec"]),
                                                             p["status"], _cell(p["source"]), at[p["id"]]))
    opens = [p for p in rows if p["status"] in ("open", "UNVERIFIED")]
    out += ["", "## Not settled", "", "%d of %d parts:" % (len(opens), len(rows)), ""]
    out += ["- **%s** (%s): %s" % (p["name"], p["status"], p["spec"]) for p in opens]
    return "\n".join(out) + "\n"


def render_sequence(parts, steps):
    out = ["# OpenDAP T1 assembly sequence", "",
           "Generated by `product/assembly/assembly.py` from `assembly.toml` and the case's export "
           "(`case/export/t1-case-parts.toml`); do not edit. Per device, at low scale (prototype), with the plain "
           "back cover (CASE-025).", ""]
    tools = []
    for s in steps:
        out += ["## %d. %s" % (s["n"], s["title"]), ""]
        names = ["%s × %d" % (parts[p]["name"], parts[p]["qty"]) for p in s["parts"]]
        out.append("- **Parts:** " + "; ".join(names + s.get("with", [])))
        out.append("- **Action:** " + s["action"])
        out.append("- **Tool:** " + s["tool"])
        if "torque" in s:
            out.append("- **Torque:** " + s["torque"])
        if "force" in s:
            out.append("- **Force:** " + s["force"])
        out.append("- **Check:** " + s["check"])
        out.append("- **Why here:** " + s["basis"])
        out += ["- **Source:** " + s["source"], ""]
        if s["tool"] not in tools and s["tool"] not in NO_TOOL:
            tools.append(s["tool"])
    out += ["## Tools", ""] + ["- " + t for t in tools]
    return "\n".join(out) + "\n"


def main(argv):
    check = "--check" in argv
    try:
        data, case = load(DATA, SCHEMA), load(CASE, CASE_SCHEMA)
        parts, steps = device(data, case)
        errs = errors(data, parts, steps)
    except RefError as e:
        print("assembly.py: %s" % e, file=sys.stderr)
        return 2
    for e in errs:
        print("assembly.py: %s" % e, file=sys.stderr)
    outs = {BOM: render_bom(parts, steps), SEQUENCE: render_sequence(parts, steps)}
    stale = [p for p, t in outs.items() if not (os.path.isfile(p) and open(p, encoding="utf-8").read() == t)]
    if check:
        for p in stale:
            print("assembly.py: %s is not current: run python3 product/assembly/assembly.py" % os.path.relpath(p, REPO),
                  file=sys.stderr)
        return 1 if errs or stale else 0
    if errs:
        return 1
    for p, t in outs.items():
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(t)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
