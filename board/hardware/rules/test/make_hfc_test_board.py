"""Build test/hat-flat-cable-rules-test.kicad_pcb: one failing and one passing object per rule of
hat-flat-cable.kicad_dru, on libs' kicad/ TestBoard (design-rules/tools/testboard.py, in the libs release
../../component.toml pins, through hardware/libsdir.py). Every value is read from the rules file, so the board follows it.

Run with KiCad's Python, from the component folder (board/); ODAP_LIBS_DIR is the pinned libs checkout
(python3 <tools>/electronics/pcb/consumes.py libs-dir .), needed for the check below:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
      hardware/rules/test/make_hfc_test_board.py
Then check it with:
  python3 "$ODAP_LIBS_DIR/kicad/design-rules/tools/check_drc.py" \
      hardware/rules/test/hat-flat-cable-rules-test.kicad_pcb
"""

import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RULES = os.path.normpath(os.path.join(HERE, "..", "hat-flat-cable.kicad_dru"))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import libsdir  # noqa: E402  the pinned libs checkout (ODAP_LIBS_DIR, D-LIBS-PIN)

sys.path.insert(0, os.path.join(libsdir.kicad_dir(), "design-rules", "tools"))

import pcbnew  # noqa: E402
from testboard import TEST_BOARD_IGNORED_CHECKS, TestBoard  # noqa: E402

NAME = "hat-flat-cable-rules-test"
P = "T1-HFC "
L2 = pcbnew.In1_Cu
CLASSES = ("USB2_90D", "USB3_90D", "LS", "PWR_VBUS")


class CableTestBoard(TestBoard):
    def __init__(self):
        super().__init__(NAME, RULES, 4)
        self._n = {}
        for c in CLASSES:
            self.add_net_class(c, c + "_*")

    def class_net(self, netclass, suffix=""):
        n = self._n[netclass] = self._n.get(netclass, 0) + 1
        net = pcbnew.NETINFO_ITEM(self.board, "%s_%d%s" % (netclass, n, suffix))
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
            widths = (self._v(lo, True), self._v(hi, True, "max")) if fail else (opt,)
            for i, w in enumerate(widths):
                self._track(x, y - 0.5 + i, x + 3, y - 0.5 + i, w, L2, self.class_net(netclass))
        self.add_row(name, build, name, count=2)

    def pair_gap(self, name, netclass, width):
        lo = self.rule(name).value("clearance")

        def build(x, y, fail):
            g = self._v(lo, True) if fail else lo / 0.95
            p, n = self.pair(netclass)
            self._track(x, y, x + 3, y, width, L2, p)
            self._track(x, y + width + g, x + 3, y + width + g, width, L2, n)
        self.add_row(name, build, name)

    def off_layer(self, name, netclass, width, layer):
        """FAIL: the track on LAYER outside HFC_CONNECTOR; PASS: on LAYER inside it."""
        def build(x, y, fail):
            if not fail:
                self._rule_area("HFC_CONNECTOR", x - 0.5, y - 1.0, x + 3.5, y + 1.0)
            self._track(x, y, x + 3, y, width, layer, self.class_net(netclass))
        self.add_row(name, build, name)

    def min_width(self, name, netclass):
        w = self.rule(name).value("track_width")

        def build(x, y, fail):
            self._track(x, y, x + 3, y, self._v(w, fail), pcbnew.F_Cu, self.class_net(netclass))
        self.add_row(name, build, name)

    def ls_to_pair(self, name, ls_width, pair_width):
        gap = self.rule(name).value("clearance")

        def build(x, y, fail):
            g = self._v(gap, fail)
            self._track(x, y, x + 3, y, ls_width, L2, self.class_net("LS"))
            yy = y + ls_width / 2 + g + pair_width / 2
            self._track(x, yy, x + 3, yy, pair_width, L2, self.class_net("USB2_90D"))
        self.add_row(name, build, name)


def main():
    tb = CableTestBoard()
    width = P + "HFC-02 [Q1]: 90 ohm pair width (L2)"
    pair_w = tb.rule(width).value("track_width", "opt")
    tb.width_band(width, "USB3_90D")
    tb.pair_gap(P + "HFC-02 [Q1]: 90 ohm pair gap (L2)", "USB2_90D", pair_w)
    tb.off_layer(P + "HFC-02 [Q1]: 90 ohm pair off L2", "USB2_90D", pair_w, pcbnew.F_Cu)
    ls = P + "HFC-04 [Q1]: Low-speed track width"
    tb.min_width(ls, "LS")
    tb.ls_to_pair(P + "HFC-04 [Q1]: Low-speed to the pairs", tb.rule(ls).value("track_width") + 0.01, pair_w)
    tb.off_layer(P + "HFC-13 [Q0]: VBUS as a track outside the connector areas", "PWR_VBUS", 0.3, pcbnew.In2_Cu)
    shutil.copyfile(RULES, os.path.join(HERE, NAME + ".kicad_dru"))   # the rules the test board runs (not committed)
    print(tb.save(HERE, ignore_checks=TEST_BOARD_IGNORED_CHECKS))


if __name__ == "__main__":
    main()
