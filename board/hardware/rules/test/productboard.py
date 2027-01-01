"""The T1 rules test board's base: tools' TestBoard (electronics/pcb/dru/testboard.py, at the tools release
../../component.toml pins, through hardware/consumes.py) with rows of any height, nets in the T1 net classes,
named rule areas, footprints, holes and zones, and the project file (make_test_board.py builds the rows)."""

import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RULES = os.path.normpath(os.path.join(HERE, "..", "t1-main-board.kicad_dru"))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import consumes  # noqa: E402  the pinned tools checkout (ODAP_TOOLS_DIR, or tools at the pinned tag; D-LIBS-PIN)

sys.path.insert(0, os.path.join(consumes.dir("tools"), "electronics", "pcb", "dru"))

import pcbnew  # noqa: E402
import testboard as tbm  # noqa: E402
from testboard import TEST_BOARD_IGNORED_CHECKS, TestBoard, mm, pt  # noqa: E402

NAME = "t1-main-board-rules-test"
P = "T1 "

# libs' kicad/ reader takes lengths only; the product rules also use angles
# (track_angle, in degrees without a unit: KiCad 10.0.7 rejects "90deg"),
# counts (via_count) and negative values. Read those as plain numbers.
_to_mm = tbm.to_mm


def _to_value(token):
    if token.startswith("-"):
        return -_to_value(token[1:])
    if re.fullmatch(r"[0-9.]+deg", token):
        return float(token[:-3])
    return _to_mm(token)


tbm.to_mm = _to_value

# Net classes used by the rules, with the netclasses.toml names.
CLASSES = ("PWR_BAT", "PWR_VSYS", "PWR_VBUS", "PWR_5V1",
           "PWR_AMP", "SW_NODE", "AUDIO_ANALOG", "AUDIO_REF", "MCLK_50SE",
           "USB2_90D", "USB3_90D", "MIPI_100D", "BAT_SENSE",
           "PWR_HAT5V", "DDR_50SE",
           "DDR_100D", "EMMC_SD_50SE", "I2S_50SE", "RF_50SE", "PWR_AUDIO",
           "ZONE_CORE", "ZONE_AUDIO", "ZONE_POWER", "ZONE_IO", "ZONE_RADIO", "ZONE_FACEPLATE",
           "ZONE_SHARED")

# Stackup v4: eight copper layers. L1 = F.Cu, L2 = In1.Cu (L1's reference,
# cut under an L1 RF line), L3 = In2.Cu (RF ground of an L1 line), L4 =
# In3.Cu (a stripline), L5 = In4.Cu (full ground), L6 = In5.Cu (a stripline,
# RF ground of an L8 line), L7 = In6.Cu (full ground, cut under an L8 RF
# line), L8 = B.Cu.
L2, L3, L4, L5 = pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu
L6, L7, L8 = pcbnew.In5_Cu, pcbnew.In6_Cu, pcbnew.B_Cu

CRT = 0.6      # courtyard square of a generic small part
EDGE_W = 0.05  # Edge.Cuts line width (testboard): physical rules measure
               # from the line's outer edge, edge_clearance from its centre
# A footprint's courtyard is measured from the courtyard line's centre.
SPACE = 3.0    # extra row height, so no rule reaches into the next row
FAR = 4.0      # half-height of rows with test points and fiducials, which
               # keep up to 3.85 mm from any edge (the cutouts of other rows)


def assertion_bound(text, rule, prop, op):
    """The number a rule's assertion compares PROP with (OP '>=' or '<=')."""
    m = re.search(r'\(rule "' + re.escape(rule) + r'".*?\(constraint assertion "([^"]+)"',
                  text, re.S)
    if not m:
        raise KeyError(f"no assertion in rule '{rule}'")
    v = re.search(re.escape(prop) + r"\s*" + re.escape(op) + r"\s*([0-9.]+)mm", m.group(1))
    if not v:
        raise KeyError(f"rule '{rule}' has no {prop} {op} bound")
    return float(v.group(1))


class ProductBoard(TestBoard):
    """Rows of any height, nets in named classes, named rule areas, footprints."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.y = tbm.TOP
        self.board_w = tbm.BOARD_W
        self._class_nets = {}
        self._prefix = {}
        self._gnd_taps = []
        with open(args[1], encoding="utf-8") as fh:
            self.text = fh.read()

    def class_net(self, netclass, shared=False):
        """A net in NETCLASS; with SHARED also in ZONE_SHARED (name suffix _ZS), so the zone
        rules leave it alone."""
        n = self._class_nets.get(netclass, 0) + 1
        self._class_nets[netclass] = n
        net = pcbnew.NETINFO_ITEM(self.board, f"{netclass}_{n}" + ("_ZS" if shared else ""))
        self.board.Add(net)
        return net

    def gnd_bus_x(self, x):
        """The GND bus beside the column of X (layer L5, In4.Cu, the full-layer
        ground, which takes GND): every GND object is joined to it, so the
        board has no unconnected GND items."""
        return (tbm.FAIL_X if x < tbm.PASS_EDGE else tbm.PASS_X) - 2.5

    def gnd_track(self, x2, y, width, layer):
        """A GND track on LAYER from the column's GND bus to X2, with the
        via that joins it to the bus."""
        bx = self.gnd_bus_x(x2)
        self.via(bx, y, 0.2, 0.45, net=self.gnd())
        self._gnd_taps.append((bx, y))
        return self.track(bx, y, x2, y, width, layer, self.gnd())

    def gnd(self):
        net = self.board.FindNet("GND")
        if net is None:
            net = pcbnew.NETINFO_ITEM(self.board, "GND")
            self.board.Add(net)
        return net

    def area(self, name, x1, y1, x2, y2, layers=None, no_fill=False):
        zone = pcbnew.ZONE(self.board)
        zone.SetIsRuleArea(True)
        zone.SetZoneName(name)
        zone.SetDoNotAllowTracks(False)
        zone.SetDoNotAllowVias(False)
        zone.SetDoNotAllowPads(False)
        zone.SetDoNotAllowZoneFills(no_fill)
        zone.SetDoNotAllowFootprints(False)
        if layers:
            ls = pcbnew.LSET()
            for layer in layers:
                ls.AddLayer(layer)
            zone.SetLayerSet(ls)
        else:
            zone.SetLayerSet(pcbnew.LSET.AllCuMask())
        outline = zone.Outline()
        outline.NewOutline()
        for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
            outline.Append(mm(x), mm(y))
        self.board.Add(zone)

    def add_row(self, name, height, builder, fires=1):
        self.label(tbm.LABEL_X, self.y, name)
        builder(tbm.FAIL_X, self.y, True)
        builder(tbm.PASS_X, self.y, False)
        self.expected_rules[name] = self.expected_rules.get(name, 0) + fires
        self.y += height
        self.row += 1

    def widen(self, x):
        self.board_w = max(self.board_w, x + 2.0)

    @staticmethod
    def _vd(limit, fail, delta):
        """Like _v, with a wider margin for checks KiCad measures coarser."""
        return limit - delta if fail else limit + delta

    def via(self, x, y, drill, diameter, vtype=None, layers=None, net=None):
        # PCB-W-02: every via of the board has teardrops enabled.
        v = super().via(x, y, drill, diameter, vtype, layers, net)
        v.SetTeardropsEnabled(True)
        return v

    def part(self, prefix, x, y, size=None, back=False, field=None):
        """A footprint with reference PREFIX<n>, centred at (x, y), with a
        square courtyard of SIZE (none if SIZE is None)."""
        n = self._prefix.get(prefix, 0) + 1
        self._prefix[prefix] = n
        fp = pcbnew.FOOTPRINT(self.board)
        fp.SetReference(f"{prefix}{n}")
        fp.SetValue("test")
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        fp.SetAttributes(pcbnew.FP_SMD | pcbnew.FP_BOARD_ONLY)
        fp.SetPosition(pt(x, y))
        if field:
            fp.SetField(*field)
        self.board.Add(fp)
        if size:
            sx, sy = size if isinstance(size, tuple) else (size, size)
            s = pcbnew.PCB_SHAPE(fp)
            s.SetShape(pcbnew.SHAPE_T_RECT)
            s.SetStart(pt(x - sx / 2, y - sy / 2))
            s.SetEnd(pt(x + sx / 2, y + sy / 2))
            s.SetLayer(pcbnew.B_CrtYd if back else pcbnew.F_CrtYd)
            s.SetWidth(mm(0.05))
            fp.Add(s)
        return fp

    def hole(self, x, y, drill, plated=False, pad=None, net=None, ref=None):
        """A mounting hole H<n> (or REF): NPTH, or plated with a round pad."""
        fp = self.part("H", x, y)
        if ref:
            fp.SetReference(ref)
        if plated:
            self.pad(fp, x, y, pad or drill + 0.6, kind="pth", drill=drill, net=net)
        else:
            self.pad(fp, x, y, drill, kind="npth", drill=drill)
        return fp

    def smd(self, prefix, x, y, size, net=None, prop=None):
        fp = self.part(prefix, x, y)
        pad = self.pad(fp, x, y, size, net=net if net is not None else self.net())
        if prop is not None:
            pad.SetProperty(prop)
        return pad

    def silk_line(self, x1, y1, x2, y2, width=0.15):
        s = pcbnew.PCB_SHAPE(self.board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(x1, y1))
        s.SetEnd(pt(x2, y2))
        s.SetLayer(pcbnew.F_SilkS)
        s.SetWidth(mm(width))
        self.board.Add(s)

    def zone(self, net, points, min_width=0.05, layer=pcbnew.F_Cu):
        z = pcbnew.ZONE(self.board)
        z.SetLayer(layer)
        z.SetNet(net)
        z.SetMinThickness(mm(min_width))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        outline = z.Outline()
        outline.NewOutline()
        for x, y in points:
            outline.Append(mm(x), mm(y))
        self.board.Add(z)
        return z

    def _gnd_bus(self):
        """Join every GND tap: one track on L5 per column and one between
        the two columns, below the last tap."""
        if len(self._gnd_taps) < 2:
            return
        y_join = max(y for _, y in self._gnd_taps) + 1.2
        buses = sorted({bx for bx, _ in self._gnd_taps})
        for bx in buses:
            y0 = min(y for b, y in self._gnd_taps if b == bx)
            self.track(bx, y0, bx, y_join, 0.2, L5, self.gnd())
        if len(buses) > 1:
            self.track(buses[0], y_join, buses[-1], y_join, 0.2, L5, self.gnd())

    def save(self, out_dir, ignore_checks=()):
        self._gnd_bus()
        # Fill the zones once testboard has drawn the outline, just before
        # it writes the board.
        save_board = pcbnew.SaveBoard

        def fill_and_save(path, board):
            pcbnew.ZONE_FILLER(board).Fill(board.Zones())
            save_board(path, board)
        pcbnew.SaveBoard = fill_and_save
        # testboard.save() sizes the outline from TOP, ROW_H and BOARD_W.
        tbm.TOP, saved_rows = self.y - self.row * tbm.ROW_H, self.row
        tbm.BOARD_W = self.board_w
        try:
            pcb = super().save(out_dir, ignore_checks)
        finally:
            pcbnew.SaveBoard = save_board
        self.row = saved_rows
        return pcb

    def write_project(self, out_dir, ignore_checks):
        super().write_project(out_dir, ignore_checks)
        path = os.path.join(out_dir, f"{self.name}.kicad_pro")
        with open(path, encoding="utf-8") as fh:
            project = json.load(fh)
        default = project["net_settings"]["classes"][0]
        for i, name in enumerate(CLASSES):
            cls = dict(default)
            cls["name"] = name
            cls["priority"] = i
            project["net_settings"]["classes"].append(cls)
        project["net_settings"]["netclass_patterns"] = [
            {"netclass": name, "pattern": f"{name}_*"} for name in CLASSES] + [
            {"netclass": "ZONE_SHARED", "pattern": "*_ZS"}]
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(project, fh, indent=2, sort_keys=True)
            fh.write("\n")
