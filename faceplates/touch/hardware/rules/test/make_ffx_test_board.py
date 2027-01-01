"""Build the test board of the touch faceplate flex's product rules (../faceplate-flex.kicad_dru): one row per
rule, a failing object on the left and a passing one on the right (tools' electronics/pcb/dru/testboard.py).
Every value is read from the rules file, so the board follows it.

TestBoard comes from the tools release the component pins (../../../component.toml), reached through
ODAP_TOOLS_DIR. Run with KiCad's Python, from the component folder (faceplates/touch):
  export ODAP_TOOLS_DIR="$(python3 <tools>/electronics/pcb/consumes.py repo-dir tools .)"
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \\
      hardware/rules/test/make_ffx_test_board.py
Then check it with:
  odw dru test hardware/rules/test/faceplate-flex-rules-test.kicad_pcb
"""

import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RULES = os.path.normpath(os.path.join(HERE, "..", "faceplate-flex.kicad_dru"))
TOOLS = os.environ.get("ODAP_TOOLS_DIR")
if not TOOLS:
    sys.exit("make_ffx_test_board.py: set ODAP_TOOLS_DIR to the pinned tools checkout "
             "(python3 <tools>/electronics/pcb/consumes.py repo-dir tools .)")
sys.path.insert(0, os.path.join(TOOLS, "electronics", "pcb", "dru"))

import pcbnew  # noqa: E402
from testboard import TEST_BOARD_IGNORED_CHECKS, TestBoard  # noqa: E402

NAME = "faceplate-flex-rules-test"
P = "T1-FFX "
L1 = pcbnew.F_Cu
CLASSES = ("MIPI_100D", "PWR_FP_3V3", "PWR_0V3", "PWR_BL_30V", "PWR_MIC", "LS")


class FlexTestBoard(TestBoard):
    def __init__(self):
        super().__init__(NAME, RULES, 2)
        self._n = {}
        for c in CLASSES:
            self.add_net_class(c, c + "_*")

    def class_net(self, netclass):
        n = self._n[netclass] = self._n.get(netclass, 0) + 1
        net = pcbnew.NETINFO_ITEM(self.board, "%s_%d" % (netclass, n))
        self.board.Add(net)
        return net

    def pair(self, netclass):
        n = self._n[netclass] = self._n.get(netclass, 0) + 1
        nets = []
        for sfx in ("P", "N"):
            net = pcbnew.NETINFO_ITEM(self.board, "%s_%d_%s" % (netclass, n, sfx))
            self.board.Add(net)
            nets.append(net)
        return nets

    def width_band(self, name, netclass):
        r = self.rule(name)
        lo, opt, hi = (r.value("track_width", k) for k in ("min", "opt", "max"))

        def build(x, y, fail):
            widths = (self.v(lo, True), self.v(hi, True, "max")) if fail else (opt,)
            for i, w in enumerate(widths):
                self.track(x, y - 0.5 + i, x + 3, y - 0.5 + i, w, L1, self.class_net(netclass))
        self.add_row(name, build, name, count=2)

    def pair_gap(self, name, netclass, width):
        lo = self.rule(name).value("clearance")

        def build(x, y, fail):
            g = self.v(lo, True) if fail else lo / 0.95
            p, n = self.pair(netclass)
            self.track(x, y, x + 3, y, width, L1, p)
            self.track(x, y + width + g, x + 3, y + width + g, width, L1, n)
        self.add_row(name, build, name)

    def off_layer(self, name, netclass, width):
        """FAIL: the track on B.Cu; PASS: the same track on F.Cu."""
        def build(x, y, fail):
            self.track(x, y, x + 3, y, width, pcbnew.B_Cu if fail else L1, self.class_net(netclass))
        self.add_row(name, build, name)

    def spacing(self, name, a_class, b_class, a_width, b_width, area=None):
        """Two tracks of different nets at the rule's clearance; FAIL just inside it, PASS just outside it, or
        (with AREA) inside the rule area that exempts them."""
        gap = self.rule(name).value("clearance")

        def build(x, y, fail):
            g = self.v(gap, fail) if fail or not area else self.v(gap, True)
            if area and not fail:
                self.rule_area(area, x - 0.5, y - 1.2, x + 3.5, y + 1.2)
            self.track(x, y, x + 3, y, a_width, L1, self.class_net(a_class))
            yy = y + a_width / 2 + g + b_width / 2
            self.track(x, yy, x + 3, yy, b_width, L1, self.class_net(b_class))
        self.add_row(name, build, name)

    def min_width(self, name, netclass, area=None):
        """FAIL: just under the minimum; PASS: just over it, or (with AREA) under it inside the exempting area."""
        w = self.rule(name).value("track_width")

        def build(x, y, fail):
            if area and not fail:
                self.rule_area(area, x - 0.5, y - 1.0, x + 3.5, y + 1.0)
            width = self.v(w, True) if fail or area else self.v(w, False)
            self.track(x, y, x + 3, y, width, L1, self.class_net(netclass))
        self.add_row(name, build, name)

    def tail_edge(self, name, width):
        """A 1 mm internal cutout with a track below it, both inside a FFX_TAIL area: their gap around the rule's
        edge_clearance (the same drawing as TestBoard's edge_clearance row, inside the area)."""
        gap = self.rule(name).value("edge_clearance")

        def build(x, y, fail):
            self.rule_area("FFX_TAIL", x - 1.5, y - 1.0, x + 3.0, y + 1.5)
            self._cutouts.append((x, y - 0.5, x + 1, y + 0.5))
            ty = y + 0.5 + self.v(gap, fail) + width / 2
            self.track(x - 1, ty, x + 2, ty, width, L1)
        self.add_row(name, build, name)


    def tail_pad_track(self, name):
        """A 0.3 mm SMD pad and a 0.1 mm track inside a FFX_TAIL area, their gap around the rule's clearance."""
        gap = self.rule(name).value("clearance")

        def build(x, y, fail):
            self.rule_area("FFX_TAIL", x - 1.0, y - 1.5, x + 3.5, y + 1.5)
            self.pad(self.footprint(x, y, pcbnew.FP_SMD), x, y, (0.3, 1.0), net=self.class_net("LS"))
            tx = x + 0.15 + self.v(gap, fail) + 0.05
            self.track(tx, y - 1.0, tx, y + 1.0, 0.1, L1, self.class_net("LS"))
        self.add_row(name, build, name)

    def tail_spacing(self, name, a_class, b_class, a_width, b_width):
        """Two tracks of different nets inside a FFX_TAIL area, their gap around the rule's clearance."""
        gap = self.rule(name).value("clearance")

        def build(x, y, fail):
            self.rule_area("FFX_TAIL", x - 0.5, y - 1.2, x + 3.5, y + 1.2)
            self.track(x, y, x + 3, y, a_width, L1, self.class_net(a_class))
            yy = y + a_width / 2 + self.v(gap, fail) + b_width / 2
            self.track(x, yy, x + 3, yy, b_width, L1, self.class_net(b_class))
        self.add_row(name, build, name)

    def twist(self, name, netclass, width):
        """FAIL: a DSI track on B.Cu reaching out of a FFX_DSI_TWIST area; PASS: whole inside it."""
        def build(x, y, fail):
            self.rule_area("FFX_DSI_TWIST", x - 0.5, y - 0.5, x + (2.0 if fail else 3.5), y + 0.5)
            self.track(x, y, x + 3, y, width, pcbnew.B_Cu, self.class_net(netclass))
        self.add_row(name, build, name)

    def twist_l2(self, name, netclass, width):
        """FAIL: another net's track on B.Cu inside a FFX_DSI_TWIST area; PASS: the same track outside it."""
        def build(x, y, fail):
            self.rule_area("FFX_DSI_TWIST", x - 0.5, y - 0.5, x + 3.5, y + 0.5)
            yy = y if fail else y + 1.5
            self.track(x, yy, x + 3, yy, width, pcbnew.B_Cu, self.class_net(netclass))
        self.add_row(name, build, name)


def main():
    tb = FlexTestBoard()
    width = P + "FFX-12 [Q1]: 100 ohm DSI width (L1)"
    dsi = tb.rule(width).value("track_width", "opt")
    tb.width_band(width, "MIPI_100D")
    tb.pair_gap(P + "FFX-12 [Q1]: 100 ohm DSI gap (L1)", "MIPI_100D", dsi)
    tb.off_layer(P + "FFX-12 [Q1]: 100 ohm DSI off L1", "MIPI_100D", dsi)
    tb.spacing(P + "FFX-13 [Q1]: DSI to other lines", "MIPI_100D", "LS", dsi, 0.1, area="FFX_CONNECTOR")
    tb.min_width(P + "FFX-18 [Q0]: FP_3V3 width", "PWR_FP_3V3", area="FFX_CONNECTOR")
    tb.min_width(P + "FFX-18 [Q0]: FP_3V3 width", "PWR_FP_3V3", area="FFX_BRANCH")
    tb.min_width(P + "FFX-19 [Q0]: 0.3 mm supply width", "PWR_0V3")
    tb.min_width(P + "FFX-20 [Q0]: MIC_1V8 width", "PWR_MIC")
    tb.spacing(P + "FFX-24 [Q0]: BL_LEDA clearance", "PWR_BL_30V", "LS", 0.3, 0.1)
    tb.twist(P + "FFX-12 [Q1]: 100 ohm DSI off L1", "MIPI_100D", dsi)
    tb.twist_l2(P + "FFX-15 [Q1]: L2 under the DSI twist", "LS", 0.1)
    tb.tail_edge(P + "FFX-04 [Q0]: FH35C tail copper to outline", 0.1)
    tb.tail_pad_track(P + "FFX-05 [Q0]: FH35C tail trace to finger")
    tb.tail_spacing(P + "FFX-24 [Q0]: BL_LEDA clearance at the FH35C tail", "PWR_BL_30V", "LS", 0.3, 0.1)
    shutil.copyfile(RULES, os.path.join(HERE, NAME + ".kicad_dru"))   # the rules the test board runs (not committed)
    print(tb.save(HERE, ignore_checks=TEST_BOARD_IGNORED_CHECKS))


if __name__ == "__main__":
    main()
