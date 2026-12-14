# Wave 1 · B · Legs CAD (`wave1/biped-cad`)

**Goal:** a parametric build123d pelvis + two 6-joint legs (`cad/templates/biped.py`), its robot spec
(`spec/examples/biped.robot.json`) and a labelled GLB (`portal/public/models/biped.glb`).

## Next
- [ ] `cad/templates/biped.py`: pelvis, two legs (hip yaw, hip roll, hip pitch, knee, ankle pitch, ankle roll), feet, proxy actuators
- [ ] build123d joints; `cad model ranges`; write stops into the joints
- [ ] `cad model interference` standing, deep squat, leg swing; snapshots front / side / three-quarter
- [ ] Mass estimate (catalog actuators + parts)
- [ ] `spec/examples/biped.robot.json`, passing `uv run spec/validate.py`
- [ ] Export `portal/public/models/biped.glb` (node names = spec labels)
- [ ] Final report

## Done

## Decisions

## Open questions

## How to verify
