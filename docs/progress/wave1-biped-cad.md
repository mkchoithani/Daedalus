# Wave 1 · B · Legs CAD (`wave1/biped-cad`)

**Goal:** a parametric build123d pelvis + two 6-joint legs (`cad/templates/biped.py`), its robot spec
(`spec/examples/biped.robot.json`) and a labelled GLB (`portal/public/models/biped.glb`).

## Next
- [x] `cad/templates/biped.py`: pelvis, two legs (hip yaw, hip roll, hip pitch, knee, ankle pitch, ankle roll), feet, proxy actuators
- [x] build123d joints; `cad model ranges`; limits set inside the geometric stops
- [x] `cad model interference` at standing, squat, swing, splay; snapshots front / side / three-quarter / squat / swing
- [x] Mass estimate (catalog actuators + parts)
- [x] `spec/examples/biped.robot.json`, passing `uv run spec/validate.py`
- [x] Export `portal/public/models/biped.glb` (node names = spec labels)
- [x] Final report
- [ ] (Wave 2, integration's call) compress the hip stack; real vendor STEP bodies once approved; URDF/MJCF

## Done
- Model: 25 parts (pelvis; per side hip yaw bracket, hip roll bracket, thigh, shank, ankle bracket, foot and 6 actuators), 12 revolute joints,
  build123d `RevoluteJoint`s with actuator cases fastened to the parent link by `RigidJoint`s. Built standing straight (all joints 0).
  Mechanism states `standing`, `squat` (hip −95, knee 130, ankle −35, soles stay flat), `swing` (left leg forward, right back),
  `splay` (roll/yaw at 30, ankle roll 25); configuration sequence `squat_cycle` (in the GLB as an animation).
- Dimensions: hip pitch axis 548 mm above the sole (thigh 210, shank 210, ankle pitch axis 128); hip roll axis 673; hip yaw axis 779;
  pelvis top 837 mm (= `height_mm`); legs 200 mm apart; foot 220 × 110 mm.
- Geometric stops (`cad model ranges`, swept a full turn): hip pitch ±115, knee −74/+137, ankle pitch ±72, ankle roll ±64,
  hip roll ±106, hip yaw clear. Limits written in the model and spec (left leg; right mirrors roll/yaw):
  hip yaw ±40, hip roll −25/+45, hip pitch −110/+30, knee 0/135, ankle pitch ±40, ankle roll ±25.
  At hip roll −10 (adduction) with the other leg as built, the two feet touch: a pose clash for the simulator's contacts, not a stop.
- Interference: none at standing, squat, swing, splay. The check was seen to fail on a real fault first (thigh/shank overlapped
  1,676 mm³ at the squat before the yoke strips were narrowed).
- Mass estimate: actuators 18.60 kg (catalog), printed parts 4.71 kg (PA12-CF at an effective 0.575 g/cm³), +10 % fasteners,
  bearings, wiring 2.33 kg → **≈ 25.6 kg** (pelvis printed 1.73 kg is the biggest printed part).
- Snapshots (not committed; outside the repo): shared notes folder `biped-snapshots/`.

## Decisions
- **Actuators.** Hip pitch and knee: X12-320 (320 N·m peak, 2.37 kg). Hip yaw, hip roll, ankle pitch: X8-120 (110 N·m, 1.4 kg).
  Ankle roll: X4-36-L (34 N·m, 0.36 kg) instead of the suggested X8-120, to save 1 kg of distal mass per foot and fit under
  the ankle pitch actuator. Rough statics for a 40 kg humanoid on one leg (400 N): knee at 90° ≈ 400 N × 0.2 m = 80 N·m
  (×1.5 = 120 < 320); hip roll ≈ 400 N × 0.1 m = 40 N·m (60 < 110); ankle pitch ≈ 400 N × 0.11 m (toe) = 44 N·m (66 < 110);
  ankle roll ≈ 400 N × 0.055 m (half foot width) = 22 N·m (33 ≈ 34: tight; fine for this 25 kg legs-only robot, 21 N·m).
  X12-320 vs RH-25: same mass class; X12-320 has twice the peak torque and backdrivability (planetary), RH-25 is
  longer. X12-320 is overkill for the legs alone but leaves room for the full humanoid. The sizing engine (C) should confirm.
- **Joint layout.** Each actuator's case is bolted to the parent link; the child is a U-yoke (two plates) straddling the
  actuator's faces with 1 mm running clearance, so no part crosses an axis. Order hip yaw → roll → pitch (serial, not
  intersecting), ankle pitch above ankle roll (serial, 85.5 mm apart).
- **Signs:** pitch about +Y (knee + flexes, hip − swings the leg forward, ankle − lifts the toe); roll about +X (+ moves the
  foot to +Y, so left + is abduction); yaw about +Z. Right leg's roll/yaw limits mirror the left's.
- **Spec conventions** follow `arm.robot.json`: joint origins are world positions in the as-built pose; each actuator has a
  `fixed` `<joint>_<side>_mount` joint to its parent link. `height_mm` = pelvis top (no torso yet).
- **Colours:** brackets and pelvis `#1C2429` (layer structure), thigh/shank/feet `#DCE6EA` (layer links), actuators `#2BA9BF`.
- **Materials:** all structure printed PA12-CF in the estimate; hip and ankle brackets are simple enough to machine in 6061
  later (≈ +0.4 kg each pair at 2.7 g/cm³ solid).
- RoboParty: no files consulted or committed; proportions are our own (hip pitch height ~0.55 m, small-humanoid class).

## Open questions
- The hip stack is tall (hip pitch → pelvis top 289 mm) because the three hip actuators are stacked serially with their
  own brackets. Wave 2 could tuck the yaw actuator inside the pelvis and put roll/pitch closer (e.g. roll actuator
  behind the pitch axis). Contract unaffected.
- Spec has no field for an estimated total mass or for "floating base"; the CAD declares `free()` on the assembly. Suggest
  `requirements.mass_estimate_kg` or a top-level `estimates` block (integration's call).
- Whether `height_mm` for a legs-only biped means pelvis top (used here) or hip height.
- Vendor STEP bodies for the MyActuator parts need the user's approval to download; proxies are used throughout.

## How to verify
```bash
cad run cad/templates/biped.py                     # 25 parts, 12 joints, 1 sequence
cad model interference <id> --pose standing --pose squat --pose swing --pose splay   # OK
cad model ranges <id>                              # ~3 min; stops listed above
uv run spec/validate.py                            # OK
```
The GLB's nodes equal the spec's 25 part labels plus the root `daedalus_biped`; it carries the `squat_cycle` animation.
The spec was generated from the model's parameters (joint origins from the model's axes, printed grams from part volumes);
regenerate it by hand from `cad/templates/biped.py` if proportions change.
