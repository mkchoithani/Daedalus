# Portal fixtures

Small stand-ins so the portal can show Wave 3 features before the workstreams that own the real files land.
The portal uses a fixture **only when the real file is absent**; each fixture is labelled "sample" in the UI.

| Fixture | Stands in for | Made by |
|---|---|---|
| `robots/expressive_head.robot.json` + `public/fixtures/expressive_head_fixture.glb` | `spec/examples/expressive_head.robot.json` (wave3/expressive-head) | `python3 portal/scripts/make_head_fixture.py` |
| `imports/sample_arm/*` | `imports/<id>/` from the importer and `corrections.json` from the corrections workstream | hand-written, based on the arm example |

Delete a fixture once the real file exists; nothing else needs to change.
