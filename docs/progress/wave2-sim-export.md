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
- [ ] Integration: if biped-rev changes again before merging, rerun `uv run sim/build.py biped && uv run sim/checks.py biped`

## Done

- Arm: `sim/arm/{arm.urdf,arm.xml,scene.xml,meshes/}`; `cad urdf validate` OK, `cad mujoco check` OK,
  checks PASS (hold drift 0.42 deg / 5 s). Sweep: shoulder stops at +101.5 of 120, elbow at +57 of 135,
  wrist at +104 of 120 (self-collision in the built geometry: upper link meets the base plate, gripper
  meets the turntable/bracket).
- Bimanual: `sim/bimanual/...`; validators OK, checks PASS (hold drift 0.6 deg / 5 s). Sweep:
  shoulder_pitch stops at -23.4 of -50 (upper link meets the shoulder-yaw servo body under the bracket),
  shoulder_yaw inward stops at 52.6 of 90 (the two arms meet: wrist servo vs other elbow servo).
- Biped (regenerated from `wave2/biped-rev` @ 1938548: spherical hip, X10-200 hip pitch/knee, X6-60 ankle
  roll). The generator reads the repo's files, so this branch's `sim/biped/` matches biped-rev, not the
  older biped still on this branch's `cad/` and `spec/`; integration should merge biped-rev before or with
  this branch. Validators OK, checks PASS. Stands 5 s on a free base at the generated gains (base height
  0.690 -> 0.689 m, tilt 0.37 deg); still stands at 0.1 x those gains (tilt 4.9 deg): kp hip/knee pitch 200,
  hip yaw/roll and ankle pitch 105, ankle roll 60 N*m/rad. Fails at 0.05 x. Mass 21.375 kg vs spec
  estimate 23.5 kg (-9.0 %; the estimate adds fasteners/wiring). Sweep: hip_roll inward stops at 15.7 of
  25 deg (the legs meet); every other joint reaches its limits.
- Collision: concave parts (hull > 1.5 x volume) now use a seeded CoACD decomposition instead of one hull.
  With single hulls the revised hip stopped outward roll at +13 deg and the knee at 121 deg; the exact CAD
  solids are clear to +45 deg, so those stops were hull artefacts. Arm and bimanual results unchanged.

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
- Bodies touching in the built pose get a `<contact><exclude>`.
- Collision of a concave part = CoACD pieces (`<part>_c<k>.stl`, seed 1, so rebuilds are byte-identical).

## Open questions

- Bimanual `shoulder_pitch_*` limit -50 is not reachable in the CAD: the upper link meets the shoulder-yaw
  servo at about -23 deg (bimanual CAD / spec owners).
- Arm and bimanual specs have no `estimates`; mass is reported from parts only.
- Biped (biped-rev) `hip_roll` inward limit 25 deg is not reachable with the other leg straight: the legs
  meet at about 15.7 deg (wave2/biped-rev).
- Should the biped's 10 % fastener/wiring allowance appear in the sim (e.g. a point mass on the pelvis)?
  Left out for now so sim mass = sum of spec parts.
- Integration: fill `assets.urdf` / `assets.mjcf` with `sim/<id>/<id>.urdf` and `sim/<id>/<id>.xml`.

## How to verify

```bash
uv run sim/build.py arm        # or bimanual, biped, all
uv run sim/checks.py all
uv run --with pytest --with mujoco --with numpy python -m pytest sim/tests -q
cad urdf validate sim/biped/biped.urdf && cad mujoco check sim/biped/scene.xml
```
