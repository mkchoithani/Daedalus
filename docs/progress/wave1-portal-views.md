# Wave 1 · D · Portal 3D views

**Branch:** `wave1/portal-views` · **Owns:** `portal/` (except the GLBs from A and B) and this file.

**Goal:** the Design page's 3D stage is driven by the robot spec (`spec/examples/*.robot.json`) instead of label prefixes, can switch between robots, and has an exploded view, isolate/fly-to and the contract's full layer set.

## Done
- [x] Read contracts (`docs/architecture.md`, `spec/robot-spec.schema.json`, `spec/examples/arm.robot.json`) and the current viewer

## Next
- [ ] Spec-driven viewer: specs imported at build time, layers / names / actuator info from the spec, graceful placeholder for a missing GLB
- [ ] Robot picker on the Design page (arm / two arms / legs / humanoid "coming next")
- [ ] Contract layers (structure, links, actuators, gripper, electronics, sensors, fasteners; only those present)
- [ ] Exploded view: slider + Assemble/Explode animation (spring), `explode_dir` → joint chain → assembly centre
- [ ] Isolate and fly-to: click part or parts-list row, camera fits it, rest fades, inspector; Esc / button returns; "fit robot" / "fit part"
- [ ] `npm run build`; browser check at 1440×900 (arm: explode, isolate, layers; missing GLB); screenshots

## Decisions
- Specs are loaded with `import.meta.glob('../../spec/examples/*.robot.json')` so new specs from A and B appear without portal changes once merged.

## Open questions
- (none yet)

## How to verify
```bash
cd portal && npm install && npm run build && npm run dev
```
Open http://localhost:5173/design.
