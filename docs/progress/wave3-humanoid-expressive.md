# Wave 3: humanoid with the expressive head

Goal: `humanoid_expressive`, the humanoid with `cad/modules/expressive_head.py` on `neck_pitch` instead of the screen face.

## Done
- `cad/templates/humanoid.py`: `build(head="screen"|"expressive")`; `--head expressive` on the CLI; `@model humanoid_expressive`
  (poses: the six emotions + `emotion_cycle`). The head module is moved onto the neck-pitch axis; `neck_adapter` is the
  child of `neck_pitch`. Default output and `spec/examples/humanoid.robot.json` unchanged.
- `spec/examples/humanoid_expressive.robot.json` (170 parts, 169 joints, `expressions` carried over), regenerate with
  `cad run cad/templates/humanoid.py --head expressive --spec` (about 7 min).
- `portal/public/models/humanoid_expressive.glb`; portal picker entry "Humanoid · expressive face" (picker now keyed by spec id; not type-checked, no node_modules here).
- `sim/build.py` and `sim/checks.py` list `humanoid_expressive`.

## Next
- Legs: knee and ankle pitch margins are below 1.5 (see report in the PR/hand-over); decide on actuators.
- Sim: `sim/build.py humanoid_expressive` (uses `parts_for` in humanoid.py) and `sim/checks.py humanoid_expressive` PASS:
  77 links, 76 joints, 26 actuators; stands (height 0.7136 -> 0.712 m, tilt 0.96 deg); sim mass 36.91 kg vs spec 40.6 kg.
  Knee tracking error 21.6 deg in the sweep (same legs as the screen humanoid).
