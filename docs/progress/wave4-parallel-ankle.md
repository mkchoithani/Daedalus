# Wave 4 prototype: parallel (RSU) ankle

Goal: try the ankle of Cervettini, Mauceri et al., "A Framework for Optimal Ankle Design of Humanoid Robots"
(Humanoids 2025, arXiv:2509.16469) on the expressive humanoid, without changing anything above the knee.

## Done
- `engine/ankle/rsu.py` (pure Python): the paper's RSU closed-form IK (eq. 7-8), the loop-existence condition (eq. 9),
  its crank/rod reparameterisation bounds (Sec. III-C), a numerical Jacobian, `tau_motor = J^-T tau_joint`, per-axis
  torque capacity, manipulability ratio (eq. 1) and a workspace report. 17 tests in `engine/ankle/tests`.
- `cad/templates/biped.py`: `ankle="parallel"` for `geometry()`, `biped_parts()`, `biped_assembly()`. The foot hangs on
  a cross (`ankle_pitch` then `ankle_roll` through one point U0, 52 mm above the ground). Two X8-120 in the shank
  (axes along Y, 205 and 101 mm above U0) turn 70 mm cranks; rods run down to ball studs 70 mm ahead of U0 and
  54.75 mm either side (motor a outboard, motor b inboard). Knee kept at 383 mm (the serial humanoid's), so the shank is
  331 mm and nothing above the knee moves. Feet widen to 121.5 mm so the studs stay on the sole. Crank and rod joints
  are set from the IK in every named pose (`linkage_angles`). The default (serial) legs, `biped_arms.py` and every
  existing spec are unchanged. Check model: `biped_parallel_ankle` (+ poses `ankle_toe_up/down`, `ankle_corner*`).
- `cad/templates/humanoid.py`: `build(head, ankle)`, `@model humanoid_expressive_parallel_ankle`, CLI
  `--ankle parallel`. Spec `spec/examples/humanoid_expressive_parallel_ankle.robot.json` (178 parts, 177 joints, 55 DoF),
  GLB `portal/public/models/humanoid_expressive_parallel_ankle.glb`.
- Spec schema: optional top-level `transmissions` (`rsu_ankle`). The cranks and rods are recorded as fixed joints (a
  closed loop is not a tree); `ankle_pitch`/`ankle_roll` carry no actuator.
- Sizing: a transmission's joints get status `transmission`; each motor gets a `transmission_motor` row from
  `J^-T tau` at every pose (sweep and realistic). Report schema extended. New test (25 sizing tests).
- Sim: `sim/build.py` gives the ankle joints equivalent drives (the smallest pure-axis torque the two motors hold
  anywhere in the joint limits, worst-case speed, rotor inertia reflected through J). The policy interface is unchanged.

## Results
Same 21 realistic poses (`engine/sizing/poses/humanoid.realistic.json`), rated torque, feet from the overrides files:

| | serial (`humanoid_expressive`) | parallel (`..._parallel_ankle`) |
|---|---|---|
| mass (spec estimate) | 40.6 kg | 39.6 kg |
| ankle motors | X10-200 (pitch) + X8-120 (roll), 3.04 kg/leg | 2 x X8-120, 2.80 kg/leg, their centre 205 mm above the ground instead of 128 mm |
| worst ankle margin | pitch 37.1 N m -> **1.62x** | motor b 23.0 N m -> **1.87x**, motor a 20.9 N m -> 2.05x |
| knee | 48.2 N m -> 1.24x (fail) | 55.2 N m -> **1.09x** (fail) |

Sim (`uv run sim/build.py humanoid_expressive_parallel_ankle`, `sim/checks.py`): PASS. 77 links, 76 joints, 26
actuators; stands (0.7136 -> 0.713 m, tilt 1.06 deg); ankle tracking 0.5 deg pitch, 0.23 deg roll; knee blocked by
self-collision at 116.7 deg (serial: 114.1) and hip roll as in the serial robot. The build took ~38 min, almost all of
it CoACD collision decomposition (no cache, one core).

Workspace (+-25 roll x +-40 pitch): the loop closes everywhere (max |k/rho| 0.93), crank-rod angle 34..152 deg,
manipulability ratio <= 1.83; the pair holds >= 61 N m roll and >= 67 N m pitch anywhere (serial: 43 / 60).
No part interference at the built pose, squat, swing, splay or any of the four pitch x roll corners.

## Caveats
- The knee gets worse: the ankle is 131 mm lower, so the same knee angle (the pose set fixes joint angles) puts the
  knee further forward. Compare at equal pelvis height before reading too much into it; the knee already failed.
- CAD rods swing in their crank's plane only: exact for pitch, a few mm off at the foot end under roll. Collision
  checks at roll poses are therefore approximate for the rods.
- Geometry is hand-chosen (the paper's "engineered RSU"), not optimised. The paper's NSGA-II search over
  (a, b, psi, gamma, delta) is the next step; `rsu.crank_rod_bounds` is the parameterisation it needs.
- Envelope (limit-sweep) motor torques reach ~50 N m at the corners, above the X8-120's 43 N m rated; the realistic
  set is what sizing uses, as for every other joint.
- Sim drives are a serial equivalent with conservative limits; a closed-loop MJCF (equality constraints) is not built.
  On hardware the policy's ankle targets go through `rsu.Ankle.ik` to the two motors.
