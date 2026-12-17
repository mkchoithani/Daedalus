# Status

## Integration branch `feat/portal-ui`
Snapshot 2026-12-14 late evening EST. Everything from Waves 0–3 is merged: arm, two arms, legs (swappable actuators), legs with arms (`biped_arms`), humanoid (screen face, five-finger hands, upgraded leg actuators: hip roll RH-25, ankle pitch X10-200, ankle roll X8-120; 1.31 m, ~39.9 kg), expressive head module (Eva-style, 19 actuators), sizing (24 tests), sim export for all robots (23 tests, humanoid regenerated after the leg upgrade and stands in MuJoCo), importer (30 tests), corrections engine (9 tests), portal (faces, import flow, corrections panel), locomotion run-2 code. 7 robot specs validate; the portal builds.

## Workstreams
All Wave 1–3 branches are merged; no unmerged work as of this snapshot. Sessions on the original account stopped at the account's monthly spend limit.

## Runpod (2026-12-16)
Nothing is billing: no pods, no endpoints, no volumes. The run-1 volume (`3urr8yky5o`) was copied to the user's Mac (`~/Documents/Daedalus-training-results/`, incl. all 21 checkpoints) and deleted. Run 2 will need a new volume.

## Follow-ups
- **FIRST (user-approved 2026-12-15): upgrade the expressive humanoid's knee and ankle pitch to `myactuator-rh-25`.** Sizing on `humanoid_expressive` gives knee 1.20× and ankle pitch 1.42× (target 1.5×). Use the leg actuator overrides in `cad/templates/biped.py` (`biped_parts(actuators=...)`) from `humanoid.py` for the expressive variant (check whether the screen humanoid should get the knee upgrade too: its knee is 1.28×), regenerate `spec/examples/humanoid_expressive.robot.json` (`--head expressive`, ~7 min), re-export the GLB, re-run interference, sizing and `uv run sim/build.py humanoid_expressive && uv run sim/checks.py humanoid_expressive`. Then compare shoulder/elbow margins against the screen humanoid (engine flags shoulder pitch 0.97×).
- **GitHub Pages:** workflow `.github/workflows/pages.yml` deploys `feat/portal-ui` to https://mkchoithani.github.io/Daedalus/ once Settings → Pages → Source = GitHub Actions and Environments → github-pages allows `feat/portal-ui`.
- **Walking training run 2** (fixed reward, RTX 4090 EU-RO-1 $0.89/h, ~$0.52, 3 h cap): code ready on `training/locomotion`, not started; needs the user's go in the session that runs it.
- **Humanoid waist:** with arms hanging the waist turns only ±27° before fingers hit the shins; move the waist actuator and torso forward to the pelvis front edge (x ≈ −44 mm).
- **Legs with arms:** add `biped_arms` to `FLOATING` and `ROBOTS` in `sim/build.py` for a standing test; its shoulder X4-36-L is on CAN while the rest of the arm is on a servo bus (wiring decision).
- **Importer/corrections:** `assets.cad_module` optional for imports; `spec/validate.py` to accept a path; a schema for `import_report.json`; `sim/build.py` to build from an arbitrary spec; corrections for moved/resized parts (transform field).
- **Expressive head:** mask is rigid in CAD (skin motion not shown); neck roll servo; jaw servos to re-check against real skin stiffness; add `servo-mg90s` etc. are now in the catalog (`towerpro-mg90s`, `kst-x08h-plus`, `savox-sh-0257mg-plus`).
- **RP1 licence:** `rp1_description` has no LICENSE file; treated as GPL-3.0 from RoboParty's other repo. Ask RoboParty to confirm.

## Open decisions for the user
- **Read training results:** a 2-vCPU CPU pod in EU-RO-1 at $0.06/h for a few minutes to read the network volume. Waiting for the user's go.
- **Runpod volume `3urr8yky5o`** (20 GB, EU-RO-1, ~$1.80/month) holds the RP1 walking-training results. Delete it once results are copied.
- **Pull request** `feat/portal-ui` → `main`: not opened (no `gh` CLI; needs GitHub sign-in in a browser). Pre-filled URL: https://github.com/mkchoithani/Daedalus/pull/new/feat/portal-ui
- **Merges:** the branches above, when they finish. Merge order notes: `wave2/biped-rev` before anything built on the legs (already merged); `wave2/sizing` before branches that use new catalog ids.

## Costs so far
Runpod: ~$0.05 (self-test pod) + $0.52 (RTX 4090 training, stopped itself after ~35 min) + the volume above. No other paid resources.

## Known issues / follow-ups
- Walking training ran on RoboParty RP1 (GPL, local only); switch to our own legs via `training/locomotion/robots/daedalus_biped.toml` → `sim/biped/biped.xml`.
- Contract: coupled joints now use `mimic`; a `linear` actuator kind may be needed for the hand actuators.
- Portal: humanoid torque table fills in once humanoid sizing lands.
