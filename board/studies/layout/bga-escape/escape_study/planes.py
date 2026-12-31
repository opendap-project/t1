"""The plane regions of the rails, their feed corridors and zones, and the zone fill. A mixin of study.Study."""

import heapq
import math
import os

import pcbnew

from .config import (AREA_MARGIN, BOARD, BODY_X, BODY_Y, C, CX, CY, NECK, PLANE_LAYERS, RAILS, V, VIA_AMPS,
                     ipc2221_inner_width, mm, rail_layers)


class PlaneBuilder:
    """The plane regions of the rails, their feed corridors and zones, and the zone fill. A mixin of
    study.Study."""

    # ------------------------------------------------------------------ planes under the core
    HP = 0.325                     # half the core pitch: cells centred on balls and interstitials
    GX0, GY0 = -6.175, -5.525      # first core ball centre (package frame)

    def vias_needed(self, net):
        return max(1, int(math.ceil(RAILS.get(net, (None, 0.0))[1] / VIA_AMPS - 1e-9)))

    def cell_of(self, x, y):
        return int(round((x - self.GX0) / self.HP)), int(round((y - self.GY0) / self.HP))

    def cell_xy(self, a, b):
        return self.GX0 + a * self.HP, self.GY0 + b * self.HP

    def rail_regions(self, k):
        """Partition the core area of plane layer k among its rails: a multi-source
        breadth-first growth from each rail's through vias on a 0.325 mm grid (balls and
        interstitials), out to the BGA_ESCAPE area. Returns {net: set(cells)}."""
        rails = sorted((n for n in RAILS if k in rail_layers(n) and self.pvias.get(n)),
                       key=lambda n: -RAILS[n][1])
        amax = int((BODY_X / 2 + AREA_MARGIN - 0.35 - self.GX0) / self.HP)
        bmax = int((BODY_Y / 2 + AREA_MARGIN - 0.35 - self.GY0) / self.HP)
        amin = -int((BODY_X / 2 + AREA_MARGIN - 0.35 + self.GX0) / self.HP)
        bmin = -int((BODY_Y / 2 + AREA_MARGIN - 0.35 + self.GY0) / self.HP)
        owner = {}
        q = []
        for net in rails:
            for (x, y) in self.pvias[net]:
                a0, b0 = self.cell_of(x, y)
                for da in (-1, 0, 1):
                    for db in (-1, 0, 1):
                        c = (a0 + da, b0 + db)
                        if c not in owner:
                            owner[c] = net
                            q.append(c)
        head = 0
        while head < len(q):
            a, b = q[head]
            head += 1
            for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c = (a + da, b + db)
                if c in owner or not (amin <= c[0] <= amax and bmin <= c[1] <= bmax):
                    continue
                owner[c] = owner[(a, b)]
                q.append(c)
        self.connect_regions(owner, k)
        self.feed_corridors(owner, k)
        regions = {}
        for c, net in owner.items():
            regions.setdefault(net, set()).add(c)
        return regions

    @staticmethod
    def cell_components(cells):
        cells, comps = set(cells), []
        while cells:
            stack = [cells.pop()]
            comp = set(stack)
            while stack:
                a, b = stack.pop()
                for c in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                    if c in cells:
                        cells.remove(c)
                        comp.add(c)
                        stack.append(c)
            comps.append(comp)
        return comps

    def connect_regions(self, owner, k):
        """Plane plan: a rail whose region came out in pieces gets a corridor of cells through
        its neighbours' regions, one cell (0.325 mm) wide, avoiding cells that hold another net's
        via; a corridor is kept only if every rail it crosses stays in one piece. KiCad's fill
        then decides whether copper passes between the vias along it."""
        foreign = {}
        for net, vias in self.pvias.items():
            if k not in rail_layers(net):
                continue
            for (x, y) in vias:
                foreign[self.cell_of(x, y)] = net
        others = [(c[0], c[1]) for kk in (k,) for c in self.L[kk].circles if c[5] and c[3] not in self.pvias]
        for (x, y) in others:
            foreign[self.cell_of(x, y)] = "~"
        for net in sorted({n for n in owner.values()}, key=lambda n: -RAILS[n][1]):
            for _ in range(8):
                mine = [c for c, n in owner.items() if n == net]
                comps = self.cell_components(mine)
                if len(comps) < 2:
                    break
                comps.sort(key=len, reverse=True)
                src, rest = comps[0], set().union(*comps[1:])
                dist, prev = {c: 0 for c in src}, {}
                heap = [(0, c) for c in src]
                heapq.heapify(heap)
                end = None
                while heap:
                    d, c = heapq.heappop(heap)
                    if d > dist.get(c, 1e9):
                        continue
                    if c in rest:
                        end = c
                        break
                    a, b = c
                    for n2 in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                        if n2 not in owner or (foreign.get(n2, net) != net):
                            continue
                        nd = d + (0 if owner[n2] == net else 1)
                        if nd < dist.get(n2, 1e9):
                            dist[n2], prev[n2] = nd, c
                            heapq.heappush(heap, (nd, n2))
                if end is None:
                    break
                path, c = [], end
                while c in prev:
                    path.append(c)
                    c = prev[c]
                donors = {owner[c] for c in path if owner[c] != net}
                # a donor may already be in pieces on a crowded layer: the corridor is refused
                # only if it adds pieces to a donor
                before = {d: len(self.cell_components([c for c, n in owner.items() if n == d])) for d in donors}
                saved = {c: owner[c] for c in path}
                for c in path:
                    owner[c] = net
                if any(len(self.cell_components([c for c, n in owner.items() if n == d])) > max(1, before[d]) for d in donors):
                    owner.update(saved)
                    break

    def outside_cell(self, c):
        x, y = self.cell_xy(*c)
        return abs(x) > BODY_X / 2 or abs(y) > BODY_Y / 2

    def feed_corridors(self, owner, k):
        """Plane necks against rail currents: a rail whose area crosses the package outline over
        fewer cells than its IPC-2221 width (inner, 18 µm, 10 °C rise, at its design current)
        gets corridors of cells from its area to the outline through its neighbours' areas, one
        cell (0.325 mm) of outline per corridor, avoiding cells that hold another net's via. A
        corridor is kept only if every rail it crosses stays in one piece and keeps its own
        outline width. KiCad's fill then decides how much copper the corridor holds; the result
        reports the filled width (feed_width_mm)."""
        foreign = {}
        for net, vias in self.pvias.items():
            if k in rail_layers(net):
                for (x, y) in vias:
                    foreign[self.cell_of(x, y)] = net
        for (x, y) in [(c[0], c[1]) for c in self.L[k].circles if c[5] and c[3] not in self.pvias]:
            foreign[self.cell_of(x, y)] = "~"
        edge = {c for c in owner if self.outside_cell(c) and any(
            (c[0] + da, c[1] + db) in owner and not self.outside_cell((c[0] + da, c[1] + db))
            for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)))}

        def need(n):
            return int(math.ceil(ipc2221_inner_width(RAILS[n][1]) / self.HP - 1e-9))

        def have(n):
            return sum(1 for c in edge if owner[c] == n)
        carved = {}
        for net in sorted({n for n in owner.values()}, key=lambda n: -RAILS[n][1]):
            for _ in range(64):
                if have(net) >= need(net):
                    break
                src = [c for c, n in owner.items() if n == net]
                dist, prev = {c: 0 for c in src}, {}
                heap = [(0, c) for c in src]
                heapq.heapify(heap)
                end = None
                while heap:
                    d, c = heapq.heappop(heap)
                    if d > dist.get(c, 1e9):
                        continue
                    if c in edge and owner[c] != net:
                        end = c
                        break
                    a, b = c
                    for n2 in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                        if n2 not in owner or foreign.get(n2, net) != net or carved.get(n2, net) != net:
                            continue
                        donor = owner[n2]
                        if donor != net and have(donor) - (1 if n2 in edge else 0) < need(donor):
                            continue
                        nd = d + (0 if donor == net else 1)
                        if nd < dist.get(n2, 1e9):
                            dist[n2], prev[n2] = nd, c
                            heapq.heappush(heap, (nd, n2))
                if end is None:
                    break
                path, c = [], end
                while c in prev:
                    path.append(c)
                    c = prev[c]
                donors = {owner[c] for c in path if owner[c] != net}
                before = {d: len(self.cell_components([c for c, n in owner.items() if n == d])) for d in donors}
                saved = {c: owner[c] for c in path}
                for c in path:
                    owner[c] = net
                bad = any(len(self.cell_components([c for c, n in owner.items() if n == d])) > max(1, before[d])
                          or have(d) < need(d) for d in donors)
                if bad:
                    owner.update(saved)
                    break
                for c in path:
                    carved[c] = net
        self.result.setdefault("feed_cells", {})[self.lname(k)] = {
            n: [have(n), need(n)] for n in sorted({n for n in owner.values()})}

    def add_zone(self, k, net, cells=None, priority=0):
        z = pcbnew.ZONE(self.board)
        z.SetLayer(self.cu[k])
        z.SetNet(self.net(net))
        z.SetLocalClearance(mm(C))
        # PCB-W-01 in BGA_ESCAPE; ESCAPE_RAIL_MIN_W sets a wider minimum for the rail planes
        # (a sliver of a rail's own fill meeting a join track at the minimum leaves a neck)
        z.SetMinThickness(mm(NECK if net == "GND" else float(os.environ.get("ESCAPE_RAIL_MIN_W", str(NECK)))))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetAssignedPriority(priority)
        o = z.Outline()
        if cells is None:
            o.NewOutline()
            for x, y in ((0.5, 0.5), (BOARD - 0.5, 0.5), (BOARD - 0.5, BOARD - 0.5), (0.5, BOARD - 0.5)):
                o.Append(mm(x), mm(y))
        else:
            h = self.HP / 2 + 0.001
            for (a, b) in sorted(cells):
                x, y = self.cell_xy(a, b)
                o.NewOutline()
                for dx, dy in ((-h, -h), (h, -h), (h, h), (-h, h)):
                    o.Append(mm(CX + x + dx), mm(CY + y + dy))
            o.Simplify()
        self.board.Add(z)
        return z

    def build_planes(self):
        self.zones = {}
        for k, role in enumerate(self.roles):
            if role == "GND":
                self.zones[(k, "GND")] = self.add_zone(k, "GND")
        self.regions = {}
        for k in PLANE_LAYERS:
            reg = self.rail_regions(k)
            for p, (net, cells) in enumerate(sorted(reg.items(), key=lambda t: -RAILS[t[0]][1])):
                self.regions[net] = cells
                self.zones[(k, net)] = self.add_zone(k, net, cells, priority=len(reg) - p)

    def fill(self):
        pcbnew.ZONE_FILLER(self.board).Fill(self.board.Zones())

    def islands(self, k, net):
        """Filled outlines of the zone (k, net) as SHAPE_LINE_CHAINs."""
        z = self.zones[(k, net)]
        ps = z.GetFilledPolysList(self.cu[k])
        return [ps.Outline(i) for i in range(ps.OutlineCount())]

    @staticmethod
    def inside(chain, x, y):
        return chain.PointInside(V(CX + x, CY + y))
