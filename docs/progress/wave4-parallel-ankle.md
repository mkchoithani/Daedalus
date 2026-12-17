# Wave 4 prototype: parallel (RSU) ankle

Goal: try the ankle of Cervettini, Mauceri et al., "A Framework for Optimal Ankle Design of Humanoid Robots"
(Humanoids 2025, arXiv:2509.16469) on the expressive humanoid, without changing anything above the knee.

## Done
- `engine/ankle/rsu.py` (pure Python): the paper's RSU closed-form IK (eq. 7-8), the loop-existence condition (eq. 9),
  its crank/rod reparameterisation bounds (Sec. III-C), a numerical Jacobian, `tau_motor = J^-T tau_joint`, per-axis
  torque capacity, manipulability ratio (eq. 1) and a workspace report. 17 tests in `engine/ankle/tests`.
- `cad/templates/biped.py`: `ankle="parallel"` for `geometry()`, `biped_parts()`, `biped_assembly()`. The foot hangs on
  a cross (`ankle_pitch` then `ankle_roll` through one point U0, 52 mm above the ground). Two X8-120 in the shank
  (axes along Y, 212 and 108 mm above U0) turn 75 mm cranks; rods run down to ball studs 75 mm ahead of U0 and
  58.75 mm either side (motor a outboard, motor b inboard). Knee kept at 383 mm (the serial humanoid's), so the shank is
  331 mm and nothing below the shoulders moves. Feet widen to 129.5 mm so the studs stay on the sole. The cranks run just
  outside the knee actuator's faces; the shank's knee yoke plates are flange-size discs (r 38 mm, `KNEE_FLANGE_R`)
  with struts behind the knee axis, so motor a's crank swings past them. Crank and rod joints
  are set from the IK in every named pose (`linkage_angles`). The default (serial) legs, `biped_arms.py` and every
  existing spec are unchanged. Check model: `biped_parallel_ankle` (+ poses `ankle_toe_up/down`, `ankle_corner*`).
- Knee fix: the stacked ankle motors need a ~320 mm shank (fork + two 96 mm motors + knee), so equal 265/265 thigh and
  shank segments do not fit, and staggering the motors only shortens it to ~293 mm (~1.23x on the X10-200, estimated).
  The parallel humanoid's knee is therefore an RH-25 (108 N m rated, verified; `HUMANOID_ACTUATORS_PARALLEL`). An
  X12-320 (85 N m, unverified) passed at 1.52x until the arm upgrades raised the mass, then fell to 1.36x.
- Arms: the sizing engine's recommendations, applied to the parallel-ankle humanoid only (`ARM_UPGRADES_PARALLEL` in
  humanoid.py): shoulder pitch and roll X6-60 -> X8-120, elbow X4-36-L -> X6-60 (were 0.96x / 1.22x / 1.20x). The
  arm geometry follows the catalog sizes (the shoulders are 27 mm wider overall); the torso side stays 1.5 mm clear of
  the larger shoulder roll yoke (`L["boss"]` grows to keep the arm line). The serial robots' geometry is unchanged (the old torso rule still governs there).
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
| mass (spec estimate) | 40.6 kg | **44.9 kg** (budget 45) |
| ankle motors | X10-200 (pitch) + X8-120 (roll), 3.04 kg/leg | 2 x X8-120, 2.80 kg/leg, their centre 205 mm above the ground instead of 128 mm |
| worst ankle margin | pitch 37.1 N m -> **1.62x** | motor b 25.7 N m -> **1.67x**, motor a 23.6 N m -> 1.83x |
| knee | X10-200: 48.2 N m -> 1.24x (fail) | RH-25: 62.5 N m -> **1.73x** |
| shoulder pitch / roll, elbow | X6-60 / X6-60 / X4-36-L: 0.97x / 1.23x / 1.20x (fail) | X8-120 / X8-120 / X6-60: **1.87x / 2.58x / 2.27x** |
| failing joints | knees, ankle pitch, shoulders, elbows | **none** (lowest 1.67x, ankle motor b) |

History: first version (2026-12-16) 39.6 kg, knee X10-200 1.09x; then knee X12-320 1.52x (41.1 kg) with arms still
failing; now arms upgraded and knee RH-25.

Sim (`uv run sim/build.py humanoid_expressive_parallel_ankle`, `sim/checks.py`): PASS. 77 links, 76 joints, 26
actuators; with RH-25 knees and the arm upgrades it stands (0.7136 -> 0.7124 m, tilt 1.43 deg); ankle
tracking 0.5 deg pitch, 0.23 deg roll; knee tracking 19.5 deg; knee blocked by self-collision at 116.4 deg (serial:
114.1) and hip roll as in the serial robot. The build took ~38 min, almost all of
it CoACD collision decomposition (no cache, one core).

Workspace (+-25 roll x +-40 pitch): the loop closes everywhere (max |k/rho| 0.94), crank-rod angle 31.6..152.9 deg,
manipulability ratio <= 1.81; the pair holds >= 64.7 N m roll and >= 65.9 N m pitch anywhere (serial: 43 / 60).
No part interference: legs at the built pose, squat, swing, splay and all four pitch x roll corners; the whole
humanoid at the built pose, squat, arms_raised, t_pose, reach, hands_open, fist and pinch.

## Caveats
- Mass is at the budget: 44.9 of 45 kg. The arm upgrades add ~3.2 kg of actuators (and the sizing scales printed
  parts up to the estimate). Lighter arm links or a lighter head are where to win it back.
- The knee load rises with the 331 mm shank (the pose set fixes joint angles, so the same knee angle puts the knee
  further forward; a gait at equal pelvis height would flex it less). `squat_pick` (knee 90) leaves the CoP outside
  the soles on these legs and is not counted.
- The serial `humanoid_expressive` keeps its failing arms and knees; the upgrades are on the parallel-ankle robot only.
- CAD rods swing in their crank's plane only: exact for pitch, a few mm off at the foot end under roll. Collision
  checks at roll poses are therefore approximate for the rods.
- Geometry is hand-chosen (the paper's "engineered RSU"), not optimised. The paper's NSGA-II search over
  (a, b, psi, gamma, delta) is the next step; `rsu.crank_rod_bounds` is the parameterisation it needs.
- Envelope (limit-sweep) motor torques reach ~50 N m at the corners, above the X8-120's 43 N m rated; the realistic
  set is what sizing uses, as for every other joint.
- Sim drives are a serial equivalent with conservative limits; a closed-loop MJCF (equality constraints) is not built.
  On hardware the policy's ankle targets go through `rsu.Ankle.ik` to the two motors.
