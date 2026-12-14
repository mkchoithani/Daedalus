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
- [ ] Review and merge each Wave 1 branch into `feat/portal-ui` as it finishes
- [ ] Plan Wave 2: URDF/MJCF from CAD, humanoid assembly, locomotion on our own legs

## Decisions
- RoboParty material is reference only (GPL-3.0 vs our MIT); no files committed.
- MyActuator STEP files: per-file user approval; `actuators/step/` is git-ignored until licences are checked.
- Marketplace prices are not recorded unless sourced and verified.
