# ADR 0009: Faceplate pinout v2, each DSI pair on one row of the FH35C

- **Status:** Accepted (2026-12-31).
- **Date:** 2026-12-31
- **Basis:** [RFC 0026](https://github.com/opendap-project/rfcs/blob/main/text/0026-faceplate-pinout-v2.md) (the major revision the interface's §7.1 routes through an RFC); [faceplate interface](../specs/faceplate-interface.md) §1.1, §7.1, §7.3 and §8 ("DSI pairs on the connector: each pair on contacts of the same row", FH35C catalog p. 1, feature 3); Hirose FH35C catalog, edition 2013.11 (Aug. 1, 2019 stamp), p. 1 (feature 3: differential pairs on identical contacts), pp. 4, 5 (two staggered rows of 26 and 25 contacts, 0.6 mm pitch within a row, offset 0.3 mm); the libs footprint `hirose:Hirose_FH35C-51S-0.3SHW_1x51-1MP_P0.3mm_Horizontal` (odd contacts on the 26-land row, even contacts on the 25-land row, marked **UNVERIFIED** in its part data); touch [faceplate flex](../../../faceplates/touch/docs/specs/faceplate-flex.md) §2.3 and open item F1.

## Context

- The FH35C-51S has two staggered rows: 26 contacts in one, 25 in the other, 0.6 mm apart within a row and offset 0.3 mm between rows (catalog pp. 4, 5). Taken in order across the connector, its contacts therefore alternate between the rows. The libs footprint numbers them that way: odd contacts on the 26-land row, even contacts on the 25-land row. Hirose's catalog does not give contact 1 or the row of each contact. They are on its drawing for approval, which was not read (Hirose's site refused automated access, 2026-12-31): **UNVERIFIED**.
- Pinout v1 put each DSI pair on two consecutive contacts: D3 (2, 3), D2 (5, 6), D1 (8, 9), D0 (11, 12), CLK (14, 15). With the rows alternating, every pair had one member on each row. Hirose asks for a differential pair on identical contacts (catalog p. 1, feature 3), and interface §8 requires each pair on one row.
- No faceplate and no body has been built to pinout v1. The main board's faceplate connector J5301 is placed but its faceplate contacts are not routed.

## Decision

1. **Pinout v2 replaces pinout v1.** The interface goes to revision 2 (`interfaces/faceplate/interface.toml`); `interfaces/faceplate/contacts.toml` holds the map.
2. **Each DSI pair sits on two neighbouring contacts of one row, with ground on its row on either side (G-S-S-G).** The contact of the other row that lies between a pair's two members is a ground:
   - 26-land row (odd contacts): 1 GND, 3/5 DSI_D3±, 7 GND, 9/11 DSI_D1±, 13 GND, 15/17 DSI_CLK±, 19 GND;
   - 25-land row (even contacts): 4 GND, 6/8 DSI_D2±, 10 GND, 12/14 DSI_D0±, 16 GND; contacts 2 and 18 carry I2C_SCL and I2C_SDA.
3. **The low-speed block moves up one contact** to give the DSI block its seventh ground: SPI/DBI on 20–24, TP_INT 25, TP_RST# 26, LCD_RST# 27, LCD_TE 28, HID_INT# 29, ALS_INT# 30, LED_R, LED_G, LED_B on 31–33. Contacts 34 to 51 do not change. The ground count stays 8 and the reserved contacts stay 5 (47–51), the floor of §7.3; no reserved contact is assigned.
4. **The identity core becomes contacts 2, 18 (I2C), 29 (HID_INT#), 36 (FP_DET#), 42, 43 (FP_3V3) and every ground.** §7.1 says the identity core never changes in any revision. It moves here once, before any faceplate or body exists, and is fixed from v2 on.
5. **The row assignment is checked, not assumed.** `interfaces.py` reads the rows from the footprint of the libs release the board pins. It fails if the assignment differs from the one `interface.toml` records, if a DSI pair leaves its row, if a pair's neighbours on its row are not ground, or if anything but ground or a low-speed line sits between its members. The board's fab order asks Hirose's drawing for approval to confirm the numbering.

## Consequences

- The board's faceplate map (`board/hardware/pinout/faceplate-host.toml`), pinout §8.2 and the faceplate interface §1.1 change with it. The main board's `blk.fp-connector` sheet is regenerated: J5301 does not move, and the DSI ESD arrays keep their lines. The fan-out at J5301 is routed to v2.
- The touch faceplate flex routes DSI clock and lane 0 on contacts 12/14 (25-land row) and 15/17 (26-land row), each pair on one row of the tail.
- If Hirose's drawing numbers the contacts differently, the check stops, and the pinout is revised against the drawing before any order.
- RFC 0026 amends RFC 0013's contact positions; RFC 0001's groups and functions stay.
