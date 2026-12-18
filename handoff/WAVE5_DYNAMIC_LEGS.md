# Hand-off: wave 5, dynamic legs (`humanoid_dynamic`)

Snapshot 2026-12-18. Continue from any Claude account on this machine.

## Where things are
- **Branch `wave5/dynamic-legs`** lives in its own worktree, **`~/Daedalus-wave5-dynamic-legs`**, made from the clone
  `~/Daedalus-expressive`. That clone's checkout stays on `wave4/capabilities-showcase`; don't switch it.
  - Base: `feat/portal-ui` @ c51874e, which already contains 2f3ad46.
  - **Pushed** to `origin/wave5/dynamic-legs` (user's go, 2026-12-18). GitHub Pages deploys only `feat/portal-ui`, so
    the live site is unaffected. From another machine: `git fetch origin && git switch wave5/dynamic-legs`.
- Commits: e0bc668 (phases 0–1), then the CAN data, the layout decision and this note.
- The three plan files in the worktree root (`DYNAMIC_LEGS_PLAN.md`, `DYNAMIC_LEGS_PLAN_v2.md`,
  `DAEDALUS_DYNAMIC_SKILLS_AND_DIMOS_PLAN.md`) are app copies and deliberately uncommitted. The agreed plan is
  `docs/plans/DYNAMIC_LEGS_PLAN_v2.md`.

## Read first
1. `docs/plans/DYNAMIC_LEGS_PLAN_v2.md`: the plan. Its decisions log has row 10, the shank decision.
2. `docs/progress/wave5-dynamic-legs.md`: what phases 0–1 found (G0, shank, hip width, catalog, CAN, questions for MyActuator).
3. `handoff/CONTEXT.md`: the whole project and the user's preferences.

## Done (phases 0 and 1)
- **G0 regression guard:** `uv run tools/regression_guard.py` takes about 5 minutes. It passes.
  - Two `humanoid` sizing reports were already out of date on `feat/portal-ui`; the guard lists them as STALE, not as failures.
  - `biped_arms` is skipped: its overrides file `biped-rev.overrides.json` isn't in the repo.
- **Shank study:** `python3 tools/feasibility/shank_and_hip.py` (0.4 s). The candidate designs come from
  `uv run tools/feasibility/optimise.py` (scipy).
- **Decision (user):** staggered ankle-motor layout, shank (knee axis → U0) = **275 mm**. The 230 mm goal is dropped.
  - Ankle motors: ~1.57× rated at 48 kg.
  - Knee flexion limited to ~110° in the 2D check.
  - Motor a: axis x +10, z 109 above U0; crank 81 mm pointing back at +20°; stud x −128 (heel).
  - Motor b: axis x −79, z 165; crank 47 mm pointing forward at +14°; stud x −30.
  - The exact numbers are in `BEST` in `shank_and_hip.py`.
- **Hip width:** X12-320 at hip pitch fits at `HIP_Y` = 110 mm. The gap between the legs is 117 mm, or 67.5 mm with
  both hips rolled 25° inward. No widening is needed.
- **Catalog:** `myactuator-x12-320` is filled from MyActuator's official sheet, V4 product manual and CAN protocol V4.4.
  Only new optional fields were added (schema extended additively).
  - The CAN motion mode (0x400+ID, in-motor PD) is also recorded on the X8-120 and X10-200.
  - `verified` is still `false`: flipping it may change other robots' sizing recommendations. Open decision.
  - The downloaded PDFs were kept outside the repo; only facts and source names were recorded.

## Open items
- G0 passed after the CAN and stall catalog additions too (2026-12-18). Re-run it at the start of each session.
- Decisions for the user: flip X12-320 `verified`; send the MyActuator questions (end of the progress doc).
- G1 still needs conservative estimates for the torque–speed curve, the gearbox momentary limit, the bearing moment
  rating and the temperature limits.

## Next: phase 3 (plan section 8): CAD v0 + spec + GLB + sim build of `humanoid_dynamic`
- Add opt-in parameters only: `HUMANOID_ACTUATORS_DYNAMIC`, leg geometry parameters (thigh, shank 275, ankle layout
  "staggered"), `@model humanoid_dynamic` through `build(head="expressive", ankle="parallel", legs="dynamic")`.
  Defaults must leave every existing model byte-identical; G0 must stay green.
- Confirm in CAD: knee flexion, crank and rod sweep, the heel stud near the sole edge, and leg-to-leg clearance.
- The CAD needs the `cad` tool from the text-to-cad plugin. The sim build takes ~40 min (CoACD).

## Rules (from the user)
- Don't change any existing robot's files or behaviour; shared code changes are additive and opt-in.
- No pushes, no purchases, no paid GPU/Runpod work without an explicit go.
- Commit only with the user's OK. Decisions that the plan sends back to the user go back to the user.
- One phase group per session, to save tokens.

## Resume prompt (paste into a new Claude Code session)
```text
Continue wave 5 (humanoid_dynamic) of Daedalus. Work in ~/Daedalus-wave5-dynamic-legs (branch wave5/dynamic-legs,
a worktree of ~/Daedalus-expressive; do not switch the main checkout). Read handoff/WAVE5_DYNAMIC_LEGS.md,
docs/plans/DYNAMIC_LEGS_PLAN_v2.md and docs/progress/wave5-dynamic-legs.md. First run
`uv run tools/regression_guard.py` (G0) and confirm it passes. Then do phase 3 only: CAD v0 + spec + GLB + sim build
of humanoid_dynamic with the staggered 275 mm ankle layout, all via new opt-in parameters. Don't push, buy anything,
or start paid GPU work; ask me before commits and before any decision the plan sends back to me.
```
