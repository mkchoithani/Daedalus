# Wave 3 · HD · Expressive head module (`wave3/expressive-head`)

**Goal:** an Eva-inspired (Faraj et al., Columbia, HardwareX 2020, BSD-3-Clause) expressive head that can replace the
humanoid's head: `cad/modules/expressive_head.py`, `spec/examples/expressive_head.robot.json` (with `expressions`),
`portal/public/models/expressive_head.glb`, `docs/heads.md`.

## Next
- [x] Read contract (architecture Wave 3, schema `expressions`/`mimic`/`skin`/`head`), humanoid neck, catalog
- [ ] `cad/modules/expressive_head.py` builds (skull sections, mask, 12 face muscles in 2 banks + Bowden, jaw x2,
      eyes with cameras, eyelids, mics, speaker, Pi + 2 hats + fan + 5 V supply, neck adapter)
- [ ] Interference clean as built, jaw open, eyes/lids at limits
- [ ] Mass, CoM and neck-pitch torque vs humanoid neck (STS3250)
- [ ] Spec generated (`--spec`), `uv run spec/validate.py` passes
- [ ] GLB exported, node names = labels
- [ ] Snapshots reviewed
- [ ] `docs/heads.md`
- [ ] Final report

## Decisions
- Module frame: origin on the humanoid's neck-pitch axis, +X forward, +Y left, +Z up. On the humanoid, translate by
  the neck_pitch origin (-58.4, 0, 1127.4); `neck_adapter` replaces the humanoid `head` as child of `neck_pitch`.
- Keep the humanoid's 2-DoF neck (STS3250 yaw + pitch) instead of Eva's 6-servo Stewart neck.
- Eva's files (Zenodo) not downloaded; design from the paper's description only.

## Open questions
