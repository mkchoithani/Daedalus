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
- [x] Actuator swap after workstream C's verification: X10-200 at hip pitch/knee, X6-60 at ankle roll (user-approved 2026-12-14)
- [ ] (Wave 2, integration's call) compress the hip stack; real vendor STEP bodies once approved; URDF/MJCF

## Done
- Model: 25 parts (pelvis; per side hip yaw bracket, hip roll bracket, thigh, shank, ankle bracket, foot and 6 actuators), 12 revolute joints,
  build123d `RevoluteJoint`s with actuator cases fastened to the parent link by `RigidJoint`s. Built standing straight (all joints 0).
  Mechanism states `standing`, `squat` (hip −95, knee 130, ankle −35, soles stay flat), `swing` (left leg forward, right back),
  `splay` (roll/yaw at 30, ankle roll 25); configuration sequence `squat_cycle` (in the GLB as an animation).
- Dimensions: hip pitch axis 553 mm above the sole (thigh 200, shank 200, ankle pitch axis 153, ankle roll axis 55); hip roll axis 678;
  hip yaw axis 784; pelvis top 842 mm (= `height_mm`); legs 200 mm apart; foot 220 × 110 mm.
- Geometric stops (`cad model ranges`, swept a full turn): hip pitch ±115, knee −74/+137, ankle pitch ±72, ankle roll ±65,
  hip roll ±110, hip yaw clear. Limits written in the model and spec (left leg; right mirrors roll/yaw):
  hip yaw ±40, hip roll −25/+45, hip pitch −110/+30, knee 0/135, ankle pitch ±40, ankle roll ±25.
  At hip roll −10 (adduction) with the other leg as built, the two feet touch: a pose clash for the simulator's contacts, not a stop.
- Interference: none at standing, squat, swing, splay. The check was seen to fail on a real fault first (thigh/shank overlapped
  1,676 mm³ at the squat before the yoke strips were narrowed).
- Mass estimate: actuators 16.60 kg (catalog), printed parts 4.45 kg (PA12-CF at an effective 0.575 g/cm³), +10 % fasteners,
  bearings, wiring 2.10 kg → **≈ 23.2 kg** (was 25.6 kg with X12-320 / X4-36-L) (pelvis printed 1.73 kg is the biggest printed part).
- Snapshots (not committed; outside the repo): shared notes folder `biped-snapshots/`.

## Decisions
- **Actuators (revised 2026-12-14).** Hip pitch and knee: **X10-200** (200 N·m peak / 60 rated, 1.64 kg, Ø124 × 63.5),
  verified by workstream C; replaces the unverified X12-320 (2.37 kg). Hip yaw, hip roll, ankle pitch: **X8-120**
  (105 peak / 43 rated, 1.4 kg). Ankle roll: **X6-60** (60 peak / 20 rated, 0.82 kg, Ø80 × 67.5); replaces the X4-36-L, whose
  10.5 N·m rated torque was below the static need. Static check, one leg carrying this 23 kg robot (230 N), against rated torque:
  knee at 90° 230 × 0.2 = 46 N·m (60 rated: ×1.3; peak ×4.3); hip roll 230 × 0.1 = 23 (43: ×1.9); ankle pitch 230 × 0.11 = 25
  (43: ×1.7); ankle roll 230 × 0.055 = 13 (20: ×1.6). For a 40 kg humanoid the knee (80 N·m) and ankle roll (22 N·m) exceed
  rated torque but stay well under peak (×2.5, ×2.7): fine for walking duty cycles, to be confirmed by C's sizing engine.
- **Catalog dependency.** `myactuator-x10-200` and `myactuator-x6-60` exist only on `wave1/actuators`. On this branch alone
  `uv run spec/validate.py` reports them unknown; with C's catalog it passes. **Merge `wave1/actuators` before this branch.**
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
uv run spec/validate.py                            # OK once wave1/actuators' catalog is in
```
The GLB's nodes equal the spec's 25 part labels plus the root `daedalus_biped`; it carries the `squat_cycle` animation.
The spec was generated from the model's parameters (joint origins from the model's axes, printed grams from part volumes);
regenerate it by hand from `cad/templates/biped.py` if proportions change.
