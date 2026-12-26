"""constraints.toml agrees with the PCB design constraints spec, the product .kicad_dru and the net classes.

Run: python3 -m unittest discover -s board/hardware/rules/tests
"""

from __future__ import annotations

import os
import re
import tomllib
import unittest

RULES = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BOARD = os.path.normpath(os.path.join(RULES, "..", ".."))
SPEC = os.path.join(BOARD, "docs", "specs", "pcb-design-constraints.md")
DRU = os.path.join(RULES, "t1-main-board.kicad_dru")
NETCLASSES = os.path.join(RULES, "netclasses.toml")
SCHEMA = "opendap.t1.pcb-constraints/v1"
ID = r"PCB-[A-Z]+-\d\d"
# How the spec's "Enforced by" column names a method, in the order the data lists them
METHODS = [("DRC", r"\bDRC\b"), ("REV", r"\bREV\b"), ("CHK", r"\bCHK\b"), ("SIM", r"\bSIM\b"), ("NC", r"\bNC\b"),
           ("schematic", r"\bschematic\b"), ("fab-notes", r"fab notes"), ("stackup", r"\bstackup\b"),
           ("case", r"\bcase\b"), ("export", r"\bexport\b"), ("placement", r"[Pp]lacement (tool|build)"),
           ("verification", r"\bV\d-\d\d|\bV\d bench"), ("interface-files", r"interface files"),
           ("grid-origin", r"grid origin"), ("ERC", r"\bERC\b")]
DRC_KINDS = {"rules", "netclass", "rule-area", "via", "kicad"}
LEVELS = {"Q0", "Q1", "Q2", "Q3", "Q4"}


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def constraints():
    with open(os.path.join(RULES, "constraints.toml"), "rb") as fh:
        data = tomllib.load(fh)
    return data, data["constraint"]


def spec_rows():
    """(id, level or None, title, enforced-by cell) of every constraint row, in spec order."""
    header = None
    for line in read(SPEC).splitlines():
        if line.startswith("| ID |"):
            header = True
        elif header and line.startswith("| PCB-"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            m = re.match(rf"({ID})(?: \[(Q\d)\])?", cells[0])
            yield m.group(1), m.group(2), re.sub(r"[`*]", "", cells[1]), cells[-1]


def methods(cell):
    outside = re.sub(r"\([^)]*\)", "", cell)
    return [name for name, pattern in METHODS if re.search(pattern, outside)]


def open_items():
    """Open item number -> the constraint IDs its text names (ranges "PCB-X-01 to X-06" expanded)."""
    spec = read(SPEC)
    items = {}
    for m in re.finditer(r"^(\d+)\. (.*)$", spec[spec.index("## 9. Open items"):], re.M):
        ids = set(re.findall(ID, m.group(2)))
        for r in re.finditer(r"PCB-([A-Z]+)-(\d\d) to (?:PCB-)?(?:[A-Z]+-)?(\d\d)", m.group(2)):
            ids.update(f"PCB-{r.group(1)}-{k:02d}" for k in range(int(r.group(2)), int(r.group(3)) + 1))
        items[int(m.group(1))] = ids
    return items


def dru_rules():
    """Constraint ID -> the levels of its rules in the product .kicad_dru; every rule must be named for one."""
    names = re.findall(r'\(rule "([^"]*)"', read(DRU))
    rules = {}
    for name in names:
        m = re.match(r"T1 PCB-([A-Z]+)-(\d\d(?:/\d\d)*) \[(Q\d)\]: ", name)   # "PCB-I-01/02": one rule, two IDs
        for cid in ([f"PCB-{m.group(1)}-{k}" for k in m.group(2).split("/")] if m else [name]):
            rules.setdefault(cid, set()).add(m.group(3) if m else None)
    return rules


class ConstraintsTest(unittest.TestCase):
    def test_schema(self):
        data, cons = constraints()
        self.assertEqual(data["schema"], SCHEMA)
        ids = [c["id"] for c in cons]
        self.assertEqual(len(ids), len(set(ids)), "a constraint is listed twice")
        known = {name for name, _ in METHODS}
        for c in cons:
            self.assertTrue(c["enforced_by"] or c.get("open"), f"{c['id']}: neither enforced nor open")
            self.assertLessEqual(set(c["enforced_by"]), known, c["id"])
            self.assertIn(c.get("level", "Q1"), LEVELS, c["id"])
            self.assertEqual("DRC" in c["enforced_by"], "drc" in c, f"{c['id']}: drc goes with DRC")
            if "drc" in c:
                self.assertIn(c["drc"], DRC_KINDS, c["id"])
                self.assertEqual(c["drc"] == "via", "drc_via" in c, f"{c['id']}: drc_via goes with via")

    def test_agrees_with_the_spec(self):
        _, cons = constraints()
        rows = list(spec_rows())
        self.assertEqual([c["id"] for c in cons], [r[0] for r in rows])
        for c, (cid, level, title, cell) in zip(cons, rows):
            self.assertEqual(c.get("level"), level, f"{cid}: level")
            self.assertEqual(c["title"], title, f"{cid}: title")
            self.assertEqual(c["enforced_by"], methods(cell), f"{cid}: enforced by")

    def test_open_items_name_their_constraints(self):
        _, cons = constraints()
        items = open_items()
        held = {}
        for c in cons:
            for n in c.get("open", []):
                self.assertIn(c["id"], items.get(n, set()), f"{c['id']}: open item {n}")
                held.setdefault(n, set()).add(c["id"])
        known = {c["id"] for c in cons}
        for n, ids in items.items():
            self.assertEqual(held.get(n, set()), ids & known, f"open item {n}")

    def test_kicad_dru_rules_are_constraints(self):
        _, cons = constraints()
        by_id = {c["id"]: c for c in cons}
        rules = dru_rules()
        self.assertTrue(rules)
        for cid, levels in rules.items():
            self.assertTrue(cid in by_id, f"rule {cid!r} names no constraint")
            self.assertEqual(levels, {by_id[cid].get("level", "Q1")}, f"{cid}: rule level")
            self.assertEqual(by_id[cid].get("drc"), "rules", f"{cid}: has rules, so drc = rules")
        for c in cons:
            if c.get("drc") == "rules":
                self.assertIn(c["id"], rules, f"{c['id']}: drc = rules but the .kicad_dru has none")
            for target in c.get("drc_via", []):
                self.assertIn(target, rules, f"{c['id']}: enforced via {target}, which has no rule")

    def test_netclass_constraints_are_in_the_net_classes(self):
        _, cons = constraints()
        named = set(re.findall(ID, read(NETCLASSES)))
        missing = [c["id"] for c in cons if c.get("drc") == "netclass" and c["id"] not in named]
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
