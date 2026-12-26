"""The decoupling model: capacitor keep-outs, front ground stacks and their relocation. A mixin of study.Study."""

import math

import pcbnew

from .config import BODY_X, BODY_Y, CAP_W, CX, CY, DECAPS, FRONT_FEED, TH_D, mm


class Decoupling:
    """The decoupling model: capacitor keep-outs, front ground stacks and their relocation. A mixin of
    study.Study."""

    def cap_keepout(self, x1, y1, x2, y2, w=None, ext=0.15):
        """A capacitor body on L1 as a rule area that keeps zone fills out."""
        z = pcbnew.ZONE(self.board)
        z.SetIsRuleArea(True)
        z.SetZoneName("DECAP_BODY")
        z.SetLayer(pcbnew.F_Cu)
        for f in ("SetDoNotAllowTracks", "SetDoNotAllowVias", "SetDoNotAllowPads", "SetDoNotAllowFootprints"):
            getattr(z, f)(False)
        z.SetDoNotAllowZoneFills(True)
        w = CAP_W + 0.05 if w is None else w
        L = math.hypot(x2 - x1, y2 - y1) or 1e-3
        ux, uy = (x2 - x1) / L, (y2 - y1) / L
        nx, ny = -uy * w / 2, ux * w / 2
        # from the edge of the power via's pad (the capacitor's power pad sits on it and joins
        # the pour there) to past the ground microvia
        ax, ay = x1 + ux * (TH_D / 2 + 0.02), y1 + uy * (TH_D / 2 + 0.02)
        bx, by = x2 + ux * ext, y2 + uy * ext
        o = z.Outline()
        o.NewOutline()
        for px, py in ((ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)):
            o.Append(mm(CX + px), mm(CY + py))
        self.board.Add(z)

    def isolated_decaps(self):
        """Front-side ground stacks of the decoupling model not connected to the SoC's ground."""
        copy, conn = self.snapshot()
        fp = next(f for f in copy.GetFootprints() if f.GetReference() == "U1")
        gpads = {p.GetNumber() for p in fp.Pads() if p.GetNetname() == "GND"}
        iso = []
        for t in copy.GetTracks():
            if t.Type() != pcbnew.PCB_VIA_T or t.GetNetname() != "GND" or t.GetViaType() != pcbnew.VIATYPE_MICROVIA:
                continue
            if not t.IsOnLayer(pcbnew.F_Cu):
                continue
            if not any(o.Type() == pcbnew.PCB_PAD_T and o.GetNumber() in gpads for o in conn.GetConnectedItems(t)):
                p = t.GetPosition()
                iso.append((round(pcbnew.ToMM(p.x) - CX, 4), round(pcbnew.ToMM(p.y) - CY, 4)))
        return iso

    def stitch_isolated_decaps(self):
        """A capacitor whose ground stack lands on a ground island moves: its stack is removed
        and placed again farther from the vias that cut the island (up to three rounds). A new
        site is kept only if the stack reaches the SoC's ground and no rail is split by it (the
        stack's L2 clearance cuts the rail pours there: vcc3v3_sys, run of 2026-12-26)."""
        moved, left, tried = 0, [], 0
        before = self.split_rails()
        for _ in range(3):
            iso = self.isolated_decaps()
            if not iso:
                break
            for (x0, y0) in iso:
                for v in list(self.board.GetTracks()):
                    if v.Type() == pcbnew.PCB_VIA_T and v.GetNetname() == "GND" and \
                            abs(pcbnew.ToMM(v.GetPosition().x) - CX - x0) < 1e-3 and \
                            abs(pcbnew.ToMM(v.GetPosition().y) - CY - y0) < 1e-3:
                        self.board.Remove(v)
                done = False
                for rad in (0.6, 0.8, 1.0, 1.3, 1.6, 2.0, 2.5):
                    for a in range(24):
                        t = 2 * math.pi * a / 24
                        x, y = x0 + rad * math.cos(t), y0 + rad * math.sin(t)
                        if abs(x) > BODY_X / 2 or abs(y) > BODY_Y / 2:
                            continue
                        if not self.via_fits(x, y, "mvf", "GND"):
                            continue
                        self.rec, tried = [], tried + 1
                        self.via(x, y, "mvf", "GND")
                        rec, self.rec = self.rec, None
                        self.fill()
                        site = (round(x, 4), round(y, 4))
                        if site in self.isolated_decaps() or len(self.split_rails()) > len(before):
                            self.undo(rec)
                            continue
                        moved += 1
                        done = True
                        break
                    if done:
                        break
            self.fill()
        left = self.isolated_decaps()
        self.result["decap_relocated"] = {"moved": moved, "still_isolated": len(left), "sites_tried": tried}
        print("  decoupling ground stacks moved %d (%d sites tried), still isolated %d" % (moved, tried, len(left)), flush=True)

    def place_decoupling(self):
        """Decoupling model: one front-side ground microvia stack per capacitor, within 1.0 mm
        of one of its rail's through vias (the capacitor's power pad sits on that via)."""
        placed, missing = {}, {}
        for net, count in sorted(DECAPS.items()):
            vias = self.pvias.get(net, [])
            got = 0
            for i in range(count):
                done = False
                for rad in (0.45, 0.55, 0.65, 0.8, 1.0):
                    for (vx, vy) in vias[i % max(1, len(vias)):] + vias[:i % max(1, len(vias))]:
                        for a in range(16):
                            t = 2 * math.pi * (a + 0.5 * (i % 2)) / 16
                            x, y = vx + rad * math.cos(t), vy + rad * math.sin(t)
                            if abs(x) > BODY_X / 2 or abs(y) > BODY_Y / 2:
                                continue
                            gk = "mvf"
                            if self.via_fits(x, y, gk, "GND"):
                                self.via(x, y, gk, "GND")
                                # the capacitor body between its two pads on L1: an obstacle
                                # for joins on the front (router map only, not a board item)
                                self.L[self.n - 1].add_seg(vx, vy, x, y, CAP_W, "CAP_" + net)
                                if FRONT_FEED:
                                    self.cap_keepout(vx, vy, x, y)
                                done = True
                                break
                        if done:
                            break
                    if done:
                        break
                got += 1 if done else 0
            placed[net] = got
            if got < count:
                missing[net] = count - got
        self.result["decap_ground_stacks"] = {"placed": placed, "missing": missing}
        # the board stitches every ground layer outside the package (PCB-S-19): ground through
        # vias around the body join the front-side ground the capacitors' stacks land on
        st = 0
        hx, hy = BODY_X / 2 + 0.7, BODY_Y / 2 + 0.7
        for (x, y) in [(sx * hx, sy * f * hy) for sx in (-1, 1) for sy in (-1, 1) for f in (1.0, 0.5, 0.0)] + \
                      [(sx * f * hx, sy * hy) for sx in (-1, 1) for sy in (-1, 1) for f in (0.5, 0.0)]:
            for d in (0.0, 0.2, 0.4, -0.2, -0.4):
                xx, yy = (x + d, y) if abs(y) >= hy - 1e-6 else (x, y + d)
                if self.via_fits(xx, yy, "th", "GND"):
                    self.via(xx, yy, "th", "GND")
                    st += 1
                    break
        self.result["ground_stitching_vias_outside"] = st
        print("  decoupling: %d ground stacks placed, missing %s" % (sum(placed.values()), missing), flush=True)
