# Corrections to Daedalus humanoid

Checked with [Daedalus](https://github.com/mkchoithani/Daedalus) (MIT): spec validator, torque sizing, MuJoCo simulation, CAD interference, parts list and licence checks. Numbers come from those tools; each item says which.

| Severity | Count |
|---|---|
| Must fix (error) | 12 |
| Should fix (warning) | 0 |
| Worth knowing (info) | 0 |

## Must fix

### Joint `ankle_pitch_left`: actuator

The motor at joint 'ankle_pitch_left' (MyActuator RMD-X8-P20-120-E (V4)) is too weak: holding the robot in its hardest realistic pose needs 32.09 N·m, and the motor gives 43 N·m continuously, a safety factor of 1.34 where 1.5 is needed. It would overheat or sag. Swap it for the MyActuator RMD-X10-P20-200-E (V4.1) (60 N·m).

- **Evidence** (torque sizing (engine/sizing)): measured **1.34** x (capacity / required); limit **1.5**
  - required from realistic pose single_leg_left@cop_heel; capacity basis rated; recommendation: myactuator-x8-120 gives only 43 N·m rated (1.34x); needs 48.14 N·m rated at 1.5x; myactuator-x10-200 gives 60 N·m (1.87x), 1.64 kg (+0.24 kg); command: uv run engine/sizing/size.py spec/examples/humanoid.robot.json --pose-set engine/sizing/poses/biped.realistic.json
- **Proposed fix:** set `/joints/11/actuator` from `"myactuator-x8-120"` to `"myactuator-x10-200"`
- **Status:** proposed · id `sizing-ankle_pitch_left`

### Part `actuator_ankle_pitch_left`: actuator

The motor body 'actuator_ankle_pitch_left' must change with joint 'ankle_pitch_left': accept this together with the joint's correction so the 3D model and parts list match.

- **Evidence** (torque sizing (engine/sizing)): measured **1.34** x (capacity / required); limit **1.5**
  - required from realistic pose single_leg_left@cop_heel; capacity basis rated; recommendation: myactuator-x8-120 gives only 43 N·m rated (1.34x); needs 48.14 N·m rated at 1.5x; myactuator-x10-200 gives 60 N·m (1.87x), 1.64 kg (+0.24 kg); command: uv run engine/sizing/size.py spec/examples/humanoid.robot.json --pose-set engine/sizing/poses/biped.realistic.json
- **Proposed fix:** set `/parts/11/actuator` from `"myactuator-x8-120"` to `"myactuator-x10-200"`
- **Status:** proposed · id `sizing-ankle_pitch_left-body`

### Joint `ankle_pitch_right`: actuator

The motor at joint 'ankle_pitch_right' (MyActuator RMD-X8-P20-120-E (V4)) is too weak: holding the robot in its hardest realistic pose needs 32.09 N·m, and the motor gives 43 N·m continuously, a safety factor of 1.34 where 1.5 is needed. It would overheat or sag. Swap it for the MyActuator RMD-X10-P20-200-E (V4.1) (60 N·m).

- **Evidence** (torque sizing (engine/sizing)): measured **1.34** x (capacity / required); limit **1.5**
  - required from realistic pose single_leg_right@cop_heel; capacity basis rated; recommendation: myactuator-x8-120 gives only 43 N·m rated (1.34x); needs 48.14 N·m rated at 1.5x; myactuator-x10-200 gives 60 N·m (1.87x), 1.64 kg (+0.24 kg); command: uv run engine/sizing/size.py spec/examples/humanoid.robot.json --pose-set engine/sizing/poses/biped.realistic.json
- **Proposed fix:** set `/joints/21/actuator` from `"myactuator-x8-120"` to `"myactuator-x10-200"`
- **Status:** proposed · id `sizing-ankle_pitch_right`

### Part `actuator_ankle_pitch_right`: actuator

The motor body 'actuator_ankle_pitch_right' must change with joint 'ankle_pitch_right': accept this together with the joint's correction so the 3D model and parts list match.

- **Evidence** (torque sizing (engine/sizing)): measured **1.34** x (capacity / required); limit **1.5**
  - required from realistic pose single_leg_right@cop_heel; capacity basis rated; recommendation: myactuator-x8-120 gives only 43 N·m rated (1.34x); needs 48.14 N·m rated at 1.5x; myactuator-x10-200 gives 60 N·m (1.87x), 1.64 kg (+0.24 kg); command: uv run engine/sizing/size.py spec/examples/humanoid.robot.json --pose-set engine/sizing/poses/biped.realistic.json
- **Proposed fix:** set `/parts/23/actuator` from `"myactuator-x8-120"` to `"myactuator-x10-200"`
- **Status:** proposed · id `sizing-ankle_pitch_right-body`

### Joint `ankle_roll_left`: actuator

The motor at joint 'ankle_roll_left' (MyActuator RMD-X6-P20-60-E (V4)) is too weak: holding the robot in its hardest realistic pose needs 20.91 N·m, and the motor gives 20 N·m continuously, a safety factor of 0.96 where 1.5 is needed. It would overheat or sag. Swap it for the MyActuator RMD-X8-P20-120-E (V4) (43 N·m).

- **Evidence** (torque sizing (engine/sizing)): measured **0.957** x (capacity / required); limit **1.5**
  - required from realistic pose single_leg_left@cop_right_edge; capacity basis rated; recommendation: myactuator-x6-60 gives only 20 N·m rated (0.96x); needs 31.36 N·m rated at 1.5x; myactuator-x8-120 gives 43 N·m (2.06x), 1.4 kg (+0.58 kg); command: uv run engine/sizing/size.py spec/examples/humanoid.robot.json --pose-set engine/sizing/poses/biped.realistic.json
- **Proposed fix:** set `/joints/13/actuator` from `"myactuator-x6-60"` to `"myactuator-x8-120"`
- **Status:** proposed · id `sizing-ankle_roll_left`

### Part `actuator_ankle_roll_left`: actuator

The motor body 'actuator_ankle_roll_left' must change with joint 'ankle_roll_left': accept this together with the joint's correction so the 3D model and parts list match.

- **Evidence** (torque sizing (engine/sizing)): measured **0.957** x (capacity / required); limit **1.5**
  - required from realistic pose single_leg_left@cop_right_edge; capacity basis rated; recommendation: myactuator-x6-60 gives only 20 N·m rated (0.96x); needs 31.36 N·m rated at 1.5x; myactuator-x8-120 gives 43 N·m (2.06x), 1.4 kg (+0.58 kg); command: uv run engine/sizing/size.py spec/examples/humanoid.robot.json --pose-set engine/sizing/poses/biped.realistic.json
- **Proposed fix:** set `/parts/12/actuator` from `"myactuator-x6-60"` to `"myactuator-x8-120"`
- **Status:** proposed · id `sizing-ankle_roll_left-body`

### Joint `ankle_roll_right`: actuator

The motor at joint 'ankle_roll_right' (MyActuator RMD-X6-P20-60-E (V4)) is too weak: holding the robot in its hardest realistic pose needs 20.91 N·m, and the motor gives 20 N·m continuously, a safety factor of 0.96 where 1.5 is needed. It would overheat or sag. Swap it for the MyActuator RMD-X8-P20-120-E (V4) (43 N·m).

- **Evidence** (torque sizing (engine/sizing)): measured **0.957** x (capacity / required); limit **1.5**
  - required from realistic pose single_leg_right@cop_left_edge; capacity basis rated; recommendation: myactuator-x6-60 gives only 20 N·m rated (0.96x); needs 31.36 N·m rated at 1.5x; myactuator-x8-120 gives 43 N·m (2.06x), 1.4 kg (+0.58 kg); command: uv run engine/sizing/size.py spec/examples/humanoid.robot.json --pose-set engine/sizing/poses/biped.realistic.json
- **Proposed fix:** set `/joints/23/actuator` from `"myactuator-x6-60"` to `"myactuator-x8-120"`
- **Status:** proposed · id `sizing-ankle_roll_right`

### Part `actuator_ankle_roll_right`: actuator

The motor body 'actuator_ankle_roll_right' must change with joint 'ankle_roll_right': accept this together with the joint's correction so the 3D model and parts list match.

- **Evidence** (torque sizing (engine/sizing)): measured **0.957** x (capacity / required); limit **1.5**
  - required from realistic pose single_leg_right@cop_left_edge; capacity basis rated; recommendation: myactuator-x6-60 gives only 20 N·m rated (0.96x); needs 31.36 N·m rated at 1.5x; myactuator-x8-120 gives 43 N·m (2.06x), 1.4 kg (+0.58 kg); command: uv run engine/sizing/size.py spec/examples/humanoid.robot.json --pose-set engine/sizing/poses/biped.realistic.json
- **Proposed fix:** set `/parts/24/actuator` from `"myactuator-x6-60"` to `"myactuator-x8-120"`
- **Status:** proposed · id `sizing-ankle_roll_right-body`

### Joint `hip_roll_left`: actuator

The motor at joint 'hip_roll_left' (MyActuator RMD-X10-P20-200-E (V4.1)) is too weak: holding the robot in its hardest realistic pose needs 40.29 N·m, and the motor gives 60 N·m continuously, a safety factor of 1.49 where 1.5 is needed. It would overheat or sag. Swap it for the MyActuator EPS-RH-25-100-E-N-D (harmonic, no brake) (108 N·m).

- **Evidence** (torque sizing (engine/sizing)): measured **1.489** x (capacity / required); limit **1.5**
  - required from realistic pose gait_mid_stance_left@cop_right_edge; capacity basis rated; recommendation: myactuator-x10-200 gives only 60 N·m rated (1.49x); needs 60.44 N·m rated at 1.5x; myactuator-rh-25 gives 108 N·m (2.68x), 2.42 kg (+0.78 kg); command: uv run engine/sizing/size.py spec/examples/humanoid.robot.json --pose-set engine/sizing/poses/biped.realistic.json
- **Proposed fix:** set `/joints/5/actuator` from `"myactuator-x10-200"` to `"myactuator-rh-25"`
- **Status:** proposed · id `sizing-hip_roll_left`

### Part `actuator_hip_roll_left`: actuator

The motor body 'actuator_hip_roll_left' must change with joint 'hip_roll_left': accept this together with the joint's correction so the 3D model and parts list match.

- **Evidence** (torque sizing (engine/sizing)): measured **1.489** x (capacity / required); limit **1.5**
  - required from realistic pose gait_mid_stance_left@cop_right_edge; capacity basis rated; recommendation: myactuator-x10-200 gives only 60 N·m rated (1.49x); needs 60.44 N·m rated at 1.5x; myactuator-rh-25 gives 108 N·m (2.68x), 2.42 kg (+0.78 kg); command: uv run engine/sizing/size.py spec/examples/humanoid.robot.json --pose-set engine/sizing/poses/biped.realistic.json
- **Proposed fix:** set `/parts/8/actuator` from `"myactuator-x10-200"` to `"myactuator-rh-25"`
- **Status:** proposed · id `sizing-hip_roll_left-body`

### Joint `hip_roll_right`: actuator

The motor at joint 'hip_roll_right' (MyActuator RMD-X10-P20-200-E (V4.1)) is too weak: holding the robot in its hardest realistic pose needs 40.29 N·m, and the motor gives 60 N·m continuously, a safety factor of 1.49 where 1.5 is needed. It would overheat or sag. Swap it for the MyActuator EPS-RH-25-100-E-N-D (harmonic, no brake) (108 N·m).

- **Evidence** (torque sizing (engine/sizing)): measured **1.489** x (capacity / required); limit **1.5**
  - required from realistic pose gait_mid_stance_right@cop_left_edge; capacity basis rated; recommendation: myactuator-x10-200 gives only 60 N·m rated (1.49x); needs 60.44 N·m rated at 1.5x; myactuator-rh-25 gives 108 N·m (2.68x), 2.42 kg (+0.78 kg); command: uv run engine/sizing/size.py spec/examples/humanoid.robot.json --pose-set engine/sizing/poses/biped.realistic.json
- **Proposed fix:** set `/joints/15/actuator` from `"myactuator-x10-200"` to `"myactuator-rh-25"`
- **Status:** proposed · id `sizing-hip_roll_right`

### Part `actuator_hip_roll_right`: actuator

The motor body 'actuator_hip_roll_right' must change with joint 'hip_roll_right': accept this together with the joint's correction so the 3D model and parts list match.

- **Evidence** (torque sizing (engine/sizing)): measured **1.489** x (capacity / required); limit **1.5**
  - required from realistic pose gait_mid_stance_right@cop_left_edge; capacity basis rated; recommendation: myactuator-x10-200 gives only 60 N·m rated (1.49x); needs 60.44 N·m rated at 1.5x; myactuator-rh-25 gives 108 N·m (2.68x), 2.42 kg (+0.78 kg); command: uv run engine/sizing/size.py spec/examples/humanoid.robot.json --pose-set engine/sizing/poses/biped.realistic.json
- **Proposed fix:** set `/parts/20/actuator` from `"myactuator-x10-200"` to `"myactuator-rh-25"`
- **Status:** proposed · id `sizing-hip_roll_right-body`
