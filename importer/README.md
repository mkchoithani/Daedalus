# importer/: bring an existing design into Daedalus

Design: [docs/import-and-corrections.md](../docs/import-and-corrections.md). The original is never edited.

```bash
uv run importer/import.py <source> --id <id> [--commit SHA] [--yes] [--license SPDX] [--description FILE]
uv run --python 3.12 --with pytest --with jsonschema --with numpy --with openpyxl --with mujoco==4.1.0 \
    python -m pytest importer/tests -q
```

`<source>`: a GitHub URL (`https://github.com/owner/repo[@ref]`, fetched as a tarball pinned to a commit),
any other git URL (cloned and pinned), a local folder (read in place, pinned by its git commit or a hash of
its files), or a `.zip` / `.tar.gz` (local or URL, pinned by its SHA-256).

| Step | What |
|---|---|
| Fetch | Downloads need the user's approval: without `--yes` it prints name, URL and size and exits 3. Files go to `imports/<id>/_local/source/` (git-ignored) |
| Hash | Every file: path, kind, SHA-256 → `provenance.files` |
| Licence | LICENSE/COPYING texts, `package.xml`, `debian/copyright`, `pyproject.toml`, `package.json`, SPDX headers → SPDX + `license_compat`. Several → the most restrictive wins. `unknown` / `incompatible` → stop (exit 2) until the user confirms with `--license` |
| Read | URDF (own reader; xacro reported, not expanded), MJCF (compiled by MuJoCo, so defaults/includes/angle units are right), STEP (text scan of products and assembly; `--step-geometry` adds build123d volumes and boxes), meshes (STL, OBJ), parts lists (CSV/TSV/XLSX), KiCad `.kicad_sch` BOM fields |
| Convert | Largest URDF/MJCF (or `--description`) → spec 0.2: parts per link with `source`, joints in the root frame at the source's zero pose, `mimic`, masses, height from the geometry, total mass; layers, sides, morphology and floating base guessed; actuators matched to the catalog by product name (high) or peak torque ±10 % and speed ±30 % (medium) |
| Write | `<id>.imported.robot.json` + `import_report.json` (every guess with its reason, gaps, unread items, inertias, BOM, actuator candidates, validation). Compatible licence → `imports/<id>/`; copyleft → `imports/<id>/_local/` |

Nothing is invented: a value the source does not give is left out and listed under `gaps`.
`--commit-source` (compatible licences only) copies the files to `imports/<id>/source/` with `ATTRIBUTION.md`.
