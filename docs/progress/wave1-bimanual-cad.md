# Wave 1 · A · Two-arm CAD (`wave1/bimanual-cad`)

## Goal

A parametric build123d model of two mirrored 5-joint arms (shoulder yaw, shoulder pitch, elbow pitch, wrist pitch, wrist roll) with 2-finger grippers on a printed torso mount; its robot spec (`spec/examples/bimanual.robot.json`); and its GLB for the portal (`portal/public/models/bimanual.glb`), with GLB node names equal to spec labels.

## Next

- [x] Read contracts (`docs/architecture.md`, `spec/robot-spec.schema.json`, `spec/examples/arm.robot.json`, `cad/arm.py`)
- [x] `cad/templates/bimanual.py` builds (`cad run cad/templates/bimanual.py`): 27 parts, 421 × 364 × 350 mm
- [x] `spec/examples/bimanual.robot.json` written (27 parts, 26 joints); validates against the catalog on `wave1/actuators` (on this branch alone it fails until that catalog is merged: see Open questions)
- [x] `portal/public/models/bimanual.glb` exported (50 KB); node names == spec labels (plus the root `daedalus_bimanual`, as in `arm.glb`)
- [x] `cad model interference` clean in the demo pose
- [x] Snapshots (iso three-quarter, robot front from +X, side hidden-line) reviewed
- [x] Final report
- [x] `explode_dir` on every part (each arm explodes along its length); spec revalidated
- [x] Resized after workstream C's sizing (2026-12-14): shoulder pitch `feetech-sts3250`, elbow `servo-30kgcm`, upper arm 160 → 140 mm; proxy sizes from C's corrected catalog

Possible follow-ups (not in scope): a gripper servo body, real vendor STEP actuators, URDF/MJCF (Wave 2), poses/joints in the CAD document so `cad model interference --pose` and `cad model ranges` can sweep limits.

## Done

- Model, spec and GLB as above; committed and pushed to `wave1/bimanual-cad`.

## Decisions

- **Frame:** robot faces +X, left arm on +Y (robot's own left). Shoulder yaw axes at y = ±`ARM_SPACING`/2 (300 mm apart), on top of a shoulder beam over the torso.
- **Parts per arm:** `actuator_shoulder_yaw_<side>` (on the beam), `shoulder_bracket_<side>` (U bracket, turns with yaw), `actuator_shoulder_pitch_<side>`, `link_upper_<side>`, `actuator_elbow_pitch_<side>`, `link_forearm_<side>`, `actuator_wrist_pitch_<side>`, `link_wrist_<side>`, `actuator_wrist_roll_<side>` (coaxial with the wrist), `gripper_palm_<side>`, `finger_left_<side>`, `finger_right_<side>`. Shared: `torso_base`, `torso_block`, `shoulder_beam`. Finger `left`/`right` is the finger on the robot's left/right with roll 0, so `finger_left_right` is the right arm's left finger.
- **Actuators** are catalog-sized proxy cylinders (`cad_fidelity: "proxy"`), sizes from the catalog on `wave1/actuators`: shoulder yaw `servo-30kgcm` (STS3215 12 V, Ø35 × 45.2), shoulder pitch `feetech-sts3250` (Ø35 × 45.2), elbow `servo-30kgcm`, wrist pitch and roll `servo-6kgcm` (XL330-M288, Ø26 × 34). The gripper's `servo-6kgcm` is named on `finger_left_slide_<side>` (as `arm.robot.json` does) but has no CAD body yet.
- **Sizing (workstream C's engine, rated torque, target 1.5×, 0.2 kg per gripper):** with the first servos and 160 mm upper arm the shoulder pitch had 0.89× and the elbow 1.16×. Scratch variants: the servo swaps alone gave the shoulder 1.42×; adding the 140 mm upper arm gives shoulder 1.53×, elbow 1.77×, wrist pitch 2.78× (peak basis: the XL330 has no rated value). Chosen by the user over the X4-36-L, which passes easily but is heavy and costly. Reach is now about 350 mm (was 372). Shoulder yaw has no gravity load and still needs a trajectory to size. Shoulder pitch still clears the bracket down to −50°.
- **No shared volume by design:** links stop 0.5 mm short of the actuator cylinders at their ends; parts that are mounted on each other (base/torso/beam/yaw servo/bracket, wrist link/roll servo/palm, palm/fingers) touch face to face. `cad/arm.py`'s links run into its servos and its fingers into its palm; this template does not copy that.
- **Spec joints** give origins and axes in world coordinates at the demo pose (as `arm.robot.json` does). Pitch axes point so a positive angle raises the link; pitch limits are relative to the link held horizontal; yaw 0 = arm pointing +X. Demo pose: yaw 10° inward, upper arm −35°, forearm −10°, wrist −60° (absolute pitch), roll 0°.
- **Shoulder pitch lower limit −50°**: swept in a check script; the upper link first meets the bracket base at about −55° (with `PITCH_CLEAR` = 45 mm). Other limits are nominal servo ranges, not swept.
- **Printed mass** estimates use `cad/arm.py`'s ratio (≈0.42 g per cm³ of solid, hours ≈ grams / 23). The torso block is a 4 mm shell, open at the bottom, so it is not counted solid.
- **Exploded view (`explode_dir`):** torso plate and block point down, the shoulder beam and each shoulder stack (yaw servo, bracket, pitch servo) point up; every other arm part points from its shoulder pitch axis through its own centre, so each arm comes apart along its curve. Computed by `explode_dir()` in the template. Previewed with offset = dir × amount × distance from the robot's centre (the cad viewer's scaling): the wrist and gripper separate well, but the upper link and elbow servo barely separate, because they point the same way at a similar distance.
- `cad run cad/templates/bimanual.py --spec` prints the parts and joints fragment; the spec file was generated from it (plus id, requirements and assets) and then committed as plain JSON.

## Open questions

- **Merge order:** the spec uses `feetech-sts3250`, which exists only in the catalog on `wave1/actuators`. Merge that branch before (or with) this one, or `uv run spec/validate.py` fails on the unknown id.

- Joint frame convention: the schema says "axis in the parent frame", but `arm.robot.json` (and this spec) give world axes at the demo pose. Integration should pick one before URDF/MJCF generation.
- `limits_deg` on prismatic joints holds millimetres (per the schema description); a `limits` or `limits_mm` key would be clearer.
- `explode_dir` gives only a direction. How far the portal moves each part is not specified. Scaling the offset by the part's distance from its arm's root (or by its depth in the joint chain), rather than from the robot's centre, would separate the parts near the shoulder too.
- No schema field for a part's demo-pose joint value or for the robot's zero pose; the demo pose lives only in the description string.

## How to verify

```bash
cad server start   # once
cad run cad/templates/bimanual.py                        # builds; prints the document id
cad model interference <id>                              # OK, no shared volume
cad model export <id> portal/public/models/bimanual.glb
uv run spec/validate.py                                  # OK
```
