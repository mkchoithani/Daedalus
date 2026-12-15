# Corrections to Bench bimanual

Checked with [Daedalus](https://github.com/mkchoithani/Daedalus) (MIT): spec validator, torque sizing, MuJoCo simulation, CAD interference, parts list and licence checks. Numbers come from those tools; each item says which.

| Severity | Count |
|---|---|
| Must fix (error) | 0 |
| Should fix (warning) | 4 |
| Worth knowing (info) | 0 |

## Should fix

### Joint `shoulder_pitch_left`: kinematics

Joint 'shoulder_pitch_left' can't reach its full range: in the simulator its parts run into each other before the minimum -50 deg (stops at -23.4). Either the range is wider than the parts allow, or the parts need reshaping. Narrowing the range to what the parts allow is safe.

- **Evidence** (MuJoCo joint sweep): measured **-23.4** deg; limit **-50**
  - range [-50.0, 120.0], reached [-23.4, 120.0] with gravity off and self-collision on
- **Proposed fix:** set `/joints/5/limits_deg` from `[-50, 120]` to `[-23, 120]`
- **Status:** proposed · id `sim-limit-shoulder_pitch_left`

### Joint `shoulder_pitch_right`: kinematics

Joint 'shoulder_pitch_right' can't reach its full range: in the simulator its parts run into each other before the minimum -50 deg (stops at -23.4). Either the range is wider than the parts allow, or the parts need reshaping. Narrowing the range to what the parts allow is safe.

- **Evidence** (MuJoCo joint sweep): measured **-23.4** deg; limit **-50**
  - range [-50.0, 120.0], reached [-23.4, 120.0] with gravity off and self-collision on
- **Proposed fix:** set `/joints/17/limits_deg` from `[-50, 120]` to `[-23, 120]`
- **Status:** proposed · id `sim-limit-shoulder_pitch_right`

### Joint `shoulder_yaw_left`: kinematics

Joint 'shoulder_yaw_left' can't reach its full range: in the simulator its parts run into each other before the minimum -90 deg (stops at -52.6). Either the range is wider than the parts allow, or the parts need reshaping. Narrowing the range to what the parts allow is safe.

- **Evidence** (MuJoCo joint sweep): measured **-52.6** deg; limit **-90**
  - range [-90.0, 90.0], reached [-52.6, 90.0] with gravity off and self-collision on
- **Proposed fix:** set `/joints/3/limits_deg` from `[-90, 90]` to `[-52, 90]`
- **Status:** proposed · id `sim-limit-shoulder_yaw_left`

### Joint `shoulder_yaw_right`: kinematics

Joint 'shoulder_yaw_right' can't reach its full range: in the simulator its parts run into each other before the maximum 90 deg (stops at 52.6). Either the range is wider than the parts allow, or the parts need reshaping. Narrowing the range to what the parts allow is safe.

- **Evidence** (MuJoCo joint sweep): measured **52.6** deg; limit **90**
  - range [-90.0, 90.0], reached [-90.0, 52.6] with gravity off and self-collision on
- **Proposed fix:** set `/joints/15/limits_deg` from `[-90, 90]` to `[-90, 52]`
- **Status:** proposed · id `sim-limit-shoulder_yaw_right`
