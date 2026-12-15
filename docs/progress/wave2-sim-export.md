# Wave 2 · S · URDF / MJCF export

Branch: `wave2/sim-export` · Owns: `sim/` and this file.

## Goal

A repeatable generator that, for a robot id, writes `sim/<id>/<id>.urdf`, `sim/<id>/<id>.xml` (MJCF),
`sim/<id>/scene.xml` and `sim/<id>/meshes/*.stl` from the spec, the actuator catalog and the CAD module,
plus checks (load, sweep, hold pose, stand) as scripts and pytest.

## Next

- [x] Generator `sim/build.py` (meshes, kinematic tree, inertia, actuators) — arm
- [x] Checks `sim/checks.py` + `sim/tests/test_sim.py` — arm loads, sweeps, holds pose
- [x] Bimanual export + checks
- [x] Biped export + 5 s standing check with floating base (report gains)
- [x] Mass report vs spec `estimates`; README in `sim/`; final report
- [x] Rerun the biped against `wave2/biped-rev` (1938548): regenerated from its `biped.py` and spec
- [x] Merge `feat/portal-ui` @ b660b70 (biped-rev, humanoid, Wave 3 contract): every robot now rebuilt from the
      specs on this branch, so `sim/` and `spec/examples/` agree
- [x] Humanoid: `sim/humanoid/` generated and checked (the generator falls back to the module's `build()`)
- [x] Contract `joint.mimic` {joint, ratio, offset}: MJCF equality + URDF mimic, follower gets no actuator;
      `sim/tests/test_mimic.py`
- [ ] When hands with coupled fingers land (spec `mimic`), rebuild that robot and rerun checks
- [ ] If a spec or CAD module changes: `uv run sim/build.py <id> && uv run sim/checks.py <id>`

## Done

State after merging `feat/portal-ui` @ b660b70; every robot rebuilt from the specs on this branch. A test
(`test_matches_spec`) checks every joint origin and axis against the spec (all within 0.0001 mm).

| Robot | Checks | Pose test | Mass (spec estimate) | Joints stopping short (self-collision) |
|---|---|---|---|---|
| arm | PASS | holds, drift 0.42 deg / 5 s | 0.528 kg (none) | shoulder +101.5/120, elbow +57/135, wrist +104/120 |
| bimanual | PASS | holds, drift 0.33 deg / 5 s | 1.270 kg (none) | shoulder_pitch -25.5/-50 (upper arm vs yaw servo), shoulder_yaw inward 66/90 (arms meet) |
| biped | PASS | stands 5 s free base, 0.684 -> 0.683 m, tilt 0.43 deg; down to 0.1 x gains | 22.31 kg (24.5, -8.9 %) | hip_roll inward 17.9/25 (legs meet), knee 118/135 (ankle servo vs X10-200 hip-roll servo) |
| humanoid | PASS | stands 5 s free base, 0.684 -> 0.683 m, tilt 0.83 deg; down to 0.2 x gains | 32.85 kg (36.1, -9.0 %) | same as biped (legs) |

All four: `cad urdf validate` OK, `cad mujoco check` OK, pytest 23 passed. The estimates add ~10 % for
fasteners and wiring, which the parts list does not carry. Humanoid: 27 actuators + 2 gripper followers.

## Decisions

- Meshes come from each CAD module's `<stem>_parts()` function (no CAD server needed), tessellated with
  build123d and written in metres in each link's frame. Collision = convex hull per part.
- Link frames are parallel to the root frame and sit on the driving joint's origin, so joint rpy = 0 and
  axes are the spec's as given. Floating base: root link frame at the root part's bbox centre.
- Inertia: exact CAD solid (OpenCascade MatrixOfInertia, checked against trimesh), scaled to the part mass.
- Torque: MJCF actuator forcerange and URDF effort = catalog peak (`--torque rated` for rated).
  kp = limit / 0.1 rad, dampratio 1. Armature = 0.5 x (10 % mass) x (0.3 d)^2 x gear^2 (servo gear 250 if
  not stated). Damping = 0.05 x peak / no-load speed.
- Gripper slide: servo torque through an assumed 10 mm pinion; second finger mimics the first.
- Bodies touching in the built pose: first the decomposed (CoACD) parts of those bodies are redone at a finer
  threshold (0.03, then 0.02), since a coarse piece can bulge past the real surface; only pairs still touching
  get a `<contact><exclude>`. (Humanoid: one coarse torso piece overlapped the right upper arm by 7 mm while
  the exact solids are 1.75 mm apart; refined, no exclude needed.)
- `joint.mimic` offset is read in the spec's units (deg / mm), ratio as follower units per leader unit; the
  schema does not say, so this is an assumption (open question).
- Collision of a concave part = CoACD pieces (`<part>_c<k>.stl`, seed 1, so rebuilds are byte-identical).

## Open questions

- Bimanual `shoulder_pitch_*` limit -50 is not reachable in the CAD: the upper link meets the shoulder-yaw
  servo at about -23 deg (bimanual CAD / spec owners).
- Arm and bimanual specs have no `estimates`; mass is reported from parts only.
- Biped (biped-rev) `hip_roll` inward limit 25 deg is not reachable with the other leg straight: the legs
  meet at about 15.7 deg (wave2/biped-rev).
- Should the biped's 10 % fastener/wiring allowance appear in the sim (e.g. a point mass on the pelvis)?
  Left out for now so sim mass = sum of spec parts.
- `joint.mimic`: are `offset` and `ratio` in spec units (deg, mm), as the generator assumes? The schema
  does not state units.
- Integration: fill `assets.urdf` / `assets.mjcf` with `sim/<id>/<id>.urdf` and `sim/<id>/<id>.xml`.

## How to verify

```bash
uv run sim/build.py arm        # or bimanual, biped, all
uv run sim/checks.py all
uv run --with pytest --with mujoco --with numpy python -m pytest sim/tests -q
cad urdf validate sim/biped/biped.urdf && cad mujoco check sim/biped/scene.xml
```
