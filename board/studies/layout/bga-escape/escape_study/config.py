"""The study's inputs and geometry: paths, stacks, rules, rails and the decoupling list (see escape.py)."""

import os
import sys

import pcbnew

from escape_study import stacks

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # the study folder
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "hardware"))  # board/hardware
import kicadcli  # noqa: E402,F401  output.py; board/hardware: $KICAD_CLI, KiCad.app, PATH
import libsdir  # noqa: E402  board/hardware: the pinned libs checkout (D-LIBS-PIN)


BOARD_REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
# ESCAPE_PINOUT=<csv> runs a variant of the ball map (same columns), for example with spare balls given nets.
PINOUT = os.environ.get("ESCAPE_PINOUT") or os.path.join(BOARD_REPO, "hardware", "pinout", "pinout.csv")
DRU = os.path.join(BOARD_REPO, "hardware", "main-board", "t1-main-board.kicad_dru")
FP_LIB = "rockchip.pretty"
FP_NAME = "Rockchip_FCCSP-565L_15.5x14.4mm_P0.4mm_P0.65mm_Ball0.25mm_Pad0.25mm_NSMD"

# ---- geometry and rules (mm). Sources: the RK3566 datasheet and the composed rules (README.md).
CX, CY = 11.0, 11.0          # package centre on the study board
BODY_X, BODY_Y = 15.5, 14.4  # RK3566 DS Rev 1.1 p. 21
BOARD = 22.0
ESCAPE_MARGIN = 0.3          # a route has escaped once it is this far outside the body
AREA_MARGIN = 1.0            # rule area BGA_ESCAPE: the body plus 1.0 mm (the courtyard)
W = 0.08                     # escape track: 0.08 mm (> PCBWay HDI 3 mil normal; CRAFT-43 series)
C = 0.0762                   # copper clearance: 3 mil, PCBWay HDI normal (PCB-G-02)
NECK = 0.0762                # narrowest copper in BGA_ESCAPE (PCB-W-01): zone minimum width
W_PWR = 0.15                 # power and ground dog-bones and joins on L1 / L10
HOLE_CU_OUT = 6 * 0.0254     # PCBWay HDI hole to copper, outer layers [P2]
# Hole to inner copper: the fab set's 9 mil (PCBWay HDI, 8 layers, normal [P1]). Sensitivity:
# ESCAPE_HOLE_CU_IN_MIL sets another value in the router and adds, to the study's rule copy only,
# a rule at that value limited to BGA_ESCAPE (PCBWay advanced is 6 mil [P2]).
HOLE_CU_IN_MIL = float(os.environ.get("ESCAPE_HOLE_CU_IN_MIL", "9"))
HOLE_CU_IN = HOLE_CU_IN_MIL * 0.0254
OUT = os.environ.get("ESCAPE_OUT", HERE)
# ESCAPE_BOARD=<board.kicad_pcb>: escape around the placed board's own parts. Every pad of another part inside
# the routing window (the front decoupling, the shield frame) is an obstacle on its layer, and the decoupling
# model is off (the board's capacitors replace it). ESCAPE_REF names the SoC on that board.
REAL_BOARD = os.environ.get("ESCAPE_BOARD", "")
REAL_REF = os.environ.get("ESCAPE_REF", "U1301")

HOLE_HOLE = 11 * 0.0254      # PCBWay HDI via hole to hole (mechanical)
# first laser level: land / drill (PCB-G-03, ADR 0032); ESCAPE_MV=<land>,<drill> runs another
MV_D, MV_H = (float(v) for v in os.environ.get("ESCAPE_MV", "0.275,0.125").split(","))
MV2_D, MV2_H = 0.275, 0.125  # second laser level: land / drill (PCB-G-03, ADR 0032)
TH_D, TH_H = 0.46, 0.20      # through via: pad / drill (PCB-G-04 0.45 mm, raised to keep PCBWay's 5 mil ring [P1])
PAD_D = 0.25                 # BGA land (libs kicad/ footprint)
EPS = 0.004                  # grid safety margin
S = 0.025                    # router grid step

# Candidate stacks, by study index k from the SoC side (k = 0 is the SoC's outer layer, the
# back of the board; k = n - 1 is L1, the front). Inside the core zone only: other zones use the
# same physical layers for other roles (docs/specs/stackup.md §3).
#   roles     per layer: SIG routing, GND ground, PWR power plane (rails of the "core" or "sys"
#             group, see RAILS)
#   signals   escape layers after the SoC's own, in order of preference; k = 2 is reached by the
#             stacked microvias (SoC side, second laser level), the others by through vias
#   core, sys the plane layer of each rail group
STACKS = {
    # stackup-v1.toml: 10 layers, HDI 2+6+2, for reference
    "v1-10l": dict(roles=["SIG", "GND", "SIG", "GND", "PWR", "PWR", "GND", "SIG", "GND", "SIG"],
                   signals=[2, 7, 9], core=5, sys=4),
    # stackup v2 (superseded): 8 layers, HDI 2+4+2, core-zone map P P G P G F G F (L1..L8;
    # studies/si/stackup/stackup-v2.toml), without the decoupling model:
    # L4 carries the SoC core rails (paired with the L5 ground across 90 µm), L2 the system rails
    # (over the L3 ground), L1 the front decoupling with joins
    "z8": dict(roles=["SIG", "GND", "SIG", "GND", "PWR", "GND", "PWR", "SIG"],
               signals=[2, 7], core=4, sys=6),
    # stackup v3: 6 layers, HDI 2+2+2, core-zone map P P G F G F (L1..L6; docs/specs/stackup.md):
    # L2 (k = 4) carries the SoC core and the system rails, paired with the L3 ground across 90 µm;
    # the core rails also pour on L1 between the decoupling capacitors (front_feed); L4 the inner
    # routing layer; split rails are joined on L4, on the L2 plane through other rails' pours
    # (plane_joins, never on the core-rail layer when it is a layer of its own) and on L1
    "v3": dict(roles=["SIG", "GND", "SIG", "GND", "PWR", "PWR"],
               signals=[2], core=4, sys=4, front_joins=True, decap=True, front_feed=True,
               plane_joins=True, plane_join_set="sys"),
    # stackup v4: 8 layers, HDI 2+4+2, core-zone map P P G F G F G F (L1..L8; docs/specs/stackup.md, ADR 0038):
    # v3's core-zone roles with one more stripline and ground between them. L8 (k = 0) the SoC side, L7 ground,
    # L6 (k = 2) the stripline the stacked microvias reach, L5 ground, L4 (k = 4) the second stripline (buried
    # L3-L6 via or through via; the escape keeps to L8 and L6, as v3 kept to L6 and L4), L3 ground, L2 (k = 6)
    # the core and system rails, L1 the front
    "v4": dict(roles=["SIG", "GND", "SIG", "GND", "SIG", "GND", "PWR", "PWR"],
               signals=[2], core=6, sys=6, front_joins=True, decap=True, front_feed=True,
               plane_joins=True, plane_join_set="sys"),
}
# ESCAPE_STACKS=<file.toml> adds candidate stacks of the same form ([stack.<name>], escape_study/stacks.py).
STACKS = stacks.merge(STACKS, stacks.from_env(os.environ))
STACK = os.environ.get("ESCAPE_STACK", "v3")
ROLES = STACKS[STACK]["roles"]
NL = len(ROLES)
K_MV2 = 2                    # reached by the stacked microvias
K_FRONT = NL - 1             # L1
K_CORE, K_SYS = STACKS[STACK]["core"], STACKS[STACK]["sys"]
SIGNAL_ORDER = STACKS[STACK]["signals"]
FRONT_JOINS = STACKS[STACK].get("front_joins", True)
JOIN_LAYERS = [k for k in SIGNAL_ORDER if 0 < k < NL - 1] + ([K_FRONT] if FRONT_JOINS else []) + [0]
# ESCAPE_PLANE_JOINS=1: a split rail may also be joined by a track on a plane layer, through
# another rail's pour (the refill clears around it; a join that splits another rail is undone
# by the next round's check)
PLANE_JOINS = os.environ.get("ESCAPE_PLANE_JOINS", "1" if STACKS[STACK].get("plane_joins") else "0") == "1"
# ESCAPE_PLANE_JOIN_SET=sys keeps joins off the core-rail layer when it is a layer of its own
# (a join there cuts a core rail's feed corridor)
PLANE_JOIN_SET = os.environ.get("ESCAPE_PLANE_JOIN_SET", STACKS[STACK].get("plane_join_set", "all"))
if PLANE_JOINS:
    _pj = [K_SYS] if PLANE_JOIN_SET == "sys" else sorted({K_CORE, K_SYS})
    JOIN_LAYERS = JOIN_LAYERS[:-1] + _pj + JOIN_LAYERS[-1:]
PLANE_JOIN_W = float(os.environ.get("ESCAPE_PLANE_JOIN_W", str(W)))
CAP_W = float(os.environ.get("ESCAPE_CAP_W", "0.30"))   # capacitor body width on L1 (0201: 0.30, 01005: 0.20)
PLANE_LAYERS = sorted({K_CORE, K_SYS} | ({NL - 1} if STACKS[STACK].get("front_feed") else set()))
DECAP = os.environ.get("ESCAPE_DECAP", "1" if STACKS[STACK].get("decap") and not REAL_BOARD else "0") == "1"
# Capacitors under the SoC on the front, per rail (Rockchip HDG 1.1 pp. 35-41): the large ones and
# the 100 nF of each supply; PLL supplies 1 uF + 100 nF each; a 100 nF per GPIO supply.
DECAPS = {"vdd_cpu": 3, "vdd_logic": 5, "vdd_gpu": 3, "vdd_npu": 2, "vcc_ddr": 5, "vcc0v6_ddr": 5,
          "vdda_0v9": 2, "vcca_1v8": 2, "vdda0v9_pmu": 2, "vcca1v8_pmu": 2, "vccio6_1v8": 1,
          "vcc_1v8": 1, "vccio_sd": 1, "vcc3v3_sys": 1, "vcc3v3_pmu": 1}

# Power rails under the core: group and design current (A), from the rail table of power tree
# v0.6 (docs/specs/power-tree.md): the regulator ratings, and for vdd_cpu its 3 A design
# estimate (the TPS6286910C is rated 6 A). The RK3566 design guide (HDG 1.1) gives no per-supply
# current, so these are UNVERIFIED as the SoC's own draw. Rails marked "est" are estimates of the
# SoC's share of a shared rail (UNVERIFIED). "core": the SoC core and LPDDR4X rails; "sys": the
# system rails.
_RAILS = {
    "vdd_cpu": ("core", 3.0), "vdd_logic": ("core", 2.5), "vdd_gpu": ("core", 2.5),
    "vdd_npu": ("core", 1.5), "vcc_ddr": ("core", 1.5), "vcc0v6_ddr": ("core", 0.3),
    "vcca_1v8": ("sys", 0.4), "vdda_0v9": ("sys", 0.4),
    "vcc3v3_sys": ("sys", 0.3),     # est
    "vcc_1v8": ("sys", 0.3),        # est
    "vccio6_1v8": ("sys", 0.1), "vcca1v8_pmu": ("sys", 0.1), "vdda0v9_pmu": ("sys", 0.1),
    "vccio_sd": ("sys", 0.1), "vcc3v3_pmu": ("sys", 0.1),   # est
}
RAILS = {n: (K_CORE if g == "core" else K_SYS, a) for n, (g, a) in _RAILS.items()}
# Optional second plane area for a core rail (ESCAPE_SECOND_FEED=vdd_logic,...): the rail also
# grows on the system-rail layer. Off by default: on z8 a second vdd_logic area on L2 cut
# vdda_0v9 into pieces no join could reconnect (run of 2026-10-25); the feed corridors on the
# rail's own layer (feed_corridors) are used instead.
SECOND_LAYER = {n: K_SYS for n in os.environ.get("ESCAPE_SECOND_FEED", "").split(",") if n}
FRONT_FEED = STACKS[STACK].get("front_feed", False)
if FRONT_FEED:
    SECOND_LAYER.update({n: NL - 1 for n, (g, _) in _RAILS.items() if g == "core"})


def rail_layers(net):
    """Plane layers of a rail: its own, plus the second-feed layer if it has one."""
    if net not in RAILS:
        return ()
    return (RAILS[net][0],) + ((SECOND_LAYER[net],) if net in SECOND_LAYER else ())
VIA_AMPS = 0.5               # PCB-P-09: >= 1 via per 0.5 A (rule of thumb, UNVERIFIED)


def ipc2221_inner_width(amps, rise=10.0, copper_um=18.0):
    """IPC-2221 internal conductor width (mm) for a current at a temperature rise, as PCB-P."""
    area_mil2 = (amps / (0.024 * rise ** 0.44)) ** (1 / 0.725)
    return area_mil2 / (copper_um / 25.4) * 0.0254


def mm(v):
    return int(round(v * 1e6))


def V(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))



def kicad_lib_dir():
    """libs kicad/: ODAP_KICAD_LIB_DIR (a kicad/ folder), else the libs release board/component.toml pins
    (hardware/libsdir.py: ODAP_LIBS_DIR, or the workspace's libs checkout at the pinned tag)."""
    c = os.environ.get("ODAP_KICAD_LIB_DIR") or libsdir.kicad_dir()
    if os.path.exists(os.path.join(c, "footprints", FP_LIB, FP_NAME + ".kicad_mod")):
        return c
    sys.exit("libs kicad/ at %s lacks the RK3566 footprint (set ODAP_LIBS_DIR or ODAP_KICAD_LIB_DIR)" % c)
