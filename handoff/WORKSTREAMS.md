# Restarting workstreams

Each workstream can be restarted in a fresh session with this pattern (replace the bracketed parts):

```text
You are workstream [name] for Daedalus. git fetch, check out (or create) branch [branch] from
origin/[branch] (or from feat/portal-ui if it doesn't exist), merge origin/feat/portal-ui, read
docs/architecture.md and docs/progress/[progress-file].md, and continue from the first unchecked
item. Only edit the files your workstream owns (see the ownership tables in docs/architecture.md).
Commit and push after each milestone to [branch]. No PRs, no merges. End with a short report.
```

| Workstream | Branch | Progress file | Owns |
|---|---|---|---|
| Humanoid (face, hands) | `wave2/humanoid` | `wave2-humanoid.md` | `cad/templates/humanoid.py`, `spec/examples/humanoid.robot.json`, its GLB |
| Portal | `wave2/portal` | `wave1-portal-views.md` | `portal/` (except GLBs) |
| Sizing + catalog | `wave2/sizing` | `wave1-actuators.md` | `engine/sizing/`, `actuators/` |
| Sim export | `wave2/sim-export` | `wave2-sim-export.md` | `sim/` |
| Walking training | `wave2/locomotion` | `wave1-locomotion.md` | `training/locomotion/` |
| Legs with arms | `wave3/biped-arms` | `wave3-biped-arms.md` | `cad/templates/biped_arms.py`, its spec and GLB |
| Expressive head | `wave3/expressive-head` | `wave3-expressive-head.md` | `cad/modules/`, `spec/examples/expressive_head.robot.json`, its GLB, `docs/heads.md` |
| Importer | `wave3/importer` | `wave3-importer.md` | `importer/`, `imports/` (not corrections) |
| Corrections | `wave3/corrections` | `wave3-corrections.md` | `corrections/`, `imports/*/corrections.json` |

The detailed original briefs for each workstream are summarised in the Wave tables of `docs/architecture.md` and in each progress file's "Goal" section.
