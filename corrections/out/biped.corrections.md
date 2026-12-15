# Corrections to Daedalus biped legs

Checked with [Daedalus](https://github.com/mkchoithani/Daedalus) (MIT): spec validator, torque sizing, MuJoCo simulation, CAD interference, parts list and licence checks. Numbers come from those tools; each item says which.

| Severity | Count |
|---|---|
| Must fix (error) | 0 |
| Should fix (warning) | 2 |
| Worth knowing (info) | 0 |

## Should fix

### Joint `hip_roll_left`: kinematics

Joint 'hip_roll_left' can't reach its full range: in the simulator its parts run into each other before the minimum -25 deg (stops at -15.7). Either the range is wider than the parts allow, or the parts need reshaping. Narrowing the range to what the parts allow is safe.

- **Evidence** (MuJoCo joint sweep): measured **-15.7** deg; limit **-25**
  - range [-25.0, 45.0], reached [-15.7, 45.1] with gravity off and self-collision on
- **Proposed fix:** set `/joints/3/limits_deg` from `[-25, 45]` to `[-15, 45]`
- **Status:** proposed · id `sim-limit-hip_roll_left`

### Joint `hip_roll_right`: kinematics

Joint 'hip_roll_right' can't reach its full range: in the simulator its parts run into each other before the maximum 25 deg (stops at 15.7). Either the range is wider than the parts allow, or the parts need reshaping. Narrowing the range to what the parts allow is safe.

- **Evidence** (MuJoCo joint sweep): measured **15.7** deg; limit **25**
  - range [-45.0, 25.0], reached [-45.1, 15.7] with gravity off and self-collision on
- **Proposed fix:** set `/joints/15/limits_deg` from `[-45, 25]` to `[-45, 15]`
- **Status:** proposed · id `sim-limit-hip_roll_right`
