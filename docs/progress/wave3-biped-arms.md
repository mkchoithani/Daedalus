# Wave 3 · BA · Legs with arms (`biped_arms`)

Branch `wave3/biped-arms` (push: `GIT_TERMINAL_PROMPT=0 git push origin HEAD:wave3/biped-arms`). No PRs, no merges.

## Goal

The cheapest legged manipulator: the biped legs with the two bimanual arms on the pelvis, no torso or head, picking
things from the floor in front of the feet (squatting) or from a low table (~450 mm) standing.

Owns: `cad/templates/biped_arms.py`, `spec/examples/biped_arms.robot.json`, `portal/public/models/biped_arms.glb`,
`engine/sizing/poses/biped_arms.realistic.json`, `engine/sizing/out/biped_arms.*`, `sim/biped_arms/`, this file.
Never edit `biped.py` or `bimanual.py` (imported).

## Checklist

- [x] Read contracts; merge `feat/portal-ui` (b660b70)
- [x] `cad/templates/biped_arms.py`: legs from `biped_parts()`, arms from `bimanual.arm_local()`, shoulder beam, joints, states
- [x] Joint limits checked with `cad model ranges`; interference at every state (all OK)
- [x] `spec/examples/biped_arms.robot.json` (`--spec`), passes `uv run spec/validate.py`
- [x] GLB export, node names = spec labels (checked: none missing)
- [x] Sizing: `engine/sizing/poses/biped_arms.realistic.json`, run with the rev sole overrides: 22/22 pass
- [x] Re-run `cad model ranges` after the X4-36-L shoulder swap: limits unchanged and inside the stops (shoulder yaw ±90 vs clashes at -111/+190)
- [x] Sim: `sim/build.py biped_arms` + `sim/checks.py` ran without code changes: PASS, but as a fixed base (see open questions)
- [x] Snapshots looked at (standing, floor pick, table pick, hips out 45°); CoM over the feet; final report

All items done. Next work is in sim/ and engine/sizing (see open questions), owned by other workstreams.

## Decisions

- **Arms hang under a forward shoulder beam.** The beam bolts to the pelvis front face; its cross bar is at
  x = 130 mm (forward of the toes at 85, 95 with the hip yawed) and the shoulder yaw axes at y = ±200 (legs within
  |y| ≤ 151). The bimanual arm is turned upside down (`Rot(180,0,0)`), its yaw servo bolted under the bar. Hanging
  puts the shoulder pitch axis ~100 mm below the bar instead of above, which is what lets the 406 mm arm reach the
  floor in biped's squat. A hip swung out 45° passes behind the arms; a leg swinging forward passes inside them.
- **Bar height** (`BEAM_RAISE` = 61 mm): bar top flush with the pelvis top (height stays 724 mm). Shoulder pitch axis
  604 mm standing, 350 mm in the squat. Raising it more shrinks the floor reach; lowering it leaves the elbow
  under the table top for near table targets.
- **Ready pose as the built pose:** upper arm down, forearm 30° below horizontal, hand pointing down; every joint 0.
- **Arm pose module globals**: `bimanual.arm_local()` builds in the pose its globals say; `_arm_pose()` sets ours
  and restores theirs (no edit to bimanual.py).
- Added a gripper servo body (`actuator_gripper_<side>`, bimanual has none); finger joints renamed `gripper_<side>`
  (driven) and `gripper_mimic_<side>` (with the Wave 3 `mimic` field), fingers relabelled by world side after the flip.
- Payload 0.2 kg per hand (as bimanual).
- **Arm actuators changed after sizing** (`ARM_ACT`, applied inside `_arm_pose()` so bimanual's own ACT is restored):
  shoulder pitch STS3250 → MyActuator X4-36-L (margin 1.28 → 8.4; the only catalog actuator that passes; the legs
  already carry its 48 V CAN bus), elbow STS3215 → STS3250 (1.48 → 2.37, same body).
- **Arm limits from `cad model ranges`:** shoulder pitch [-140, 90] (link meets bracket at ±141, elbow servo meets
  pelvis at +99), elbow [-55, 175] (forearm meets upper arm at -57 / +177), wrist pitch [-165, 45] (-169 / +49).
- Near table targets use an elbow-high reach-over pose (forward fold stops at -57).

## Reach (hand pitched down as far as limits allow, grasp point 30 mm above the surface)

- Floor, biped squat (hip -95, knee 130, ankle -35): x = 85..259 mm (toes at 85). Not reachable standing.
- 450 mm table standing, edge at x = 150, elbow and wrist servo kept above the top: x = 284..494 mm.

## Sizing (rated torque, target 1.5, `--max-poses 100000`, biped-rev sole overrides; 52/52 poses valid)

hip roll 1.84 (gait terminal stance, CoP at the sole edge), knee 3.41 (squat floor pick), hip pitch 5.55,
ankle pitch 2.13, ankle roll 1.58, shoulder pitch 8.41 (X4-36-L), elbow 2.37 (STS3250), wrist pitch 2.10.
Mass 26.4 kg (actuators 18.6). Standing CoM x = -21 mm (sole x = -135..85, centre -25).

## Open questions

- **sim/ treats biped_arms as a fixed base.** `sim/build.py` has `FLOATING = {"biped", "humanoid"}`, so the robot
  is bolted to the world at the pelvis and `checks.py` runs the 5 s hold (passes, 0.12° drift) instead of the
  stand test. Needs (in `sim/`, not edited here): add `biped_arms` to `FLOATING` (and to `ROBOTS` so `all` builds
  it). The build otherwise works: 27 links, 26 joints, 24 actuators, gripper mimic from the spec.
- **Sizing engine treats biped_arms as non-legged** for its defaults (`morphology in ("biped", "humanoid")` in
  `engine/sizing/sizing.py`): the envelope sweep stands on the pelvis (legs hang), so leg results come from the
  realistic pose set only (that is what `required_torque_nm` uses). Payload goes to each hand (deepest leaves),
  which is what we want here. Adding `biped_arms` to the legged list would make the envelope stand on the feet.
- **Sole overrides:** `engine/sizing/examples/biped-rev.overrides.json` centres the soles at y = ±100, the merged
  legs are at ±110. Used as instructed; a `biped_arms` (or updated biped) overrides file with ±110 would be exact.
- Sim mass 24.0 kg vs spec estimate 26.4 kg (sim has no +10 % misc and uses printed grams unscaled).
- Sim sweep "blocked" hip roll inward at ±16.7° (the feet meet) and knee at 114.8° with the hip straight (shank meets
  the hip roll bracket): both from biped.py, same as the biped; the squat (hip -95) clears (interference OK).
- Shoulder pitch X4-36-L is a 48 V CAN actuator on an otherwise TTL-servo arm: wiring/bus choice for integration.

## How to verify

```bash
cad run cad/templates/biped_arms.py            # build; prints the id
cad run cad/templates/biped_arms.py --reach    # reach table and pick poses
cad model interference <id> --pose floor_pick  # and every other state
uv run spec/validate.py
```
