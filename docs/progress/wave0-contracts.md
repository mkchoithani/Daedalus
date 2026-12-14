# Wave 0 · Contracts (integration)

**Goal:** shared contracts so Wave 1 workstreams can run in parallel.

## Done
- [x] `docs/architecture.md`: pipeline, conventions, file ownership, third-party rules, resume protocol
- [x] `spec/robot-spec.schema.json` and `spec/actuator.schema.json`
- [x] `spec/validate.py` (`uv run spec/validate.py`) with cross-reference checks
- [x] `actuators/catalog.json`: 3 generic servo classes + 5 MyActuator models (unverified, from a listing screenshot)
- [x] `spec/examples/arm.robot.json` for the existing arm
- [x] Wave 1 sessions launched (A–E)

## Next (integration)
- [x] Merged all five Wave 1 branches into `feat/portal-ui` (2026-12-14, `bc04f58`): specs validate, 12 sizing tests pass, portal builds and shows arm / two arms / legs
- [x] Contract fixes (spec 0.2, 2026-12-14): root-frame joints, `drives`, `summary`, `estimates`, `limits_mm`, `explode_mm`, height meaning, arm labels renamed to `actuator_*`. Was: joint origin/axis frame (root vs parent), `drives` field linking actuator parts to joints, total-mass field, prismatic limits unit (field named `limits_deg`), explode distance rule, `height_mm` meaning for legs-only, arm labels `motor_*` → `actuator_*`
- [ ] Legs sizing: engine reports knee, ankle pitch and ankle roll failing vs rated torque (static foot-planted sweep); check whether the worst-case poses are realistic before changing actuators
- [ ] Portal polish: friendlier robot descriptions (specs hold technical notes), hide payload/budget when a spec has none, legs framing cut off at the top
- [ ] Workstream E: GPU plan with live Runpod price (waiting for the user's go), README, resume test
- [x] Wave 2 planned and launched (see architecture.md, Wave 2 table)
- [ ] Merge Wave 2 branches as they finish; fill `assets.urdf` / `assets.mjcf` in specs from `sim/`

## Decisions
- RoboParty material is reference only (GPL-3.0 vs our MIT); no files committed.
- MyActuator STEP files: per-file user approval; `actuators/step/` is git-ignored until licences are checked.
- Marketplace prices are not recorded unless sourced and verified.
