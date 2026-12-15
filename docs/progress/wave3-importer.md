# Wave 3 · IM · Importer

Branch `wave3/importer`. Owns `importer/`, `imports/` (except `imports/*/corrections.json`), `imports/.gitignore`.

## Goal

`uv run importer/import.py <source> --id <id>` reads an existing design (git repo, local folder or archive),
pins and hashes it, detects its licence, parses URDF / MJCF / STEP / meshes / parts lists / KiCad, and writes
`<id>.imported.robot.json` (spec 0.2 with `provenance`, per-part `source`, `mimic`) plus `import_report.json`
listing everything it could not read or had to guess.

## Checklist

- [x] Progress file, `imports/.gitignore` (`*/_local/`)
- [x] Fetch / pin / hash; licence detection with SPDX + `license_compat`; stop on `unknown`
- [x] Parsers: URDF, MJCF, STEP (text scan + optional build123d), meshes, BOM CSV/XLSX, KiCad BOM fields
- [x] Converter to spec + report; validate the output
- [x] Tests on synthetic fixtures
- [x] RP1 pilot (local only), `imports/rp1/README.md`
- [x] Hand-off notes and final report

## Decisions

- Output location follows the licence: `compatible` → `imports/<id>/`; `copyleft_local_only` → `imports/<id>/_local/`
  (git-ignored), because the spec carries names and numbers taken from their files.
- `imports/.gitignore` rather than a root `.gitignore`, to avoid merge clashes.

- MJCF is read through MuJoCo (compiled model at qpos0) so defaults, includes and angle units are right; a body
  with several joints gets virtual links between them (reported).
- Actuators matched by name (high) or by peak torque ±10 % and speed ±30 % (medium). Prismatic joints only by name.
- Geometry sizes stored as MuJoCo-style half-extents in both readers.
- The importer has its own copy of `spec/validate.py`'s cross-reference checks, since validate.py only reads spec/examples/.

## Done (2026-12-14)

30 tests pass. RP1 pilot: all 10 descriptions read; URDF and MJCF of the 24-DoF model agree exactly
(joints, limits, mass 39.1 kg, height 1321 mm). See `imports/rp1/README.md`.

## Open questions

1. `rp1_description` has no licence file. GPL-3.0 comes from `roboparty_description`. The user should confirm.
2. `assets.cad_module` is required by the schema, but imported designs have no build123d module. For now it points at
   the source description; the contract may want it optional when `provenance` is present.
3. `spec/validate.py` could also validate `imports/*/*.imported.robot.json` (integration owns it).
4. Spec has no fields for inertia, BOM or joint effort/velocity; they live in `import_report.json`.
5. Copyleft outputs (spec + report) stay in `_local/`, so the corrections workstream reads RP1 from there.

## Verify

```bash
uv run --with pytest python -m pytest importer/tests -q
```
