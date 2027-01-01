"""Rows of the T1 rules test board: widths, clearances, vias, edges, holes, parts and courtyards.

A mixin of make_test_board.ProductTestBoard; the board helpers come from productboard.ProductBoard."""

import pcbnew

from productboard import CRT, EDGE_W, L5, SPACE, tbm  # noqa: E402


class PhysicalRows:
    """Rows of the T1 rules test board: widths, clearances, vias, edges, holes, parts and courtyards."""

    def width_row(self, name, layer, netclass=None, area=None):
        w = self.rule(name).value("track_width")
        height = max(tbm.ROW_H, w + 3.0)

        def build(x, y, fail):
            if area:
                self.area(area, x - 0.5, y - 0.5, x + 3.5, y + 0.5)
            net = self.class_net(netclass) if netclass else None
            cy = y + w / 2
            # A wide track's round ends reach w / 2 past its end points: the
            # failing one starts at the FAIL column, the passing one clears it.
            xs = x + w / 2 if fail else max(x, tbm.FAIL_X + 2 * w + 2.0)
            self.track(xs, cy, xs + 1, cy, self.v(w, fail), layer, net)
            self.widen(xs + 1 + w / 2)
        self.add_row(name, height, build)

    def clearance_row(self, name, width, net_a=None, net_b=None, area=None,
                      layer=pcbnew.F_Cu, width_b=None, gnd_b=False):
        """Two tracks; WIDTH for the first, WIDTH_B (default WIDTH) for the
        second; centre lines apart by the gap plus the two half widths."""
        gap = self.rule(name).value("clearance")
        wb = width if width_b is None else width_b
        height = max(tbm.ROW_H, gap + width + wb + 2.5)

        def build(x, y, fail):
            if area:
                self.area(area, x - 0.5, y - 0.5, x + 3.5, y + width + wb + gap + 0.5)
            g = self.v(gap, fail)
            a = self.class_net(net_a) if net_a else None
            self.track(x, y, x + 3, y, width, layer, a)
            yb = y + width / 2 + g + wb / 2
            if gnd_b:
                self.gnd_track(x + 3, yb, wb, layer)
            else:
                b = self.class_net(net_b) if net_b else None
                self.track(x, yb, x + 3, yb, wb, layer, b)
        self.add_row(name, height, build)

    def via_diameter_row(self, name, drill, vtype=None, layers=None):
        dia = self.rule(name).value("via_diameter")

        def build(x, y, fail):
            self.via(x, y, drill, self.v(dia, fail), vtype, layers)
        self.add_row(name, tbm.ROW_H, build)

    def via_drill_row(self, name, ring, vtype=None, layers=None):
        drill = self.rule(name).value("hole_size")

        def build(x, y, fail):
            d = self.v(drill, fail)
            self.via(x, y, d, d + 2 * ring, vtype, layers)
        self.add_row(name, tbm.ROW_H, build)

    def edge_row(self, name, width, area=None):
        gap = self.rule(name).value("edge_clearance")

        def build(x, y, fail):
            if area:
                self.area(area, x - 1.5, y - 0.5, x + 2.5, y + 0.5 + gap + width + 0.5)
            self._cutouts.append((x, y - 0.5, x + 1, y + 0.5))
            ty = y + 0.5 + self.v(gap, fail) + width / 2
            self.track(x - 1, ty, x + 2, ty, width, pcbnew.F_Cu)
        self.add_row(name, max(tbm.ROW_H, gap + 3.0), build)

    def foreign_track_row(self, name, area, allowed, width=0.2):
        """A track of another net in the area (FAIL), an allowed one (PASS)."""
        def build(x, y, fail):
            cy = y + width / 2
            self.area(area, x - 0.5, y - 0.5, x + 3.5, y + width + 0.5)
            net = self.net() if fail else allowed()
            self.track(x + width / 2, cy, x + 3 - width / 2, cy,
                        0.2 if fail else width, pcbnew.F_Cu, net)
        self.add_row(name, max(tbm.ROW_H, width + 2.5), build)

    def hole_to_part_row(self, name, drill, prefix, ref=None):
        """A mounting hole (reference REF, or the next H<n>) and a part's courtyard to its right."""
        gap = self.rule(name).value("physical_hole_clearance")

        def build(x, y, fail):
            hx = x + drill / 2
            self.hole(hx, y, drill, ref=ref)
            cx = hx + drill / 2 + self.v(gap, fail) + CRT / 2
            self.part(prefix, cx, y, CRT)
            self.widen(cx + CRT)
        self.add_row(name, drill + SPACE, build)

    def hole_to_bga_row(self, name, drill, pad):
        gap = self.rule(name).value("physical_hole_clearance")

        def build(x, y, fail):
            hx = x + drill / 2
            self.hole(hx, y, drill)
            fp = self.part("U", hx, y)  # no courtyard: only the pad is tested
            px = hx + drill / 2 + self.v(gap, fail) + pad / 2
            self.pad(fp, px, y, pad, bga=True, net=self.net())
            self.widen(px + pad)
        self.add_row(name, max(tbm.ROW_H, drill + 2.0), build)

    def hole_to_copper_row(self, name, drill, width, layer=pcbnew.F_Cu, ref=None):
        gap = self.rule(name).value("hole_clearance")

        def build(x, y, fail):
            self.hole(x + drill / 2, y, drill, ref=ref)
            ty = y + drill / 2 + self.v(gap, fail) + width / 2
            self.track(x - 1, ty, x + drill + 1, ty, width, layer)
        self.add_row(name, max(tbm.ROW_H, drill + gap + 2.0), build)

    def plated_hole_net_row(self, name, drill):
        def build(x, y, fail):
            net = self.net() if fail else self.gnd()
            hx = x + drill / 2 + 0.3
            self.hole(hx, y, drill, plated=True, net=net)
            if not fail:  # join the GND bus on L5
                bx = self.gnd_bus_x(hx)
                self._gnd_taps.append((bx, y))
                self.track(bx, y, hx, y, 0.2, L5, net)
        self.add_row(name, max(tbm.ROW_H, drill + 2.0), build)

    def hole_to_edge_row(self, name, drill):
        gap = self.rule(name).value("physical_hole_clearance")

        def build(x, y, fail):
            self._cutouts.append((x, y - 0.5, x + 1, y + 0.5))
            hy = y + 0.5 + EDGE_W / 2 + self.v(gap, fail) + drill / 2
            self.hole(x + 0.5, hy, drill)
        self.add_row(name, gap + drill + SPACE, build)

    def part_to_edge_row(self, name, prefix, area=None):
        gap = self.rule(name).value("physical_clearance")

        def build(x, y, fail):
            if area:
                self.area(area, x - 1.5, y - 0.5, x + 2.5, y + 0.5 + gap + CRT + 0.5)
            self._cutouts.append((x, y - 0.5, x + 1, y + 0.5))
            cy = y + 0.5 + EDGE_W / 2 + self.v(gap, fail) + CRT / 2
            self.part(prefix, x + 0.5, cy, CRT)
        self.add_row(name, 2 * gap + CRT + SPACE, build)

    def courtyard_row(self, name, field):
        gap = self.rule(name).value("courtyard_clearance")
        big = 2.0

        def build(x, y, fail):
            self.part("U", x + big / 2, y, big, field=field)
            # KiCad reports courtyard gaps rounded up by about 0.01 mm.
            cx = x + big + self._vd(gap, fail, 0.05) + CRT / 2
            self.part("C", cx, y, CRT)
            self.widen(cx + CRT)
        self.add_row(name, big + gap + SPACE, build)
