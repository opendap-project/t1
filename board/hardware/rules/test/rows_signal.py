"""Rows of the T1 rules test board: pairs and layers, RF cut-outs, zones and rule areas.

A mixin of make_test_board.ProductTestBoard; the board helpers come from productboard.ProductBoard."""

import pcbnew

from productboard import L2, L3, tbm  # noqa: E402


class SignalRows:
    """Rows of the T1 rules test board: pairs and layers, RF cut-outs, zones and rule areas."""

    def pair_nets(self, netclass):
        """Two nets KiCad reads as a differential pair (suffix _P / _N)."""
        n = self._class_nets.get(netclass, 0) + 1
        self._class_nets[netclass] = n
        nets = []
        for sfx in ("P", "N"):
            net = pcbnew.NETINFO_ITEM(self.board, f"{netclass}_{n}_{sfx}")
            self.board.Add(net)
            nets.append(net)
        return nets

    def layer_row(self, name, netclass, width, fail_layer, pass_layer, fail_width=None):
        """A class track on a layer the class may not use (FAIL), and on one
        it may use (PASS). FAIL_WIDTH keeps the failing track clear of the
        width rules of its layer."""
        def build(x, y, fail):
            w = (fail_width or width) if fail else width
            cy = y + w / 2
            self.track(x + w / 2, cy, x + 3 - w / 2, cy, w,
                        fail_layer if fail else pass_layer, self.class_net(netclass))
        self.add_row(name, max(tbm.ROW_H, width + 2.5), build)

    def band_width_row(self, name, layer, netclass):
        """FAIL: one track under the minimum and one over the maximum; PASS:
        one track at the optimum (the computed width)."""
        r = self.rule(name)
        lo, opt, hi = (r.value("track_width", k) for k in ("min", "opt", "max"))

        def build(x, y, fail):
            widths = (self.v(lo, True), self.v(hi, True, "max")) if fail else (opt,)
            for i, w in enumerate(widths):
                ty = y + i * 1.0
                self.track(x, ty, x + 3, ty, w, layer, self.class_net(netclass))
        self.add_row(name, tbm.ROW_H + 1.0, build, fires=2)

    def pair_gap_row(self, name, layer, netclass):
        """A pair at the class width: FAIL just under the minimum gap, PASS at
        the computed gap (the minimum plus 5 %)."""
        lo = self.rule(name).value("clearance")
        w = self._pair_width(layer, netclass)

        def build(x, y, fail):
            g = self.v(lo, True) if fail else lo / 0.95
            p, n = self.pair_nets(netclass)
            self.track(x, y, x + 3, y, w, layer, p)
            self.track(x, y + w + g, x + 3, y + w + g, w, layer, n)
        self.add_row(name, tbm.ROW_H, build)

    def _pair_width(self, layer, netclass):
        """The class's computed width on LAYER, read from its width rule."""
        side = "outer" if layer in (pcbnew.F_Cu, pcbnew.B_Cu) else {pcbnew.In3_Cu: "In3.Cu", pcbnew.In5_Cu: "In5.Cu"}[layer]
        for rule in self.rules.values():
            if (rule.layer == side and "track_width" in rule.constraints
                    and f"'{netclass}'" in (rule.condition or "")):
                return rule.value("track_width", "opt")
        raise KeyError(f"no {side} width rule for {netclass}")

    def rf_cutout_row(self, name, fail_layer, pass_layer, pass_gnd, plane=False):
        """Rule area RF_CUTOUT on L2 and L3 only (the side of an L1 line).
        FAIL: a track of another net on FAIL_LAYER inside it. PASS: a track
        on PASS_LAYER inside it, on GND if PASS_GND (joined to the bus).
        With PLANE, both sides also get a GND plane on L2 over the area: on
        the FAIL side its fill enters the area (a second report), on the
        PASS side the area keeps the fill out, as the board draws it."""
        def build(x, y, fail):
            self.area("RF_CUTOUT", x - 0.5, y - 0.8, x + 3.5, y + 0.8,
                      layers=(L2, L3), no_fill=plane and not fail)
            if plane:
                bx = self.gnd_bus_x(x)
                self.via(bx, y - 1.0, 0.2, 0.45, net=self.gnd())
                self._gnd_taps.append((bx, y - 1.0))
                self.zone(self.gnd(), ((bx - 0.5, y - 1.5), (x + 4, y - 1.5), (x + 4, y + 1.5),
                                       (bx - 0.5, y + 1.5)), layer=L2)
            if fail:
                self.track(x, y, x + 3, y, 0.2, fail_layer, self.net())
            elif pass_gnd:
                self.gnd_track(x + 3, y, 0.2, pass_layer)
            else:
                self.track(x, y, x + 3, y, 0.2, pass_layer, self.net())
        self.add_row(name, tbm.ROW_H + 1.5, build, fires=2 if plane else 1)

    def zone_layer_row(self, name, area, netclass, fail_layer, pass_layer, width=None,
                       pass_class=None, pour=False, pass_pour=None):
        """FAIL: a NETCLASS track (or, with POUR, a copper zone) on FAIL_LAYER inside AREA.
        PASS: the same class on PASS_LAYER (or PASS_CLASS on the same layer) inside it, a pour
        if PASS_POUR (default POUR). A track takes WIDTH, or the class's width on its layer when
        WIDTH is None. Nets are also ZONE_SHARED, so the zone rules of PCB-S-17 leave them
        alone."""
        def build(x, y, fail):
            self.area(area, x - 0.5, y - 0.5, x + 3.5, y + 0.5)
            layer = fail_layer if fail else pass_layer
            cls = netclass if fail or not pass_class else pass_class
            net = self.class_net(cls, shared=True)
            if pour if fail else (pour if pass_pour is None else pass_pour):
                self.zone(net, ((x, y - 0.3), (x + 3, y - 0.3), (x + 3, y + 0.3), (x, y + 0.3)),
                          layer=layer)
            else:
                w = width if width is not None else self._pair_width(layer, cls)
                self.track(x + w / 2, y, x + 3 - w / 2, y, w, layer, net)
        self.add_row(name, tbm.ROW_H + 0.5, build)

    def zone_row(self, name, zone, foreign):
        """FAIL: a track of FOREIGN's zone inside ZONE_<zone>. PASS: a track of the zone's own
        class, and a foreign track wholly inside a ZONE_CORRIDOR crossing the zone."""
        def build(x, y, fail):
            self.area("ZONE_" + zone, x - 0.5, y - 0.5, x + 3.5, y + 2.0)
            if fail:
                self.track(x, y, x + 3, y, 0.2, pcbnew.F_Cu, self.class_net("ZONE_" + foreign))
            else:
                self.track(x, y, x + 3, y, 0.2, pcbnew.F_Cu, self.class_net("ZONE_" + zone))
                self.area("ZONE_CORRIDOR", x - 0.7, y + 0.8, x + 3.7, y + 1.6)
                self.track(x, y + 1.2, x + 3, y + 1.2, 0.2, pcbnew.F_Cu,
                            self.class_net("ZONE_" + foreign))
        self.add_row(name, tbm.ROW_H + 2.0, build)

    def part_in_area_row(self, name, area):
        def build(x, y, fail):
            self.area(area, x - 0.5, y - 1.0, x + 3.5, y + 1.0)
            field = ("Thermal", "hot") if fail else None
            self.part("U", x + 1.5, y, 1.0, field=field)
        self.add_row(name, tbm.ROW_H, build)

    def area_copper_row(self, name, area):
        """A track inside the no-copper area (FAIL), one beside it (PASS)."""
        def build(x, y, fail):
            self.area(area, x - 0.5, y - 0.5, x + 2.5, y + 0.5)
            ty = y if fail else y + 1.5
            self.track(x, ty, x + 2, ty, 0.2, pcbnew.F_Cu, self.net())
        self.add_row(name, tbm.ROW_H + 1.5, build)

    def pad_in_area_row(self, name, area, allowed):
        """An SMD pad of another net in the area (FAIL), an allowed one (PASS)."""
        def build(x, y, fail):
            self.area(area, x - 0.5, y - 1.0, x + 3.5, y + 1.0)
            net = self.net() if fail else allowed()
            self.smd("R", x + 1.5, y, 0.6, net=net)
        self.add_row(name, tbm.ROW_H, build)

    def part_outside_area_row(self, name, area, field):
        """A footprint with FIELD outside the area (FAIL), inside it (PASS)."""
        def build(x, y, fail):
            self.area(area, x - 0.5, y - 1.0, x + 1.5, y + 1.0)
            self.part("D", x + (3.5 if fail else 0.5), y, 1.0, field=field)
            self.widen(x + 4.5)
        self.add_row(name, tbm.ROW_H, build)
