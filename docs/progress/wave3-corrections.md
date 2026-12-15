# Wave 3 · CR · Checks and corrections

Branch `wave3/corrections`. Owns `corrections/`, `imports/*/corrections.json`, this file.

## Goal
`corrections/check.py` runs the existing checks on a robot spec and writes a schema-valid corrections file;
`apply.py` produces the corrected spec from accepted corrections; `report.py` writes a Markdown report for upstream.

## Checklist
- [x] Read contract docs, schemas, sizing/sim READMEs
- [x] `common.py` (findings, JSON pointers, merge keeping decisions)
- [x] checks: validate, structure (naming, kinematics, assets), mass, sizing, sim, interference, bom, licence
- [x] `check.py`, `apply.py`, `report.py`, `corrections/README.md`
- [x] fixtures (`broken_arm`, `pendulum`) + pytest (9 tests)
- [x] run on arm, bimanual, biped, humanoid (`corrections/out/`) and fixtures
- [x] RP1 run locally (results only in the scratchpad, nothing committed)
- [ ] When Eva is imported: run `check.py` on `imports/eva/`, commit `imports/eva/corrections.json` (compatible licence)

## Results (2026-12-14)
| Spec | Errors | Warnings | Info | Highlights |
|---|---|---|---|---|
| arm | 4 | 8 | 4 | shoulder_pitch and elbow_pitch below margin (0.81×, 1.1×); elbow can only reach +57° of +135° (sim), shoulder +101° of 120°, wrist +104° of 120°; 5 non-proxy overlaps (forearm/upper link 3.4 cm³, fingers/palm); stale `required_torque_nm` |
| bimanual | 0 | 4 | 0 | shoulder_pitch reaches −23° of −50°, shoulder_yaw ±52° of ±90° (both sides): torso bracket in the way |
| biped | 0 | 2 | 0 | hip_roll inward stops at 15.7° of 25° (legs touch) |
| humanoid | 12 | 0 | 0 | with the realistic biped pose set: ankle pitch/roll and hip roll below 1.5× on both legs (e.g. ankle_roll 0.96×); no sim model yet |
| broken_arm fixture | 11+ | 10 | 5 | every planted mistake found; sizing re-run with the 36 kg → 0.036 kg fix gives sane swaps |
| pendulum fixture | 1 | 2 | 0 | hold drift 31.6° > 5°; limit narrowed to [−150, 32] |
| RP1 (local) | 0 | 1 | 1 | licence not in source (GPL supplied by hand); sizing 24/24 pass (actuators were matched by torque, so circular); its MJCF has torque motors and no home key, so only load/mass ran |

## Decisions
- Ids are stable slugs from check + target (e.g. `sizing-shoulder_pitch`), so re-runs update in place.
- Re-run: accepted/rejected kept when before/after unchanged; re-opened (proposed + note) when the fix changed;
  decided entries no longer found are kept with a note; entries from checks that did not run are kept untouched.
- Example specs: corrections written to `corrections/out/` (`--out`), never into `spec/`.
- An actuator swap is two entries (joint and motor body) because one JSON pointer changes one value; apply.py warns
  if only one is accepted.
- Sizing runs with the mass *error* fixes applied (else a g/kg typo poisons every recommendation).
- Overlaps with `cad_fidelity: proxy` motor bodies are one info item, not errors.
- MJCFs not made by sim/build.py (no home key or no position servos) get load + mass only.
- RP1 outputs are never committed (copyleft, and the source has no licence file).

## Open questions (for integration / other workstreams)
- `spec/validate.py` takes no path; we run an unmodified copy in a temp layout. A `validate.py <spec>` mode would be cleaner.
- `sim/build.py` and `sim/checks.py` take a robot id and read `spec/examples/<id>` / `sim/<id>/`; an imported spec
  can't be built. A `--spec <path> --out <dir>` mode would let corrections run sweep/hold/stand on imports (RP1).
- `sim/checks.py` sweep reports "blocked" from a dynamic ramp; a weak actuator could look like a collision. The
  hold test is gravity-on, the sweep gravity-off, so it is mostly collisions, but a contact-pair list would make the
  evidence exact.
- engine/sizing puts a leaf part's centre of mass at its joint origin (pendulum fixture sizes at 0 N·m); with
  meshes/MJCF available, `--mjcf` or CoM overrides from the importer would help.
- Existing sim models are older than their specs in places (biped `estimates` 23.5 → 24.5 kg); the `sim-model-stale`
  check only compares joint ranges.
- The arm's catalog recommendation jumps from a 55 g servo to a 0.36 kg MyActuator: the catalog has nothing between.
- Printability (`cad model dfm --process printing`) is not wired in yet.
- BOM: CSV only (no XLSX).
