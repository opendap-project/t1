"""Rows of the T1 rules test board: pads, silk, vias near pads, angles, necks, teardrops and via counts.

A mixin of make_test_board.ProductTestBoard; the board helpers come from productboard.ProductBoard."""

import pcbnew

from productboard import EDGE_W, FAR, L4, SPACE, assertion_bound, tbm  # noqa: E402


class PadRows:
    """Rows of the T1 rules test board: pads, silk, vias near pads, angles, necks, teardrops and via counts."""

    def pad_size_row(self, name, prop):
        low = assertion_bound(self.text, name, "A.Size_X", ">=")

        def build(x, y, fail):
            self.smd("FID" if "FIDUCIAL" in str(prop) else "TP", x, y,
                     self.v(low, fail), prop=prop)
        self.add_row(name, 2 * FAR, build)

    def pad_to_track_row(self, name, pad, prop=None, netclass=None, constraint="clearance",
                         prefix="R"):
        """An SMD pad and a track of another net below it."""
        gap = self.rule(name).value(constraint)

        def build(x, y, fail):
            net = self.class_net(netclass) if netclass else self.net()
            self.smd(prefix, x + pad / 2, y, pad, net=net, prop=prop)
            ty = y + pad / 2 + self.v(gap, fail) + 0.1
            self.track(x - 0.5, ty, x + pad + 0.5, ty, 0.2, pcbnew.F_Cu)
        self.add_row(name, max(tbm.ROW_H, pad + gap + 2.0, 2 * FAR + pad), build)

    def pad_to_pad_row(self, name, pad, prop_a, prop_b, prefix_b):
        """Two SMD pads of one net (so only the physical rule applies)."""
        gap = self.rule(name).value("physical_clearance")

        def build(x, y, fail):
            net = self.net()
            self.smd("TP", x + pad / 2, y, pad, net=net, prop=prop_a)
            bx = x + pad + self.v(gap, fail) + pad / 2
            self.smd(prefix_b, bx, y, pad, net=net, prop=prop_b)
            self.track(x + pad / 2, y, bx, y, 0.2, pcbnew.F_Cu, net)
            self.widen(bx + pad + FAR)
        self.add_row(name, 2 * FAR + pad, build)

    def own_pads_row(self, name, pad, netclass):
        """Two SMD pads of other nets, the first in NETCLASS, closer than the rule's clearance:
        in two footprints (fail) and in one footprint (pass), for a rule that leaves a
        footprint's own pins out."""
        gap = 0.2
        assert gap < self.rule(name).value("clearance")

        def build(x, y, fail):
            a, b = self.class_net(netclass), self.net()
            fp = self.part("U", x, y)
            self.pad(fp, x + pad / 2, y, pad, net=a)
            bx = x + pad + gap + pad / 2
            fp_b = self.part("U", bx, y) if fail else fp
            p2 = self.pad(fp_b, bx, y, pad, net=b)
            p2.SetNumber("2")
            self.widen(bx + pad + FAR)
        self.add_row(name, 2 * FAR + pad, build)

    def pad_to_edge_row(self, name, pad, prop):
        gap = self.rule(name).value("edge_clearance")

        def build(x, y, fail):
            self._cutouts.append((x, y - 0.5, x + 1, y + 0.5))
            py = y + 0.5 + self.v(gap, fail) + pad / 2
            self.smd("FID" if "FIDUCIAL" in str(prop) else "TP", x + 0.5, py, pad,
                     prop=prop)
        self.add_row(name, gap + pad + FAR + SPACE, build)

    def silk_to_pad_row(self, name, pad, width=0.15):
        gap = self.rule(name).value("silk_clearance")

        def build(x, y, fail):
            self.smd("R", x + pad / 2, y, pad)
            sx = x + pad + self.v(gap, fail) + width / 2
            self.silk_line(sx, y - pad / 2, sx, y + pad / 2, width)
        self.add_row(name, max(tbm.ROW_H, pad + 2.0), build)

    def silk_to_edge_row(self, name, width=0.15):
        """KiCad 10.0.7 reports a silkscreen line near the board edge only
        when the edge clips it, and measures text to an internal cutout in a
        way that does not follow the text's position, so the FAIL line
        crosses the cutout and the PASS line keeps the clearance."""
        gap = self.rule(name).value("silk_clearance")

        def build(x, y, fail):
            self._cutouts.append((x, y - 0.5, x + 1, y + 0.5))
            sy = y + 0.5 + EDGE_W / 2 + gap + 0.01 + width / 2
            self.silk_line(x - 0.5, y if fail else sy, x + 1.5, sy, width)
        self.add_row(name, gap + SPACE + FAR, build)

    def via_near_pad_row(self, name, pad, drill, dia):
        """An open via next to an SMD pad of its own net; on the PASS side
        also a filled and capped via inside a pad, which the rule allows."""
        gap = self.rule(name).value("physical_hole_clearance")

        def build(x, y, fail):
            net = self.net()
            self.smd("R", x + pad / 2, y, pad, net=net)
            vx = x + pad + self.v(gap, fail) + drill / 2
            self.via(vx, y, drill, dia, net=net)
            self.track(x + pad / 2, y, vx, y, 0.2, pcbnew.F_Cu, net)
            if not fail:
                net2 = self.net()
                px = vx + 2.0
                self.smd("R", px, y, pad, net=net2)
                v = self.via(px, y, drill, dia, net=net2)
                v.SetFillingMode(pcbnew.FILLING_MODE_FILLED)
                v.SetCappingMode(pcbnew.CAPPING_MODE_CAPPED)
                self.widen(px + pad)
        self.add_row(name, max(tbm.ROW_H, pad + 2.0), build)

    def angle_row(self, name, length=1.5):
        limit = self.rule(name).value("track_angle")

        def build(x, y, fail):
            import math
            a = math.radians(limit - 1.0 if fail else limit + 1.0)
            net = self.net()
            x1, y1 = x + length, y + length
            self.track(x, y1, x1, y1, 0.15, pcbnew.F_Cu, net)
            # second segment leaving the corner at the interior angle a
            x2, y2 = x1 - length * math.cos(a), y1 - length * math.sin(a)
            self.track(x1, y1, x2, y2, 0.15, pcbnew.F_Cu, net)
        # KiCad reports each acute pair once per order of the two segments.
        self.add_row(name, max(tbm.ROW_H, length + 2.0), build, fires=2)

    def neck_row(self, name, area=None, netclass=None):
        neck = self.rule(name).value("connection_width")

        def build(x, y, fail):
            if area:
                self.area(area, x - 0.5, y - 0.5, x + 7.5, y + 3.5)
            net = self.class_net(netclass) if netclass else self.net()
            # KiCad only reports a neck more than about 0.01 mm under the limit, and reports a 0.0562 mm neck
            # under the 0.0762 mm escape limit twice (KiCad 10.0.7): 0.03 mm either side gives one report.
            w = self._vd(neck, fail, 0.03)
            yc = y + 1.5
            self.zone(net, ((x, y), (x + 3, y), (x + 3, yc - w / 2), (x + 4, yc - w / 2),
                            (x + 4, y), (x + 7, y), (x + 7, y + 3), (x + 4, y + 3),
                            (x + 4, yc + w / 2), (x + 3, yc + w / 2), (x + 3, y + 3),
                            (x, y + 3)), min_width=min(0.05, w / 2))
            self.smd("R", x + 1.5, yc, 0.6, net=net)
            self.smd("R", x + 5.5, yc, 0.6, net=net)
            self.widen(x + 7)
        self.add_row(name, 4.5, build)

    def teardrop_row(self, name):
        def build(x, y, fail):
            v = self.via(x, y, 0.125, 0.275, pcbnew.VIATYPE_MICROVIA, (pcbnew.F_Cu, pcbnew.In1_Cu))
            v.SetTeardropsEnabled(not fail)
        self.add_row(name, tbm.ROW_H, build)

    def via_count_row(self, name, netclass, width):
        """Vias on one net of the class, joined by a track on L4 at the
        class's inner width (PCB-S-14 keeps impedance classes on L4 inside)."""
        limit = int(round(self.rule(name).value("via_count", "max")))

        def build(x, y, fail):
            net = self.class_net(netclass)
            n = limit + 1 if fail else limit
            pitch = 0.8
            for i in range(n):
                self.via(x + i * pitch, y, 0.2, 0.45, net=net)
            self.track(x, y, x + (n - 1) * pitch, y, width, L4, net)
            self.widen(x + n * pitch)
        self.add_row(name, tbm.ROW_H, build)
