# Wave 3 · IM · Importer

Branch `wave3/importer`. Owns `importer/`, `imports/` (except `imports/*/corrections.json`), `imports/.gitignore`.

## Goal

`uv run importer/import.py <source> --id <id>` reads an existing design (git repo, local folder or archive),
pins and hashes it, detects its licence, parses URDF / MJCF / STEP / meshes / parts lists / KiCad, and writes
`<id>.imported.robot.json` (spec 0.2 with `provenance`, per-part `source`, `mimic`) plus `import_report.json`
listing everything it could not read or had to guess.

## Checklist

- [ ] Progress file, `imports/.gitignore` (`*/_local/`)
- [ ] Fetch / pin / hash; licence detection with SPDX + `license_compat`; stop on `unknown`
- [ ] Parsers: URDF, MJCF, STEP (text scan + optional build123d), meshes, BOM CSV/XLSX, KiCad BOM fields
- [ ] Converter to spec + report; validate the output
- [ ] Tests on synthetic fixtures
- [ ] RP1 pilot (local only), `imports/rp1/README.md`
- [ ] Hand-off notes and final report

## Decisions

- Output location follows the licence: `compatible` → `imports/<id>/`; `copyleft_local_only` → `imports/<id>/_local/`
  (git-ignored), because the spec carries names and numbers taken from their files.
- `imports/.gitignore` rather than a root `.gitignore`, to avoid merge clashes.

## Open questions

(see bottom of file once filled)

## Verify

```bash
uv run --with pytest python -m pytest importer/tests -q
```
