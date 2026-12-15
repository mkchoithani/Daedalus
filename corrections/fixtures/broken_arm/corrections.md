# Corrections to Broken arm (test fixture)

**Original design:** the original authors, from <https://example.org/broken-arm>, licensed GPL-3.0-only. All credit for the design is theirs; this report only lists issues found when checking it, so they can be fixed upstream if useful.

Checked with [Daedalus](https://github.com/mkchoithani/Daedalus) (MIT): spec validator, torque sizing, MuJoCo simulation, CAD interference, parts list and licence checks. Numbers come from those tools; each item says which.

| Severity | Count |
|---|---|
| Must fix (error) | 12 |
| Should fix (warning) | 10 |
| Worth knowing (info) | 5 |

## Must fix

### Joint `elbow_pitch`: actuator

The motor at joint 'elbow_pitch' (Feetech STS3215 7.4 V (ST-3215-C001)) is too weak: holding the robot in its hardest position within its joint ranges needs 0.57 N·m, and the motor gives 0.64 N·m continuously, a safety factor of 1.12 where 1.5 is needed. It would overheat or sag. Swap it for the Feetech STS3215 12 V (ST-3215-C018) (0.98 N·m).

- **Evidence** (torque sizing (engine/sizing)): measured **1.117** x (capacity / required); limit **1.5**
  - required from envelope pose sweep; capacity basis rated; recommendation: servo-20kgcm gives only 0.64 N·m rated (1.12x); needs 0.86 N·m rated at 1.5x; servo-30kgcm gives 0.98 N·m (1.71x), 0.055 kg (+0.00 kg); command: sized with the proposed mass fixes applied (mass-implausible-link_forearm); if you reject those, re-run the check; uv run engine/sizing/size.py corrections/fixtures/broken_arm/broken_arm.imported.robot.json
- **Proposed fix:** set `/joints/6/actuator` from `"servo-20kgcm"` to `"servo-30kgcm"`
- **Status:** proposed · id `sizing-elbow_pitch`

### Part `actuator_elbow_pitch`: actuator

The motor body 'actuator_elbow_pitch' must change with joint 'elbow_pitch': accept this together with the joint's correction so the 3D model and parts list match.

- **Evidence** (torque sizing (engine/sizing)): measured **1.117** x (capacity / required); limit **1.5**
  - required from envelope pose sweep; capacity basis rated; recommendation: servo-20kgcm gives only 0.64 N·m rated (1.12x); needs 0.86 N·m rated at 1.5x; servo-30kgcm gives 0.98 N·m (1.71x), 0.055 kg (+0.00 kg); command: sized with the proposed mass fixes applied (mass-implausible-link_forearm); if you reject those, re-run the check; uv run engine/sizing/size.py corrections/fixtures/broken_arm/broken_arm.imported.robot.json
- **Proposed fix:** set `/parts/6/actuator` from `"servo-20kgcm"` to `"servo-30kgcm"`
- **Status:** proposed · id `sizing-elbow_pitch-body`

### Joint `shoulder_pitch`: actuator

The motor at joint 'shoulder_pitch' (ROBOTIS Dynamixel XL330-M288-T) is too weak: holding the robot in its hardest position within its joint ranges needs 1.40 N·m, and the motor gives 0.52 N·m continuously, a safety factor of 0.37 where 1.5 is needed. It would overheat or sag. Swap it for the MyActuator RMD-X4-P36-36-E-L (V4.1) (10.5 N·m).

- **Evidence** (torque sizing (engine/sizing)): measured **0.371** x (capacity / required); limit **1.5**
  - required from envelope pose sweep; capacity basis peak; recommendation: servo-6kgcm gives only 0.52 N·m peak (0.37x); needs 2.10 N·m rated at 1.5x; myactuator-x4-36-l gives 10.5 N·m (7.49x), 0.36 kg (+0.34 kg); command: sized with the proposed mass fixes applied (mass-implausible-link_forearm); if you reject those, re-run the check; uv run engine/sizing/size.py corrections/fixtures/broken_arm/broken_arm.imported.robot.json
- **Proposed fix:** set `/joints/4/actuator` from `"servo-6kgcm"` to `"myactuator-x4-36-l"`
- **Status:** proposed · id `sizing-shoulder_pitch`

### Part `actuator_shoulder_pitch`: actuator

The motor body 'actuator_shoulder_pitch' must change with joint 'shoulder_pitch': accept this together with the joint's correction so the 3D model and parts list match.

- **Evidence** (torque sizing (engine/sizing)): measured **0.371** x (capacity / required); limit **1.5**
  - required from envelope pose sweep; capacity basis peak; recommendation: servo-6kgcm gives only 0.52 N·m peak (0.37x); needs 2.10 N·m rated at 1.5x; myactuator-x4-36-l gives 10.5 N·m (7.49x), 0.36 kg (+0.34 kg); command: sized with the proposed mass fixes applied (mass-implausible-link_forearm); if you reject those, re-run the check; uv run engine/sizing/size.py corrections/fixtures/broken_arm/broken_arm.imported.robot.json
- **Proposed fix:** set `/parts/4/actuator` from `"servo-6kgcm"` to `"myactuator-x4-36-l"`
- **Status:** proposed · id `sizing-shoulder_pitch-body`

### Joint `base_yaw`: kinematics

Joint 'base_yaw' has its range written backwards (minimum 170 is larger than maximum -170). Swapping the two keeps the same range.

- **Evidence** (joint tree): see details
- **Proposed fix:** set `/joints/0/limits_deg` from `[170, -170]` to `[-170, 170]`
- **Status:** proposed · id `kinematics-limits-reversed-base_yaw`

### Spec `/provenance/license_compat`: licence

The design is marked 'compatible', but its licence GPL-3.0-only is copyleft local only. Treating it as more open than it is could publish files we may not share.

- **Evidence** (licence): see details
  - license 'GPL-3.0-only' → copyleft_local_only
- **Proposed fix:** set `/provenance/license_compat` from `"compatible"` to `"copyleft_local_only"`
- **Status:** proposed · id `licence-compat-wrong`

### Spec `/provenance/files`: licence

1 file(s) of this copyleft local only design are committed to the repository. They must stay only on your machine (git-ignored).

- **Evidence** (licence): measured **1** files; limit **0**
  - corrections/fixtures/broken_arm/bom.csv
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `licence-files-committed`

### Part `link_forearm`: mass

Part 'link_forearm' is listed at 36 kg, heavier than a whole small robot. This looks like grams typed as kilograms; 0.036 kg is more likely.

- **Evidence** (mass check): measured **36** kg; limit **20**
  - likely unit mix-up (g entered as kg)
- **Proposed fix:** set `/parts/7/mass_kg` from `36` to `0.036`
- **Status:** proposed · id `mass-implausible-link_forearm`

### Joint `finger_left_slide`: naming

The name 'Gripper_Palm' does not follow the Daedalus naming rule (lower-case words joined by underscores, starting with a letter), so the 3D viewer, simulator and parts list can't match it up. Renaming it 'gripper_palm' (here and everywhere it is referred to) fixes that.

- **Evidence** (Daedalus spec validator): see details
  - joints/10/parent: 'Gripper_Palm' does not match '^[a-z][a-z0-9_]*$'
- **Proposed fix:** set `/joints/10/parent` from `"Gripper_Palm"` to `"gripper_palm"`
- **Status:** proposed · id `validate-joints-10-parent-58bd58`

### Joint `finger_right_slide`: naming

The name 'Gripper_Palm' does not follow the Daedalus naming rule (lower-case words joined by underscores, starting with a letter), so the 3D viewer, simulator and parts list can't match it up. Renaming it 'gripper_palm' (here and everywhere it is referred to) fixes that.

- **Evidence** (Daedalus spec validator): see details
  - joints/11/parent: 'Gripper_Palm' does not match '^[a-z][a-z0-9_]*$'
- **Proposed fix:** set `/joints/11/parent` from `"Gripper_Palm"` to `"gripper_palm"`
- **Status:** proposed · id `validate-joints-11-parent-58bd58`

### Joint `wrist_palm`: naming

The name 'Gripper_Palm' does not follow the Daedalus naming rule (lower-case words joined by underscores, starting with a letter), so the 3D viewer, simulator and parts list can't match it up. Renaming it 'gripper_palm' (here and everywhere it is referred to) fixes that.

- **Evidence** (Daedalus spec validator): see details
  - joints/9/child: 'Gripper_Palm' does not match '^[a-z][a-z0-9_]*$'
- **Proposed fix:** set `/joints/9/child` from `"Gripper_Palm"` to `"gripper_palm"`
- **Status:** proposed · id `validate-joints-9-child-58bd58`

### Part `Gripper_Palm`: naming

The name 'Gripper_Palm' does not follow the Daedalus naming rule (lower-case words joined by underscores, starting with a letter), so the 3D viewer, simulator and parts list can't match it up. Renaming it 'gripper_palm' (here and everywhere it is referred to) fixes that.

- **Evidence** (Daedalus spec validator): see details
  - parts/10/label: 'Gripper_Palm' does not match '^[a-z][a-z0-9_]*$'
- **Proposed fix:** set `/parts/10/label` from `"Gripper_Palm"` to `"gripper_palm"`
- **Status:** proposed · id `validate-parts-10-label-58bd58`

## Should fix

### Bom Item `line 12: LED ring`: bom

The parts list has 'LED ring' (× 1) but the design has no part like it. Either the design is missing a part or the parts list has a stale line.

- **Evidence** (parts list vs design): measured **1** pcs; limit **0**
  - bom.csv line 12
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `bom-extra-led_ring`

### Part `shoulder_bracket`: bom

The design has 1 × 'shoulder_bracket' (shoulder_bracket) but the parts list doesn't, so someone buying from the list would come up short.

- **Evidence** (parts list vs design): measured **0** pcs; limit **1**
  - bom.csv
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `bom-missing-shoulder_bracket`

### Bom Item `finger`: bom

The parts list says 3 × 'finger' but the design uses 2 (finger_left, finger_right).

- **Evidence** (parts list vs design): measured **3** pcs; limit **2**
  - bom.csv
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `bom-qty-finger`

### Joint `wrist_pitch`: kinematics

Joint 'wrist_pitch' has its direction written with length 2 instead of 1. The direction is clear, so it can be rescaled safely.

- **Evidence** (joint tree): measured **2**; limit **1**
- **Proposed fix:** set `/joints/8/axis` from `[0, 2, 0]` to `[0.0, 1.0, 0.0]`
- **Status:** proposed · id `kinematics-axis-unit-wrist_pitch`

### Spec `/provenance/commit`: licence

The design isn't pinned to a version (commit, tag or archive), so the corrections can't be matched to the exact files they were made from.

- **Evidence** (licence): see details
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `licence-not-pinned`

### Part `actuator_elbow_pitch`: mass

Motor part 'actuator_elbow_pitch' is listed at 0.2 kg but the Feetech STS3215 7.4 V (ST-3215-C001) weighs 0.055 kg according to its datasheet.

- **Evidence** (mass check): measured **0.2** kg; limit **0.055**
  - catalog servo-20kgcm mass_kg; tolerance ±15%
- **Proposed fix:** set `/parts/6/mass_kg` from `0.2` to `0.055`
- **Status:** proposed · id `mass-actuator-vs-catalog-actuator_elbow_pitch`

### Spec `/estimates/actuator_mass_kg`: mass

The design says its motors weigh 1 kg in total, but the 4 motors in it weigh 0.15 kg according to their datasheets.

- **Evidence** (mass check): measured **1** kg; limit **0.146**
  - sum of catalog mass_kg over actuator parts
- **Proposed fix:** set `/estimates/actuator_mass_kg` from `1.0` to `0.146`
- **Status:** proposed · id `mass-estimate-actuators`

### Part `link_upper`: mass

Part 'link_upper' has no weight. The torque check counts it as weightless, so the motors that carry it may be sized too small.

- **Evidence** (mass check): see details
  - no mass_kg, no catalog actuator, no printed.grams
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `mass-missing-link_upper`

### Part `finger_left`: naming

Part 'finger_left' is named as a left-side part but is marked as on the right side. One of the two is wrong; check which side it really is on.

- **Evidence** (naming conventions): see details
  - label suffix _left
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `naming-side-finger_left`

### Spec `/assets/cad_module`: other

The design points to a cad module file 'cad/does_not_exist.py' that isn't there, so the checks that need it could not run.

- **Evidence** (asset files): see details
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `assets-missing-cad_module`

## Worth knowing

### Joint `elbow_pitch`: actuator

The design records 1.1 N·m as the torque joint 'elbow_pitch' needs, but the sizing check finds 0.57 N·m. The recorded number is out of date.

- **Evidence** (torque sizing (engine/sizing)): measured **0.5731** N·m; limit **1.1**
- **Proposed fix:** set `/joints/6/required_torque_nm` from `1.1` to `0.573`
- **Status:** proposed · id `sizing-required-torque-elbow_pitch`

### Joint `shoulder_pitch`: actuator

The design records 2.13 N·m as the torque joint 'shoulder_pitch' needs, but the sizing check finds 1.40 N·m. The recorded number is out of date.

- **Evidence** (torque sizing (engine/sizing)): measured **1.4023** N·m; limit **2.13**
- **Proposed fix:** set `/joints/4/required_torque_nm` from `2.13` to `1.402`
- **Status:** proposed · id `sizing-required-torque-shoulder_pitch`

### Joint `wrist_pitch`: actuator

The design records 0.35 N·m as the torque joint 'wrist_pitch' needs, but the sizing check finds 0.14 N·m. The recorded number is out of date.

- **Evidence** (torque sizing (engine/sizing)): measured **0.1373** N·m; limit **0.35**
- **Proposed fix:** set `/joints/8/required_torque_nm` from `0.35` to `0.137`
- **Status:** proposed · id `sizing-required-torque-wrist_pitch`

### Spec `/provenance/files`: licence

1 of 1 source files have no checksum, so later changes to them can't be detected.

- **Evidence** (licence): measured **1**; limit **0**
  - bom.csv
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `licence-files-unhashed`

### Part `link_forearm`: mass

Part 'link_forearm' gives two different weights: 36 kg and 36 g of print. The listed 36 kg is used; if it includes inserts or hardware that is fine.

- **Evidence** (mass check): measured **36** kg; limit **0.036**
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `mass-printed-vs-mass-link_forearm`
