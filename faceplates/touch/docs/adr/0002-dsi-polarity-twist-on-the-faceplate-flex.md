# ADR 0002: DSI polarity twist on the faceplate flex

- **Status:** Accepted
- **Date:** 2026-12-31
- **Basis:** [faceplate flex spec](../specs/faceplate-flex.md) §2.3 (tail mating), §3 (FFX-12 to FFX-15), §4 (conductor map), §4.1; t1 [faceplate interface v3.0](../../../../product/docs/specs/faceplate-interface.md) §2.1 (100 Ω differential, length-matched pairs) and pinout v2 (product [ADR 0009](../../../../product/docs/adr/0009-faceplate-pinout-v2-dsi-pairs-on-one-row.md)); Focus LCDs E35GH-I-MW800-CB spec p. 5 (FH12-20S contacts 14, 15, 17, 18); BOM line 81 (one lane at about 337 Mb/s).

## Context

- The tail meets the board's FH35C contact for contact, so on the flex the DSI fingers run, from west to east seen from the display, CLK−, CLK+, D0−, D0+ (pinout v2). The FH12-20S that takes the display's TFT tail has CLK+ and CLK− on contacts 14 and 15, D0+ and D0− on 17 and 18.
- Lines that leave one connector row and reach another on one layer without crossing keep their order as a ribbon does. `pcb/tests/test_twist.py` places the FH12-20S in every orientation (front or back, 0, 90, 180 and 270°) and finds none that keeps that order: on the front each pair arrives with its polarity swapped, on the back the two pairs arrive swapped. A fold of the flex does not change this, since it mirrors both rows together.
- The display tail is inserted into the FH12-20S from the display side; the connector sits on the front, under the tail (spec §9).

## Decision

1. **Each DSI pair crosses its own polarity once, near the FH12-20S, inside the rule area `FFX_DSI_TWIST`.** N drops to L2 between two 0.15 / 0.35 mm vias for about 0.85 mm and P crosses over it on L1 at 45°. This hop is the only DSI copper on L2.
2. The hop is counted in each pair's length match (FFX-14). At about 337 Mb/s the hop is a few picoseconds of a rise time near 300 ps (**UNVERIFIED**: rise time from the D-PHY class, not measured on this panel).
3. The product rules carry the exception only inside the area: DSI off L1 is allowed whole inside `FFX_DSI_TWIST` (FFX-12), and inside the area L2 holds nothing but the pairs' hop and the ground plane (FFX-15). Both rules fire on the rules' test board.
4. The plan holds exactly one hop per pair, between exactly two vias, inside the single `FFX_DSI_TWIST` area: `pcb/tests/test_twist.py`.

Rejected:

- **Swap the two pairs instead** (connector on the back): both members of both pairs would cross, with more L2 under the pairs than one hop each.
- **Change the faceplate pinout:** another major revision of the faceplate interface for a crossing the flex resolves locally.
- **Invert the lane polarity in the SoC's DSI controller:** support on the board's SoC and its mainline driver is not confirmed (**UNVERIFIED**), and the faceplate would then depend on a body-side setting.

## Consequences

- Two vias per pair on the flex, and a short L2 segment under P within the plane's opening; the coupon K3 (spec §11) and the TDR check FFX-16 cover the pairs with the hop in them.
- The twist keeps the pairs' own L2 to one hop each, and so the other line that meets the pairs, I2C_SCL (contact 2, east of them while every I2C device is west), does not cross under them either: it goes round the FH12-20S's east end and crosses under that connector's pin row; rule areas `FFX_DSI_PLANE` keep L2 tracks out from under the pairs along their whole path (spec §4.1).
- A later faceplate with more lanes reuses the same twist, one per pair, if its connector keeps the same contact order.
