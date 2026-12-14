# Wave 2 · H · Humanoid assembly (`wave2/humanoid`)

**Goal:** `cad/templates/humanoid.py`, a build123d humanoid that imports the biped legs (`cad/templates/biped.py`) and adds a
waist yaw, a torso with an electronics bay, two MyActuator arms with grippers and a head with a camera on a neck yaw/pitch;
its spec `spec/examples/humanoid.robot.json` (passing `uv run spec/validate.py`) and `portal/public/models/humanoid.glb`.
Target 1.2–1.4 m standing, 24–30 DoF.

## Next
- [ ] `cad/templates/humanoid.py` builds (legs imported, waist, torso + electronics, arms, neck + head + camera)
- [ ] Mechanism states (standing, squat, arms_raised, reach) and `cad model interference` clean in each
- [ ] Mass table and centre of mass over the support polygon (standing)
- [ ] `spec/examples/humanoid.robot.json` generated (`--spec`), `uv run spec/validate.py` passes
- [ ] `portal/public/models/humanoid.glb` exported, node names = spec labels
- [ ] Snapshots front / side / three-quarter (+ poses) reviewed
- [ ] Final report

## Done
(nothing yet)

## Decisions
(filled in as work proceeds)

## Open questions

## How to verify
```bash
cad run cad/templates/humanoid.py
cad model interference <id> --pose standing --pose squat --pose arms_raised --pose reach
cad run cad/templates/humanoid.py --spec > /tmp/frag.json   # parts/joints/estimates fragment (see below)
uv run spec/validate.py
```
