# Wave 2 · H · Humanoid assembly (`wave2/humanoid`)

**Goal:** `cad/templates/humanoid.py`, a build123d humanoid that imports the biped legs (`cad/templates/biped.py`) and adds a
waist yaw, a torso with an electronics bay, two MyActuator arms with grippers and a head with a camera on a neck yaw/pitch;
its spec `spec/examples/humanoid.robot.json` (passing `uv run spec/validate.py`) and `portal/public/models/humanoid.glb`.
Target 1.2–1.4 m standing, 24–30 DoF.

## Next
- [x] `cad/templates/humanoid.py` builds (legs imported, waist, torso + electronics, arms, neck + head + camera)
- [x] Mechanism states (standing, squat, arms_raised, t_pose, reach) and `cad model interference` clean in each
- [x] Mass table and centre of mass over the support polygon (standing)
- [x] `spec/examples/humanoid.robot.json` generated (`--spec`), `uv run spec/validate.py` passes
- [x] `portal/public/models/humanoid.glb` exported, node names = spec labels
- [x] Snapshots front / side / three-quarter (+ squat, reach, arms raised) reviewed
- [x] `cad model ranges` on waist, elbow, shoulder roll, neck pitch, shoulder pitch; limits inside the stops
- [x] Final report
- [x] Rebuilt on `wave2/biped-rev` @ 7e3669e/1791f9c (biped.py checked out temporarily, not committed here): upper body
      over the set-back pelvis (x0 = −58.4), torso 300 mm, spec + GLB regenerated, interference, ranges, CoM redone
- [x] Face display (request 2026-12-14): head redesigned round a 4.3" screen; `display_face`, `display_panel`,
      `display_driver`, `face_bezel`; camera moved behind a brow slot; interference at neck limits; spec + GLB regenerated
- [x] Wave 3 contract merged (feat/portal-ui b660b70): `expressions.screen` for the face, `mimic` on coupled finger joints
- [x] Five-finger hands (request 2026-12-14): 6 drives per hand, PIP/DIP/IP as `mimic`, couplings in the CAD, poses
      hands_open / fist / pinch, interference, ranges, mass/CoM, spec + GLB; head split into a swappable module
- [x] Leg actuator upgrades (user-approved): merged wave2/biped-rev @ 2fad9f5 and feat/portal-ui 4f8cc3c; legs built with
      `biped_parts(actuators=HUMANOID_ACTUATORS)`; spec ids from `actuators_for()`; checks, spec and GLB redone
- [ ] If biped.py changes again: `cad run cad/templates/humanoid.py --spec`, re-export the GLB, re-run interference and
      `--mass` (the CAD follows the legs; the spec and GLB are generated files)

## Done
- **Model:** 62 parts, 29 joints in build123d (27 actuated DoF + 2 mimic finger slides): legs 12 (from `biped.biped_parts()`),
  waist yaw 1, per arm shoulder pitch / roll / yaw, elbow, wrist roll, gripper (one servo; front finger driven, back finger
  `gripper_mimic_<side>`), neck yaw + pitch. `free()` floating base. States `standing`, `squat`, `arms_raised`, `t_pose`, `reach`;
  sequences `squat_cycle`, `reach_cycle` (both in the GLB as animations).
- **Size (on biped rev 2):** 1279 mm tall (head top), 613 mm across the shoulders. Pelvis top 724 (biped), waist actuator,
  torso 793–1093 mm (300 tall, 391 wide, 160 deep), shoulder pitch axis 1048, elbow 758, wrist 578, fingertips ≈ 456,
  neck pitch 1127, head 1149–1279. The whole upper body stands on the waist axis at x = −58.4 (the pelvis centre).
- **Mass (estimate):** 36.1 kg = actuators 23.51 kg (catalog; legs 17.56, upper body 5.95) + printed PA12-CF 7.25 kg
  (0.575 g/cm³ of modelled volume, as the biped) + electronics/sensors 2.10 kg (assumed) + 10 % fasteners/bearings/wiring.
- **Centre of mass (standing, built pose):** (−41.4, 0.0, 581) mm. Support polygon (both feet) x −135…85, y −165…165 mm:
  CoM is 94 mm ahead of the heels and 126 mm behind the toes, centred laterally.
- (Wave 1 legs, superseded: 1352 mm, 36.8 kg, CoM (0.7, 0, 628) in x −80…140.)
- **Interference:** none at standing, squat, arms_raised, t_pose, reach, and at limit extremes (waist ±90 with an arm forward, elbows −120,
  shoulder roll 90 + elbow −120, neck pitch ±30 with yaw ±80, shoulder pitch +60/−180, wrist roll 150 + gripper open, legs squat).
  Pose clashes with the arms hanging (simulator contacts, not stops): hip roll 44, or hip roll 30 with yaw 30 (toes out),
  touches the front finger to the thigh/shank/knee (≤ 1.2 cm³); hip roll 30 alone, squat and swing are clean. The check was seen to fail on real overlaps:
  legs adducted (hip roll −25/+25: 12 pairs), and on Wave 1 legs hip roll +45 hit the hanging hand (no longer, arms are wider).
  On rev 2 it also caught a bug: the electronics were fastened to an unplaced copy and did not turn with the torso (battery
  vs torso at waist 45); fixed in `build()`.
- **Joint stops (`cad model ranges`, re-swept on rev 2 after the electronics fix):** waist yaw clear over a full turn with the arms hanging; shoulder pitch clear;
  shoulder roll −111/+91 (pose clash with the pelvis below −4 when hanging); shoulder yaw clear (with `L_UPPER` 260 the
  hanging forearm's elbow yoke met the torso bottom at ±14, so the upper arm went to 290 mm and the elbow below the torso); elbow clash with the shoulder yaw actuator at ±131;
  neck pitch −82/+82 (head meets torso at −57/+49). All limits sit inside these.
- **Caveat learned:** `cad model interference --pose` on a pose outside a joint's limits, or repeated on an unchanged build, can
  return a cached OK without measuring (`0.01 s`, `0 measured`). An early "waist clear to 90" was such a result; `ranges`
  showed the hanging forearm hit the pelvis corner at ±17. Fixed by placing the arm line outside the pelvis's largest plan
  radius (measured from the part), not by narrowing the limit.
- Snapshots (not committed): shared notes folder `humanoid-snapshots/` (robot_front, robot_side, three_quarter, squat,
  arms_raised, reach).

- **Face display (on feat/portal-ui bbae0ab, biped rev 2):** 66 parts. Head widened 120 → 130 mm (130 tall, 120 deep), edge
  radius 20 → 10 so the front is flat across a 110 × 110 mm bezel opening (10 mm rim). In it, flush with the head front, a
  printed `face_bezel` (3 mm, structure) with a screen window and an 80 × 12 mm camera slot above it. Behind the bezel the
  `display_panel` (4.3" 800 × 480 IPS TFT, outline 105.5 × 67.2 × 3 mm, 55 g assumed); in the window `display_face`, the visible
  area **95.04 × 53.86 mm** (Y × Z), a 0.8 mm slab whose front face is flat at x = 4.4 mm (2.2 mm behind the bezel face),
  normal +X, centre z ≈ 1201 in the built pose; `display_driver` board (12 × 80 × 60 mm, 30 g) behind the panel. The depth
  camera (`camera_head`, D435-class 90 × 25 × 25) moved from the head front into the head behind the brow slot, above the
  screen. Mass 36.2 kg, CoM (−41.4, 0, 583) mm, height unchanged at 1279.
  Checks: interference clean at standing and neck pitch ±30 × yaw ±80 (all four corners), plus reach, arms raised, squat,
  T-pose; neck pitch stops unchanged (head meets torso at −57/+49); `inspect display_face` gives 0.8 × 95.04 × 53.86 mm.
  Snapshots `head_front.png`, `head_xray.png`, `three_quarter_front.png` in the shared notes folder.

- **Five-finger hands (both sides):** grippers replaced. Per hand: hollow printed palm 78 × 32 × 88 mm (width × thickness ×
  length) on the wrist roll, palm side facing the body, index forward; four fingers (index 38/23/18, middle 41/26/19, ring
  38/24/18, little 30/19/16 mm axis-to-axis, 16 × 16 mm section, little 14) and a thumb (metacarpal 25, proximal 34, distal 27)
  on a vertical opposition axis just ahead of the index edge, 48 mm below the palm top. Hand length ≈ 190 mm (adult ≈ 190).
  **6 actuators per hand**, all inside the palm: one MCP drive per finger (`actuator_finger_<f>_mcp_<side>`), thumb rotation
  and thumb MCP; proxies of a micro serial-bus servo (SCS0009 class, 23.2 × 12.1 × 25.25 mm, 13.4 g, ≈ 0.23 N·m), no
  catalog id (neither `feat/portal-ui` nor `wave2/sizing` has a hand actuator yet). 14 joints per hand: MCP/PIP/DIP × 4,
  thumb rotation/MCP/IP; PIP (×1.0), DIP (×0.75) and thumb IP (×1.0) carry `mimic` to their drive and are `gear_pair`
  couplings in the CAD (`curl_<finger>_<side>`, `curl_thumb_<side>`). Built pose = relaxed half-curl (MCP 25, PIP 30,
  DIP 20 deg); + flexes / opposes. Limits (relative): MCP −35/+60 (little +45), PIP −30/+60, DIP −20/+60, thumb rotation
  −40/+50, thumb MCP −20/+50, IP −15/+50. Labels: `palm_<side>`, `finger_<f>_{proximal,middle,distal}_<side>`,
  `finger_thumb_{metacarpal,proximal,distal}_<side>` (layer `gripper`), hand servos on `actuators`.
  **DoF:** 37 actuated (legs 12, waist 1, arms 2 × 5, hands 2 × 6, neck 2), 101 joints in the spec, 102 parts.
  **Poses:** `hands_open` (curl −25, thumb −40/−15), `fist` (curl 60, little 45, thumb 0/45: thumb 4 mm over the fingers),
  `pinch` (index 20, others 45, thumb 30/0: index and thumb tips 2.1 mm apart, measured); sequence `grasp_cycle`.
  **Checks:** interference clean at standing, hands_open, fist, pinch, squat, arms_raised, t_pose, reach, waist ±89/60,
  neck ±29/±79, elbows −120, shoulder yaw −90/+45 with wrist 150, hip yaw ±30. The little finger's tip met its palm at
  curl 55 → its MCP limit is +45. `ranges`: index MCP stop +69 (distal meets palm at +60 alone), thumb rotation −134/+66.
  Pose clashes left to the simulator: thumb at full opposition and curl with the index fully curled; and the hanging
  hand vs the leg from hip roll 15° (10° clean), since the half-curled fingers point at the knee.
  **Arm proportions:** `L_FOREARM` 180 → 140 so the longer hand hangs at a human-like height (elbow → palm 186 mm,
  fingertips ≈ 380 mm above the floor); reach 668 mm; `payload_kg` 1.0 → 0.5 (four 0.23 N·m finger drives give
  roughly 20 N of grip).
  **Mass:** 36.2 kg (hands ≈ 176 g each: 96 g printed + 80 g servos, ≈ +75 g per hand over the gripper; the shorter
  forearm takes about as much off). CoM (−41.3, 0, 583) mm, unchanged within 1 mm.
  **Head module interface:** `screen_head()` is now its own function, called through `HEAD_MODULE`; `neck_interface(L)`
  gives the mount (parent `neck_bracket`, joint `neck_pitch` axis +Y at (x0, 0, 1127), yoke gap 47.2 mm, keep above the
  neck bracket disc). The expressive head (wave3/expressive-head) can mount there.
  Snapshots `hand_standing/fist/pinch/hands_open.png`, `three_quarter_front.png` in the shared notes folder.

- **Leg actuator upgrades (biped rev 3, 2fad9f5):** hip roll RH-25, ankle pitch X10-200, ankle roll X8-120 (hip yaw, hip
  pitch, knee stay X10-200), passed through `LEG_OVERRIDES = legs.HUMANOID_ACTUATORS`; `LEG_ACT = legs.actuators_for(...)`
  feeds the spec's leg joint/part actuator ids and the mass table. Result: 1309 mm tall (pelvis top 724 → 754), waist axis /
  pelvis centre x = −84.4 (was −58.4), shoulders 571 mm, 37 DoF, 102 parts.
  **Mass:** 39.9 kg (actuators 26.76 kg, +3.2 kg over rev 2; printed 7.36, electronics/sensors 2.19, +10 %): the ask said
  "about +1.6 kg", the legs session's own actuator total is +3.2 kg, which is what the catalog gives.
  **CoM (standing):** (−55.9, 0, 586) mm; support box x −135…85, y ±165: 79 mm ahead of the heels, 141 mm behind the toes.
  **Checks:** interference clean at standing, hands_open, fist, pinch, squat, arms_raised, t_pose, reach, swing, waist −89,
  neck ±29/±79, elbows −120, shoulder yaw/wrist extremes, ankles ±40 pitch / ±25 roll, hip roll 10/12/15, toes out ≤ 25.
  Pose clashes with the arms hanging (simulator contacts, not stops): waist yaw beyond ±27 (`ranges`: fingertips meet the
  shanks; the waist itself is clear over a full turn), hip yaw ±30 both toes out (thumb tip vs thigh, 14 mm³). Cause: the
  pelvis/waist axis moved 26 mm back while the hips and feet stayed at x = 0, so the legs sit 84 mm ahead of the waist axis
  and the hanging hands sweep into them. A possible fix (not done, it changes the layout): sit the waist actuator and torso
  at the pelvis's front edge (x ≈ −44) instead of its centre; that also brings the CoM forward towards the feet's centre.

## Decisions
- **Legs imported, not copied.** `import biped as legs; legs.biped_parts()` builds pelvis + legs with their joints; the upper body
  is placed from the pelvis *as built* (top and half-width measured from the part), so `wave2/biped-rev` flows through. Leg joint
  records for the spec are read from the build123d joints (axis, limits) and `legs.ACTUATOR`.
- **New arms, not the bimanual arm scaled.** The bimanual arm uses 3 kg·cm hobby servos (≤ 2.9 N·m peak); a 1.35 m humanoid arm
  holding 1 kg at 0.56 m needs ≈ 10 N·m at the shoulder. Arms are MyActuator joints laid out like the biped (case on the parent
  link, child yoke/cradle on the output, 1 mm running gap). Sizing (static, arm horizontal, 1 kg payload at 562 mm reach, arm
  below the shoulder 2.22 kg): shoulder pitch ≈ 9.9 N·m ×1.5 = 14.8 < X6-60 rated 20 (60 peak) → **X6-60** for shoulder pitch and
  roll; elbow (forearm + hand 0.44 kg) ≈ 3.5 N·m ×1.5 = 5.3 < X4-36-L rated 10.5 → **X4-36-L** for elbow and shoulder yaw;
  wrist roll **Feetech STS3250**; gripper **servo-30kgcm**.
- **Waist yaw X6-60** (60 N·m peak; yaw carries inertia only, the bending load goes through its cross-roller bearing).
  **Neck yaw/pitch STS3250** (head + camera 0.23 kg, ≈ 0.1 N·m). Neck yaw servo hangs inside the torso top to save 45 mm height.
- **Arm line from the pelvis:** shoulder roll axis at y = ±241 mm, chosen so the hanging forearm stays 6 mm outside the pelvis's largest
  plan radius about the waist axis (193 mm on rev 2, sampled from its edges), so the waist turns a full circle with the arms
  down; torso width follows (391 mm). `TORSO_H` 260 → 300 when the pelvis top dropped 837 → 724, to stay near 1.3 m;
  `L_UPPER` 260 → 290 so the elbow sits below the torso (shoulder yaw free with the arm hanging). Reach 592 mm: shoulder
  pitch ≈ 10.7 N·m static with 1 kg at full reach, ×1.5 = 16 < X6-60 rated 20.
- **Signs:** right-hand rule about +X/+Y/+Z for every joint (consistent with the biped): shoulder pitch − raises the arm forward,
  elbow − flexes, neck pitch + looks down; roll + moves the hand to +Y; right side mirrors roll/yaw limits (shoulder roll, shoulder
  yaw, wrist roll).
- **Limits (left):** waist ±90, shoulder pitch −180/+60, shoulder roll 0/90 (no adduction with the arm hanging: the forearm meets the
  pelvis at −4), shoulder yaw ±90, elbow −120/0, wrist roll ±150, gripper 0–20 mm per finger, neck yaw ±80, neck pitch ±30.
- **Electronics bay** (proxy boxes, `electronics` layer, colour `#6E7F73`): battery 90×150×60 1.40 kg (48 V 5 Ah assumed),
  driver/power-CAN board 0.25 kg, compute (Jetson-class) 0.35 kg, stacked low in the torso. **Sensors** (`#B89A6A`): IMU in the
  torso, depth camera 90×25×25 mm 75 g on the head front.
- **Spec is generated:** `cad run cad/templates/humanoid.py --spec` writes the whole file (parts, joints, estimates, explode
  dirs, CoM in the description). Each actuator has a `<joint>_mount` fixed joint to its parent, as the biped spec does.

## Open questions
- The committed spec and GLB are built from `wave2/biped-rev`'s biped.py, which this branch does not contain (H must not edit
  biped.py). Merge biped-rev before or with this branch; with Wave 1's biped.py the CAD still builds (1.35 m, verified earlier)
  but the spec/GLB would need regenerating.
- Adduction of a hanging arm, and full hip abduction with the arm hanging, are pose clashes left to the simulator's contacts.
- Torso is 391 mm wide (shoulders 613 mm) on a 1.28 m robot because the hanging arms clear the 368 mm rev-2 pelvis at any
  waist angle. Alternatives: a narrower/rounder pelvis in biped.py, or arms closer with a waist limit of about ±15° when
  the arms hang (integration's call).
- Hand actuators have no catalog id: add a micro serial-bus servo (SCS0009 class) or micro linear actuator to the catalog,
  then set `HAND_SERVO["id"]` and regenerate the spec. The 0.23 N·m class is a guess for a light hand; size it in C.
- `mimic` covers the coupled finger joints; the sim export should turn them into MJCF equality / URDF mimic.
- No vendor STEP bodies; all actuators are proxies.
- Display module dimensions are the common 4.3" 800 × 480 size class (active 95.04 × 53.86, outline 105.5 × 67.2 × 3 mm), not a
  specific vendor part: confirm against the chosen panel's datasheet (and its interface: 40-pin RGB, MIPI DSI or HDMI via the
  driver board) before printing the bezel. A round 4" panel was the alternative; landscape 15:9 fits the 130 mm head and leaves
  room for the camera brow.

## How to verify
```bash
cad run cad/templates/humanoid.py                    # 62 parts, 29 joints, 2 sequences, 1279 mm tall (biped rev 2)
cad model interference <id> --pose standing --pose squat --pose arms_raised --pose t_pose --pose reach   # OK
cad run cad/templates/humanoid.py --mass             # mass table, CoM, support box
cad run cad/templates/humanoid.py --spec             # regenerates spec/examples/humanoid.robot.json
uv run spec/validate.py                              # OK
cad model export <id> portal/public/models/humanoid.glb
```
