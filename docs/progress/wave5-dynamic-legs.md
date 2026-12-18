# Wave 5: dynamic legs (`humanoid_dynamic`)

Plan: [docs/plans/DYNAMIC_LEGS_PLAN_v2.md](../plans/DYNAMIC_LEGS_PLAN_v2.md). Branch `wave5/dynamic-legs`. Simulation first; no
hardware is bought before phase 8.

## Phase 0: repo check, branch, regression guard (2026-12-18)

- Local clone `~/Daedalus-expressive`: `feat/portal-ui`, `wave4/capabilities-showcase`, `wave4/parallel-ankle` match
  origin; no unpushed commits. `feat/portal-ui` has moved on from the plan's 3aee16f to **c51874e** (merge of the
  walking policy, 14th capability) and **already contains 2f3ad46** (the parallel-ankle training TOML), so nothing was
  cherry-picked. Only local leftovers: untracked `__pycache__`, `sim/MUJOCO_LOG.TXT`, `.claude/`, and an old stash on
  `wave3/humanoid-expressive` ("robots.ts picker fix", same as origin 3edd2bb).
- `wave5/dynamic-legs` was created from `feat/portal-ui` @ c51874e as a separate worktree
  (`~/Daedalus-wave5-dynamic-legs`), so the main checkout stays on its branch.
- Guard: `uv run tools/regression_guard.py` (about 5 min; `--base <ref>`, default `feat/portal-ui`).
  1. No file of an existing robot differs from the base (spec, `sim/<id>/`, GLB, capability folder, training TOML and
     runs, committed sizing reports and the inputs they name), including untracked files.
  2. Every committed `engine/sizing/out/<id>.sizing.json` is re-run with the inputs and settings it records; report and
     sized spec must match, ignoring run metadata. If a re-run differs from the committed file, the base ref's code is
     re-run too: identical to that means the committed report was already stale at the base (listed, not failed).
  3. `spec/validate.py` passes.

**G0: PASS** on the untouched branch, and again after the phase 1 catalog and schema additions:
10 sizing outputs identical; `humanoid.sizing.json` / `humanoid.sized.robot.json` were already stale at
`feat/portal-ui` (the spec gained five-finger hands after the report; our re-run equals the base's re-run);
`biped_arms` cannot be re-run because its recorded overrides file `engine/sizing/examples/biped-rev.overrides.json` is
not in the repo (the file check still covers it). Pre-existing, not touched here.

## Phase 1: feasibility

### Shank (plan 6.1)
`python3 tools/feasibility/shank_and_hip.py` (pure geometry, uses `engine/ankle/rsu.py`; templates not changed or
imported; designs found by `uv run tools/feasibility/optimise.py`). Knee X12-320, two X8-120 ankle motors.
Criterion for the ankle motors: worst motor torque for the 48 kg ankle demand (pitch 53.9, roll 24.9 N·m, scaled from
the committed sizing report) no more than 4 % above today's ankle, which keeps them ≥ 1.5× in sizing.

| Shank (knee → U0) | Layout | Ankle-motor load vs today | ≈ margin at 48 kg | Knee flexion limit | Rods (Euler SF) |
|---|---|---|---|---|---|
| 338 mm | today's stack, X12 knee | 1.00 | 1.56× | — | 2.6 |
| 275 | 1 (one height, fore–aft) | 1.24 | 1.26× ✗ | 113° | 2.6 |
| 230 | 1 | 1.30 | 1.20× ✗ | 119° | 3.6 |
| **275** | **1s (staggered: one motor low near the centre, one high behind)** | **0.99** | **1.57× ✓** | **110°** | **2.7** |
| 250 | 1s | 1.06 | 1.47× (just short) | 116° | 3.6 |
| 230 | 1s | 1.09 | 1.44× ✗ | 115° | 4.4 |
| 275 | 2 (beside the knee) | 1.31 | 1.19× ✗ | 76° | 0.8 ✗ |
| 230 | 2 | 1.45 | 1.08× ✗ | 38° | 1.0 ✗ |

- **Decision (user, 2026-12-18): staggered layout at 275 mm.** CAD v0 (phase 3) builds it and checks knee flexion,
  crank and rod sweep, and the heel stud in the real model.
- **≤ 275 mm is reachable** only with the staggered variant of layout 1 (both ball studs behind the ankle: heel at
  x −128 and x −30). Layout 1 at one height loses pitch capacity (the front motor cannot reach a stud far enough
  forward); layout 2 fails on motor load, rod buckling and knee flexion.
- **Goal ≤ 230 mm is not reached** with ankle margins kept: 230 mm costs ~1.44× on the ankle motors.
- Trade-off of the 275 mm design: the rear motor limits knee flexion to ~110° in this check (LIMITS 0..135; today's
  sim already blocks at 116.4° by self-collision; the pose set needs 90°). The check is a 2D thigh-beam test and may be
  pessimistic if the beam and motor don't share a Y slice; confirm in CAD.
- Not modelled: crank and rod sweep against the shank structure and the other leg, the heel stud near the sole edge,
  ankle-motor inertia about the hip (motors sit 110–166 mm below the knee vs 119–223 today).

### Hip width (plan 6.2)
X12-320 at hip pitch (85 mm vs 63.5 mm long): thigh-yoke inner faces move from 69.3 to 58.5 mm off the centre
plane, so the gap between the legs at the hip goes from 138.5 to 117 mm (87 → 67.5 mm with both hips rolled 25° in).
Hip-roll sweep radius 76.9 → 81.9 mm, so the yaw arm and pelvis rise ~5 mm; the X12-320 hip roll (85 mm vs RH-25
89.5 mm) moves ~2 mm forward. No interference found at `HIP_Y` = 110 mm, so the hips need not widen and hip roll keeps
its ~1.41×. Confirm in CAD.

### Catalog (gate G1, simulation stage)
Official sheet: <https://www.myactuator.com/x12-320details> (Technical Parameters image, read 2026-12-18; the page
exists but is not linked from the RMD-X list). New optional fields in `spec/actuator.schema.json` and on
`myactuator-x12-320` in `actuators/catalog.json`; existing values unchanged (they match the sheet).

| Field | Value |
|---|---|
| Rated / no-load speed | 100 / 125 rpm at 48 V |
| Voltage | 48 V rated, **20–70 V range, 70 V max**; sheet note: above rated voltage, speed must not exceed rated speed (100 rpm = 10.5 rad/s) |
| Torque | 85 N·m rated, **320 N·m peak** (V4 product manual) |
| Stall | 150 N·m 10 s, 200 N·m 8 s, 250 N·m 7 s, 300 N·m 3 s (75.3 A) |
| Torque–speed | **curve not published**; linear model (0, 320) → (100, 85) → (125, 0) at 48 V |
| Speed at 12S cut-off (~40 V) | no-load 10.9 rad/s; ~74 N·m at 9 rad/s (118 at 48 V, 89 at 42 V) |
| Rotor inertia | 12.9 kg·cm² (taken as rotor side → 0.52 kg·m² reflected; side not stated) |
| Electrical | Ke 17.9 V/krpm, 30 A rated / 100 A peak phase, 0.12 Ω, 0.05 mH, 20 pole pairs, 75 %, 900 W, class F |
| Gearbox | backlash ≤ 15 arcmin, back-drive 3.8 N·m; **momentary limit not published** |
| Bearing | crossed roller, axial 4.5 kN (tension and compression), radial 5 kN; **moment rating not published** |
| Encoder | dual absolute, 17 bit motor side and 17 bit output side |
| Order code | RMD-X12-P20-320-E, N = no brake; -E carries EtherCAT and CAN |
| CAN | 1 Mbit/s, standard 8-byte frames. **One-frame motion mode (MIT-style)**: command 0x400+ID, reply 0x500+ID; p_des 16 bit ±12.566 rad, v_des 12 bit ±45 rad/s, kp 12 bit 0–500, kd 12 bit 0–5, t_ff 12 bit ±max torque; PD runs in the motor. Other commands 0x140+ID, reply 0x240+ID (protocol V4.4, series-wide, also recorded on the X8-120 and X10-200) |
| Price | **not published** |

`verified` stays `false` for now: flipping it could change other robots' sizing recommendations (sizing prefers verified
entries), which needs a decision and a guard run.

**G1 (simulation stage): partial.** Published: speed, voltage, rated and peak torque, stall times, inertia, bearing
load ratings, encoders, CAN motion-mode frame. Conservative estimates needed for simulation: torque–speed curve, gearbox
momentary limit, bearing moment, temperature limits. The in-motor PD the plan assumes (section 12) exists, so the
host-side fallback is not needed.

Sources: the official sheet above, plus two PDFs from the official zips on <https://www.myactuator.com/downloads-xseries>:
"X Series-V4 product manual- 261029" (in "(X-V4) Protocol and manual of V4 261029.zip") and "CAN BUS Motor Motion
Protocol V4.4 260425" (in both the X-V4 and X-V4.1 zips; the English text says kp 0..1000, the Chinese text and the
worked example 0..500).

**Questions for MyActuator:** torque–speed curves at 48 V and ~40 V; how long peak torque may be held at speed (the
stall table's temperature-rise column, 13/5/7/43 °C, looks garbled); gearbox momentary/impact limit; output bearing
moment rating; whether 12.9 kg·cm² is rotor or output side; winding and case temperature limits; whether note 2
(speed ≤ rated above 48 V) also applies when the bus rises to 50.4 V on a full 12S pack and during regen; whether the
motion-mode kp range is 0..500 or 0..1000 and the default max torque t_ff maps to; which flange pattern is the
output; price and lead time.
