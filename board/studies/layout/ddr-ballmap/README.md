# LPDDR4X ball map

**Question.** Does the board connect every RK3566 LPDDR4 output to the memory pin Rockchip's reference assigns it?

The RK3566 allows no DQ or CA swap on LPDDR4/LPDDR4X: "The DQ and CA order cannot be swap and must be assigned
according to the reference schematic" (RK3566 Hardware Design Guide V1.1, p. 22, §2.1.9.2). The same list allows
byte and DQ swaps on DDR3 and DDR4 and on LPDDR3's upper bytes, not on LPDDR4X, so channels, byte lanes, DQ bits
and the command/address group all stay where the reference puts them. A board that differs does not train.

**Reference.** [`reference.toml`](reference.toml): each SoC LPDDR4 function and the JEDEC 200-ball memory pin it
connects to, 71 rows. Rockchip's reference schematic was not available to read (**UNVERIFIED**). The rows come from
two public RK3566 open-hardware schematics with a 200-ball LPDDR4X part, which agree row for row, as a secondary
source: Radxa ZERO 3W v1.12 (sheet 8, DDR PHY; sheet 14, LPDDR4X_1X32bit) and Radxa ROCK 3C v1.400 (the same
sheets). Both connect each function to the memory pin of the same name and channel (DQn to DQn, An to CAn, DQSn to
DQSn, DMn to DMIn, CLK to CK, CKEn, CSn, ODT0_CA to ODT_CA, RESETn). Their SoC balls for the data group agree with
the libs RK3566 symbol (42 of 42), and their memory balls with the libs MT53E1G32D2FW symbol (28 of 28 connected
rows; the 4 others are the second rank, NC on this part).

**Check.** `check.py` reads the board's pads for U1301 (RK3566) and U2101 (LPDDR4X), names each ball from the libs
symbols the board pins (`hardware/libsdir.py`), and lists every net whose SoC function and memory pin are not a
reference row and every reference row the board lacks. The second-rank rows (CKE1, CS1 of both channels) are
reported as unused: the part is single rank and board ADR 0024 decision 4 leaves those outputs unconnected.

    python3 board/studies/layout/ddr-ballmap/check.py
    python3 -m unittest discover -s board/studies/layout/ddr-ballmap/tests

The tests include the check on the committed board; pre-commit runs them whenever the board, `reference.toml`, `check.py` or the libs
pin changes, so a placement change such as rotating U2101 keeps the connection or fails the commit.

**Result** (board on 2026-12-31, libs v0.3.38): 67 nets checked, 67 match, 0 mismatches, 0 missing; CKE1_A,
CS1n_A, CKE1_B and CS1n_B unused.

**Open.** The reference map rests on the secondary source until Rockchip's reference schematic is read or Rockchip
reviews the DDR layout.
