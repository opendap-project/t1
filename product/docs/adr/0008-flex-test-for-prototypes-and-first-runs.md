# ADR 0008: Flex test for prototypes and first runs

- **Status:** Accepted (2026-12-31).
- **Date:** 2026-12-31
- **Basis:** board [ADR 0027](../../../board/docs/adr/0027-flying-probe-test-for-prototypes-and-first-runs.md) (flying probe for the board's prototypes and first runs) and [ADR 0028](../../../board/docs/adr/0028-flying-probe-targets-on-passive-pads.md); the options recorded as Context in the [board requirements](../../../board/docs/requirements/README.md) ("Flex test"); [faceplate-flex](../../../faceplates/touch/docs/specs/faceplate-flex.md) §11 (FFX-34, FFX-35, coupons K1–K5); [hat-flat-cable](../../../board/docs/specs/hat-flat-cable.md) §14 (coupons C1–C7); [RFC 0023](https://github.com/opendap-project/rfcs/blob/main/text/0023-flex-circuits-in-the-hardware-harness.md) §7 (compliance is a release item, not a prototype gate); libs `kicad/design-rules/pcbway-flex` (the prototype fab's flex rules and what it does not publish).

## Context

- The T1 has flexible circuits beside its rigid board: the touch faceplate flex, the flexes of the classic and cassette faceplates when they have them, and the HAT flat cable. Their prototypes are ordered from the prototype fab, in small builds, like the board's.
- The board is tested by flying probe on prototypes and first runs, with no fixture (ADR 0027). The options for the flexes were recorded in the board requirements: A, the fab's flying-probe net test of the bare flex; B, a fixture net test; C, A or B plus the project's own coupons and first-article checks.
- The prototype fab lists a four-wire flying-probe tester among the equipment of its flexible PCBs, for micro opens and micro shorts (its flexible PCB page, read 2026-12-31), and describes flying probe as needing no fixture, for development and small batches (its flying-probe page). It does not publish that the test is included by default for a flex, how a flex is held for the probe, or the probe force on unsupported polyimide (**UNVERIFIED**).
- A net test of a flat flex finds opens and shorts as built. It does not show what a bend does: a crack at a fold, or a contact that opens only when the flex is formed and mated as in the product.

## Decision

1. **Option C.** Every prototype and first-run flex is tested twice: at the fab, bare; and at incoming inspection, bent and mated.
2. **At the fab: flying-probe net test of every net, opens and shorts, on every flex.** The fab notes of each flex ask for 100 % electrical test by flying probe; no fixture is made. How the flex is held for the probe is the fab's, confirmed by its DFM review at order time.
3. **Test access** as FFX-35 for the faceplate flexes, and the same rule for the HAT flat cable: every net reaches a pad the probe can land on (a tail contact, an SMT land or a test pad), on a stiffened area only, never in a bend zone or its margin.
4. **At incoming inspection: a bend and continuity check of every flex.** Each flex is mated at both ends to its bench fixture boards (the fixtures of K4 and of C2), formed to its design bend radius and held as in the product, and every net is checked for continuity end to end and for isolation from its neighbours. A flex that fails is rejected. The coupon members of each spec (K1–K5, C1–C7) are measured on the few parts per build their tables name.
5. A fixture net test for a volume run is a new decision, for the flexes as for the board (ADR 0027).

## Consequences

- No test fixture is made for any prototype flex. The fab package's flex notes carry the electrical-test request, and each flex's test pads stay on stiffened areas.
- Each flex has bench fixture boards that mate its connectors; the faceplate flex's K4 fixture and the HAT cable's C2 fixtures serve the incoming check, so the check adds no fixture of its own.
- The performance class (IPC-6013 class 2 or 3, with its bend tests and coupon acceptance) stays a release item (RFC 0023 §7); this decision does not set it.
