# Wave 3 · HD · Expressive head module (`wave3/expressive-head`)

**Goal:** an Eva-inspired (Faraj et al., Columbia, HardwareX 2020, BSD-3-Clause) expressive head that can replace the
humanoid's head: `cad/modules/expressive_head.py`, `spec/examples/expressive_head.robot.json` (with `expressions`),
`portal/public/models/expressive_head.glb`, `docs/heads.md`.

## Next
- [x] Read contract (architecture Wave 3, schema `expressions`/`mimic`/`skin`/`head`), humanoid neck, catalog
- [x] `cad/modules/expressive_head.py` builds (skull sections, mask, 12 face muscles in 2 banks + Bowden, jaw x2,
      eyes with cameras, eyelids, mics, speaker, Pi + 2 hats + fan + 5 V supply, neck adapter)
- [x] Interference clean as built, jaw open, eyes/lids at limits
- [x] Mass, CoM and neck-pitch torque vs humanoid neck (STS3250)
- [x] Spec generated (`--spec`), `uv run spec/validate.py` passes
- [x] GLB exported, node names = labels
- [x] Snapshots reviewed
- [x] `docs/heads.md`
- [x] Final report

## Done
- **Model:** 74 parts, 18 actuated DoF + 3 mimic (eye_pitch_right, eyelid_lower_left/right), 19 actuators (17 MG90S-class
  proxies + 2 catalog XL330 on the jaw). Poses: neutral, joy, surprise, fear, sadness, disgust, anger (from the AU
  table), jaw_open, eyes_up_left, eyes_down_right, blink, lids_wide, all_max, all_min; sequence `emotion_cycle` (in GLB).
- **Interference:** clean as built and at eyes_up_left, eyes_down_right, blink, lids_wide; all_max / all_min clean
  except anchors vs their bonded skin (<= 11 mm3, declared `--fit anchor_<m> mask|mask_chin`). Jaw checked by direct
  booleans at 12.5 and 25 deg (cad's jaw_open pose returned a cached 0-measured OK): clean; a planted 40 deg jaw hits the
  neck adapter / base / face, so the check sees real overlaps.
- **Mass / CoM / neck:** 1.02 kg, CoM (13, 0, 128) mm from the pitch axis; static neck-pitch torque 0.76 N.m worst over
  +-30 deg vs STS3250 rated 1.57 (2.1x). Clearance to the humanoid neck servo / bracket / torso >= 28.7 mm at pitch
  -30/0/30 x jaw 0/25.
- **Power:** ~13 A peak at 5 V, ~3 A typical. **Cost:** ~$400 parts (unverified).
- Snapshots (not committed): shared notes folder `expressive-head-snapshots/` (iso, xray, explode, emotions, side).

## Decisions
- Module frame: origin on the humanoid's neck-pitch axis, +X forward, +Y left, +Z up. On the humanoid, translate by
  the neck_pitch origin (-58.4, 0, 1127.4); `neck_adapter` replaces the humanoid `head` as child of `neck_pitch`.
- Keep the humanoid's 2-DoF neck (STS3250 yaw + pitch) instead of Eva's 6-servo Stewart neck.
- Eva's files (Zenodo) not downloaded; design from the paper's description only.

## Open questions
See docs/heads.md (catalog entries for micro servos, head roll, rigid mask in CAD, jaw torque vs skin).

## Verify
`cad run cad/modules/expressive_head.py` then `cad model interference <id> [--pose P]`; `--check` for mass/neck;
`--spec` then `uv run spec/validate.py`; `cad model export <id> portal/public/models/expressive_head.glb`.
