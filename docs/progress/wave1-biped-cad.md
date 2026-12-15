# Wave 1 · B · Legs CAD (`wave1/biped-cad`)

**Goal:** a parametric build123d pelvis + two 6-joint legs (`cad/templates/biped.py`), its robot spec
(`spec/examples/biped.robot.json`) and a labelled GLB (`portal/public/models/biped.glb`).

## Wave 2 · B2 · Legs revision (`wave2/biped-rev`)

Brief (from integration, 2026-12-14): verified actuators, lower the hip, explode directions, re-run every check, spec 0.2.

### Next
- [x] Merge `origin/feat/portal-ui` (spec 0.2, commit 355784e); conflict in `biped.robot.json` resolved by regenerating it
- [x] Actuators: X10-200 at hip pitch and knee, X6-60 at ankle roll (user-approved); X8-120 joints re-checked (below)
- [x] Lower the hip: spherical hip, stack 289 → 184 mm (pelvis top 842 → 737 mm)
- [x] `explode_dir` + `explode_mm` on every part (`EXPLODE` / `explode()` in `biped.py`)
- [x] Interference (4 poses + 3 extra), joint stops, mass + `estimates`, validate, GLB
- [x] Hip roll and hip yaw → X10-200, stance widened (user decision, 2026-12-14; see "Revision 2")
- [x] Knee: no change needed. On C's realistic pose set (wave2/sizing @220a4f4) the knee needs 15.6 N·m (×3.9 rated on the X10-200).
  The ×1.39 below is the limit-sweep envelope, which includes far-from-walking poses (one-leg stance with the knee at 135°).

### Revision 2 (user, 2026-12-14): X10-200 at hip roll and yaw, wider stance
Supersedes the numbers below where they differ.
- **Actuators:** hip yaw, hip roll, hip pitch, knee: X10-200; ankle pitch: X8-120; ankle roll: X6-60.
- **Stance:** `HIP_Y` 100 → 110 mm (legs 220 mm apart); the pelvis is 368 mm wide (was 320).
- **Hip:** the roll actuator moved back by `HIP_ROLL_SETBACK` = 8 mm (`X_HIP_ROLL` = −116.75, `X_HIP_YAW` = −58.4).
  Without the setback the thigh met the roll bracket's lower bridge at +28° hip extension. The yaw bracket's cradle now
  spans the wider roll actuator. Heights: hip pitch/roll 553, hip yaw 685, pelvis top **724 mm**.
- **Interference:** clean at standing, squat, swing, splay (toes out 30°), one foot in 30°, in 30°/15°, and both hips
  extended +30°. Both feet turned in 30° at once touches toe to toe (563 mm³): a pose clash for the simulator.
- **Joint stops:** hip pitch −111/+32, knee −74/+137, ankle pitch ±72, ankle roll ±65, hip roll ±94, yaw clear. All
  limits lie inside.
- **Mass:** actuators 17.6 + printed 4.8 + 10 % 2.2 = **24.5 kg**; standing CoM x = −34 mm (foot centre −25), z = 436 mm.
- **Sizing (C's engine, 3f6669d, rated, target 1.5):** hip yaw 35 N·m → ×1.70 pass; hip roll 37 → ×1.63 pass; hip pitch
  34 → ×1.77 pass; **knee 43 → ×1.39 fail** (peak ×4.6); ankle pitch 19 → ×2.21 pass; ankle roll 9.9 → ×2.02 pass.
- `uv run spec/validate.py` OK; GLB re-exported (nodes = labels + root); snapshots refreshed in `biped-snapshots/`.
- API: added `HIP_ROLL_SETBACK`; nothing renamed.
- **Realistic pose set** (C, wave2/sizing @220a4f4, run on 1938548: X8-120 hip roll/yaw, 23.5 kg). Standing, squats at
  60°/90°, single-leg stance, gait keyframes, body leaning to balance: every joint passes on rated torque. Hip roll is the
  tightest at 27.1 N·m (×1.59 on the X8-120, ≈ ×2.2 on the X10-200 now). The X10-200 hip upgrade was decided on the
  envelope numbers; on realistic poses it is extra margin (+1 kg).
- **Decision (user, 2026-12-14):** keep the X10-200 at hip roll and yaw for the extra margin.
- **Downstream importers:** `wave2/humanoid` (H) and the planned `wave3/biped-arms` import `biped_parts()` and rely on the pelvis
  geometry (top z = 724, centre x = `X_HIP_YAW`, 160 × 368 mm). Keep both stable; note any change here and tell integration.


### Revision 3 (integration, 2026-12-14): per-joint actuator overrides for the humanoid
- **API:** `biped_parts(actuators=None)` takes joint → catalog id overrides, e.g.
  `biped_parts(actuators=HUMANOID_ACTUATORS)`; joints not named keep `ACTUATOR`. `actuators_for(overrides)` returns the
  full joint → id map (use it for spec `actuator` ids instead of `ACTUATOR`). `geometry(overrides)` returns every derived
  height/offset (`Z_ANKLE_ROLL`, `Z_ANKLE`, `Z_KNEE`, `Z_HIP`, `X_HIP_ROLL`, `Z_YAW_ARM`, `Z_HIP_YAW`, `X_HIP_YAW`,
  `PELVIS_TOP`, `r(joint)`, `len(joint)`); `leg(side, g)` and `pelvis_part(cuts, g)` take it. `biped_assembly(overrides)`
  builds the posed assembly. New: `HUMANOID_ACTUATORS` = hip roll RH-25, ankle pitch X10-200, ankle roll X8-120, and a
  check model `biped_humanoid_legs` (no spec or GLB of its own). Module constants (`Z_HIP`, `PELVIS_TOP`, ...) still
  describe the default legs only. No labels or joint names changed.
- **Catalog read from file:** `CATALOG` now loads diameter and length for every entry of `actuators/catalog.json`, so
  any catalog id works.
- **Yaw axis rule:** a hip roll actuator longer than the default moves the yaw axis back by 1.5× the extra half-length,
  so the rear overhang (and toes-out clearance) stays as built. With the default actuators the shift is 0.
- **Default legs unchanged:** the re-exported `biped.glb` is byte-identical to the committed one; spec unchanged.
- **Humanoid legs** (`biped_humanoid_legs`): ankle roll axis 63, ankle pitch 183, knee 383, hip 583, hip yaw 702.6,
  pelvis top **754.4 mm** (+30 mm: the bigger ankle actuators raise the leg; thigh and shank lengths are fixed).
  `X_HIP_ROLL` −129.75, `X_HIP_YAW` (pelvis centre) **−84.4** (was −58.4). Pelvis width unchanged (368 mm; yaw actuator
  unchanged). Leg actuators 20.76 kg (+3.2 kg over the default 17.56 kg).
- **Checks (humanoid legs):** interference clean at standing, squat, swing, splay, toes out 30° on both legs, one foot
  in 30°, both hips extended +30°, and ankles at ±40° pitch with ±25° roll. Before the yaw-axis rule, toes out 30° on both
  legs grazed the two rear roll brackets (3 mm³).
- **Joint stops (humanoid legs):** hip pitch −111/+35, knee −74/+137, ankle pitch ±74, ankle roll ±99, hip roll ±94, yaw
  clear: every limit lies inside. Torque sizing of the humanoid is workstream C's.

### What changed
- **Spherical hip.** The hip roll actuator (axis X) now sits *behind* the hip pitch actuator at the pitch axis's height
  (`X_HIP_ROLL` = −115 mm), so the roll and pitch axes cross at (0, ±100, 553). The roll bracket is a yoke fore and aft of
  the roll actuator with a bridge underneath and a saddle forward over the pitch actuator. The yaw actuator is tucked into
  the pelvis right above, its axis at `X_HIP_YAW` = −57.5 mm (over the middle of the hip, not through the crossing: with it at
  x = 0, toes-out 30° swung the two rear roll actuators into each other). The yaw bracket is a disc on the yaw output with
  an arm back to a cradle over the roll actuator; its underside clears the pitch saddle's roll sweep (`ROLL_SWEEP`).
  Hip pitch → pelvis top: 289 → 184 mm. Heights: hip pitch/roll 553, hip yaw 679, pelvis top 737 mm.
- **Foot** re-centred under the centre of mass: `FOOT_X` 30 → −25 mm (standing CoM x = −31 mm, z = 430 mm).
- **Hip yaw limits** ±40 → ±30 (leg-to-leg clearance with toes in or out; a 30° pose is checked clean).
- **Spec 0.2:** `summary`, `estimates`, `drives` on each actuator, `explode_dir`/`explode_mm` on each part.
- **Public API kept for the humanoid workstream (H):** `biped()`, `biped_parts()`, `leg(side)`, `pelvis_part()`, `CHAIN`,
  `limits()`, `ACTUATOR`, `LIMITS`, all part labels and joint names: **no renames**. Added: `EXPLODE`, `explode(key, side)`,
  `X_HIP_ROLL`, `X_HIP_YAW`, `Z_YAW_ARM`, `THIGH_DISC`, `ROLL_SWEEP`. Removed: `CRADLE_H`. `Z_HIP_ROLL` now equals `Z_HIP`.
  The pelvis is centred on x = `X_HIP_YAW` (a torso should sit over it).

### Checks (2026-12-14)
- Interference: clean at standing, squat, swing, splay (toes out 30°, roll 30°, ankle roll 25°), toes-in 30°, and both hips
  extended +30°. Both hips adducted −25° at once crosses the legs (thighs/shanks share volume): a leg-to-leg pose clash
  for the simulator's contacts, as in Wave 1 (one hip adducting −12° already brings a foot to the other ankle).
- Joint stops (`cad model ranges`): hip pitch −111/+33, knee −74/+137, ankle pitch ±72, ankle roll ±65, hip roll ±102, yaw
  clear. All limits lie inside (hip pitch −110/+30, knee 0/135, ankle pitch ±40, ankle roll ±25, hip roll −25/+45, yaw ±30).
- Mass: actuators 16.6 kg + printed 4.8 kg + 10 % 2.1 kg = **23.5 kg** (`estimates.total_mass_kg`).
- `uv run spec/validate.py`: OK (arm, bimanual, biped, catalog). GLB: 25 nodes = spec labels + root `daedalus_biped`.
- Snapshots (shared notes folder, `biped-snapshots/`): front, side, three-quarter, back three-quarter, squat, swing, exploded.

### Sizing (workstream C's balance-aware engine, commit 3f6669d on `wave1/actuators`, not yet on `feat/portal-ui`)
Rated torque, margin target 1.5, 40 000 poses, single support with the CoM over the sole:

| joint | needs N·m | actuator | rated | margin | |
|---|---|---|---|---|---|
| hip yaw | 33–35 | X8-120 | 43 | 1.23–1.31 | fail |
| hip roll | 34 | X8-120 | 43 | 1.27 | fail |
| hip pitch | 28–32 | X10-200 | 60 | 1.89–2.17 | pass |
| knee | 42 | X10-200 | 60 | 1.43–1.44 | just under (peak ×4.8) |
| ankle pitch | 19 | X8-120 | 43 | 2.24 | pass |
| ankle roll | 9.7 | X6-60 | 20 | 2.07 | pass |

(`feat/portal-ui`'s older engine, without the balance filter, gives ankle loads of ~95 N·m, which are not physical.)
Options, not taken without a decision: X10-200 at hip roll and yaw (rated 60 → ×1.7–1.8, +1.0 kg). The Ø124 actuators
bring back the toes-out clash, so the stance would widen (`HIP_Y` 100 → ~110 mm, pelvis ~+40 mm). The knee could go to the
RH-25 (rated 108, +0.8 kg each, Ø110 × 89.5) or stay on the X10-200 at 1.43, which is fine for walking duty.

## Wave 1 (history)

### Next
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
