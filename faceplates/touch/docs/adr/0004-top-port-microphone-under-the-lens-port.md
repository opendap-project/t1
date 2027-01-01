# ADR 0004: Top-port microphone under the lens's port

- **Status:** Accepted
- **Date:** 2027-01-01
- **Amended by:** [ADR 0005](0005-the-flex-foot-and-neck-in-the-board-to-seat-gap.md) (decision items 2 and 3: the foot and the neck in the board-to-seat gap)
- **Basis:** FPT-024 (the main microphone centred below the display, must); [faceplate flex spec](../specs/faceplate-flex.md) §4.1, §6 (FFX-36), §9 item 3; t1 [faceplate interface](../../../../product/docs/specs/faceplate-interface.md) §8 (the display-to-board gap, amended 2027-01-01); the frame's lens port (`case/frame/frame.toml` `[lens.port]`); study `hardware/studies/mic-duct`; ST DS12698 Rev 3 (MP34DT06J); ST AN4427 Rev 2 (gasket design for MEMS microphones).

## Context

- FPT-024 puts the main microphone at the centre below the display. The frame's lens carries the sound port there: a Ø 1.2 ± 0.05 mm hole at (0, −42.4), ±0.1 mm in position, behind a mesh disc in the edge adhesive (`case/frame/frame.toml` `[lens.port]`).
- The faceplate flex carried a bottom-port microphone (Infineon IM73D122) on its back face (L2), 12 mm off centre, with a port hole through the flex and the FR-4 stiffener. Two facts ruled that out. First, the part hung from L2 into the board-to-seat gap, which lifted the whole component area off the seat. Second, its port would reach the lens's hole only through a side duct.
- Three options were compared on the same opening:
  - (a): keep the bottom-port part and lift the component area;
  - (b): a microphone 3.7 mm west of the opening, with a side duct cut in the frame's underside;
  - (c): a top-port microphone on the flex's front face (L1), straight under the opening.
- The duct from the lens to the microphone forms a resonator. `hardware/studies/mic-duct` models the path as rigid tubes carrying plane waves, with the microphone's front chamber fitted to AN4427 Tables 1 and 2. Its fixture tests reproduce AN4427 Tables 1 to 3 within 3 % (Tables 1 and 2) and 6 % (Table 3). The model is lossless, so its gains are upper bounds: a mesh and the walls lower the peak, not its frequency. The frame bore's length varies by ±0.55 mm with the stack heights; its results give the resonance over that range.

| Path | Tubes (length / r, mm, outside first) | First resonance (Hz) | With the bore ±0.55 mm (Hz) | Rise at 4 kHz (dB, bound) | Rise at 8 kHz (dB, bound) |
|---|---|---|---|---|---|
| (b) side duct to a microphone at x −3.7 | 0.9 / 0.6, 3.17 / 0.6, 3.7 / 0.4, 1.09 / 0.5 | 10534 | 10057 to 11027 | +1.8 | +9.3 |
| (c) microphone at x 0, straight under the opening | 0.9 / 0.6, 3.17 / 0.6, 1.09 / 0.5 | 16596 | 15022 to 18524 | +0.7 | +2.9 |

- The frame bore's radius (0.6 mm) is **UNVERIFIED** until the frame drawing fixes it.
- MP34DT06J: top port, HCLGA-4, 3 × 4 × 1.0 ± 0.1 mm, 64 dB(A) SNR (DS12698 Rev 3). The IM73D122 it replaces gives 73 dB(A) (its libs record). No requirement sets the microphone's SNR.

## Decision

1. **The faceplate's microphone is the MP34DT06J (MK401), top port, on L1 at x 0 under the lens's port**, its port under the opening. The path runs through the lens hole (r 0.6), the frame's bore (r 0.6) and a gasket (r 0.5) on the microphone's top face, with the mesh in the lens's edge adhesive (path (c)).
2. **The foot lies at the seat**, in the frame's channel, with every part on L1 and nothing on L2. The FH12-20S (J301) moves east of the tail, the foot extends east to x 19.0, and the DSI pairs run east under the neck before their twist (spec §4.1).
3. **The foot's FR-4 stiffener (0.2 mm) hangs into the board-to-seat gap** over the board's front parts. It stays whole. `pcb/zbudget.py` stacks the tolerances and checks every board part under it by MPN:
   - worst case 0.04 mm clear, root sum square 0.21 mm (MAX98357A and TVS2200, 0.80 mm);
   - the tape, stiffener adhesive, FR-4 and solder tolerances are **UNVERIFIED**;
   - the board's bow is not budgeted: no figure exists, and the prototype measures it.
   The interface §8 carries the exception, dated 2027-01-01.

Rejected:

- **(a) Keep the bottom-port IM73D122 on L2:** the component area leaves the seat, and the port still needs a duct to the opening at x 0.
- **(b) Side duct to an off-centre microphone:** its first resonance falls to 10.0 to 11.0 kHz against (c)'s 15.0 to 18.5 kHz, and the bound rises 9.3 dB at 8 kHz against 2.9 dB, and the duct must be cut and sealed in the frame's underside.

## Consequences

- The faceplate trades 9 dB of SNR (64 against 73 dB(A)) for a straight path whose first resonance is at 15.0 kHz or more, and a flat response to about 6 kHz (DS12698 Rev 3 Fig. 3).
- The PDM interface is unchanged: LR low, data valid while the clock is low (DS12698 Rev 3 Table 6), the channel the board's ambient microphone shares.
- The flex takes one reflow pass (every part on L1), and the microphone's window in the stiffener and the PI stiffener in front of it go away.
- If the fab's tolerances take the gap's margin, the fallback is a 0.1 mm stainless stiffener, then a height keep-out on the board under the foot.
- The frame's pocket over the foot takes the microphone's top: z 7.34 mm nominal, 7.47 mm maximum (device frame; the flex's L1 face at z 6.318 in the anchor stack).
