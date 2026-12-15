# Wave 3 · CR · Checks and corrections

Branch `wave3/corrections`. Owns `corrections/`, `imports/*/corrections.json`, this file.

## Goal
`corrections/check.py` runs the existing checks on a robot spec and writes a schema-valid corrections file;
`apply.py` produces the corrected spec from accepted corrections; `report.py` writes a Markdown report for upstream.

## Checklist
- [x] Read contract docs, schemas, sizing/sim READMEs
- [x] `common.py` (findings, JSON pointers, merge keeping decisions)
- [x] checks: validate (runs an unmodified copy of spec/validate.py), structure (naming, kinematics, assets), mass
- [ ] checks: sizing, sim (load/sweep/hold/stand via sim/checks.py), interference (`cad model interference`), bom, licence
- [ ] check.py CLI
- [ ] apply.py, report.py
- [ ] fixtures + pytest
- [ ] run on arm, bimanual, biped, humanoid + fixtures; RP1 if available locally (never commit)
- [ ] README + final report

## Decisions
- Ids are stable slugs from check + target (e.g. `sizing-shoulder_pitch`), so re-runs update in place.
- Re-run: accepted/rejected kept when before/after unchanged; re-opened (proposed + note) when the fix changed;
  decided entries no longer found are kept with a note; entries from checks that did not run are kept untouched.
- Example specs: corrections written to `corrections/out/` (`--out`), never into `spec/`.

## Open questions
- `spec/validate.py` takes no path; we run a copy in a temp layout. A `validate.py <spec>` mode would be cleaner.
