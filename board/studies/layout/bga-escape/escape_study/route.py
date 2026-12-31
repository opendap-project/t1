"""Signal escape: dog-bones, routes out of the package, retries and supply repairs. A mixin of study.Study."""

import csv
import math
import os

import pcbnew

from .config import (AREA_MARGIN, BOARD, BODY_X, BODY_Y, CX, CY, ESCAPE_MARGIN, FP_LIB, FP_NAME, K_MV2,
                     PAD_D, PINOUT, REAL_BOARD, S, SIGNAL_ORDER, V, W, mm)
from .grid import astar, seg_point_dist, simplify


class EscapeRouting:
    """Signal escape: dog-bones, routes out of the package, retries and supply repairs. A mixin of study.Study."""

    # ---- goals
    def outside(self, x, y):
        return abs(x) >= BODY_X / 2 + ESCAPE_MARGIN or abs(y) >= BODY_Y / 2 + ESCAPE_MARGIN

    def h_out(self, i, j):
        x, y = self.L[0].xy(i, j)
        return max(0.0, min(BODY_X / 2 + ESCAPE_MARGIN - abs(x), BODY_Y / 2 + ESCAPE_MARGIN - abs(y))) / S

    def route_out(self, li, x, y, net, own_circle=None, window_box=None, max_expand=300000):
        lay = self.L[li]
        inner = 0 < li < self.n - 1
        own = []
        if own_circle is not None:
            c = own_circle
            own.append(lambda s, c=c: lay.remove_circle_stamp(c, inner, s))
        start = lay.cell(x, y)
        win = None
        if window_box:
            a, b = lay.cell(window_box[0], window_box[1])
            c2, d2 = lay.cell(window_box[2], window_box[3])
            win = (max(0, min(a, c2)), max(0, min(b, d2)), min(lay.nx, max(a, c2) + 1), min(lay.ny, max(b, d2) + 1))
        path = astar(lay, start, lambda i, j: self.outside(*lay.xy(i, j)), self.h_out, max_expand, win, own)
        if not path:
            return None
        return [lay.xy(i, j) for i, j in simplify(path)]

    # ------------------------------------------------------------------ run
    def run(self, lib_dir):
        # board outline and the BGA_ESCAPE rule area
        r = pcbnew.PCB_SHAPE(self.board)
        r.SetShape(pcbnew.SHAPE_T_RECT)
        r.SetStart(V(0, 0))
        r.SetEnd(V(BOARD, BOARD))
        r.SetLayer(pcbnew.Edge_Cuts)
        r.SetWidth(mm(0.05))
        self.board.Add(r)
        z = pcbnew.ZONE(self.board)
        z.SetIsRuleArea(True)
        z.SetZoneName("BGA_ESCAPE")
        z.SetLayerSet(pcbnew.LSET.AllCuMask())
        for f in ("SetDoNotAllowTracks", "SetDoNotAllowVias", "SetDoNotAllowPads",
                  "SetDoNotAllowZoneFills", "SetDoNotAllowFootprints"):
            getattr(z, f)(False)
        o = z.Outline()
        o.NewOutline()
        ax, ay = BODY_X / 2 + AREA_MARGIN, BODY_Y / 2 + AREA_MARGIN
        for x, y in ((-ax, -ay), (ax, -ay), (ax, ay), (-ax, ay)):
            o.Append(mm(CX + x), mm(CY + y))
        self.board.Add(z)

        # footprint and nets
        fp = pcbnew.FootprintLoad(os.path.join(lib_dir, "footprints", FP_LIB), FP_NAME)
        fp.SetReference("U1")
        fp.SetPosition(V(CX, CY))
        fp.SetFPIDAsString("rockchip:" + FP_NAME)
        self.board.Add(fp)
        self.fp = fp
        fp.Flip(V(CX, CY), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)   # the SoC is on the back
        if REAL_BOARD:
            fp.SetOrientation(self.real_soc().GetOrientation())  # as the placed board has it
        with open(PINOUT, newline="") as fh:
            rows = {r["ball"]: r for r in csv.DictReader(fh)}
        balls = {}
        seen = {}
        for pad in sorted(fp.Pads(), key=lambda p: p.GetNumber()):
            b = pad.GetNumber()
            row = rows[b]
            p = pad.GetPosition()
            x, y = pcbnew.ToMM(p.x) - CX, pcbnew.ToMM(p.y) - CY
            net = row["net"]
            kind = "nc" if net in ("NC", "") else ("gnd" if row["function"] == "ground" else
                                                     ("pwr" if row["function"] == "power" else "sig"))
            if kind == "sig":
                # a signal net on two balls (joined outside the package on the real board) gets
                # one net per ball here, so each escape is checked on its own
                if net in seen:
                    net = "%s_%s" % (net, b)
                seen[net] = b
            if kind != "nc":
                pad.SetNet(self.net(net))
            balls[b] = dict(x=x, y=y, net=net, kind=kind, ring=not b.startswith("1"))
            self.L[0].add_circle(x, y, PAD_D / 2, net if kind != "nc" else "~" + b, -1.0)
        self.balls = balls
        if REAL_BOARD:
            self.real_obstacles()

        sig = [b for b, v in balls.items() if v["kind"] == "sig"]
        self.result["used_signal_balls"] = len(sig)
        self.result["power_balls"] = sum(v["kind"] == "pwr" for v in balls.values())
        self.result["ground_balls"] = sum(v["kind"] == "gnd" for v in balls.values())

        def edge_dist(v):
            return min(BODY_X / 2 - abs(v["x"]), BODY_Y / 2 - abs(v["y"]))

        # 1. ring signals on L10 (the SoC side): outward, outer row first, then inner balls through the gaps
        escaped = {}
        for b in sorted([b for b in sig if balls[b]["ring"]], key=lambda b: edge_dist(balls[b])):
            v = balls[b]
            x, y = v["x"], v["y"]
            box = self.out_window(x, y, 1.0)
            own = (x, y, PAD_D / 2, v["net"], -1.0, False)
            path = self.route_out(0, x, y, v["net"], own, box, 60000)
            if path:
                self.track(path, 0, W, v["net"])
                escaped[b] = 1
        self.result["escaped"][self.lname(0)] = len(escaped)

        # 2. vias: ring ground balls first (microvia L10-L9 into the L9 plane)
        gnd = [b for b, v in balls.items() if v["kind"] == "gnd"]
        for b in sorted([b for b in gnd if balls[b]["ring"]], key=lambda b: edge_dist(balls[b])):
            if not self.place_via(b, "gnd"):
                self.result["failed"].append(b)
        # 3. vias for every signal that did not escape on L10 (ring: in the channel; core: at
        # the interstitials, outer core rows also in the channel), outer balls first: stacked
        # microvias L10-L9-L8 first; a through via (L3, L1) only when L8 has no way out
        need_via = [b for b in sig if b not in escaped]
        need_via.sort(key=lambda b: (not balls[b]["ring"], edge_dist(balls[b])))
        pwr = [b for b, v in balls.items() if v["kind"] == "pwr"]
        core_pg = [b for b in pwr + gnd if not balls[b]["ring"]]
        sites = {}
        pwr_sites = {}
        self.ballrec = {}
        later = []
        for b in need_via + sorted(core_pg, key=lambda b: edge_dist(balls[b])):
            role = balls[b]["kind"]
            if role != "sig":
                later.append(b)   # core power and ground: after the signals are routed
                continue
            self.rec = []
            s = self.place_via(b, role)
            self.ballrec[b], self.rec = self.rec, None
            if s and role == "sig":
                sites[b] = s
            elif s and role == "pwr":
                pwr_sites[b] = s
            elif not s:
                later.append(b) if role != "sig" else self.result["failed"].append(b)
        # 4. inner and front layers: route every signal via out, layer by layer (L8, then L3,
        # then L1), vias nearest the package edge first
        order = list(SIGNAL_ORDER)
        todo = sorted(sites, key=lambda b: self.site_edge(sites[b]))
        for li in order:
            done = []
            for b in todo:
                x, y, kind = sites[b]
                if kind == "mv2" and li != K_MV2:
                    continue  # the stacked microvias stop on L8
                net = balls[b]["net"]
                own = next(c for c in self.L[li].circles if c[3] == net and
                           abs(c[0] - x) < 1e-6 and abs(c[1] - y) < 1e-6)
                path = self.route_out(li, x, y, net, own, self.out_window(x, y, 3.0), 250000)
                if not path:
                    path = self.route_out(li, x, y, net, own, None, 500000)
                if path:
                    self.rec = self.ballrec[b]
                    self.track(path, li, W, net)
                    self.rec = None
                    done.append(b)
            self.result["escaped"][self.lname(li)] = len(done)
            todo = [b for b in todo if b not in done]
            print("  %s: %d routed, %d left" % (self.lname(li), len(done), len(todo)), flush=True)
        # rip-up and retry: a signal boxed in on every layer moves its via (routed dog-bone on
        # L10 to any site within 1.3 mm) to the first site from which it escapes, stacked
        # microvias first, then a through via
        moved = {}
        for b in list(todo):
            li = self.retry(b, order)
            if li is None:
                li = self.retry_with_neighbour(b, order, sites)
            if li is not None:
                moved[b] = self.lname(li)
                self.result["escaped"][self.lname(li)] = self.result["escaped"].get(self.lname(li), 0) + 1
                todo.remove(b)
        self.result["moved_vias"] = moved
        self.result["unrouted"] = sorted(todo)
        self.result["failed"] += sorted(todo)

        # 5. core power (through vias, shared between adjacent balls of one rail once the rail
        # has its PCB-P-09 count) and ground (microvias to L9), placed around the routed
        # signals; a ball whose four interstitial sites are taken gets a routed dog-bone
        orphans = []
        for b in later:
            role = balls[b]["kind"]
            s = self.place_via(b, role)
            if not s:
                s = self.repair_supply(b, order, sites)
            if not s and role == "pwr" and REAL_BOARD:
                orphans.append(b)
                continue
            if s and role == "pwr":
                pwr_sites[b] = s
            elif not s:
                self.result["failed"].append(b)

        # on the placed board: a power ball with no via site of its own joins its rail on L6, to a via or to a
        # ball already joined, in passes until no ball joins
        joined = {}
        while orphans:
            left = []
            for b in orphans:
                net = balls[b]["net"]
                targets = [s[:2] for n, s in pwr_sites.items() if balls[n]["net"] == net]
                targets += [(balls[n]["x"], balls[n]["y"]) for n in joined if balls[n]["net"] == net]
                vias = [s[:2] for n, s in pwr_sites.items() if balls[n]["net"] == net]
                if self.join_rail(b, targets) or self.join_rail_inner(b, vias):
                    joined[b] = True
                else:
                    left.append(b)
            if len(left) == len(orphans):
                break
            orphans = left
        # still alone: out of the package like a signal (stacked microvias, then L4), joined to its rail by the
        # next routing stage
        out = [b for b in orphans if b not in joined and self.escape_supply(b)]
        self.result["joined_to_rail"] = sorted(joined)
        self.result["supply_escaped_l4"] = sorted(out)
        self.result["failed"] += sorted(b for b in orphans if b not in joined and b not in out)
        self.pwr_sites = pwr_sites
        return self.result

    def broad_sites(self, x, y, rad, step=0.05):
        pts = []
        k = int(rad / step)
        for i in range(-k, k + 1):
            for j in range(-k, k + 1):
                d = math.hypot(i * step, j * step)
                if 0.3 <= d <= rad:
                    pts.append((d, round((x + i * step) / S) * S, round((y + j * step) / S) * S))
        pts.sort()
        return [(px, py) for _, px, py in pts]

    def dogbone_to(self, x, y, px, py, w, net, limit=6000):
        """Straight dog-bone if it fits, else a routed one on L1; adds the track. True on success."""
        if self.dogbone_fits(x, y, px, py, w, net):
            self.track([(x, y), (px, py)], 0, w, net)
            return True
        lay = self.L[0]
        goal = lay.cell(px, py)
        own = (x, y, PAD_D / 2, net, -1.0, False)
        stamp = [lambda sg, c=own: lay.remove_circle_stamp(c, False, sg)]
        path = astar(lay, lay.cell(x, y), lambda i, j: (i, j) == goal,
                     lambda i, j: max(abs(i - goal[0]), abs(j - goal[1])), limit, None, stamp)
        if not path:
            return False
        pts = [lay.xy(i, j) for i, j in simplify(path)]
        pts[0], pts[-1] = (x, y), (px, py)
        self.track(pts, 0, w, net)
        return True

    def route_ball(self, b, px, py, kind, order):
        net = self.balls[b]["net"]
        for li in order:
            if kind == "mv2" and li != K_MV2:
                continue
            own = next(c for c in self.L[li].circles if c[3] == net and
                       abs(c[0] - px) < 1e-6 and abs(c[1] - py) < 1e-6)
            path = self.route_out(li, px, py, net, own, None, 300000)
            if path:
                self.track(path, li, W, net)
                return li
        return None

    def retry_with_neighbour(self, b, order, sites):
        """Rip up one neighbouring signal (via, dog-bone and escape), place and route the boxed
        ball first, then put the neighbour back through its own retry. Kept only if both escape."""
        v = self.balls[b]
        near = sorted((math.hypot(sites[n][0] - v["x"], sites[n][1] - v["y"]), n) for n in sites
                      if n != b and n in self.ballrec and math.hypot(sites[n][0] - v["x"], sites[n][1] - v["y"]) < 1.4)
        for _, n in near:
            saved_n = self.ballrec[n]
            saved_b = self.ballrec.get(b, [])
            n_layer = next((e[2] for e in saved_n if e[0] == "s" and e[2] > 0), None)
            self.undo(saved_n)
            self.ballrec[n] = []
            li = self.retry(b, order)
            if li is not None:
                ln = self.retry(n, order)
                if ln is not None:
                    self.result["escaped"][self.lname(ln)] = self.result["escaped"].get(self.lname(ln), 0) + 1
                    if n_layer is not None:
                        self.result["escaped"][self.lname(n_layer)] -= 1
                    return li
                # restore both as they were
                self.undo(self.ballrec[b])
                self.replay(saved_b)
                self.ballrec[b] = saved_b
            self.replay(saved_n)
            self.ballrec[n] = saved_n
        return None

    def repair_supply(self, b, order, sites):
        """A power or ground ball with no legal via site: move one neighbouring signal's via
        (and its escape) elsewhere, take the freed site, keep it only if the signal escapes."""
        v = self.balls[b]
        near = []
        for n in sites:
            if n not in self.ballrec:
                continue
            d = math.hypot(sites[n][0] - v["x"], sites[n][1] - v["y"])
            for e in self.ballrec[n]:
                if e[0] == "s":
                    q = e[3]
                    d = min(d, seg_point_dist(q[0], q[1], q[2], q[3], v["x"], v["y"]))
            if d < 0.6:
                near.append((d, n))
        near.sort()
        for _, n in near:
            saved_n = self.ballrec[n]
            n_layer = next((e[2] for e in saved_n if e[0] == "s" and e[2] > 0), None)
            self.undo(saved_n)
            self.ballrec[n] = []
            self.rec = []
            s = self.place_via(b, v["kind"])
            rec_b, self.rec = self.rec, None
            if s:
                ln = self.retry(n, order)
                if ln is not None:
                    if n_layer is not None:
                        self.result["escaped"][self.lname(n_layer)] -= 1
                    self.result["escaped"][self.lname(ln)] = self.result["escaped"].get(self.lname(ln), 0) + 1
                    self.result.setdefault("moved_for_supply", {})[n] = b
                    return s
            self.undo(rec_b)
            self.replay(saved_n)
            self.ballrec[n] = saved_n
        return None

    def replay(self, rec):
        """Re-add the items of an undone record (tracks and vias)."""
        new = []
        for e in rec:
            if e[0] == "s":
                t = e[1]
                self.board.Add(t)
                q = self.L[e[2]].add_seg(*e[3])
                new.append(("s", t, e[2], q))
            elif e[0] == "b":
                self.board.Add(e[1])
                new.append(e)
            elif e[0] == "c":
                c = e[2]
                self.L[e[1]].add_circle(c[0], c[1], c[2], c[3], c[4], c[5], e[3])
                new.append(e)
            elif e[0] == "v":
                self.result["vias"][e[1]] += 1
                new.append(e)
        rec[:] = new

    def retry(self, b, order):
        v = self.balls[b]
        x, y, net = v["x"], v["y"], v["net"]
        old = self.ballrec.get(b, [])
        self.undo(old)
        for kind in ("mv2", "th"):
            for px, py in self.broad_sites(x, y, 1.3):
                if not self.via_fits(px, py, kind, net):
                    continue
                self.rec = []
                ok = self.dogbone_to(x, y, px, py, W, net)
                if ok:
                    self.via(px, py, kind, net)
                    li = self.route_ball(b, px, py, kind, order)
                    if li is not None:
                        self.ballrec[b], self.rec = self.rec, None
                        return li
                self.undo(self.rec)
                self.rec = None
        # nothing better: put the original items back
        self.replay(old)
        self.ballrec[b] = old
        return None
