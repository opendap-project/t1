#!/usr/bin/env python3
"""RK3566 BGA escape and core-plane study on the T1 main board's stackup (stackup v3).

Run with KiCad's Python (pcbnew, numpy), from any directory, one stack per run:

    PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
    $PY hardware/studies/bga-escape/escape.py                    # v3 (default), z8, v1-10l

Inputs (read only):
- the RK3566 footprint from libs kicad/, the release board/component.toml pins (hardware/libsdir.py:
  ODAP_LIBS_DIR, or the workspace's libs checkout at that tag; ODAP_KICAD_LIB_DIR names a kicad/ folder);
- the ball nets from hardware/pinout/pinout-v1.csv;
- the composed T1 rules hardware/t1-main-board/t1-main-board.kicad_dru, copied next to the study
  board as bga-escape-<stack>.kicad_dru.

The SoC sits on the back of the board (ADR 0016), so the study places the footprint flipped on
B.Cu. Study layer index k counts from the SoC side: k = 0 is the back (B.Cu, the board's last
layer), k = n - 1 is L1 (F.Cu, the front). STACKS below gives each candidate's roles inside the
core zone; the zone maps of the whole board are in docs/specs/stackup-v3.md §3.

Writes bga-escape-<stack>.kicad_pcb / .kicad_pro / .kicad_dru and bga-escape-<stack>.result.json
in this folder (ESCAPE_OUT=<dir> writes elsewhere). The method, the assumptions and the results are
in README.md.

Method, in short: a grid router (0.025 mm grid, 8 directions, A* with a turn penalty) over obstacle
maps inflated by the clearances below; every geometric clearance is checked exactly again when a via
is placed. The power planes under the core are drawn as one zone per rail on its plane layer, grown
from the rail's vias; KiCad fills them, and KiCad's DRC with the composed rules is the judge.

Decoupling model (stacks with decap=True, ESCAPE_DECAP=0/1 overrides): every capacitor of
Rockchip's list near the SoC (HDG 1.1 pp. 35-41) gets its ground through a front-side stacked
microvia (L1-L2-L3, kind 'mvf') within 1.0 mm of one of its rail's through vias, where its power
pad lands; its body is an obstacle on L1 and a keep-out for the L1 fill; ground through vias
around the package join the front-side ground, as the board's stitching will (PCB-S-19).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from escape_study.config import HOLE_CU_IN_MIL, STACK, kicad_lib_dir, pcbnew  # noqa: E402
from escape_study.study import Study  # noqa: E402


def main():
    pcbnew.KIID.SeedGenerator(1)
    lib = kicad_lib_dir()
    print("%s, inner hole to copper %g mil" % (STACK, HOLE_CU_IN_MIL), flush=True)
    st = Study()
    res = st.run(lib)
    st.planes()
    name = st.save()
    st.relieve_necks(name)
    print("  %s: escaped %s; failed %d; via-in-pad %d; ground islands left %d; rails split %s" % (
        name, res["escaped"], len(res["failed"]), len(res["via_in_pad"]), res["ground_islands_left"],
        {n: r["plane_pieces"] for n, r in res["rails"].items() if r["plane_pieces"] > 1}), flush=True)


if __name__ == "__main__":
    main()

