"""Board geometry of the T1 main board: outline, height areas, zones, corridors, holes (pure Python).

Device frame of PCB-M-04: origin at the board centre, x across, y along, +y towards the top wall,
millimetres. KiCad draws the board centre at (100, 100) mm with its y pointing down
(KiCad y = 100 - device y). "Front" is F.Cu (towards the display), "back" is B.Cu (towards the
battery). Every value cites its source; values the case has not fixed are marked UNVERIFIED.
The zones and corridors are floorplan v1's (docs/specs/floorplan.md §2, §4), the same rectangles
as the floorplan study (studies/layout/floorplan/floorplan.toml).
"""

from __future__ import annotations

import math
import os
import sys
import tomllib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), *[os.pardir] * 4, "interfaces"))
import interfaces  # noqa: E402  (t1 interfaces/interfaces.py: the display footprint, the faceplate interface's datum)

OX, OY = 100.0, 100.0

# Outline (PCB-M-01, M-02; board ADR 0025): body 62.5 x 95.0 mm (T1-031 maximum, t1 ADR 0006) less
# 1.2 mm walls (case interface, ADR 0025) = cavity 60.1 x 92.6 mm, less 0.5 mm per side (CB-03)
# = 59.1 x 91.6 mm. The body grows evenly about the device centre (PCB-M-04), so the pocket, the display
# and every fixed part keep their device-frame positions; the extra width and height go to the edges
# and the bands. The walls, the board clearance and the corner radius are the product envelope's
# (product/records/envelope.toml [case]); the corners are concentric with the cavity's: the case's
# radius less the wall and the clearance (CRAFT-35), PROVISIONAL while the case's radius is.
_ENVELOPE = os.path.join(os.path.dirname(os.path.abspath(__file__)), *[os.pardir] * 4, "product", "records",
                         "envelope.toml")
with open(_ENVELOPE, "rb") as _fh:
    _CASE = tomllib.load(_fh)["case"]
BODY = (62.5, 95.0)
WALL = _CASE["wall_mm"]
CLEARANCE = _CASE["board_clearance_mm"]
BW, BH = BODY[0] - 2 * WALL - 2 * CLEARANCE, BODY[1] - 2 * WALL - 2 * CLEARANCE
HX, HY = BW / 2, BH / 2
CORNER_R = round(_CASE["corner_radius_mm"] - WALL - CLEARANCE, 4)
CORNER_STATUS = _CASE.get("corner_radius_status", "confirmed")


def inside_outline(x, y, margin=0.0):
    """True when the device-frame point lies inside the rounded outline shrunk by margin mm."""
    ax, ay = abs(x), abs(y)
    if ax > HX - margin + 1e-9 or ay > HY - margin + 1e-9:
        return False
    cx, cy = HX - CORNER_R, HY - CORNER_R
    if ax <= cx or ay <= cy:
        return True
    return math.hypot(ax - cx, ay - cy) <= CORNER_R - margin + 1e-9


def rect_in_outline(r, margin=0.0):
    """True when a rectangle (x0, y0, x1, y1) lies wholly inside the outline shrunk by margin."""
    return all(inside_outline(x, y, margin) for x in (r[0], r[2]) for y in (r[1], r[3]))


def corner_cut_rects(margin=0.0, step=0.1):
    """Rectangles that cover, in each of the four corners, the area outside the outline shrunk by margin (a
    staircase over the arc, each strip closed from the arc's lowest point over the strip to the edge)."""
    cx, cy, rm = HX - CORNER_R, HY - CORNER_R, CORNER_R - margin
    out = []
    n = int(math.ceil(CORNER_R / step))
    for i in range(n):
        x0, x1 = cx + i * step, min(cx + (i + 1) * step, HX)
        dx = x1 - cx
        y0 = cy + math.sqrt(rm * rm - dx * dx) if dx < rm else cy
        for sx in (1, -1):
            for sy in (1, -1):
                xa, xb = sorted((sx * x0, sx * x1))
                ya, yb = sorted((sy * y0, sy * HY))
                out.append((xa, ya, xb, yb))
    return out

# Height areas (ADR 0016; PCB-Z-01 to Z-04)
# The display footprint is the faceplate interface's datum (interfaces/faceplate/interface.toml [mechanical]):
# PROVISIONAL, 1.5 mm toward the top until the case gives it (product decision log D18).
DISP = interfaces.display_rect()
DISPLAY = (DISP[2] - DISP[0], DISP[3] - DISP[1])
# PCB-Z-02: the bands from the inner wall. They were 17.0 and 7.0 mm in the 59.5 x 94.3 mm body with
# 1.6 mm walls; the pocket does not move, so each band gains half the 0.7 mm of extra height plus the
# 0.4 mm of thinner wall: 17.75 and 7.75 mm (arithmetic, ADR 0025).
BAND_BOTTOM = 17.75 - CLEARANCE
BAND_TOP = 7.75 - CLEARANCE
POCKET_W = 51.3                          # PCB-Z-01: pocket footprint width on the board
POCKET = (-POCKET_W / 2, -HY + BAND_BOTTOM, POCKET_W / 2, HY - BAND_TOP)
FP_AREA_H = 10.0                         # faceplate connection area depth (ADR 0016 item 1, UNVERIFIED)

H_FRONT_DISPLAY = 1.0                    # PCB-Z-03
H_FRONT_OUTSIDE = 6.8                    # PCB-Z-04 (UNVERIFIED)
H_BACK_POCKET = 1.5                      # PCB-Z-01
H_BACK_BAND = 14.2                       # PCB-Z-02
# PCB-Z-10: the speaker box's back chamber along the bottom wall (case CB-05, ADR 0035), its top at z -3.0 against
# the board's back face at z 3.754 (CB-09): 6.754 mm, less ISO 2768-m's 0.2 mm for 6 to 30 mm
SPEAKER_CHAMBER = (1.25, -46.0, 15.80, -39.42)
H_BACK_CHAMBER = 6.5
H_CONTACT_WINDOW = 3.3                   # PCB-L-05: free height at the battery-contact window

# Zones (floorplan v1 §2): rectangles x0, y0, x1, y1 with the layers they cover
Y_SPLIT = -8.0
X_AUDIO, X_POWER = -6.2, 6.2
Y_RADIO, X_RADIO = 30.0, 3.0
# The faceplate connection area (zone FACEPLATE) stays where floorplan v1 §2 put it, from the bottom edge the display
# had when it was centred; the display moving up 1.5 mm (D18) leaves that edge 1.5 mm inside the area.
FP_Y0 = -82.94 / 2                                      # floorplan v1 §2 (ADR 0016 item 1)
FP = (-9.5, FP_Y0, 9.5, FP_Y0 + FP_AREA_H)              # faceplate connection area (zone FACEPLATE)
HAT_STRIP = (X_POWER, -34.0, 20.0, -28.0)
CW = (-5.0, -28.2, X_POWER, -18.8)                      # battery contact window and margin (floorplan)

# layer sets: None = every copper layer; "front" = F.Cu + In1.Cu; "back" = B.Cu;
# "not_back" = all but B.Cu; "inner_back" = all but F.Cu and In1.Cu
ZONES = {
    "CORE": [((-HX, Y_SPLIT, HX, Y_RADIO), None), ((X_RADIO, Y_RADIO, HX, HY), None)],
    "RADIO": [((-HX, Y_RADIO, X_RADIO, HY), None)],
    "AUDIO": [((-HX, -HY, FP[0], Y_SPLIT), None),
              ((FP[0], FP[3], X_AUDIO, Y_SPLIT), None), ((FP[0], -HY, X_AUDIO, FP[1]), None),
              ((FP[0], FP[1], X_AUDIO, FP[3]), "inner_back")],
    "IO": [((X_AUDIO, -HY, X_POWER, CW[1]), None), ((X_AUDIO, CW[3], X_POWER, Y_SPLIT), None),
           ((X_AUDIO, CW[1], CW[0], CW[3]), None), ((CW[0], CW[1], X_POWER, CW[3]), "not_back"),
           (HAT_STRIP, None)],
    "POWER": [((FP[2], -HY, HX, HAT_STRIP[1]), None), ((FP[2], HAT_STRIP[3], HX, Y_SPLIT), None),
              ((HAT_STRIP[2], HAT_STRIP[1], HX, HAT_STRIP[3]), None),
              ((X_POWER, HAT_STRIP[3], FP[2], Y_SPLIT), None), ((X_POWER, -HY, FP[2], FP[1]), None),
              ((X_POWER, FP[1], FP[2], HAT_STRIP[1]), "inner_back"),
              ((CW[0], CW[1], X_POWER, CW[3]), "back")],
    "FACEPLATE": [(FP, "front")],
}
CORRIDORS = {
    "core-audio": (-11.0, -11.0, -5.0, -5.0),
    "core-io": (-4.0, -11.0, 4.0, -5.0),
    "core-power": (8.0, -11.0, 14.0, -5.0),
    "core-radio": (-22.0, 27.0, -12.0, 33.0),
    "io-faceplate": (-9.5, -31.5, 9.5, -27.5),
}

# Mounting holes (PCB-M-08, PCB-H): positions UNVERIFIED until the case; 2.2 mm (M2 class)
# same distance from the edges as in the 55.3 x 90.1 mm outline: top 3.5 mm from the side and top edges,
# bottom 2.75 mm from the side edges at y -27.0 (beside the battery-contact window); H3 3.5 mm from the left edge,
# in line with H1, so the touch faceplate's flex arm passes its 3.8 mm standoff (faceplate anchors, option C)
# H1 and H2 sit lower for the touch faceplate's sleeve joint, its pan head 3.0 mm from the top wall's inner face
# (board ADR 0018): H2 at y 41.3; H1 at y 41.57, as low as the Action button under it allows (the washerless
# joint's ring, PCB-H-01) with the button column on the eMMC's rework clearance (PCB-D-01)
HOLES = [(-(HX - 3.5), 41.57), (HX - 3.5, 41.3), (-(HX - 3.5), -27.0), (HX - 2.75, -27.0)]
HOLE_D = 2.2
# Datum holes (case CB-09): the case locates the board in plane on two 1.0 mm dowels, a round hole and a slot
# on one horizontal line over the pocket floor (the screws' two clearances exceed the speaker pads' budget).
# (ref, x, y, drill along x, drill along y), NPTH, +-0.05 mm. The slot's long axis lies along that line.
DATUMS = [("DH1", -25.80, -24.55, 1.10, 1.10), ("DH2", 27.60, -24.55, 1.80, 1.10)]
# Parts keep clear of a datum hole's centre (round) or its slot's axis ends: on the back, the case's 2.4 mm pillar
# and 0.2 mm (1.4 mm); on the front, 0.5 mm from the hole edge (0.55 + 0.5 mm).
DATUM_RING = {"B": 1.4, "F": 1.05}


def datum_discs():
    """(x, y) centres of the discs the placement keeps clear around the datum holes (a slot: both ends)."""
    out = []
    for _r, x, y, dx, dy in DATUMS:
        h = max(dx - dy, 0.0) / 2
        out += [(x - h, y), (x + h, y)] if h else [(x, y)]
    return out


H01_RING = 1.4        # PCB-H-01: courtyards 1.4 mm from the hole edge (UNVERIFIED screw)
H01_RING_JOINT = {0: 1.0, 1: 1.0}   # PCB-H-01 at H1, H2: the sleeve joint's washerless pan head, 4.0 + 0.2 mm


def h01_ring(i):
    """PCB-H-01's ring from the edge of hole i (0-based, g.HOLES order)."""
    return H01_RING_JOINT.get(i, H01_RING)
H05_MLCC = 3.0        # PCB-H-05: MLCC courtyard 3 mm from the hole edge (UNVERIFIED)
B01_EDGE = 0.3        # PCB-B-01: courtyard 0.3 mm from the board edge (J*, SW* exempt)
D01_BGA = 2.0         # PCB-D-01: BGA rework clearance, courtyard to courtyard (UNVERIFIED)

# Battery contacts (ADR 0020 item 2; PCB-L-04): seven positions at 3.5 mm pitch, the third empty
CONTACT_PITCH = 3.5
CONTACT_X0, CONTACT_Y = -2.0, -23.5
CONTACT_PAD = (2.7, 7.0)            # pad across x, along y after the 90° rotation (PCB-L-04)


def contact_x(k: int) -> float:
    return CONTACT_X0 + k * CONTACT_PITCH


def contact_window():
    """Rule area BATTERY_CONNECTOR: the contact pads' extent plus 1 mm (PCB-L-05)."""
    return (contact_x(0) - CONTACT_PAD[0] / 2 - 1.0, CONTACT_Y - CONTACT_PAD[1] / 2 - 1.0,
            contact_x(6) + CONTACT_PAD[0] / 2 + 1.0, CONTACT_Y + CONTACT_PAD[1] / 2 + 1.0)


def contact_esd_area():
    """Rule area BATTERY_ESD: the mid-cell and NTC pads grown by 3 mm (PCB-L-08, UNVERIFIED)."""
    return (contact_x(3) - CONTACT_PAD[0] / 2 - 3.0, CONTACT_Y - CONTACT_PAD[1] / 2 - 3.0,
            contact_x(4) + CONTACT_PAD[0] / 2 + 3.0, CONTACT_Y + CONTACT_PAD[1] / 2 + 3.0)


def contact_empty():
    """Rule area BATTERY_CONTACT_EMPTY: the empty position (PCB-L-04)."""
    return (contact_x(2) - CONTACT_PAD[0] / 2, CONTACT_Y - CONTACT_PAD[1] / 2,
            contact_x(2) + CONTACT_PAD[0] / 2, CONTACT_Y + CONTACT_PAD[1] / 2)


def battery_pocket_area():
    """Rule area BATTERY_POCKET: the pocket footprint grown by 3 mm (PCB-L-01, UNVERIFIED margin)."""
    return (POCKET[0] - 3, POCKET[1] - 3, POCKET[2] + 3, POCKET[3] + 3)


# Speaker (BOM v1 line 33): in its own case box under the jacks (ADR 0035); on the board only as its two
# spring pads (plan.FIXED TP5501, TP5502). PCB-Z-09's shelf is withdrawn: the bottom band keeps PCB-Z-02.

LAYER_SETS = {
    None: ("F", "B"), "front": ("F",), "back": ("B",), "not_back": ("F",), "inner_back": ("B",),
}


def zone_rects(zone: str, side: str):
    """Rectangles of a zone on one side's outer layer ("F" or "B")."""
    return [r for r, layers in ZONES[zone] if side in LAYER_SETS[layers]]


def height_areas(side: str):
    """(rect, max height) pairs covering one side; later entries override earlier ones."""
    board = (-HX, -HY, HX, HY)
    if side == "F":
        return [(board, H_FRONT_OUTSIDE), (DISP, H_FRONT_DISPLAY)]
    return [(board, H_BACK_BAND), (SPEAKER_CHAMBER, H_BACK_CHAMBER), (POCKET, H_BACK_POCKET)]


def rect_area(r):
    return max(0.0, r[2] - r[0]) * max(0.0, r[3] - r[1])


def overlap(a, b):
    return rect_area((max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])))


def to_kicad(x: float, y: float):
    return OX + x, OY - y
