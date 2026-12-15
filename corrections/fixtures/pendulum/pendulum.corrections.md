# Corrections to Pendulum (test fixture)

Checked with [Daedalus](https://github.com/mkchoithani/Daedalus) (MIT): spec validator, torque sizing, MuJoCo simulation, CAD interference, parts list and licence checks. Numbers come from those tools; each item says which.

| Severity | Count |
|---|---|
| Must fix (error) | 1 |
| Should fix (warning) | 2 |
| Worth knowing (info) | 0 |

## Must fix

### Joint `swing`: simulation

Held still in its built pose, the robot sags under its own weight in the simulator: joint 'swing' drifts 31.56° in 5 s (more than 5°). The motors are too weak or the gains too low.

- **Evidence** (MuJoCo hold test): measured **31.56** deg; limit **5**
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `sim-hold`

## Should fix

### Joint `swing`: kinematics

Joint 'swing' can't reach its full range: in the simulator its parts run into each other before the maximum 150 deg (stops at 32.9). Either the range is wider than the parts allow, or the parts need reshaping. Narrowing the range to what the parts allow is safe.

- **Evidence** (MuJoCo joint sweep): measured **32.9** deg; limit **150**
  - range [-150.0, 150.0], reached [-150.4, 32.9] with gravity off and self-collision on
- **Proposed fix:** set `/joints/0/limits_deg` from `[-150, 150]` to `[-150, 32]`
- **Status:** proposed · id `sim-limit-swing`

### Spec `/assets/cad_module`: other

The design points to a cad module file 'cad/does_not_exist.py' that isn't there, so the checks that need it could not run.

- **Evidence** (asset files): see details
- **Proposed fix:** none automatic; needs a designer's decision
- **Status:** proposed · id `assets-missing-cad_module`
