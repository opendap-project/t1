"""Build test/t1-main-board-rules-test.kicad_pcb: one failing and one passing object per rule.

The product rules use net classes, named rule areas, footprint references,
footprint fields and pad fabrication properties, so this board extends
tools' TestBoard (electronics/pcb/dru/testboard.py, in the tools release
../../component.toml pins, through hardware/consumes.py) with nets in those classes, rule areas, footprints with
courtyards, holes, zones, and rows of any height. Every value is read from
the rules file, so the board follows it.

The board's base is productboard.py (ProductBoard: nets, areas, parts, holes, zones, the project file); the
row kinds are mixins in rows_physical.py, rows_pads.py and rows_signal.py; this script lays out the rows.

Run with KiCad's Python, from the component folder (board/):
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
      hardware/rules/test/make_test_board.py
Then check it with the pinned tools' DRC check (ODAP_TOOLS_DIR: python3 <tools>/electronics/pcb/consumes.py
repo-dir tools .):
  python3 "$ODAP_TOOLS_DIR/electronics/pcb/dru/drctest.py" hardware/rules/test/t1-main-board-rules-test.kicad_pcb
"""

import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from productboard import (HERE, L2, L3, L4, L5, L6, L7, NAME, P, RULES, TEST_BOARD_IGNORED_CHECKS,  # noqa: E402
                          ProductBoard, pcbnew)
from rows_pads import PadRows  # noqa: E402
from rows_physical import PhysicalRows  # noqa: E402
from rows_signal import SignalRows  # noqa: E402


class ProductTestBoard(PhysicalRows, PadRows, SignalRows, ProductBoard):
    """The T1 rules test board: every row kind on the product base."""


def main():
    tb = ProductTestBoard(NAME, RULES, copper_layers=8)
    tb._prefix["H"] = 2    # H1 and H2 are the sleeve-joint holes (PCB-H-01, H-02): only their rows name them
    micro = (pcbnew.VIATYPE_MICROVIA, (pcbnew.F_Cu, pcbnew.In1_Cu))
    fid = pcbnew.PAD_PROP_FIDUCIAL_GLBL
    tp = pcbnew.PAD_PROP_TESTPOINT

    # Geometry (PCB-G)
    tb.clearance_row(P + "PCB-G-01 [Q1]: Copper clearance", width=0.2)
    tb.width_row(P + "PCB-G-01 [Q1]: Track width", pcbnew.F_Cu)
    tb.clearance_row(P + "PCB-G-02 [Q1]: Copper clearance in the BGA escape", width=0.1,
                     area="BGA_ESCAPE")
    tb.width_row(P + "PCB-G-02 [Q1]: Track width in the BGA escape", pcbnew.F_Cu,
                 area="BGA_ESCAPE")
    tb.via_diameter_row(P + "PCB-G-03 [Q1]: Microvia diameter", 0.125, *micro)
    # ring 0.1 mm: the failing drill keeps the via over the diameter rule
    tb.via_drill_row(P + "PCB-G-03 [Q1]: Microvia drill", 0.1, *micro)
    tb.via_diameter_row(P + "PCB-G-04 [Q1]: Mechanical via diameter", 0.2)
    tb.edge_row(P + "PCB-G-05 [Q1]: Copper to board edge", width=0.2)
    # L4 (In3.Cu), an inner signal layer: no zone rule acts on it outside the corridors
    tb.hole_to_copper_row(P + "PCB-G-11 [Q1]: Hole to copper, inner layers (eight-layer row)", 0.5, 0.1,
                          layer=pcbnew.In3_Cu)

    # Voltage spacing (PCB-V)
    tb.pad_to_track_row(P + "PCB-V-01 [Q1]: Exposed termination spacing", pad=0.6)
    tb.pad_to_track_row(P + "PCB-V-02 [Q1]: VBUS termination spacing", pad=0.6,
                        netclass="PWR_VBUS")

    # Power (PCB-P)
    for rule, netclass in (
            ("PCB-P-01 [Q0]: Battery path track width", "PWR_BAT"),
            ("PCB-P-02 [Q0]: VSYS track width", "PWR_VSYS"),
            ("PCB-P-03 [Q0]: VBUS input track width", "PWR_VBUS"),
            ("PCB-P-04 [Q0]: 5.1 V source track width", "PWR_5V1"),
            ("PCB-P-20 [Q0]: HAT 5 V track width", "PWR_HAT5V")):
        tb.width_row(P + rule + " (outer)", pcbnew.F_Cu, netclass)
        tb.width_row(P + rule + " (inner)", pcbnew.In1_Cu, netclass)
    tb.width_row(P + "PCB-P-06 [Q1]: Amplifier rail track width", pcbnew.In2_Cu, "PWR_AMP")

    # Audio and clocks (PCB-A, PCB-I-09)
    tb.clearance_row(P + "PCB-A-06 [Q1]: Switch node to analog audio", width=0.2,
                     net_a="SW_NODE", net_b="AUDIO_ANALOG")
    tb.foreign_track_row(P + "PCB-A-07 [Q1]: Foreign track in the analog audio area",
                         "AUDIO_ANALOG", lambda: tb.class_net("AUDIO_ANALOG"))
    mclk_w = tb.rule(P + "PCB-I-05/06/08/09 [Q1]: 50 ohm single-ended width (L4)") \
        .value("track_width", "opt")
    tb.clearance_row(P + "PCB-I-09 [Q1]: Master clock to other nets", width=mclk_w,
                     net_a="MCLK_50SE", layer=L4, width_b=0.1)
    tb.own_pads_row(P + "PCB-I-09 [Q1]: Master clock to other nets", 0.3, "MCLK_50SE")

    # Mounting holes (PCB-H)
    tb.hole_to_part_row(P + "PCB-H-01 [Q1]: Part under the screw head", 2.2, "R")
    tb.hole_to_copper_row(P + "PCB-H-02 [Q1]: Copper under the screw head", 2.2, 0.2)
    tb.hole_to_part_row(P + "PCB-H-01 [Q1]: Part under the screw head, sleeve joint", 2.2, "R", ref="H1")
    tb.hole_to_copper_row(P + "PCB-H-02 [Q1]: Copper under the screw head, sleeve joint", 2.2, 0.2,
                          ref="H2")
    tb.plated_hole_net_row(P + "PCB-H-03 [Q2]: Plated mounting hole on GND", 2.2)
    tb.hole_to_edge_row(P + "PCB-H-04 [Q1]: Mounting hole to board edge", 2.2)
    tb.hole_to_part_row(P + "PCB-H-05 [Q1]: MLCC to mounting hole", 2.2, "C")
    tb.hole_to_bga_row(P + "PCB-H-06 [Q2]: BGA to mounting hole", 2.2, 0.25)

    # Board edges and panelisation (PCB-B)
    tb.part_to_edge_row(P + "PCB-B-01 [Q1]: Part to board edge", "R")
    tb.edge_row(P + "PCB-B-02 [Q1]: Copper to edge at a break tab", width=0.2,
                area="BREAK_TAB")
    tb.part_to_edge_row(P + "PCB-B-03 [Q1]: MLCC at a break tab", "C",
                        area="BREAK_TAB")

    # Assembly (PCB-D)
    tb.courtyard_row(P + "PCB-D-01 [Q1]: BGA rework clearance", ("Rework", "BGA"))
    tb.pad_size_row(P + "PCB-D-02 [Q1]: Fiducial size", fid)
    tb.pad_to_track_row(P + "PCB-D-03 [Q1]: Fiducial clear area", pad=1.0, prop=fid,
                        constraint="physical_clearance", prefix="FID")
    tb.pad_to_edge_row(P + "PCB-D-04 [Q2]: Fiducial to board edge", 1.0, fid)
    tb.silk_to_edge_row(P + "PCB-D-05 [Q2]: Silkscreen to board edge")
    tb.pad_size_row(P + "PCB-D-06 [Q2]: Test point size", tp)
    tb.pad_to_pad_row(P + "PCB-D-07 [Q2]: Test point spacing", 1.0, tp, tp, "TP")
    tb.pad_to_pad_row(P + "PCB-D-08 [Q2]: Test point to other pads", 1.0, tp, None, "R")
    tb.pad_to_edge_row(P + "PCB-D-09 [Q2]: Test point to board edge", 1.0, tp)
    tb.via_near_pad_row(P + "PCB-D-10 [Q1]: Open via near an SMD pad", 0.6, 0.2, 0.45)

    # Routing hygiene (PCB-W)
    tb.neck_row(P + "PCB-W-01 [Q1]: Copper neck")
    tb.neck_row(P + "PCB-W-01 [Q1]: Copper neck on impedance classes", netclass="DDR_50SE")
    tb.neck_row(P + "PCB-W-01 [Q1]: Copper neck in the BGA escape", area="BGA_ESCAPE")
    tb.teardrop_row(P + "PCB-W-02 [Q2]: Teardrops on vias")
    for line, netclass in (("USB 2", "USB2_90D"), ("USB 3", "USB3_90D"),
                           ("MIPI", "MIPI_100D")):
        tb.via_count_row(P + f"PCB-W-03 [Q2]: Vias per {line} line", netclass,
                         tb._pair_width(L4, netclass))

    # Stackup layers and impedance classes (PCB-S-14, PCB-I, PCB-R-03)
    # fail_width 0.1: on L2 no class width rule applies, so a narrower track would also fire PCB-G-01
    tb.layer_row(P + "PCB-S-14 [Q1]: Impedance class on a plane layer", "USB2_90D",
                 tb._pair_width(L4, "USB2_90D"), L2, L4, fail_width=0.1)
    tb.layer_row(P + "PCB-S-14 [Q1]: Master clock on an outer layer", "MCLK_50SE",
                 mclk_w, pcbnew.F_Cu, L4, fail_width=0.1)
    rf_w = tb.rule(P + "PCB-I-07 [Q1]: RF line width").value("track_width", "opt")
    tb.layer_row(P + "PCB-S-14 [Q1]: RF line on an inner layer", "RF_50SE", rf_w,
                 L4, pcbnew.B_Cu)
    for rule, layer, netclass in (
            ("PCB-I-05/06/08 [Q1]: 50 ohm single-ended width (outer)", pcbnew.F_Cu,
             "DDR_50SE"),
            ("PCB-I-05/06/08/09 [Q1]: 50 ohm single-ended width (L4)", L4, "MCLK_50SE"),
            ("PCB-I-05/06/08/09 [Q1]: 50 ohm single-ended width (L6)", L6, "DDR_50SE"),
            ("PCB-I-01/02 [Q1]: 90 ohm pair width (outer)", pcbnew.B_Cu, "USB3_90D"),
            ("PCB-I-01/02 [Q1]: 90 ohm pair width (L4)", L4, "USB2_90D"),
            ("PCB-I-01/02 [Q1]: 90 ohm pair width (L6)", L6, "USB3_90D"),
            ("PCB-I-04/05 [Q1]: 100 ohm pair width (outer)", pcbnew.F_Cu, "MIPI_100D"),
            ("PCB-I-04/05 [Q1]: 100 ohm pair width (L4)", L4, "DDR_100D"),
            ("PCB-I-04/05 [Q1]: 100 ohm pair width (L6)", L6, "MIPI_100D"),
            ("PCB-I-07 [Q1]: RF line width", pcbnew.F_Cu, "RF_50SE")):
        tb.band_width_row(P + rule, layer, netclass)
    tb.pair_gap_row(P + "PCB-I-01/02 [Q1]: 90 ohm pair gap (outer)", pcbnew.F_Cu,
                    "USB2_90D")
    tb.pair_gap_row(P + "PCB-I-01/02 [Q1]: 90 ohm pair gap (L4)", L4,
                    "USB3_90D")
    tb.pair_gap_row(P + "PCB-I-01/02 [Q1]: 90 ohm pair gap (L6)", L6,
                    "USB2_90D")
    tb.pair_gap_row(P + "PCB-I-04/05 [Q1]: 100 ohm pair gap (outer)", pcbnew.B_Cu,
                    "DDR_100D")
    tb.pair_gap_row(P + "PCB-I-04/05 [Q1]: 100 ohm pair gap (L4)", L4,
                    "MIPI_100D")
    tb.pair_gap_row(P + "PCB-I-04/05 [Q1]: 100 ohm pair gap (L6)", L6,
                    "DDR_100D")
    tb.clearance_row(P + "PCB-I-07 [Q1]: RF line to same-layer ground", width=rf_w,
                     net_a="RF_50SE", width_b=0.2, gnd_b=True)
    for rule, layer in (("PCB-S-24 [Q1]: LPDDR4X spacing on L4", L4),
                        ("PCB-S-24 [Q1]: LPDDR4X spacing on L6", L6)):
        tb.clearance_row(P + rule, width=tb._pair_width(layer, "DDR_50SE"), net_a="DDR_50SE",
                         layer=layer, width_b=0.1)
    # The PASS track of the cut-out row is on L4, outside the area's layers:
    # the area applies only on the side it is drawn for.
    tb.rf_cutout_row(P + "PCB-R-03 [Q1]: Copper in the RF ground cut-out", L2, L4, False,
                     plane=True)
    tb.rf_cutout_row(P + "PCB-R-03 [Q1]: Foreign copper on the RF ground pour", L3, L3, True)

    # Zone-aware layers (PCB-S-14, PCB-S-18, PCB-S-25, PCB-P-22, PCB-A-20)
    tb.zone_layer_row(P + "PCB-S-14 [Q1]: Impedance class on L1 in the core zone", "ZONE_CORE",
                      "USB2_90D", pcbnew.F_Cu, L4)
    tb.zone_layer_row(P + "PCB-S-14 [Q1]: Impedance class on L4 in the power or radio zone",
                      "ZONE_POWER", "USB2_90D", L4, pcbnew.B_Cu)
    tb.zone_layer_row(P + "PCB-S-18 [Q1]: Foreign copper on a corridor reference layer",
                      "ZONE_CORRIDOR", "AUDIO_REF", L3, L4, width=0.2)
    tb.zone_layer_row(P + "PCB-S-25 [Q1]: Foreign copper on the full-layer ground", "ZONE_CORE",
                      "AUDIO_REF", L5, L4, width=0.2)
    tb.zone_layer_row(P + "PCB-S-25 [Q1]: Foreign copper on the full-layer ground", "ZONE_IO",
                      "AUDIO_REF", L7, L6, width=0.2)
    tb.zone_layer_row(P + "PCB-S-25 [Q1]: Foreign copper on L2 outside the core zone", "ZONE_IO",
                      "AUDIO_REF", L2, L4, width=0.2)
    tb.zone_layer_row(P + "PCB-S-25 [Q1]: Foreign copper on L3 outside the power zone",
                      "ZONE_AUDIO", "AUDIO_REF", L3, L4, width=0.2)
    tb.zone_layer_row(P + "PCB-P-22 [Q0]: VBUS on an inner layer in the I/O zone", "ZONE_IO",
                      "PWR_HAT5V", L4, pcbnew.F_Cu, pour=True)
    tb.zone_layer_row(P + "PCB-A-20 [Q1]: Inner pour in the analog audio area", "AUDIO_ANALOG",
                      "PWR_AUDIO", L4, L4, width=0.2, pour=True, pass_pour=False)

    # Zones (PCB-S-17)
    for zone, label, foreign in (("CORE", "core", "AUDIO"), ("AUDIO", "audio", "CORE"),
                                 ("POWER", "power", "AUDIO"), ("IO", "I/O", "POWER"),
                                 ("RADIO", "radio", "POWER"), ("FACEPLATE", "faceplate", "POWER")):
        tb.zone_row(P + f"PCB-S-17 [Q1]: Foreign track in the {label} zone", zone, foreign)

    # Battery interface and heat placement (PCB-L)
    tb.part_in_area_row(P + "PCB-L-01 [Q0]: Hot part at the battery pocket",
                        "BATTERY_POCKET")
    tb.foreign_track_row(P + "PCB-L-02 [Q0]: Foreign track at the battery contacts",
                         "BATTERY_CONNECTOR", lambda: tb.class_net("PWR_BAT"),
                         width=tb.rule(P + "PCB-P-01 [Q0]: Battery path track width (outer)")
                         .value("track_width") + 0.01)
    tb.pad_in_area_row(P + "PCB-L-05 [Q0]: Foreign pad at the battery contacts",
                       "BATTERY_CONNECTOR", lambda: tb.class_net("BAT_SENSE"))
    tb.area_copper_row(P + "PCB-L-04 [Q0]: Copper at the empty battery contact position",
                       "BATTERY_CONTACT_EMPTY")
    tb.part_outside_area_row(P + "PCB-L-08 [Q1]: Battery contact ESD away from the contacts",
                             "BATTERY_ESD", ("ESD", "battery"))

    # The PCB-A-20 and PCB-P-22 rows' pours have no pad to join: their isolated-fill report is a fixture
    # artefact, not a rule.
    shutil.copyfile(RULES, os.path.join(HERE, NAME + ".kicad_dru"))   # the rules the test board runs (not committed)
    print(tb.save(HERE, ignore_checks=tuple(TEST_BOARD_IGNORED_CHECKS) + ("isolated_copper",)))


if __name__ == "__main__":
    main()

