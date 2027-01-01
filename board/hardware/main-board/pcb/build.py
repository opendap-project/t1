#!/usr/bin/env python3
"""Build the T1 main board's placement: t1-main-board.kicad_pcb from the schematic.

Run from anywhere with Python 3.11 or later (KiCad 10 installed):

    python3 hardware/main-board/pcb/build.py            # board + placement-result.json
    python3 hardware/main-board/pcb/build.py --drc      # and KiCad's DRC with the composed rules
    python3 hardware/main-board/pcb/build.py --incremental [--move REF,REF]   # keep the committed placement
    python3 hardware/main-board/pcb/build.py --full     # place every part again by the search

Placement mode: incremental (incremental.py) once the board has committed route data (ROUTE_DATA)
or with --incremental: every part keeps its committed position except the parts the change touches
(new, removed, or no longer legal where they stand, and those --move names); a part with no room
stops the build with the smallest set of parts it would have to move. Otherwise, or with --full,
the search places every part (placement variants below).

Steps: export the netlist with kicad-cli; read every footprint's geometry with KiCad's Python
(fpgeom.py); take part heights from the 3D models (heights.py); place (placement.py, plan.py);
check what DRC does not (checks.py) and that every converter's and IC's capacitors stand within
their bound of the pins they serve (proximity.py: the build fails otherwise) and that the interfaces
plan.FACING names face their partners (facing.py: a must row fails the build); write the board
with KiCad's Python (kicad_write.py); report
the area budget and occupancy (occupancy.py) in placement-result.json. Nothing here is edited by
hand: change plan.py or the tools and run again. The same inputs give the same board.
Environment: kicad-cli is $KICAD_CLI, else KiCad.app's ($KICAD_APP), else PATH (board/hardware/kicadcli.py); KICAD_PY
overrides KiCad.app's Python. Every KiCad process runs with ODAP_LIBS_DIR at the libs checkout
board/component.toml pins (kicadcli.env), so the DRC summary in placement-result.json never counts missing libraries.
"""

from __future__ import annotations

import datetime
import glob
import json
import os
import subprocess
import sys
import tempfile
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import incremental  # noqa: E402
import kicadcli  # noqa: E402  board/hardware: $KICAD_CLI, KiCad.app, PATH
import checks  # noqa: E402
import facing  # noqa: E402
import geometry as g  # noqa: E402
import heights as hmod  # noqa: E402
import netlist as nlmod  # noqa: E402
import occupancy  # noqa: E402
import placement  # noqa: E402
import plan  # noqa: E402
import planes  # noqa: E402
import silklands  # noqa: E402
import proximity  # noqa: E402
import variants as pcb_variants  # noqa: E402
import zones  # noqa: E402

PROJECT = os.path.abspath(os.path.join(HERE, ".."))
BOARD_REPO = os.path.abspath(os.path.join(PROJECT, "..", ".."))
NAME = "t1-main-board"
SCH = os.path.join(PROJECT, NAME + ".kicad_sch")
PCB = os.path.join(PROJECT, NAME + ".kicad_pcb")
STACKUP = os.path.join(BOARD_REPO, "hardware", "stackup", "stackup-v4.toml")
RESULT = os.path.join(HERE, "placement-result.json")
# committed route data: its presence switches the build to incremental placement (an engineering
# change after routing never re-places a zone)
ROUTE_DATA = os.path.join(HERE, "..", "route")
KICAD_CLI = kicadcli.cli() or "kicad-cli"
KICAD_PY = os.environ.get("KICAD_PY", kicadcli.app() + "/Contents/Frameworks/Python.framework/Versions/Current/bin/python3")
ISSUE_DATE = os.environ.get("T1_ISSUE_DATE", "2026-10-27")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, env=kicadcli.env())
    if r.returncode != 0:
        sys.stderr.write(r.stdout + r.stderr)
        raise SystemExit("failed: " + " ".join(cmd[:3]))
    return r.stdout


# ------------------------------------------------------------------ stackup (stackup v4)

def stackup_spec():
    """KiCad stackup layers from hardware/stackup/stackup-v4.toml (stackup v4 §2)."""
    with open(STACKUP, "rb") as fh:
        st = tomllib.load(fh)
    cu_names = {"L1": "F.Cu", "L2": "In1.Cu", "L3": "In2.Cu", "L4": "In3.Cu", "L5": "In4.Cu", "L6": "In5.Cu",
                "L7": "In6.Cu", "L8": "B.Cu"}
    layers = [{"name": "F.SilkS", "type": "Top Silk Screen"}, {"name": "F.Paste", "type": "Top Solder Paste"}]
    nd = 0
    total = 0.0
    for L in st["layer"]:
        t = L["thickness_um"] / 1000.0
        total += t
        if L["type"] == "mask":
            top = L["name"].endswith("top")
            layers.append({"name": "F.Mask" if top else "B.Mask", "type": "Top Solder Mask" if top else "Bottom Solder Mask",
                           "thickness": t, "epsilon_r": L["er"]})
        elif L["type"] == "copper":
            layers.append({"name": cu_names[L["name"]], "type": "copper", "thickness": t})
        else:
            nd += 1
            core = L["name"].lower().startswith("core")
            layers.append({"name": "dielectric %d" % nd, "type": "core" if core else "prepreg", "thickness": t,
                           "material": L["material"].split(" (")[0][:40], "epsilon_r": L["er"]})
    layers += [{"name": "B.Paste", "type": "Bottom Solder Paste"}, {"name": "B.SilkS", "type": "Bottom Silk Screen"}]
    return {"layers": layers, "thickness": round(total, 4), "finish": "ENIG"}


# ------------------------------------------------------------------ spec

def rule_areas():
    out = []
    for z, r, layers in zones.rule_areas():
        out.append({"name": "ZONE_" + z, "rect": list(r), "layers": layers})
    for k, r in sorted(zones.corridors().items()):
        out.append({"name": "ZONE_CORRIDOR", "rect": list(r), "layers": zones.CU})
    out.append({"name": "BATTERY_POCKET", "rect": list(g.battery_pocket_area()), "layers": ["B.Cu"]})
    out.append({"name": "BATTERY_CONNECTOR", "rect": list(g.contact_window()), "layers": ["B.Cu"]})
    out.append({"name": "BATTERY_CONTACT_EMPTY", "rect": list(g.contact_empty()), "layers": ["B.Cu"]})
    out.append({"name": "BATTERY_ESD", "rect": list(g.contact_esd_area()), "layers": ["B.Cu"]})
    # analog audio (floorplan v1 §4 item 5): x < -6.2, y < -14
    out.append({"name": "AUDIO_ANALOG", "rect": [-g.HX, -g.HY, g.X_AUDIO, -14.0], "layers": zones.CU})
    sx, sy = 15.5 / 2 + 1.0, 14.4 / 2 + 1.0       # RK3566 body + 1 mm (as the floorplan study)
    out.append({"name": "BGA_ESCAPE", "rect": [plan.SOC[0] - sx, plan.SOC[1] - sy, plan.SOC[0] + sx, plan.SOC[1] + sy],
                "layers": zones.CU})
    return out


def drawings_and_texts():
    d, t = [], []
    d.append({"rect": list(g.DISP), "layer": "User.1"})
    t.append({"x": 0, "y": g.DISP[3] - 1.5, "text": "PCB-Z-03 front under the display: parts <= 1.0 mm", "layer": "User.1", "size": 0.8})
    d.append({"rect": list(g.FP), "layer": "User.1"})
    t.append({"x": 0, "y": g.FP[3] - 1.0, "text": "faceplate connection area: FH35C and its ESD only", "layer": "User.1", "size": 0.6})
    d.append({"rect": list(g.POCKET), "layer": "User.2"})
    t.append({"x": 0, "y": g.POCKET[3] - 1.5, "text": "PCB-Z-01 back under the pocket: parts <= 1.5 mm", "layer": "User.2", "size": 0.8})
    t.append({"x": 0, "y": -g.HY + 1.2, "text": "PCB-Z-02 bottom band <= 14.2 mm", "layer": "User.2", "size": 0.6})
    d.append({"rect": list(g.SPEAKER_CHAMBER), "layer": "User.2"})
    t.append({"x": (g.SPEAKER_CHAMBER[0] + g.SPEAKER_CHAMBER[2]) / 2, "y": g.SPEAKER_CHAMBER[3] - 0.8,
              "text": "PCB-Z-10 speaker chamber <= 6.5 mm", "layer": "User.2", "size": 0.5})
    t.append({"x": 0, "y": g.HY - 1.2, "text": "PCB-Z-02 top band <= 14.2 mm", "layer": "User.2", "size": 0.6})
    for z, r, layers in zones.rule_areas():
        if "F.Cu" in layers and (r[2] - r[0]) > 8 and (r[3] - r[1]) > 8:
            t.append({"x": (r[0] + r[2]) / 2, "y": (r[1] + r[3]) / 2, "text": z, "layer": "User.3", "size": 1.5})
    ir = plan.IDENTITY["rect"]
    for i, line in enumerate(plan.IDENTITY["lines"]):
        t.append({"x": (ir[0] + ir[2]) / 2, "y": ir[3] - 1.2 - 1.4 * i, "text": line, "layer": "B.SilkS",
                  "size": plan.IDENTITY["size"], "stroke": 0.15})
    return d, t


def footprint_specs(nl, placed, geom):
    out = []
    for ref in sorted(placed):
        p = placed[ref]
        c = nl.components[ref]
        fields = dict(c.fields)
        if ref in plan.THERMAL_HOT:
            fields["Thermal"] = "hot"
        if ref in plan.REWORK_BGA:
            fields["Rework"] = "BGA"
        if c.block == "blk.charger-battery" and c.ref.startswith("D") and any(
                nlmod.short(n).endswith(("BAT_MID", "BAT_NTC")) for n in c.nets):
            fields["ESD"] = "battery"
        ph = plan.PLACEHOLDER.get(c.footprint)
        if ph:
            fields["Placeholder"] = ph[1]
        stock = silklands.stock_of(c.footprint)      # tables are kept by the stock id
        if stock in plan.CRAFT_EXEMPT:
            fields["Craft_Exempt"] = plan.CRAFT_EXEMPT[stock]
        sheet = c.sheet_names.rstrip("/").rsplit("/", 1)[-1] if c.sheet_names else ""
        out.append({"ref": ref, "fpid": c.footprint, "x": p.x, "y": p.y, "rot": p.rot, "side": p.side,
                    "value": c.value, "fields": fields, "path": c.path, "sheetname": sheet,
                    "sheetfile": c.sheet_file, "dnp": c.dnp, "pins": c.pins,
                    "exclude_bom": c.exclude_bom or c.ref.startswith("TP"),   # the symbol's, kept in parity
                    "model": plan.model_for(stock, fields.get("MPN", "")),
                    "placeholder": {"courtyard": list(ph[0])} if ph else None})
    for ref, x, y, side, kind in plan.FIDUCIALS:
        out.append({"ref": ref, "fpid": plan.FIDUCIAL_FP, "x": x, "y": y, "rot": 0, "side": side, "value": "Fiducial",
                    "fields": {}, "board_only": True, "exclude_bom": True, "fiducial": kind, "pins": {}})
    return out


# ------------------------------------------------------------------ main

def want_incremental() -> bool:
    if "--full" in sys.argv:
        return False
    return "--incremental" in sys.argv or os.path.exists(ROUTE_DATA)


def moves() -> list:
    """--move REF,REF: parts the incremental placement places again."""
    if "--move" not in sys.argv:
        return []
    i = sys.argv.index("--move")
    if i + 1 >= len(sys.argv):
        raise SystemExit("--move needs a comma-separated list of references")
    return [r for r in sys.argv[i + 1].split(",") if r]


def apply_route(tmp):
    """Apply route/route.json to the board with the pinned tools' odw route (tools electronics/pcb/route), after
    checking that the placement it was routed on is the board's: a stale route stops the build."""
    data = os.path.join(ROUTE_DATA, "route.json")
    if not os.path.isfile(data):
        print("route data: none (placement only)")
        return
    import consumes  # board/hardware: the pinned tools checkout
    route_py = os.path.join(consumes.dir("tools"), "electronics", "pcb", "route", "route.py")
    with open(data) as fh:
        route = json.load(fh)
    if "placement_scope" in route:
        # the parts within reach of the route (route_scope.py): a change elsewhere keeps the route
        import route_scope
        import route_stamp
        changed = route_scope.check(route["placement_scope"], route_stamp.read_parts(PCB), route)
        if changed:
            raise SystemExit("route/route.json: the placement under the route changed (%s): route again"
                             % ", ".join(changed))
    else:
        want = route.get("placement_digest")
        got = run([KICAD_PY, os.path.join(os.path.dirname(route_py), "kicadboard.py"), "digest", PCB]).strip()
        if want != got:
            raise SystemExit("route/route.json was routed on another placement (%s, the board is %s): route again"
                             % (want, got))
    os.environ["KICAD_PYTHON"] = KICAD_PY
    run([sys.executable, route_py, "apply", PCB, data, os.path.join(ROUTE_DATA, "profile.toml"), "--fill"])
    print("route data applied (stage %s): %d tracks, %d vias, %d zones" % (
        route.get("stage"), len(route.get("tracks", [])), len(route.get("vias", [])), len(route.get("zones", []))))


def main():
    want_drc = "--drc" in sys.argv
    with tempfile.TemporaryDirectory() as tmp:
        net = os.path.join(tmp, NAME + ".net")
        run([KICAD_CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", net, SCH])
        geom_path = os.path.join(tmp, "geom.json")
        run([KICAD_PY, os.path.join(HERE, "fpgeom.py"), net, geom_path, plan.FIDUCIAL_FP])
        with open(geom_path) as fh:
            geom = json.load(fh)
        nl = nlmod.load(net)
        for fpid, (cy, _) in plan.PLACEHOLDER.items():
            geom[fpid] = {"courtyard": list(cy), "pads": None, "holes": [], "pad_pos": {}, "pad_count": 0, "models": []}
        missing = sorted({c.footprint for c in nl.components.values() if geom.get(c.footprint) is None})
        if missing:
            raise SystemExit("footprints not found: " + ", ".join(missing))
        hts = {r: hmod.height(c.footprint, geom[c.footprint], c.fields.get("MPN", ""))[0]
               for r, c in nl.components.items()}
        # placement variants (placement.Placer.VARIANTS): the first with every part placed and every
        # capacitor within its bound, else the one with the fewest failures, then the fewest beyond
        best = None
        report = None
        if want_incremental():
            with open(RESULT) as fh:
                kept = json.load(fh)
            k = kept["placement_variant"]["index"]
            pl_ = placement.Placer(nl, geom, hts, placement.Placer.VARIANTS[k])
            report = incremental.run(pl_, kept, placement.edge_rotations(nl, geom), move=moves())
            print("incremental placement: %d kept, placed again %s, new %s, removed %s" % (
                report["kept"], ", ".join("%s (%s)" % kv for kv in sorted(report["placed_again"].items())) or "none",
                ", ".join(report["new"]) or "none", ", ".join(report["removed"]) or "none"))
            best = ((len(pl_.failed), 0, 0), k, pl_, dict(pl_.placed), dict(pl_.failed))
        for k, opts in enumerate(placement.Placer.VARIANTS if best is None else ()):
            pl_ = placement.Placer(nl, geom, hts, opts)
            pd_, fd_ = pl_.run(placement.edge_rotations(nl, geom))
            bad_ = [r for r in proximity.check(nl, pl_.pad_xy, set(pd_), placement.is_switch_node) if not r["ok"]]
            score = (len(fd_), len(bad_), sum(r["mm"] - r["bound"] for r in bad_))
            print("placement variant %d %s: %d failed, %d capacitors beyond their bound" % (k, opts, len(fd_), len(bad_)))
            if best is None or score < best[0]:
                best = (score, k, pl_, pd_, fd_)
            if score[:2] == (0, 0):
                break
        _, variant, placer, placed, failed = best

        spec = {"seed": 7, "copper_layers": 8, "stackup": stackup_spec(), "outline": [-g.HX, -g.HY, g.HX, g.HY], "corner_radius": g.CORNER_R,
                "title_block": {"title": "OpenDAP T1 main board", "revision": "A", "date": ISSUE_DATE,
                                "company": "The OpenDAP Project",
                                "comment1": "Placement stage: parts placed, not routed",
                                "comment2": "CERN-OHL-S-2.0"},
                "holes": [{"ref": "H%d" % i, "x": x, "y": y, "d": g.HOLE_D} for i, (x, y) in enumerate(g.HOLES, 1)]
                + [{"ref": r, "x": x, "y": y, "d": min(dx, dy), "size": [dx, dy]} for r, x, y, dx, dy in g.DATUMS],
                "rule_areas": rule_areas(), "footprints": footprint_specs(nl, placed, geom)}
        spec["drawings"], spec["texts"] = drawings_and_texts()
        spec_path = os.path.join(tmp, "spec.json")
        with open(spec_path, "w") as fh:
            json.dump(spec, fh)
        print(run([KICAD_PY, os.path.join(HERE, "kicad_write.py"), spec_path, PCB]).strip().splitlines()[-1])
        # KiCad 10 design variants: the schematic's per-variant data onto the footprints (variants.py)
        descs = {}
        for vf in sorted(glob.glob(os.path.join(HERE, "..", "..", "variants", "*.toml"))):
            with open(vf, "rb") as fh:
                vd = tomllib.load(fh)
            descs[vd.get("name", "")] = vd.get("description", "")
        vinfo = pcb_variants.apply(PCB, os.path.dirname(PCB), descs)
        print("variant data on the board: %d parts, variants %s" % (vinfo["parts"], ", ".join(vinfo["variants"]) or "none"))
        # routing stage S0: the planes (planes.py); then the committed route data (route/), when there is any
        # (pcbnew rewrites the project file beside a board it saves; the generator owns it, so it is kept)
        pro = PCB[:-len(".kicad_pcb")] + ".kicad_pro"
        with open(pro, "rb") as fh:
            pro_bytes = fh.read()
        planes_path = os.path.join(tmp, "planes.json")  # computed here: geometry needs Python 3.11, pcbnew runs 3.9
        with open(planes_path, "w") as fh:
            json.dump(planes.planes(), fh)
        print(run([KICAD_PY, os.path.join(HERE, "planes_write.py"), planes_path, PCB]).strip().splitlines()[-1])
        apply_route(tmp)
        print(run([KICAD_PY, os.path.join(HERE, "via_treatment.py"), PCB]).strip().splitlines()[-1])
        with open(pro, "wb") as fh:
            fh.write(pro_bytes)

    # checks and reports
    window = {r for r, c in nl.components.items() if c.footprint.startswith("kyocera-avx:")}
    fixed = set(plan.FIXED) | window
    pl = {r: {"side": p.side, "zone": p.zone, "rect": p.rect, "zones": p.zones,
              "holes": placer.holes_at(r, p.x, p.y, p.side, p.rot), "vias": placer.vias_at(r, p.x, p.y, p.side, p.rot),
              "pads": placer.pads_at(r, p.x, p.y, p.side, p.rot)} for r, p in placed.items()}
    # a shield frame is checked as the four rectangles of its courtyard ring (placement v1 decision 15)
    for r, f in placer.frames.items():
        p = pl.pop(r)
        for k, q in enumerate(placement.frame_ring(f)):
            pl["%s#%d" % (r, k)] = dict(p, rect=q)
            hts["%s#%d" % (r, k)] = hts[r]
            fixed.add("%s#%d" % (r, k))
    allf = checks.run(pl, hts, placer.zone_rects, exempt_zone=fixed, window_parts=window,
                      lids=[(f["side"], f["inside"], f["max_h"]) for f in placer.frames.values()])
    probe_findings, probes = checks.probe_targets(nl.components, geom, placed, rail_nets(nl))
    hand_findings, hand = checks.hand_probe_targets(
        nl.components, geom, placed, rail_nets(nl), [(f["side"], f["inside"]) for f in placer.frames.values()])
    probe_findings += hand_findings
    allf += probe_findings
    relief = [f for f in allf if f[0] == "PCB-Z-01" and f[1] in plan.POCKET_RELIEFS]
    findings = [f for f in allf if f not in relief]
    reliefs = {}
    for _, ref, _ in relief:
        r = placed[ref].rect
        cut = zones.intersect(r, g.POCKET)
        reliefs[ref] = {"row": plan.POCKET_RELIEFS[ref], "height_mm": round(hts[ref], 2),
                        "courtyard": [round(v, 2) for v in r], "in_pocket": [round(v, 2) for v in cut],
                        "depth_into_pocket_mm": round(min(cut[2] - cut[0], cut[3] - cut[1]), 2)}
    rings = {r: placement.frame_ring(f) for r, f in placer.frames.items()}
    budget = occupancy.floorplan_budget(nl, geom, hts, plan.FLOORPLAN_ZONE_OF_BLOCK, plan.FACEPLATE_REFS,
                                        rings=rings)
    occ = occupancy.placed_occupancy({k: v for r, p in placed.items() for k, v in (
        [("%s#%d" % (r, i), (p.zone, p.side, q)) for i, q in enumerate(rings[r])] if r in rings
        else [(r, (p.zone, p.side, p.rect))])}, placer.zone_rects)
    sides = {"F": 0, "B": 0}
    for p in placed.values():
        sides[p.side] += 1
    prox = proximity.check(nl, placer.pad_xy, set(placed), placement.is_switch_node)
    prox_bad = [r for r in prox if not r["ok"]]
    centre = lambda r: (placed[r].x, placed[r].y)  # noqa: E731
    facing_rows = facing.check(nl, placer.pad_xy, centre, plan.FACING)
    order_rows = facing.order(nl, placer.pad_xy, centre, plan.FACING_ORDER)
    facing_bad = [r for r in facing_rows if r["must"] and not r["ok"]] + [r for r in order_rows if not r["ok"]]
    result = {
        "parts": len(nl.components), "placed": len(placed), "failed": failed,
        "per_side": sides, "board_only": [f[0] for f in plan.FIDUCIALS] + ["H1", "H2", "H3", "H4"] + [d[0] for d in g.DATUMS],
        "placeholders": sorted(r for r, c in nl.components.items() if c.footprint in plan.PLACEHOLDER),
        "outline_mm": [round(g.BW, 2), round(g.BH, 2)],
        "checks": [list(f) for f in findings],
        "pocket_reliefs": reliefs,
        "routing_room": routing_room(placed, budget, rings),
        "shield_frames": {r: {"id": f["id"], "side": f["side"], "inside": list(f["inside"]),
                              "land_outer": list(f["land_out"]), "courtyard_outer": list(f["court_out"]),
                              "max_part_height_mm": f["max_h"],
                              "parts_inside": sorted(q for q, pq in placed.items() if q != r and pq.side == f["side"]
                                                     and zones.intersect(pq.rect, f["inside"]))}
                          for r, f in sorted(placer.frames.items())},
        "floorplan_budget_real_courtyards": budget,
        "placed_occupancy": occ,
        "zone_deltas": [{"zone": z, "rect": list(r), "layers": spec_ or "all", "reason": why}
                        for z, r, spec_, why in plan.ZONE_DELTAS],
        "block_moves": {b: {"zone": z, "reason": why} for b, (z, why) in plan.BLOCK_ZONE.items()},
        "converter_to_inductor_mm": converter_distances(nl, placed),
        "probe_targets": {
            "rails": len(probes),
            "with_test_pad": sorted(n for n, t in probes.items() if any(x.startswith("TP") for x in t)),
            "missing": sorted(n for n, t in probes.items() if not t),
            "fewest": min((len(t) for t in probes.values()), default=0),
            "hand_missing": sorted(n for n, t in hand.items() if t is None),
            "hand_under_lid": sorted(n for n, t in hand.items() if t and t["under_lid"]),
            "hand_targets": {n: t for n, t in sorted(hand.items())},
        },
        "capacitor_proximity": {
            "bounds_mm": {k: {"mm": v[0], "basis": v[1]} for k, v in proximity.BOUNDS.items()},
            "checked": {k: sum(1 for r in prox if r["role"] == k) for k in proximity.BOUNDS},
            "worst_mm": {k: max([r["mm"] for r in prox if r["role"] == k] or [0.0]) for k in proximity.BOUNDS},
            "violations": prox_bad,
            "rows": {r["ref"]: [r["role"], r["owner"], r["nearest"], r["mm"]] for r in prox},
        },
        "interface_facing": facing_rows,
        "interface_order": order_rows,
        "positions": {r: [p.x, p.y, p.rot, p.side, p.zone] for r, p in sorted(placed.items())},
        "placement_variant": {"index": variant, "options": placement.Placer.VARIANTS[variant]},
        "signatures": incremental.signatures(placer),
        "placement_mode": {"mode": "incremental", **report} if report else {"mode": "full"},
    }
    if want_drc:
        result["drc"] = drc()
    with open(RESULT, "w") as fh:
        json.dump(result, fh, indent=1, sort_keys=True)
        fh.write("\n")
    print("placed %d of %d parts (front %d, back %d), %d failed; %d check findings; %d pocket reliefs" % (
        len(placed), len(nl.components), sides["F"], sides["B"], len(failed), len(findings), len(reliefs)))
    print("outline %.1f x %.1f mm; board need %.1f %%, placed courtyard %.1f %%, factor left %.2f" % (
        g.BW, g.BH, *result["routing_room"].values()))
    for f in findings:
        print("  check: %s %s: %s" % tuple(f))
    print("capacitor proximity: %d checked (%s), %d beyond their bound" % (
        len(prox), ", ".join("%s %d <= %.1f mm" % (k, result["capacitor_proximity"]["checked"][k], v[0])
                              for k, v in proximity.BOUNDS.items()), len(prox_bad)))
    pt = result["probe_targets"]
    print("probe targets (PCB-T-02): %d rail nets, %d with a test pad, %d without a target; fewest pads on a rail %d" % (
        pt["rails"], len(pt["with_test_pad"]), len(pt["missing"]), pt["fewest"]))
    print("hand-probe targets (land of 0402 or larger, PCB-T-02): %d rails without one, %d only under a shield lid" % (
        len(pt["hand_missing"]), len(pt["hand_under_lid"])))
    for r in prox_bad:
        print("  proximity: %s (%s of %s) %.2f mm from %s, bound %.1f mm" % (
            r["ref"], r["role"], r["owner"], r["mm"], r["nearest"], r["bound"]))
    print("interface facing: %d checked, %d must rows and %d orders failing" % (
        len(facing_rows) + len(order_rows), len(facing_bad) - sum(1 for r in order_rows if not r["ok"]),
        sum(1 for r in order_rows if not r["ok"])))
    for r in facing_rows:
        if not r["ok"]:
            print("  facing: %s balls for %s (%d nets) %.2f mm toward %s%s" % (
                r["part"], r["what"], r["nets"], r["mm"], r["partner"], "" if r["must"] else " (reported)"))
    for r in order_rows:
        if not r["ok"]:
            print("  order: %s groups cross between %s and %s" % (r["what"], r["part"], r["partner"]))
    if want_drc:
        d = result["drc"]
        print("DRC: %d errors, %d warnings, %d unconnected" % (d["errors"], d["warnings"], d["unconnected"]))
    # a capacitor beyond its bound or a rail without a probe target fails the build, as a part
    # without a place does
    return 1 if (failed or prox_bad or probe_findings or facing_bad) else 0


def rail_nets(nl):
    """The nets PCB-T-02 asks a probe target on: the power tree's rails, the battery path's nets
    (powerdata.POWER_PADS, PCB-L-09) and both sides of every measurement link and shunt (their
    Constraints name PCB-T-02)."""
    sys.path.insert(0, os.path.join(HERE, "..", "generator"))
    from powerdata import POWER_PADS, RAILS
    want = (set(RAILS) | set(POWER_PADS)) - {"GND"}
    nets = {n for n in nl.nets if n in want}
    for c in nl.components.values():
        if "PCB-T-02" in c.fields.get("Constraints", "").split():
            nets |= set(c.pins.values())
    return sorted(nets)


def routing_room(placed, budget, rings=None):
    """Board need by the floorplan method, placed courtyard and the placement and routing factor
    left (both sides' area over the placed courtyard), whole board and per zone and side. A shield
    frame counts its courtyard ring."""
    area = 2 * g.BW * g.BH
    rings = rings or {}
    cy = sum(sum(occupancy.rect_area(q) for q in rings[r]) if r in rings else occupancy.rect_area(p.rect)
             for r, p in placed.items())
    need = sum(z["need_mm2"] for z in budget.values())
    return {"board_need_pct": round(100 * need / area, 1), "placed_courtyard_pct": round(100 * cy / area, 1),
            "factor_left": round(area / cy, 2)}


def converter_distances(nl, placed):
    """Distance from each converter to its inductor, through the switch-node net (mm)."""
    res = {}
    for r, c in sorted(nl.components.items()):
        if not r.startswith("L") or r not in placed:
            continue
        for n in c.nets:
            if placement.is_switch_node(n):
                for o, _ in nl.nets.get(n, []):
                    if o != r and o.startswith("U") and o in placed:
                        a, b = placed[o], placed[r]
                        res[r] = {"converter": o, "mm": round(((a.x - b.x) ** 2 + (a.y - b.y) ** 2) ** 0.5, 2),
                                  "sides": a.side + b.side}
    return res


def drc():
    """KiCad's DRC with the composed rules and schematic parity; summary by type and rule."""
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "drc.json")
        subprocess.run([KICAD_CLI, "pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity",
                        "-o", out, PCB],
                       capture_output=True, text=True, env=kicadcli.env())
        with open(out) as fh:
            d = json.load(fh)
    by = {}
    errors = warnings = 0
    for v in d.get("violations", []):
        sev = v.get("severity")
        errors += sev == "error"
        warnings += sev == "warning"
        desc = v.get("description", "")
        rule = desc.split("(rule '")[-1].split("'")[0] if "(rule '" in desc else ""
        key = "%s | %s | %s" % (sev, v.get("type"), rule)
        by[key] = by.get(key, 0) + 1
    for v in d.get("schematic_parity", []):
        sev = v.get("severity")
        errors += sev == "error"
        warnings += sev == "warning"
        key = "%s | %s | parity" % (sev, v.get("type"))
        by[key] = by.get(key, 0) + 1
    return {"errors": errors, "warnings": warnings, "unconnected": len(d.get("unconnected_items", [])),
            "by_type": dict(sorted(by.items())),
            "schematic_parity": len(d.get("schematic_parity", []))}


if __name__ == "__main__":
    sys.exit(main())
