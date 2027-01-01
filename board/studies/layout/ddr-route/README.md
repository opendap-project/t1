# LPDDR4X route between the RK3566 and the LPDDR4X (stage S2)

**Question.** Can the 67 LPDDR4X nets route from the far end of their escape (stage S1) to the LPDDR4X balls of U2101? If they can, the route data follows for stage S2. If they can't, which lever closes the route: a placement move, a spacing rule or a layer count?

The study reads the placed board, measures the channel's capacity with a flow model, and tries the route with a grid router. The answer, on stackup v3 (six layers), was no: no lever within the six-layer stack reached the flow bar and routed. PCB-S-22 then sent it back to the maintainers as a stack-up question, and they chose eight layers (stackup v4, [ADR 0038](../../../docs/adr/0038-eight-layers-for-the-lpddr4x-channel.md)).

## Run

From this folder, with KiCad's Python for the two readers and Python 3.11 or later, numpy and scipy for the rest:

```sh
python3 extract.py ../../../hardware/main-board/t1-main-board.kicad_pcb OUT.json   # KiCad's Python
python3 levers.py results/extract-v3.json                  # the lever matrix (results/levers.md); --list, --only
python3 flow.py EXTRACT.json --plan                        # one flow case
python3 run.py EXTRACT.json ROUTE.json [--l4-k K]          # the router
python3 cuts.py EXTRACT.json                               # cut capacities
python3 lengths.py ROUTE.json                              # length and skew against PCB-I-05
python3 neck.py EXTRACT.json ROUTE.json                    # necked length per net
python3 -m unittest discover tests                         # fixture tests
```

| File | What it does |
|---|---|
| `extract.py` | Reads the placed board inside the core-zone window: the obstacles on L6 and L4, the DDR nets' end pads, and the escape copper of stage S1 |
| `netpads.py` | Every net's pads and its escape end, for the demand of later stages across the cuts |
| `dram.py` | The LPDDR4X's own ground and supply vias, placed before its signals |
| `router.py` | The grid router: per-region rules (the escape floor inside the two ball fields; PCB-I-05 and PCB-S-24 outside), multi-layer A* |
| `run.py` | Negotiated routing (PathFinder): every net from its escape end to its ball, iterated until no cell is shared |
| `flow.py` | The routing capacity: a concurrent two-commodity flow (one commodity per channel) on a grid, as a linear program. λ is the largest factor by which both channels' nets route at once; λ − 1 is the margin |
| `levers.py` | The lever matrix: λ for each placement, rule and stack-up option |
| `cuts.py` | Cut capacity: the tracks each cut must carry against the tracks its rules let through |
| `lengths.py`, `neck.py` | Length and skew against PCB-I-05, and the necked length per net |
| `swap-rules.toml` | What the RK3566 allows to swap between the controller and the memory, with sources. Byte, bit and channel swaps are not allowed |
| `results/extract-v3.json` | The six-layer board's extract (stackup v3), the input of the lever matrix |

## The bar

Fluid flow is optimistic: tracks are whole, and the router pays for every bend and via. So the study asks for λ ≥ 1.2 (a 20 % margin) before it tries the router. At six layers even λ 1.225 did not route, so λ near 1.2 is necessary, not sufficient. The router's run is the proof.

## Results

### Six layers (stackup v3)

The lever matrix is in [results/levers.md](results/levers.md). The bottleneck is the SoC's east exit, between the RK3566's ball field and its shield frame (KiCad x 99–111, y 80–92). No lever inside the rules reaches 1.2: the best is 1.064, with L4 at 2 × W. A lever reaches 1.2 only by moving U2101 with what lies right of the corridor. The move the frame allows is +4.5 mm, and it reaches 1.225 only with L4 at 2.7 × W.

**Run 24** routed that case with the router:

- Setup: `run.py` on `flow.real_move(extract-v3, 4.5)` with `--l4-k 2.7`.
- Outcome: after seven negotiation rounds, all 67 nets were still in conflict.
- Conflict cells per round: 22 537, 17 559, 15 929, 15 778, 14 975, 13 439, 13 705. The count stopped falling, with the hot spot still at the SoC's east exit (x 108–110, y 80–90).

Six layers do not close the channel. PCB-S-22 returned this result to the maintainers, and they chose eight layers.

### Eight layers (stackup v4)

The v4 rows of the lever matrix model the stack's three DDR layers:

- L8, the outer layer (today's L6);
- L6, the stripline the SoC reaches through the L8–L7–L6 microvias;
- L4, the third layer, reached from L6 by the buried L3–L6 via.

Both striplines keep 3 × W (PCB-S-24). L4 takes L6's obstacle map: that is conservative, since a buried via blocks all four core layers but a microvia does not reach L4. The router confirms the v4 result on the v4 board (stage S2).

## Not covered

- The LPDDR4X simulation (IBIS models are not public): crosstalk and timing are checked against Rockchip's rules (PCB-I-05) and the stack-up's coupling figures, not simulated. **UNVERIFIED**.
