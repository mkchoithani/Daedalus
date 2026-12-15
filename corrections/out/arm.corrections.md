# Corrections to Bench sorting arm

Checked with [Daedalus](https://github.com/mkchoithani/Daedalus) (MIT): spec validator, torque sizing, MuJoCo simulation, CAD interference, parts list and licence checks. Numbers come from those tools; each item says which.

| Severity | Count |
|---|---|
| Must fix (error) | 4 |
| Should fix (warning) | 8 |
| Worth knowing (info) | 4 |

## Must fix

### Joint `elbow_pitch`: actuator

The motor at joint 'elbow_pitch' (Feetech STS3215 7.4 V (ST-3215-C001)) is too weak: holding the robot in its hardest position within its joint ranges needs 0.57 N·m, and the motor gives 0.64 N·m continuously, a safety factor of 1.12 where 1.5 is needed. It would overheat or sag. Swap it for the Feetech STS3215 12 V (ST-3215-C018) (0.98 N·m).

- **Evidence** (torque sizing (engine/sizing)): measured **1.117** x (capacity / required); limit **1.5**
  - required from envelope pose sweep; capacity basis rated; recommendation: servo-20kgcm gives only 0.64 N·m rated (1.12x); needs 0.86 N·m rated at 1.5x; servo-30kgcm gives 0.98 N·m (1.71x), 0.055 kg (+0.00 kg); command: uv run engine/sizing/size.py spec/examples/arm.robot.json --max-poses 20000
- **Proposed fix:** set `/joints/6/actuator` from `"servo-20kgcm"` to `"servo-30kgcm"`
- **Status:** proposed · id `sizing-elbow_pitch`

### Part `actuator_elbow_pitch`: actuator

The motor body 'actuator_elbow_pitch' must change with joint 'elbow_pitch': accept this together with the joint's correction so the 3D model and parts list match.

- **Evidence** (torque sizing (engine/sizing)): measured **1.117** x (capacity / required); limit **1.5**
  - required from envelope pose sweep; capacity basis rated; recommendation: servo-20kgcm gives only 0.64 N·m rated (1.12x); needs 0.86 N·m rated at 1.5x; servo-30kgcm gives 0.98 N·m (1.71x), 0.055 kg (+0.00 kg); command: uv run engine/sizing/size.py spec/examples/arm.robot.json --max-poses 20000
- **Proposed fix:** set `/parts/6/actuator` from `"servo-20kgcm"` to `"servo-30kgcm"`
- **Status:** proposed · id `sizing-elbow_pitch-body`

### Joint `shoulder_pitch`: actuator

The motor at joint 'shoulder_pitch' (Feetech STS3215 12 V (ST-3215-C018)) is too weak: holding the robot in its hardest position within its joint ranges needs 1.22 N·m, and the motor gives 0.98 N·m continuously, a safety factor of 0.81 where 1.5 is needed. It would overheat or sag. Swap it for the MyActuator RMD-X4-P36-36-E-L (V4.1) (10.5 N·m).

- **Evidence** (torque sizing (engine/sizing)): measured **0.806** x (capacity / required); limit **1.5**
  - required from envelope pose sweep; capacity basis rated; recommendation: servo-30kgcm gives only 0.98 N·m rated (0.81x); needs 1.82 N·m rated at 1.5x; myactuator-x4-36-l gives 10.5 N·m (8.63x), 0.36 kg (+0.30 kg); command: uv run engine/sizing/size.py spec/examples/arm.robot.json --max-poses 20000
- **Proposed fix:** set `/joints/4/actuator` from `"servo-30kgcm"` to `"myactuator-x4-36-l"`
- **Status:** proposed · id `sizing-shoulder_pitch`

### Part `actuator_shoulder_pitch`: actuator

The motor body 'actuator_shoulder_pitch' must change with joint 'shoulder_pitch': accept this together with the joint's correction so the 3D model and parts list match.

- **Evidence** (torque sizing (engine/sizing)): measured **0.806** x (capacity / required); limit **1.5**
  - required from envelope pose sweep; capacity basis rated; recommendation: servo-30kgcm gives only 0.98 N·m rated (0.81x); needs 1.82 N·m rated at 1.5x; myactuator-x4-36-l gives 10.5 N·m (8.63x), 0.36 kg (+0.30 kg); command: uv run engine/sizing/size.py spec/examples/arm.robot.json --max-poses 20000
- **Proposed fix:** set `/parts/4/actuator` from `"servo-30kgcm"` to `"myactuator-x4-36-l"`
- **Status:** proposed · id `sizing-shoulder_pitch-body`

## Should fix

### Part `finger_left`: collision

Parts 'finger_left' and 'gripper_palm' overlap by 0.2 cm³ in the built pose, where they are joined to each other. If one is meant to sit inside the other (a press fit or a bearing in its bore) that's fine; otherwise one needs reshaping.

- **Evidence** (CAD interference): measured **224** mm3; limit **0**
  - cad model interference: finger_left ∩ gripper_palm
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `interference-finger_left-gripper_palm`

### Part `finger_right`: collision

Parts 'finger_right' and 'gripper_palm' overlap by 0.2 cm³ in the built pose, where they are joined to each other. If one is meant to sit inside the other (a press fit or a bearing in its bore) that's fine; otherwise one needs reshaping.

- **Evidence** (CAD interference): measured **224** mm3; limit **0**
  - cad model interference: finger_right ∩ gripper_palm
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `interference-finger_right-gripper_palm`

### Part `link_forearm`: collision

Parts 'link_forearm' and 'link_upper' overlap by 3.4 cm³ in the built pose, where they are joined to each other. If one is meant to sit inside the other (a press fit or a bearing in its bore) that's fine; otherwise one needs reshaping.

- **Evidence** (CAD interference): measured **3411.54** mm3; limit **0**
  - cad model interference: link_forearm ∩ link_upper
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `interference-link_forearm-link_upper`

### Part `link_forearm`: collision

Parts 'link_forearm' and 'link_wrist' overlap by 1.4 cm³ in the built pose, where they are joined to each other. If one is meant to sit inside the other (a press fit or a bearing in its bore) that's fine; otherwise one needs reshaping.

- **Evidence** (CAD interference): measured **1446.84** mm3; limit **0**
  - cad model interference: link_forearm ∩ link_wrist
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `interference-link_forearm-link_wrist`

### Part `link_upper`: collision

Parts 'link_upper' and 'shoulder_bracket' overlap by 10.6 cm³ in the built pose, where they are joined to each other. If one is meant to sit inside the other (a press fit or a bearing in its bore) that's fine; otherwise one needs reshaping.

- **Evidence** (CAD interference): measured **10592.4** mm3; limit **0**
  - cad model interference: link_upper ∩ shoulder_bracket
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `interference-link_upper-shoulder_bracket`

### Joint `elbow_pitch`: kinematics

Joint 'elbow_pitch' can't reach its full range: in the simulator its parts run into each other before the maximum 135 deg (stops at 57.2). Either the range is wider than the parts allow, or the parts need reshaping. Narrowing the range to what the parts allow is safe.

- **Evidence** (MuJoCo joint sweep): measured **57.2** deg; limit **135**
  - range [-135.0, 135.0], reached [-135.0, 57.2] with gravity off and self-collision on
- **Proposed fix:** set `/joints/6/limits_deg` from `[-135, 135]` to `[-135, 57]`
- **Status:** proposed · id `sim-limit-elbow_pitch`

### Joint `shoulder_pitch`: kinematics

Joint 'shoulder_pitch' can't reach its full range: in the simulator its parts run into each other before the maximum 120 deg (stops at 101.5). Either the range is wider than the parts allow, or the parts need reshaping. Narrowing the range to what the parts allow is safe.

- **Evidence** (MuJoCo joint sweep): measured **101.5** deg; limit **120**
  - range [-10.0, 120.0], reached [-10.0, 101.5] with gravity off and self-collision on
- **Proposed fix:** set `/joints/4/limits_deg` from `[-10, 120]` to `[-10, 101]`
- **Status:** proposed · id `sim-limit-shoulder_pitch`

### Joint `wrist_pitch`: kinematics

Joint 'wrist_pitch' can't reach its full range: in the simulator its parts run into each other before the maximum 120 deg (stops at 104). Either the range is wider than the parts allow, or the parts need reshaping. Narrowing the range to what the parts allow is safe.

- **Evidence** (MuJoCo joint sweep): measured **104** deg; limit **120**
  - range [-120.0, 120.0], reached [-120.0, 104.0] with gravity off and self-collision on
- **Proposed fix:** set `/joints/8/limits_deg` from `[-120, 120]` to `[-120, 104]`
- **Status:** proposed · id `sim-limit-wrist_pitch`

## Worth knowing

### Joint `elbow_pitch`: actuator

The design records 1.1 N·m as the torque joint 'elbow_pitch' needs, but the sizing check finds 0.57 N·m. The recorded number is out of date.

- **Evidence** (torque sizing (engine/sizing)): measured **0.5731** N·m; limit **1.1**
- **Proposed fix:** set `/joints/6/required_torque_nm` from `1.1` to `0.573`
- **Status:** proposed · id `sizing-required-torque-elbow_pitch`

### Joint `shoulder_pitch`: actuator

The design records 2.13 N·m as the torque joint 'shoulder_pitch' needs, but the sizing check finds 1.22 N·m. The recorded number is out of date.

- **Evidence** (torque sizing (engine/sizing)): measured **1.2163** N·m; limit **2.13**
- **Proposed fix:** set `/joints/4/required_torque_nm` from `2.13` to `1.216`
- **Status:** proposed · id `sizing-required-torque-shoulder_pitch`

### Joint `wrist_pitch`: actuator

The design records 0.35 N·m as the torque joint 'wrist_pitch' needs, but the sizing check finds 0.14 N·m. The recorded number is out of date.

- **Evidence** (torque sizing (engine/sizing)): measured **0.1373** N·m; limit **0.35**
- **Proposed fix:** set `/joints/8/required_torque_nm` from `0.35` to `0.137`
- **Status:** proposed · id `sizing-required-torque-wrist_pitch`

### Spec `/parts`: collision

8 overlaps involve simple stand-in shapes for motors, not their real bodies. Re-check with the vendor's 3D model before printing.

- **Evidence** (CAD interference): measured **8** pairs
  - actuator_shoulder_pitch/shoulder_bracket 82,922 mm³; actuator_shoulder_pitch/link_upper 20,020 mm³; actuator_elbow_pitch/link_upper 15,897 mm³; actuator_base_yaw/turntable 12,742 mm³; actuator_base_yaw/shoulder_bracket 12,742 mm³; actuator_elbow_pitch/link_forearm 11,577 mm³; actuator_wrist_pitch/link_forearm 8,633 mm³; actuator_wrist_pitch/link_wrist 6,534 mm³
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `interference-proxy-bodies`
