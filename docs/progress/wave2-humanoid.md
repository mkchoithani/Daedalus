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
- [ ] When `wave2/biped-rev` merges: rerun `cad run cad/templates/humanoid.py --spec`, re-export the GLB, re-run
      interference and `--mass` (the CAD follows the legs automatically; the spec and GLB are generated files)

## Done
- **Model:** 62 parts, 29 joints in build123d (27 actuated DoF + 2 mimic finger slides): legs 12 (from `biped.biped_parts()`),
  waist yaw 1, per arm shoulder pitch / roll / yaw, elbow, wrist roll, gripper (one servo; front finger driven, back finger
  `gripper_mimic_<side>`), neck yaw + pitch. `free()` floating base. States `standing`, `squat`, `arms_raised`, `t_pose`, `reach`;
  sequences `squat_cycle`, `reach_cycle` (both in the GLB as animations).
- **Size:** 1352 mm tall (head top), 569 mm across the shoulders, 220 mm deep (feet). Pelvis top 837 (biped), waist actuator,
  torso 905–1166 mm, shoulder pitch axis 1120, elbow 860, wrist 680, fingertips 558, neck pitch 1200, head 1221–1352.
- **Mass (estimate):** 36.8 kg = actuators 24.55 kg (catalog; legs 18.6, upper body 5.95) + printed PA12-CF 6.82 kg
  (0.575 g/cm³ of modelled volume, as the biped) + electronics/sensors 2.10 kg (assumed) + 10 % fasteners/bearings/wiring.
- **Centre of mass (standing, built pose):** (0.7, 0.0, 628) mm. Support polygon (both feet) x −80…140, y −155…155 mm:
  CoM is 81 mm ahead of the heels and 139 mm behind the toes, centred laterally.
- **Interference:** none at standing, squat, arms_raised, t_pose, reach, and at limit extremes (waist ±90 with an arm forward, elbows −120,
  shoulder roll 90 + elbow −120, neck pitch ±30 with yaw ±80, shoulder pitch +60/−180, wrist roll 150 + gripper open, legs squat).
  The check was seen to fail on real overlaps: legs adducted (hip roll −25/+25: 12 pairs) and hip roll +45 with the arm hanging
  (thigh vs fingers / wrist): that is a pose clash, not a stop.
- **Joint stops (`cad model ranges`):** waist yaw clear over a full turn with the arms hanging; shoulder pitch clear;
  shoulder roll −111/+91 (pose clash with the pelvis below −4 when hanging); elbow clash with the shoulder yaw actuator at ±131;
  neck pitch −82/+82 (head meets torso at −57/+49). All limits sit inside these.
- **Caveat learned:** `cad model interference --pose` on a pose outside a joint's limits, or repeated on an unchanged build, can
  return a cached OK without measuring (`0.01 s`, `0 measured`). An early "waist clear to 90" was such a result; `ranges`
  showed the hanging forearm hit the pelvis corner at ±17. Fixed by placing the arm line outside the pelvis's largest plan
  radius (measured from the part), not by narrowing the limit.
- Snapshots (not committed): shared notes folder `humanoid-snapshots/` (robot_front, robot_side, three_quarter, squat,
  arms_raised, reach).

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
- **Arm line from the pelvis:** shoulder roll axis at y = ±219 mm, chosen so the hanging forearm stays 6 mm outside the pelvis's largest
  plan radius (171 mm, sampled from its edges), so the waist turns a full circle with the arms down; torso width follows (347 mm).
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
- `wave2/biped-rev` was not on origin when this was built; the legs are the Wave 1 ones (X12-320 at hip pitch/knee, unverified
  in the catalog). Regenerate spec + GLB after it merges (checklist above).
- Adduction of a hanging arm, and full hip abduction with the arm hanging, are pose clashes left to the simulator's contacts.
- Torso is 347 mm wide (shoulders 569 mm) because the arms are placed outside the 320 mm biped pelvis; a narrower pelvis in the biped (or arms in
  front of the hip line) would give a more human shoulder width.
- Gripper mimic: the spec has no mimic field; `gripper_mimic_<side>` is a plain prismatic joint with no actuator (the description
  says it follows `gripper_<side>`). The sim export (S) should couple them.
- No vendor STEP bodies; all actuators are proxies.

## How to verify
```bash
cad run cad/templates/humanoid.py                    # 62 parts, 29 joints, 2 sequences, 1352 mm tall
cad model interference <id> --pose standing --pose squat --pose arms_raised --pose t_pose --pose reach   # OK
cad run cad/templates/humanoid.py --mass             # mass table, CoM, support box
cad run cad/templates/humanoid.py --spec             # regenerates spec/examples/humanoid.robot.json
uv run spec/validate.py                              # OK
cad model export <id> portal/public/models/humanoid.glb
```
