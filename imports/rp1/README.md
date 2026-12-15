# RP1 import pilot (local only)

RoboParty RP1 (`github.com/Roboparty/rp1_description`, commit `93cf6cd84316be6446e8f04e9013b4c0f6c40e45`).
**No RoboParty file, and nothing derived from one, is committed.** Daedalus treats RP1 as GPL-3.0 (see
`docs/architecture.md`, `training/locomotion/robots/rp1.toml`), so every output stays in the git-ignored `_local/`.

## Reproduce

```bash
# 1. fetch (about 76 MB, mostly STL meshes). Without --yes the importer only prints the URL and stops.
#    The repo itself has no licence file, so the importer stops with "licence unknown" (expected, see below).
uv run importer/import.py https://github.com/Roboparty/rp1_description \
    --commit 93cf6cd84316be6446e8f04e9013b4c0f6c40e45 --id rp1 --yes

# 2. import with the licence Daedalus records for RP1; outputs go to imports/rp1/_local/
uv run importer/import.py https://github.com/Roboparty/rp1_description \
    --commit 93cf6cd84316be6446e8f04e9013b4c0f6c40e45 --id rp1 --license GPL-3.0-only \
    --description mjcf/robot_24dof.xml
```

Outputs: `imports/rp1/_local/rp1.imported.robot.json` and `imports/rp1/_local/import_report.json`.
Without `--description` the importer takes the largest model (`urdf/rp1_hand.urdf`, 63 links with hands).

## Pilot result (2026-12-14)

- All 10 descriptions read (4 URDF, 6 MJCF), nothing unread. The spec validates.
- 24-DoF model: 25 parts, 24 revolute joints, humanoid (medium confidence), floating base, 39.1 kg, 1321 mm tall.
- The URDF (`urdf/rp1_24dof.urdf`) and the MJCF (`mjcf/robot_24dof.xml`) give identical joint origins, axes,
  limits, mass and height when imported separately, which cross-checks both readers.
- Hand model (`rp1_hand.urdf`): 63 parts, 62 joints, 10 mimic joints (fingers), 32 parts guessed as `gripper`.
- Actuators: matched **by torque only**. RP1 names no products, so every match is `specs`, medium confidence.
  From the MJCF (no speeds): 140 N·m → `myactuator-rh-25`, 55/64 N·m → `myactuator-x6-60`, 32 N·m → `myactuator-x4-36-l`.
  From the URDF, the speed limits rule out the 140 N·m and 32 N·m matches, so only 8 joints match. These are
  guesses for the corrections workstream to confirm, not RP1's real motors.
- Gaps: no build123d module (`assets.cad_module` points at the source file); no separate actuator parts
  (none invented); layers are name guesses (see `layer_confidence` per part in the report).

## Licence finding

`rp1_description` at this commit has **no licence file or licence metadata**. The GPL-3.0 reading comes from
RoboParty's `roboparty_description` package (`debian/copyright`), a different repository. Without a licence,
a repo is formally all rights reserved, so the user should confirm with RoboParty. Keeping everything local is
the safe choice either way.
