"""The Study class: the board and router state, the escape run, track and via primitives."""

import math

import pcbnew

from .config import (BODY_X, BODY_Y, C, CX, CY, ESCAPE_MARGIN, HOLE_CU_IN, HOLE_CU_IN_MIL, HOLE_CU_OUT,
                     HOLE_HOLE, MV2_D, MV2_H, MV_D, MV_H, NECK, NL, RAILS, ROLES, S, STACK, TH_D, TH_H, V, mm)
from .grid import Layer, seg_point_dist, seg_seg_dist, touch_width
from .route import EscapeRouting
from .supply import PlacedBoard
from .vias import ViaSites
from .planes import PlaneBuilder
from .connect import Connectivity
from .decap import Decoupling
from .output import StudyOutput


class Study(EscapeRouting, PlacedBoard, ViaSites, PlaneBuilder, Connectivity, Decoupling, StudyOutput):
    """The study board: the SoC footprint, the routing grid, the router state and the result; the steps are
    the mixins' (escape, vias, planes, connectivity, decoupling, output)."""

    def __init__(self):
        self.n = NL
        self.roles = ROLES
        self.board = pcbnew.BOARD()
        self.board.SetCopperLayerCount(NL)
        # study index k -> KiCad layer of L(10 - k): B.Cu, In8.Cu, ..., In1.Cu, F.Cu
        self.cu = [pcbnew.B_Cu] + [getattr(pcbnew, "In%d_Cu" % i) for i in range(NL - 2, 0, -1)] + [pcbnew.F_Cu]
        for k, (lid, role) in enumerate(zip(self.cu, self.roles)):
            self.board.SetLayerName(lid, "L%d_%s" % (NL - k, role))
        hx, hy = BODY_X / 2 + ESCAPE_MARGIN + 0.3, BODY_Y / 2 + ESCAPE_MARGIN + 0.3
        self.x0, self.y0 = -round(hx / S) * S, -round(hy / S) * S
        nx, ny = int(round(2 * -self.x0 / S)) + 1, int(round(2 * -self.y0 / S)) + 1
        self.L = [Layer(k, self.x0, self.y0, nx, ny) for k in range(NL)]
        self.nets = {}
        self.rec = None
        self.result = {"stack": STACK, "soc_side": "L%d (B.Cu)" % NL, "roles": {
            "L%d" % (NL - k): r for k, r in enumerate(ROLES)},
            "hole_to_inner_copper_mil": HOLE_CU_IN_MIL, "escaped": {}, "failed": [],
            "vias": {}, "via_in_pad": [], "shared_power_vias": 0}

    @property
    def pvias(self):
        """net -> [(x, y)]: the through vias of the power rails now on the board (read from
        the obstacle map, so a via removed by a rip-up is gone from it too)."""
        out = {}
        for c in self.L[0].circles:
            if c[5] and c[3] in RAILS:
                out.setdefault(c[3], []).append((c[0], c[1]))
        return out

    @staticmethod
    def lname(k):
        return "L%d" % (NL - k)

    # ---- board items (package frame: origin at the package centre)
    def net(self, name):
        if name not in self.nets:
            ni = pcbnew.NETINFO_ITEM(self.board, name)
            self.board.Add(ni)
            self.nets[name] = ni
        return self.nets[name]

    def track(self, pts, li, w, net):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(self.board)
            t.SetStart(V(CX + x1, CY + y1))
            t.SetEnd(V(CX + x2, CY + y2))
            t.SetWidth(mm(w))
            t.SetLayer(self.cu[li])
            t.SetNet(self.net(net))
            self.board.Add(t)
            q = self.L[li].add_seg(x1, y1, x2, y2, w, net)
            if self.rec is not None:
                self.rec.append(("s", t, li, q))

    def via(self, x, y, kind, net):
        """kind: 'th' through via; 'mv2' stacked microvias from the SoC side over two laser levels
        (signals to study layer 2); 'mvg' one microvia into the ground plane under the SoC."""
        def add(vtype, a, b, d, h):
            v = pcbnew.PCB_VIA(self.board)
            v.SetViaType(vtype)
            v.SetPosition(V(CX + x, CY + y))
            v.SetLayerPair(self.cu[a], self.cu[b])
            v.SetWidth(mm(d))
            v.SetDrill(mm(h))
            v.SetNet(self.net(net))
            if vtype == pcbnew.VIATYPE_THROUGH and net not in RAILS:
                ps = v.Padstack()
                ps.SetUnconnectedLayerMode(pcbnew.UNCONNECTED_LAYER_MODE_REMOVE_EXCEPT_START_AND_END)
                v.SetPadstack(ps)
            self.board.Add(v)
            if self.rec is not None:
                self.rec.append(("b", v))

        def circ(k, *a):
            c = self.L[k].add_circle(x, y, *a)
            if self.rec is not None:
                self.rec.append(("c", k, c, 0 < k < self.n - 1))
        if self.rec is not None:
            self.rec.append(("v", kind))
        if kind == "th":
            add(pcbnew.VIATYPE_THROUGH, 0, self.n - 1, TH_D, TH_H)
            # signal and ground through vias: non-functional pads removed on inner layers (pads
            # stay on both outer layers and where a track joins), so another net's copper keeps
            # the hole clearance from the barrel, not the copper clearance from a 0.46 mm pad.
            # Power vias keep every pad: KiCad 10.0.7 does not count a plane fill as a connection
            # to a via whose pad on that layer is removed (observed in this study)
            for k in range(self.n):
                inner = 0 < k < self.n - 1
                bare = inner and net not in RAILS     # power vias keep every pad (plane joints)
                circ(k, TH_H / 2 if bare else TH_D / 2, net, TH_H / 2, True, inner)
        elif kind == "mv2":
            add(pcbnew.VIATYPE_MICROVIA, 0, 1, MV_D, MV_H)
            add(pcbnew.VIATYPE_MICROVIA, 1, 2, MV2_D, MV2_H)
            circ(0, MV_D / 2, net, MV_H / 2)
            circ(1, MV2_D / 2, net, MV2_H / 2)
            circ(2, MV2_D / 2, net, MV2_H / 2)
        elif kind == "mvg":
            add(pcbnew.VIATYPE_MICROVIA, 0, 1, MV_D, MV_H)
            circ(0, MV_D / 2, net, MV_H / 2)
            circ(1, MV_D / 2, net, MV_H / 2)
        elif kind == "mvf":
            # front-side stacked microvias L1-L2-L3: a decoupling capacitor's ground
            f = self.n - 1
            add(pcbnew.VIATYPE_MICROVIA, f, f - 1, MV_D, MV_H)
            add(pcbnew.VIATYPE_MICROVIA, f - 1, f - 2, MV2_D, MV2_H)
            circ(f, MV_D / 2, net, MV_H / 2)
            circ(f - 1, MV2_D / 2, net, MV2_H / 2)
            circ(f - 2, MV2_D / 2, net, MV2_H / 2)
        self.result["vias"][kind] = self.result["vias"].get(kind, 0) + 1

    def undo(self, rec):
        for e in reversed(rec):
            if e[0] == "s":
                self.board.Remove(e[1])
                self.L[e[2]].del_seg(e[3])
            elif e[0] == "b":
                self.board.Remove(e[1])
            elif e[0] == "c":
                self.L[e[1]].del_circle(e[2], e[3])
            elif e[0] == "v":
                self.result["vias"][e[1]] -= 1

    # ---- exact clearance check of a via site
    def via_fits(self, x, y, kind, net):
        f = self.n - 1
        layers = {"th": range(self.n), "mv2": (0, 1, 2), "mvg": (0, 1), "mvf": (f, f - 1, f - 2)}[kind]
        for k in layers:
            if kind == "th":
                r, hole, mech = (TH_H / 2 if 0 < k < self.n - 1 and net not in RAILS else TH_D / 2), TH_H / 2, True
            elif kind == "mvf" and k < f:
                r, hole, mech = MV2_D / 2, MV2_H / 2, False
            elif kind == "mv2" and k >= 1:
                r, hole, mech = MV2_D / 2, MV2_H / 2, False
            else:
                r, hole, mech = MV_D / 2, MV_H / 2, False
            inner = 0 < k < self.n - 1
            hcu = HOLE_CU_IN if inner else HOLE_CU_OUT
            for (cx, cy, cr, cnet, chole, cmech) in self.L[k].near_circles(x, y):
                if abs(cx - x) > 1.2 or abs(cy - y) > 1.2:
                    continue
                d = math.hypot(cx - x, cy - y)
                if cnet == net:
                    if d < 1e-6 and k > 0:
                        return False  # no stacking on own items except the L1 pad (via in pad)
                    if mech and cmech and d < hole + chole + HOLE_HOLE:
                        return False  # hole to hole applies whatever the net
                    if 1e-6 < d < r + cr and touch_width(r, cr, d) < NECK:
                        return False  # lands of one net that barely touch leave a copper neck (PCB-W-01)
                    continue
                # KiCad applies the hole-to-copper rule when either item is a pad or a
                # mechanical via (PCBWay HDI rule condition, observed with KiCad 10.0.7)
                cpad = chole < 0
                need = r + cr + C
                if (mech or cmech or cpad) and hole > 0:
                    need = max(need, hole + hcu + cr)
                if (mech or cmech) and chole > 0:
                    need = max(need, chole + hcu + r)
                if mech and cmech:
                    need = max(need, hole + chole + HOLE_HOLE)
                if d < need:
                    return False
            for (x1, y1, x2, y2, w, snet) in self.L[k].segs:
                if snet == net:
                    continue
                d = seg_point_dist(x1, y1, x2, y2, x, y)
                need = r + w / 2 + C
                if mech:
                    need = max(need, hole + hcu + w / 2)
                if d < need:
                    return False
        return True

    def dogbone_fits(self, x1, y1, x2, y2, w, net):
        for (cx, cy, cr, cnet, chole, cmech) in self.L[0].near_circles((x1 + x2) / 2, (y1 + y2) / 2,
                                                                       math.hypot(x2 - x1, y2 - y1) / 2 + 0.8):
            if cnet == net:
                continue
            if seg_point_dist(x1, y1, x2, y2, cx, cy) < cr + C + w / 2:
                return False
            if cmech and seg_point_dist(x1, y1, x2, y2, cx, cy) < chole + HOLE_CU_OUT + w / 2:
                return False
        for (a, b, c, d, sw, snet) in self.L[0].segs:
            if snet == net:
                continue
            if seg_seg_dist((a, b, c, d), (x1, y1, x2, y2)) < sw / 2 + C + w / 2:
                return False
        return True
