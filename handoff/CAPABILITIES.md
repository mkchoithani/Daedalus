# Capabilities showcase: handoff

Branch: `wave4/capabilities-showcase` (from `wave4/parallel-ankle` @ 38339c8). Last updated 2026-12-17.

## Goal

Show visitors what `humanoid_expressive_parallel_ankle` can do on the design page
(`/design?robot=humanoid_expressive_parallel_ankle`): poses, gestures, balance, expressions, tasks. Generate them
in simulation, then export videos and joint-motion data. The site only plays back the finished results; visitors
don't run a simulator.

Decision (from the user): phases A–C (poses, gestures, expressions, simple tasks) run **locally on the Mac** with
MuJoCo 3.4, at no Runpod cost. Runpod is only for walking (phase D, MJX/Brax policy training in
`training/locomotion/`). Before creating any billable Runpod resource, give the user the GPU type and hourly price
and wait for their go. Don't push the site live or open a PR without their review.

## What exists

- `sim/capabilities.py` (new): 13 capabilities defined as keyframes (`capabilities()`):
  arm_range, squat, bow, one_leg, step_in_place, ankle_sway, wave, point, nod_shake, look_around, expressions,
  reach_low, reach_forward.
  - A whole-body stance solver (`Robot.solve`, damped least squares over the floating base and 12 leg joints)
    keeps both soles flat (or one foot lifted), puts the CoM over the support point and applies pelvis drop/lean,
    every 10 ms.
  - Full MuJoCo physics with a free base tracks those targets using the model's position actuators. Face, eye and
    finger joints have no motors in the MJCF, so they are set kinematically (the manifest says so).
  - Health per clip: fell, pelvis tilt deviation, foot slip, peak |torque|/forcerange, tracking error.
    `ok` = no fall, tilt < 8°, slip < 20 mm, torque < 100 %.
  - Export to `portal/public/capabilities/<robot>/`: `<id>.mp4` (H.264 720p), `.webm` (VP9), `.jpg` poster,
    `.motion.json` (joint tracks in spec units at 30 fps, plus pelvis quaternion and height change), and
    `manifest.json` (titles, categories, descriptions, specs, checks).
  - The video scene is restyled to the portal palette (dark studio, parts coloured by layer).
  - Run: `python3 sim/capabilities.py humanoid_expressive_parallel_ankle [--only wave squat] [--no-video] [--out DIR]`
- `sim/play_capabilities.py` (new): watch them live in the MuJoCo window, one after another in real physics
  (same plans; driven from `mujoco.set_mjcb_control` inside the managed viewer, so plain `python3` works on
  macOS). `python3 sim/play_capabilities.py [--only wave squat] [--no-loop] [--list]`. Planning is shared
  through `make_plan` / `plan_targets` / `apply_targets` in `capabilities.py`.
- Physics results (2026-12-17, `--no-video`, ~30 s for all on the Mac):
  - **Pass (8):** arm_range, squat, bow, wave, point, nod_shake, look_around, reach_forward. No falls, tilt < 6°,
    peak torque ≤ 39 %, IK residual ~1e-5.
  - **Fail (5):**
    - one_leg, step_in_place, ankle_sway and reach_low **fall**. Their IK residual is 0.8–1.1.
      **Diagnosis (revised): most likely a solver bug, not the robot.** A target that is slightly out of reach
      would leave a residual of a few cm and plateau; ~1 m means `Robot.solve` diverges. ankle_sway only asks for
      a 4–7 cm CoM shift, which a 40 kg humanoid with ±40° ankle pitch should do easily, and it still diverged.
      A one-leg CoM shift of 0.11 m needs ~10° of hip roll, which is within the ~18° reached inward.
      **Fix, in this order (all in `sim/capabilities.py`):**
      1. Solver: cap the step size per iteration (clip ‖dx‖, or a line search on the weighted residual); check
         convergence on a lateral CoM sweep (0 → 0.11 m) in isolation; look at the rotation-error frame from
         `mju_subQuat` (it's in the target's local frame, rotated with `d.xmat`; check it's the right frame and
         sign) and the CoM Jacobian (`mj_jacSubtreeCom` on the pelvis). At plan time, stop the clip if the
         residual is > 1e-3, before physics runs.
      2. Then tune the motions: CoM shift 0.08–0.09 m instead of 0.11, slower weight transfer before a foot
         lifts, and a shallower reach_low (it really does press the knee/ankle limits at drop 0.26 + lean 40°).
      **Robot change only if one_leg still fails after the solver fix:** then the cause is inward hip roll
      stopping at ~17.8° instead of the rated 25° (the sweep shows it blocked, probably a collision). Worth
      checking in the CAD anyway, since walking needs that range for weight shift.
    - expressions only fails on foot slip, 22.5 mm (threshold 20). The feet drift slowly while standing still for
      13 s. Look at friction/PD, or measure slip per ~3 s window.

## Robot facts (from Phase 0)

- MJCF: `sim/humanoid_expressive_parallel_ankle/scene.xml`; 40.8 kg; 26 motors (legs 12, waist, 2×5 arm, neck 2,
  jaw); 76 moving joints. It stands for 5 s and reaches every joint's full range except knees (116° of 135°) and
  inward hip roll (~18°).
- The parallel ankle is modelled as virtual `ankle_pitch` (±40°) / `ankle_roll` (±25°) joints; the crank meshes
  are visual only.
- Conventions: +x forward, z up. shoulder_pitch negative = arm forward/up; left shoulder_roll positive = out
  (right side is mirrored, handled by `arm()`); elbow negative = bend; hip_pitch negative = thigh forward; knee
  positive = bend; ankle_pitch positive = toes down; finger mcp positive = curl.
- No grasping: the fingers have no motors in the sim, so there are no pick-and-place clips (`reach_low` shows the
  motion only).

## Portal facts

- `portal/src/components/viewer/RobotStage.tsx` takes a `pose` prop (joint → deg/mm) and eases toward it (k=7/s).
  For replay it needs: (1) an immediate, non-eased mode; (2) root rotation about the pelvis from
  `root_quat`/`pivot_mm` (for bows and leans); (3) floor contact from the *posed* bounding box. Today
  `applyExplode` uses the static `baseMinY`, so a squat would float.
- `DesignPage.tsx` reads `?robot=`; the robot registry is `portal/src/data/robots.ts`. Palette:
  `portal/src/lib/palette.ts`.

## Done on 2026-12-17 (second session)

- Rendered the 9 passing clips into `portal/public/capabilities/humanoid_expressive_parallel_ankle/` (7.6 MB of
  video in all). The video scene has no horizon haze, a tighter camera, and a raised-hand wave (shoulder yaw 90).
  `manifest.json` has a `planned` list (capabilities that don't pass yet, plus Walking) that the page shows as
  "In progress".
- `portal/src/components/CapabilitiesPanel.tsx`: a "What it can do" panel on the design page, under the 3D stage.
  It fetches the manifest (hidden when a robot has none) and has category filters with counts, poster cards
  (muted preview on mouse hover, lazy images), a modal player (webm then mp4, Esc to close) with that clip's
  physics checks, and the "In progress" line. Checked in the browser at desktop and 375 px mobile.
- Note: `expressions` is shown although its `ok` is false. It never falls; it only slips 22.5 mm against a 20 mm
  limit (see below).

## Next steps

1. Rerun `sim/capabilities.py --no-video` and fix the failing capabilities (tune keyframes: com, drop, lean,
   timings). Drop any that can't pass honestly, and say why.
2. When a fixed capability passes, render it with `--only <id>`. It moves from "In progress" into the grid by
   itself.
3. (Done: the Capabilities panel.) Still open: a key-specs strip from `manifest.specs`.
4. "Replay in 3D": load `<id>.motion.json` and drive `RobotStage` frame by frame (play/pause, speed, scrub),
   with the viewer changes listed above.
5. Verify with `cd portal && npm run dev` in the browser at desktop and mobile widths, and take screenshots.
6. A README section on how to add a capability. Then commit, push and show the user. Phase D (walking on Runpod)
   comes only after the user approves the cost.
