"""The planes step, the DRC, the neck reliefs and the saved board, rules copy, project and result. A mixin of
study.Study."""

import json
import math
import os
import subprocess

import pcbnew

from .config import (C, CAP_W, CX, CY, DECAP, DRU, FRONT_JOINS, HOLE_CU_IN_MIL, MV_D, MV_H, OUT, PLANE_JOINS,
                     PLANE_LAYERS, RAILS, STACK, TH_D, TH_H, W, ipc2221_inner_width, kicadcli, mm,
                     rail_layers)


class StudyOutput:
    """The planes step, the DRC, the neck reliefs and the saved board, rules copy, project and result. A mixin of
    study.Study."""

    def planes(self):
        """Draw and fill the planes, repair cut-off ground islands with through vias, join split
        rails on L1, then record the per-rail figures."""
        self.joins = {}
        self.result["front_joins"] = FRONT_JOINS
        self.result["plane_joins"] = PLANE_JOINS
        self.result["cap_body_w_mm"] = CAP_W
        self.result["decoupling_model"] = DECAP
        if DECAP:
            self.place_decoupling()
        self.build_planes()
        self.fill()
        repairs = 0
        for _ in range(6):
            isl = self.ground_islands()
            if not isl:
                break
            placed = sum(1 for ch, pts in isl if self.repair_ground(ch, pts))
            repairs += placed
            print("  ground islands %d, through vias added %d" % (len(isl), placed), flush=True)
            # a new through via cuts the power planes too: redraw them around it
            for key in [k for k in self.zones if k[1] != "GND"]:
                self.board.Remove(self.zones.pop(key))
            for k in PLANE_LAYERS:
                reg = self.rail_regions(k)
                for p, (net, cells) in enumerate(sorted(reg.items(), key=lambda t: -RAILS[t[0]][1])):
                    self.regions[net] = cells
                    self.zones[(k, net)] = self.add_zone(k, net, cells, priority=len(reg) - p)
            self.fill()
            if not placed:
                break
        self.result["ground_through_vias_added"] = repairs
        self.result["ground_islands_left"] = len(self.ground_islands())
        self.result["ground_clusters_kicad"] = self.ground_clusters()
        self.result["join_rounds"] = 0
        self.join_split_rails()
        if DECAP:
            self.stitch_isolated_decaps()
            # a relocated ground stack (L1-L3) cuts the L2 pours it lands in: a rail joined above
            # can be split again (vcc3v3_sys, run of 2026-12-26), so look again and join
            split = self.split_rails()
            self.result["rails_split_by_decap_relocation"] = split
            if split:
                self.join_split_rails()
                left = self.isolated_decaps()
                self.result["decap_relocated"]["still_isolated_after_rejoin"] = len(left)
        rails = {}
        snap = self.snapshot()
        for net in sorted(RAILS):
            if not self.pvias.get(net):
                continue
            vias, comps = self.rail_components(net, snap)
            amps = RAILS[net][1]
            rails[net] = {
                "layer": "+".join(self.lname(k) for k in rail_layers(net)), "design_current_A": amps,
                "balls": sum(1 for v in self.balls.values() if v["net"] == net),
                "through_vias": len(vias), "vias_needed_PCB_P_09": self.vias_needed(net),
                "plane_pieces_before_joins": None, "plane_pieces": len(comps),
                "feed_width_mm": round(self.feed_width(net), 2),
                "ipc2221_inner_width_mm": round(ipc2221_inner_width(amps), 2),
            }
        for net, js in self.result.get("rail_joins", {}).items():
            rails[net]["plane_pieces_before_joins"] = rails[net]["plane_pieces"] + len(js)
        for r in rails.values():
            if r["plane_pieces_before_joins"] is None:
                r["plane_pieces_before_joins"] = r["plane_pieces"]
        self.result["rails"] = rails

    def drc(self, name):
        """KiCad's DRC on the saved study board with its rule copy: the JSON report."""
        cli = kicadcli.cli() or "kicad-cli"
        out = os.path.join(OUT, "." + name + ".drc.json")
        subprocess.run([cli, "pcb", "drc", "--format", "json", "--severity-all", "-o", out,
                        os.path.join(OUT, name + ".kicad_pcb")], check=True, capture_output=True, env=kicadcli.env())
        with open(out) as fh:
            rep = json.load(fh)
        os.remove(out)
        return rep

    def relieve_necks(self, name):
        """Where two joins of one rail meet on a plane layer, the rail's own fill can leave a
        sliver against the corner of the joins: a copper neck (PCB-W-01). The layout draws such
        joins as one track; the study keeps the rail's own fill 0.15 mm off the shared corner
        (a rule area that keeps fills out) and refills. Up to three rounds."""
        tracks = {t.m_Uuid.AsString(): t for t in self.board.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T}
        relieved = []
        for _ in range(3):
            rep = self.drc(name)
            necks = [v for v in rep["violations"] if v["severity"] == "error" and v["type"] == "connection_width"]
            added = 0
            for v in necks:
                items = [tracks.get(it.get("uuid")) for it in v["items"]]
                if len(items) != 2 or None in items or items[0].GetNetname() != items[1].GetNetname() \
                        or items[0].GetNetname() not in RAILS or items[0].GetLayer() != items[1].GetLayer():
                    continue
                ends = lambda t: [(pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)) for p in (t.GetStart(), t.GetEnd())]
                (x, y), _ = min(((p, q) for p in ends(items[0]) for q in ends(items[1])),
                                key=lambda pq: math.hypot(pq[0][0] - pq[1][0], pq[0][1] - pq[1][1]))
                z = pcbnew.ZONE(self.board)
                z.SetIsRuleArea(True)
                z.SetZoneName("NECK_RELIEF")
                z.SetLayer(items[0].GetLayer())
                for f in ("SetDoNotAllowTracks", "SetDoNotAllowVias", "SetDoNotAllowPads", "SetDoNotAllowFootprints"):
                    getattr(z, f)(False)
                z.SetDoNotAllowZoneFills(True)
                o = z.Outline()
                o.NewOutline()
                for i in range(12):
                    a = 2 * math.pi * i / 12
                    o.Append(mm(x + 0.15 * math.cos(a)), mm(y + 0.15 * math.sin(a)))
                self.board.Add(z)
                relieved.append({"net": items[0].GetNetname(), "layer": self.board.GetLayerName(items[0].GetLayer()),
                                 "at_mm": [round(x - CX, 3), round(y - CY, 3)]})
                added += 1
            if not added:
                break
            self.fill()
            self.save()
        self.result["neck_reliefs"] = relieved
        rep = self.drc(name)
        errors = [v for v in rep["violations"] if v["severity"] == "error"]
        self.result["drc"] = {"errors": len(errors), "unconnected": len(rep.get("unconnected_items", [])),
                              "error_types": sorted({v["type"] for v in errors})}
        self.save()
        print("  neck reliefs %d; DRC errors %d, unconnected %d" % (
            len(relieved), self.result["drc"]["errors"], self.result["drc"]["unconnected"]), flush=True)

    def save(self):
        name = "bga-escape-" + STACK
        ds = self.board.GetDesignSettings()
        ds.m_SolderMaskExpansion = 0
        ds.m_SolderMaskMinWidth = mm(3 * 0.0254)   # PCBWay advanced green web [P2]
        pcbnew.SaveBoard(os.path.join(OUT, name + ".kicad_pcb"), self.board)
        with open(DRU) as fh:
            text = fh.read()
        if HOLE_CU_IN_MIL != 9:
            text += ('\n(rule "Study: hole to inner copper under the RK3566"\n\t(layer inner)\n'
                     "\t(condition \"(A.Type == 'Pad' || (A.Type == 'Via' && A.Via_Type != 'Micro')) && "
                     "A.intersectsArea('BGA_ESCAPE')\")\n"
                     "\t(constraint hole_clearance (min %gmil))\n)\n" % HOLE_CU_IN_MIL)
        with open(os.path.join(OUT, name + ".kicad_dru"), "w") as fh:
            fh.write(text)
        zero = {k: 0.0 for k in (
            "min_clearance", "min_connection", "min_copper_edge_clearance", "min_groove_width",
            "min_hole_clearance", "min_hole_to_hole", "min_microvia_diameter", "min_microvia_drill",
            "min_silk_clearance", "min_text_height", "min_text_thickness", "min_through_hole_diameter",
            "min_track_width", "min_via_annular_width", "min_via_diameter")}
        project = {
            "board": {"design_settings": {"rules": zero}},
            "meta": {"filename": name + ".kicad_pro", "version": 3},
            "net_settings": {"classes": [{
                "name": "Default", "priority": 2147483647, "clearance": C, "track_width": W,
                "via_diameter": TH_D, "via_drill": TH_H, "microvia_diameter": MV_D, "microvia_drill": MV_H,
                "diff_pair_gap": 0.1, "diff_pair_width": 0.1, "diff_pair_via_gap": 0.1}],
                "meta": {"version": 4}},
        }
        with open(os.path.join(OUT, name + ".kicad_pro"), "w") as fh:
            json.dump(project, fh, indent=2, sort_keys=True)
            fh.write("\n")
        with open(os.path.join(OUT, name + ".result.json"), "w") as fh:
            json.dump(self.result, fh, indent=1, sort_keys=True)
            fh.write("\n")
        return name
