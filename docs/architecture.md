# Daedalus architecture (Wave 0 contract)

This document is the contract every workstream builds against. It exists so that several agents can work in parallel without their pieces drifting apart. **Change it only through the integration branch** (`feat/portal-ui` for now); a workstream that needs a change says so in its hand-off instead of editing it.

## Robots we support

| Morphology | Example | Status |
|---|---|---|
| `arm` | 4-joint tabletop arm + gripper | Built (`cad/arm.py`, portal demo) |
| `bimanual` | Two mirrored arms on a torso mount | Wave 1 |
| `biped` | Pelvis + two 6-joint legs | Wave 1 |
| `humanoid` | Biped + torso + two arms + head | Wave 2 (assembled from the above) |

## How the pieces connect

```
 robot-spec.json  ──►  CAD template (build123d)  ──►  GLB (labelled parts)  ──►  portal 3D stage
   (spec/)               (cad/templates/)              (portal/public/models/)     (layers, explode)
        │                       │
        │                       └──►  URDF / MJCF (Wave 2)  ──►  training (training/)
        └──►  actuator sizing (engine/sizing/)  ◄──  actuator catalog (actuators/)
```

Every arrow is a file. No workstream calls another's code at runtime in Wave 1.

## The contracts

1. **Robot spec**: [`spec/robot-spec.schema.json`](../spec/robot-spec.schema.json). One JSON file per robot: morphology, task requirements, parts (with labels and layers), joints (with axes, limits and actuator references) and asset paths. Examples live in `spec/examples/`.
2. **Actuator**: [`spec/actuator.schema.json`](../spec/actuator.schema.json). One entry per actuator model in [`actuators/catalog.json`](../actuators/catalog.json): torque, speed, mass, size, mounting, comms, CAD file and where each number came from.
3. **Validation**: `uv run spec/validate.py` checks every spec example and the catalog against the schemas. Run it before pushing.

## Conventions

- **Units:** millimetres, degrees, kilograms, newton-metres, seconds. CAD is +Z up; the portal converts to +Y up.
- **Part labels** (the build123d `label`, which becomes the GLB node name): `snake_case`, unique per robot, in the form `<role>[_<side>][_<index>]`, for example `link_upper_left`, `actuator_knee_right`, `foot_left`. Sides are `left` / `right` from the robot's own point of view.
- **Layers:** every part declares one layer in the spec: `structure`, `links`, `actuators`, `gripper`, `electronics`, `sensors`, `fasteners`. The portal reads layers from the spec, not from label prefixes.
- **Joints:** named `<joint>[_<side>]`, e.g. `hip_pitch_left`. Each has a parent part, a child part, an axis in the parent frame, an origin in millimetres and limits in degrees. A joint driven by a catalog actuator gives its `actuator` id.
- **Actuators in CAD:** use the real vendor STEP body where the catalog has one (`step.read` in build123d), labelled `actuator_<joint>`. Fall back to a simple cylinder of the catalog's diameter and length when no STEP is available, and say so in the spec (`"cad_fidelity": "proxy"`).
- **GLB export:** one GLB per robot at `portal/public/models/<robot-id>.glb`, exported with `cad model export`. Node names must equal the part labels in the spec.

## Workstreams and file ownership

Each workstream works on its own branch and **only edits the paths it owns**. Shared contract files are read-only for workstreams.

| Workstream | Branch | Owns | Reads |
|---|---|---|---|
| A · Two-arm CAD | `wave1/bimanual-cad` | `cad/templates/bimanual.py`, `spec/examples/bimanual.robot.json`, `portal/public/models/bimanual.glb` | spec, catalog, `cad/arm.py` |
| B · Legs CAD | `wave1/biped-cad` | `cad/templates/biped.py`, `spec/examples/biped.robot.json`, `portal/public/models/biped.glb` | spec, catalog |
| C · Actuators + sizing | `wave1/actuators` | `actuators/` (except the schema), `engine/sizing/` | spec |
| D · Portal 3D views | `wave1/portal-views` | `portal/` (except `portal/public/models/*.glb` from A and B) | spec, examples |
| E · Locomotion training | `wave1/locomotion` | `training/locomotion/` | spec |

Contract files owned by integration only: `docs/architecture.md`, `spec/*.schema.json`, `spec/validate.py`, `spec/examples/arm.robot.json`.

## Third-party material

- **RoboParty (Roboto Origin, RP1):** reference only. Roboto Origin is GPL-3.0 and Daedalus is MIT, so none of their files (CAD, code, URDF/MJCF) are committed here. Proportions, joint layouts and actuator choices may inform our own designs.
- **MyActuator STEP files:** downloaded only with the user's approval, per file. Check the licence before committing a vendor file; if redistribution is unclear, keep it out of git (`actuators/step/` is git-ignored) and record its source URL in the catalog.
- **Prices:** marketplace prices can be wrong or misleading. Record a price only with its source and date, and mark it unverified until checked.

## Resuming work (if a session stops)

Sessions can stop at any time, for example when a usage limit runs out. Every workstream must be resumable from the repo alone:

1. **Progress file:** each workstream keeps `docs/progress/<workstream>.md` (e.g. `docs/progress/wave1-biped-cad.md`) with: goal, what is done, what is next (as a checklist), decisions made, open questions, and how to verify the current state.
2. **Small commits, pushed often:** commit and push the branch after each milestone (at least every hour of work), with the progress file updated in the same commit. Nothing important lives only in a session's memory or an uncommitted file.
3. **Resume rule:** a session that starts or restarts on a workstream first runs `git pull`, reads `docs/architecture.md` and its progress file, then continues from the first unchecked item.

## Integration

Workstreams push their branch and stop; they do not open pull requests or merge. The integration session reviews each branch, merges it into the integration branch, and resolves contract changes.
