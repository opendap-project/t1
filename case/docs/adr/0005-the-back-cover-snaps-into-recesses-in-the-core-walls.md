# ADR 0005: The back cover snaps into recesses in the core's walls

- **Status:** Accepted (2026-12-31).
- **Amended by:** [ADR 0006](0006-the-back-cover-preloads-the-pack-and-closes-the-cover-detect-contact.md) (the pack's preload patch, the cover-detect post, the right-wall hook at y −24.0)
- **Date:** 2026-12-31
- **Basis:** CASE-025 (the plain back cover snaps on); CASE-006 (swappable for a HAT case); T1-055 (the battery replaceable with common tools); CB-02 (walls 1.2 mm); the envelope's back-cover layer (z −12.1 to −10.6, `product/records/envelope.toml`); case ADR 0004 (the speaker box along the bottom wall); the case core's data and checks; the cantilever snap-fit equations (strain 1.5·t·y/L², deflection force b·t³·E·y/(4·L³)).

## Context

- The back cover fills the back opening of the core's cavity, 60.1 × 92.6 mm with a 3.8 mm corner radius, in a 1.5 mm layer under the battery.
- The speaker box and its mount occupy the bottom wall's inner face from x −27.55 to 19.60 down to z −10.55, 0.05 mm above the cover's inner face. The HAT cable's device-side volumes reach the cover plane from x 1.62 to 28.3 near y −30. The battery fills the pocket (x ±25.65, y −28.55 to 38.55) down to the cover.
- The walls carry openings for the jacks, the USB-C, the microSD and the buttons; a recess must leave wall between them and itself.
- Removing the cover is how the battery is replaced (T1-055), so it opens with common tools and survives repeated removal.

## Decision

1. **A plate inset in the back opening**, its outline the cavity's less 0.1 mm a side, polycarbonate, 1.5 mm thick.
2. **Nine snap hooks** stand on the plate's inner face along the walls, 0.05 mm from them: three on each long wall, two on the top wall, one on the bottom wall at x 23.0, beyond the speaker box. Each is 4.0 mm wide, 0.8 mm thick and 5.0 mm long, with a 0.35 mm nose (30° lead, 60° retention) that enters a recess in the wall's inner face.
3. **The core's catches:** each recess is 0.4 mm deep (0.8 mm of wall left) and 4.4 mm wide; its lower face sits 0.03 mm above the nose's, so the hooks pull the plate onto a seat ledge beside each hook. A pry scallop in the back rim at x 25.0 on the bottom wall takes a spudger to lift the bottom hook first.
4. **Seal:** an adhesive closed-cell foam strip on the plate's edge for the prototype, a TPE lip overmoulded on it for production (IP65 aimed at, never a blocker).
5. The recesses and seats are the core's catches for any back piece. A HAT case's retention, preloaded for the pogo field's 23.4 N (hat-standard ADR 0007), is that HAT case's design.

## Consequences

- **Checks** (`case/back-cover/cad/checks.md`):

  | Check | Value |
  |---|---|
  | Hook strain at full deflection | 2.03 %, against 2.4 % allowed for repeated use (**UNVERIFIED** until the resin's data sheet) |
  | Insertion force | 5.6 N per hook, about 50 N for all nine |
  | Release force | 30.4 N per hook (60° retention face, friction 0.4) |
  | Sites | every hook, seat and the pry scallop on a straight stretch of its wall |
  | Nearest thing to a hook's swept volume | 1.2 mm |

- **Design for manufacturing:**

  | Item | Low scale (prototype, small batches) | High scale (production) |
  |---|---|---|
  | Plate and hooks | Machined polycarbonate, or printed for fit trials | Moulded; each nose's undercut by a lifter |
  | Core catches | Recesses cut with a T-slot cutter through the back opening; ledges machined with the walls | Recesses by lifters or side actions (the walls already carry side actions for their openings); ledges moulded |
  | Seal | Adhesive foam strip | Overmoulded TPE lip |
  | Assembly | Bottom edge in first, then pressed until every hook snaps | Same, by fixture |
  | Removal and repair | A spudger in the pry scallop, then hook by hook | Same |
  | Yield risk | The hooks' root strain (a root radius, **UNVERIFIED** until a fit trial); the recesses' depth | Same; hook fatigue checked by repeated removal on the prototype |

- The case core builds the recesses, seats and pry scallop from the cover's plan; `case/export/t1-back-cover.step` is the cover's solid, checked against the core's and the speaker box's STEPs.
- **UNVERIFIED:** the material values (modulus, permissible strain, friction), the release force in use, the seal's compression and the hooks' fatigue life. The prototype measures the removal force and repeats removal to check the hooks.
