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
- [ ] Joint limits checked with `cad model ranges`; interference at every state
- [ ] `spec/examples/biped_arms.robot.json` (`--spec`), passes `uv run spec/validate.py`
- [ ] GLB export, node names = spec labels
- [ ] Sizing: `engine/sizing/poses/biped_arms.realistic.json`, run with the rev sole overrides; margins
- [ ] Sim: `sim/build.py biped_arms` + `sim/checks.py` (no `sim/` code changes)
- [ ] Snapshots looked at; CoM over the feet; final report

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

## Reach (hand pitched down as far as limits allow, grasp point 30 mm above the surface)

- Floor, biped squat (hip -95, knee 130, ankle -35): x = 85..259 mm (toes at 85). Not reachable standing.
- 450 mm table standing, edge at x = 150, elbow and wrist servo kept above the top: x = 162..494 mm.

## Open questions

- (filled in as found)

## How to verify

```bash
cad run cad/templates/biped_arms.py            # build; prints the id
cad run cad/templates/biped_arms.py --reach    # reach table and pick poses
cad model interference <id> --pose floor_pick  # and every other state
uv run spec/validate.py
```
