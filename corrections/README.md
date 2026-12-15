# corrections/: check a design, propose corrections, show them

Runs Daedalus's own checks on a robot spec (usually an imported one), writes every finding as a correction
([`spec/corrections.schema.json`](../spec/corrections.schema.json)), builds the corrected spec from the ones
you accept, and writes a report you can send to the original authors. The imported spec is never changed.

```bash
uv run corrections/check.py imports/<id>/<id>.imported.robot.json        # -> imports/<id>/corrections.json
uv run corrections/apply.py imports/<id>/<id>.imported.robot.json imports/<id>/corrections.json
                                                                          # -> imports/<id>/<id>.robot.json (validated)
uv run corrections/report.py imports/<id>/corrections.json               # -> imports/<id>/corrections.md
uv run --with pytest --with jsonschema --with mujoco --with numpy python -m pytest corrections/tests -q
```

For a spec that is not an import, `check.py` writes `<name>.corrections.json` next to it; use `--out` to put it
elsewhere (the example results are in [`out/`](out/)). Options: `--only`/`--skip <check>`, `--quick` (sim: load
only), `--mjcf`, `--bom`, `--sizing-report`, `--sizing-arg`.

## Checks

Each check reuses an existing tool; a check whose inputs are missing is skipped with a reason (printed), and
its earlier entries are kept.

| Check | Tool | Finds | Automatic fix (`after`) |
|---|---|---|---|
| `validate` | an unmodified copy of `spec/validate.py`, run on this spec alone | schema and cross-reference errors | snake_case for labels that break the naming pattern (every reference gets the same new name); `drives` from an `actuator_<joint>` label |
| `structure` | (contract rules in `docs/architecture.md`) | actuator label ≠ `actuator_<joint>`, side vs `_left`/`_right`, unpaired sides, zero / non-unit axes, reversed, missing or > 360° limits, range excluding the built pose, two parents, loose parts, loops, missing asset files | unit axis, swapped limits, `side` from the label |
| `mass` | same precedence as `engine/sizing` | missing or zero masses, grams typed as kg, actuator body vs catalog, `estimates.actuator_mass_kg` vs catalog sum, total below its parts, over budget | catalog mass, mass ÷ 1000, catalog sum |
| `sizing` | `engine/sizing/size.py` (reuses the inputs of a published report for the same spec; legged robots get the realistic biped pose set when the joints match) | joints below the torque margin, moving joints with no motor, stale `required_torque_nm` | recommended catalog actuator (joint and its motor body, two entries), computed torque |
| `sim` | `sim/checks.py` with its `load` pointed at the design's MJCF | load failure, NaN in the sweep, joints blocked before their limits (geometry), sag in hold, falls in stand, standing effort > 67 %, model mass vs estimate, model older than the spec | narrowed limits to what the parts allow |
| `interference` | `cad run` + `cad model interference` | parts sharing volume in the built pose (proxy motor bodies summarised as one info) | none |
| `bom` | CSV parts list (`--bom` or a provenance file of kind `bom`) | in the design but not the list, in the list but not the design, quantity mismatch | none (the list is not in the spec) |
| `licence` | `provenance` + `import_report.json` | unknown / incompatible licence, `license_compat` missing or more open than the licence, copyleft files tracked by git, licence not found in the source, unpinned source, unhashed files, missing attribution | the licence's class |

When `mass` finds errors with a fix (e.g. grams typed as kilograms), `sizing` runs with those fixes applied, so one
typo doesn't turn every motor recommendation into a 4 kg harmonic drive; the details say so.

## Ids, re-runs and decisions

- An id is built from the check and its target (`sizing-shoulder_pitch`, `mass-missing-link_upper`,
  `sim-limit-hip_roll_left`), so a re-run updates the same entry instead of adding a duplicate.
- `accepted` / `rejected` (with `decided_by`, `decided_at`, `note`) survive re-runs while `before` and `after` stay
  the same. If the proposed fix changes, the entry goes back to `proposed` with a note saying what was decided.
- A decided entry the latest run no longer finds is kept, with a note. Entries from a check that did not run this
  time are kept unchanged; proposed entries from a check that ran and no longer finds them are dropped.
- `apply.py` applies an accepted correction only if the spec still holds its `before` at `field` (else it says to
  re-run the check), never writes over the imported spec, sets `provenance.corrections`, warns when a joint's and
  its motor body's actuators disagree, and validates the result with `spec/validate.py`.

## Fixtures

- [`fixtures/broken_arm/`](fixtures/broken_arm/): the example arm with a mistake of every kind (a mis-cased label,
  missing and 1000× masses, an undersized motor, a non-unit axis, reversed limits, a wrong side, a GPL licence
  marked compatible, a parts list with an extra line and a wrong quantity).
- [`fixtures/pendulum/`](fixtures/pendulum/): a one-joint MJCF whose link hits a stop at 33° of its ±150° range and
  whose motor can't hold it level.

Licence note: corrections and reports for a `copyleft_local_only` import name its parts and values; keep them in the
import's git-ignored `_local/` folder (`--out`) rather than committing them.
