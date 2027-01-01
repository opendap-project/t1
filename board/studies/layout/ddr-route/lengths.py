#!/usr/bin/env python3
"""LPDDR4X length and skew against PCB-I-05, from the escape (stage S1) and the DDR route (stage S2).

    lengths.py ROUTE.json [ROUTE2.json ...] [--json OUT.json]

Each net's length is the sum of its tracks in the route files, from the SoC ball to the LPDDR4X ball (vias
counted as their layer span, 0 here: the microvias are 0.1 mm or less). Groups: per channel, each DQ byte
(DQ0-7 and DM0 with DQS0, DQ8-15 and DM1 with DQS1) and the CA group (CA, CKE, CS, ODT) with CK. Limits
(PCB-I-05): DQ/DM to DQS within a byte <= 15.2 mm; CA to CK <= 12.7 mm; DQS and CK pair halves <= 0.30 mm;
DQS to CK <= 30.5 mm. Exit 1 when a limit fails.
"""

# SPDX-FileCopyrightText: 2026 The OpenDAP Project
# SPDX-License-Identifier: GPL-3.0-or-later

import json
import math
import re
import sys

LIMITS = {"byte": 15.2, "ca": 12.7, "pair": 0.30, "dqs_ck": 30.5}


def lengths(files):
    out = {}
    for f in files:
        with open(f) as fh:
            d = json.load(fh)
        for t in d.get("tracks", []):
            n = t["net"].split("/")[-1]
            if not n.startswith("DDR_"):
                continue
            out[n] = out.get(n, 0.0) + sum(math.hypot(b[0] - a[0], b[1] - a[1])
                                           for a, b in zip(t["points"], t["points"][1:]))
    return out


def groups(L):
    rows = []
    for ch in ("A", "B"):
        def g(name):
            for k in (name + "_" + ch, name.replace("_CA", "_CA") + "_" + ch):
                if k in L:
                    return L[k]
            k = [n for n in L if re.fullmatch(name + "_" + ch + "(_N)?", n)]
            return L[k[0]] if k else None
        ck = [g("DDR_CLKP"), g("DDR_CLKN")]
        for b in (0, 1):
            dqs = [g("DDR_DQS%dP" % b), g("DDR_DQS%dN" % b)]
            if None not in dqs:
                rows.append(("pair", "DQS%d_%s" % (b, ch), abs(dqs[0] - dqs[1]), LIMITS["pair"]))
                ref = sum(dqs) / 2
                mem = ["DDR_DQ%d" % (8 * b + i) for i in range(8)] + ["DDR_DM%d" % b]
                for m in mem:
                    v = g(m)
                    if v is not None:
                        rows.append(("byte", "%s_%s" % (m[4:], ch), abs(v - ref), LIMITS["byte"]))
                if None not in ck:
                    rows.append(("dqs_ck", "DQS%d_%s" % (b, ch), abs(ref - sum(ck) / 2), LIMITS["dqs_ck"]))
        if None not in ck:
            rows.append(("pair", "CLK_%s" % ch, abs(ck[0] - ck[1]), LIMITS["pair"]))
            ref = sum(ck) / 2
            for n in sorted(L):
                if re.fullmatch(r"DDR_(A\d|CKE\d|CS\d|ODT\d_CA)_%s(_N)?" % ch, n):
                    rows.append(("ca", n[4:], abs(L[n] - ref), LIMITS["ca"]))
    return rows


def main(argv):
    out = argv[argv.index("--json") + 1] if "--json" in argv else None
    files = [a for a in argv if a.endswith(".json") and a != out]
    L = lengths(files)
    rows = groups(L)
    bad = [r for r in rows if r[2] > r[3]]
    for kind, name, v, lim in rows:
        print("%-7s %-14s %7.3f mm  limit %6.2f  %s" % (kind, name, v, lim, "FAIL" if v > lim else "ok"))
    print("nets %d, length %.2f-%.2f mm; %d checks, %d failed" % (len(L), min(L.values()), max(L.values()), len(rows), len(bad)))
    if out:
        with open(out, "w") as fh:
            json.dump({"lengths_mm": {k: round(v, 3) for k, v in sorted(L.items())},
                       "checks": [{"kind": k, "name": n, "value_mm": round(v, 3), "limit_mm": lim} for k, n, v, lim in rows]},
                      fh, indent=1)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
