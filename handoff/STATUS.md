# Status (snapshot 2026-12-14 ~21:30 EST)

## Integration branch `feat/portal-ui` (b660b70)
Merged: Wave 0 contracts; Wave 1 (arm, two arms, legs, actuators + sizing, portal 3D views, locomotion pipeline); Wave 2 (revised legs, sizing with realistic poses, URDF/MJCF export, portal polish, locomotion GPU plumbing, humanoid); Wave 3 contract. Specs validate, sizing tests (22) and sim tests (12) pass, portal builds and shows arm, two arms, legs and humanoid.

## Workstream branches with work not yet merged
| Branch | Tip | What's there / next |
|---|---|---|
| `wave2/humanoid` | 766a2fc | Screen face (4.3" 800×480 display, `display_face` node, camera moved); five-finger hands next (6 actuators per hand, coupled joints via `mimic`) |
| `wave2/portal` | 6af170f | Animated emotion face on `display_face`; next: mechanical-face controls, "Start from an existing design" path, Corrections panel |
| `wave2/sizing` | ec56dfc | MuJoCo cross-check, humanoid groundwork; next: hand/face micro-actuators in the catalog, humanoid sizing |
| `wave2/sim-export` | 7159501 | Humanoid export added, contract `mimic` supported, all robots rebuilt from the merged specs |
| `wave2/locomotion` | 68cedc4 | GPU run done (see costs below); results not read yet |
| `wave3/biped-arms` | 9f9041c | Legs + arms on a forward shoulder beam; checks and sizing in progress |
| `wave3/importer` | b109896 | Just started: import existing designs (URDF/MJCF/STEP/BOM/KiCad), licence detection, RP1 local pilot |
| `wave3/expressive-head` | (not pushed yet) | Eva-style FACS head module; work so far is uncommitted in the original machine's worktree, so a new account starts this one fresh |
| `wave3/corrections` | (not pushed yet) | Checks → corrections.json → corrected spec → upstream report; not pushed yet, so a new account starts this one fresh |

Older Wave 1 branches (`wave1/*`) are merged; some have later commits that were superseded by Wave 2 branches.

## Paused
All workstream sessions on the original account hit the usage limit at ~21:30 EST (resets 01:40 EST). Their pushed branches above are the safe state.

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
