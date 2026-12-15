# Wave 1 · D · Portal 3D views

**Branch:** `wave1/portal-views` · **Owns:** `portal/` (except the GLBs from A and B) and this file.

**Goal:** the Design page's 3D stage is driven by the robot spec (`spec/examples/*.robot.json`) instead of label prefixes, can switch between robots, and has an exploded view, isolate/fly-to and the contract's full layer set.

## Done
- [x] Read contracts (`docs/architecture.md`, `spec/robot-spec.schema.json`, `spec/examples/arm.robot.json`) and the current viewer
- [x] Spec-driven viewer: `portal/src/data/robots.ts` imports every spec and `actuators/catalog.json` at build time; layers, names, printed data, actuator rows and torque margins come from the spec + catalog. `ArmStage.tsx` replaced by the generic `RobotStage.tsx`
- [x] Missing GLB → holographic placeholder + card (HEAD check rejects 404 and the SPA's `text/html` fallback; an error boundary catches loader failures). Missing spec → "spec in progress" card
- [x] Robot picker (Arm / Two arms / Legs / Humanoid); a robot without a spec shows "being built", humanoid is disabled "coming next" until a spec exists. Selection in `?robot=`
- [x] Contract layers (structure, links, actuators, gripper, electronics, sensors, fasteners), only those present in the spec; arm-only overlays (reach, waypoints) only for `morphology: arm`
- [x] Exploded view: slider + Explode/Assemble button; critically damped spring, snapped to exact CAD positions at 0; camera re-frames once it settles
- [x] Isolate and fly-to: click a part in 3D, a Parts-tab row or an actuator-table row → camera-controls `fitToSphere`, the rest fades to 7%, inspector shows spec data; Esc, the ✕ or the "Full robot" pill return. Fit robot / fit part / zoom buttons; wheel does nothing (page scroll keeps working)
- [x] Deep links for review: `?robot=&part=&explode=&hide=&spin=0`
- [x] Code splitting: pages are `lazy()` routes, the 3D stage is `lazy()` in the Design page, vendor groups `react` / `three` / `r3f` / `postprocessing` in `vite.config.ts`. Initial load ≈ 105 kB entry + 218 kB React + shared app chunks; three.js (743 kB, one library) loads only with the stage, so `chunkSizeWarningLimit` is 800. No build warnings
- [x] `npm run build` passes; checked at 1440×900 (headless Chrome screenshots + in-app browser DOM checks: parts-list isolate, Esc, explode toggle, wheel not captured, no console errors); missing-GLB path checked with a temporary local spec (not committed)

## Next
- [x] Checked against A's and B's pushed specs + GLBs (`wave1/bimanual-cad` 3fc3f64, `wave1/biped-cad` fadf0b4), copied in locally only: both load, layers/parts/stats come from their specs
- [x] Framing fix: camera fits the robot's box from the current angle (`fitBox`) instead of a bounding sphere, framed for the explode *target*; the explode spring is solved exactly per frame so slow devices finish on time; fog/floor scale with the framing
- [x] Stat fallbacks: no payload → mass budget → printed grams; no torque margins/budget → "N joints · torque not sized yet"; torque-margin toggle only when margins exist
- [ ] After integration merges A and B: re-check `?robot=bimanual` / `?robot=biped` on the merged branch

## Decisions
- Specs are loaded with `import.meta.glob('../../../spec/examples/*.robot.json')` (+ the catalog the same way) so new specs from A and B appear without portal changes once merged. `vite.config.ts` allows `..` for the dev server.
- The picker matches a spec by `morphology` (prefers `id === morphology`).
- GLB URL = spec `assets.glb` with `portal/public/` stripped; falls back to `models/<id>.glb`.
- Explode direction order: `explode_dir` (CAD frame = frame of the part's parent node) → actuator body: its mount joint's axis, signed away from the assembly centre → joint chain: child centre minus parent centre (or minus joint origin) → assembly centre. Offsets accumulate down the chain so children travel with parents; the chain root stays put. The model is lifted so nothing goes below the floor.
- Actuator body → driven joint: label `actuator_<joint>` (contract convention) first, else the moving joint with the same catalog id whose parent equals the body's mount parent (works for the arm's `motor_*` labels).
- Rated torque = catalog `rated_torque_nm`, else `peak_torque_nm`; flagged "unverified" when the catalog says so.
- Fly-to uses our own `fitBox` (keeps the viewing angle, fits all 8 box corners against both FOVs) rather than camera-controls' `fitToBox` (snaps to an axis view) or `fitToSphere` (leaves long, thin robots tiny).
- B's biped GLB is exported in metres (root scale 0.001) while the arm and A's bimanual are in mm; the viewer detects a model under 5 units and scales ×1000. Worth a line in the contract.

- `useGlbStatus` lives in its own file so the Design page doesn't statically import the stage chunk. The React group has the highest priority because rolldown groups pull in their dependencies, which otherwise dragged React (and the 3D vendors) into the initial load.

## Open questions (contract)
- The spec has no explicit link from an actuator body part to the joint it drives; the portal infers it. A `drives: <joint name>` field on parts (or `body: <part label>` on joints) would remove the guess.
- The arm's parts still use `motor_*` labels while the contract says `actuator_<joint>`; harmless for the portal, but worth aligning when the arm is re-exported.
- `origin_mm` / `axis` are "in the parent frame"; for the arm they are in the robot's root CAD frame. The portal treats them as root CAD frame. Worth stating explicitly in the schema.

## How to verify
```bash
cd portal && npm install && npm run build && npx vite preview --port 4317
```
Open http://localhost:4317/design, plus `?explode=1`, `?part=motor_shoulder`, `?hide=structure,links`, `?robot=bimanual` (placeholder until A lands). Headless screenshot:
```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --use-angle=swiftshader --enable-unsafe-swiftshader --user-data-dir=/tmp/chrome-shot --window-size=1440,900 --virtual-time-budget=10000 --screenshot=out.png "http://localhost:4317/design?spin=0&explode=1"
```

---

# Wave 2 · D2 · Portal polish + humanoid view

**Branch:** `wave2/portal` (from `wave1/portal-views` + `origin/feat/portal-ui` at 355784e, spec 0.2). **Owns:** `portal/` (except GLBs) and this file.

## Done
- [x] Merged `origin/feat/portal-ui` (spec 0.2); my Wave 1 framing/stats commit `b8aa291`, which was not merged yet, is included
- [x] Spec 0.2 types: `drives`, `explode_mm`, `mass_kg`, `limits_mm`, `summary`, `estimates`. `drivenJoint()` uses `drives` first; the 0.1 guesses remain only as a fallback
- [x] Stats: built from what the spec has (`statsFor()` in DesignPage): height or reach, payload, estimated mass (`estimates.total_mass_kg`, else the sizing report's total, else the mass budget), DOF, parts, lowest margin (else "N joints · torque not sized yet"), budget; at most 5, grid adapts. No more 0 kg / $0 cards
- [x] Framing: fits the robot's bounding box from the current view angle, for the explode target, in both normal and exploded states (done in `b8aa291`, rechecked on all robots)
- [x] Explode (0.2 rule): `explode_mm` sets the part's own travel along `explode_dir` or the derived direction, and is absolute (not added to the parent's travel); without it, travel is derived and children inherit their parent's. Actuators slide along the axis of the joint they `drive`. Left/right halves (legs, arms) also spread apart sideways from where they leave the centre line, so the legs separate clearly without `explode_dir`
- [x] Sizing: `portal/src/data/sizing.ts` is the only reader of `engine/sizing/out/*.sizing.json` (build-time glob, tolerant of missing fields; no file means the spec's numbers). The actuator table shows required torque, capacity (rated/peak basis), the report's margin, "no gravity load", "not sized" (prismatic), and the lightest passing suggestion; the panel hint names the method and pose count
- [x] Humanoid: nothing to wire. Tested with a temporary local `humanoid.robot.json`: GLB missing → placeholder card; GLB present → renders; the picker enables Humanoid when a spec exists
- [x] Bloom: near-white printed parts get a satin finish (low clearcoat); bloom threshold 1.0, so only HDR highlights (emissive glows) bloom; gentler selection glow on light parts
- [x] `npm run build` passes, no warnings. Screenshots (headless Chrome, 1440 wide): every robot normal / exploded / isolated, humanoid placeholder and loaded, arm sizing table (shared notes folder `wave2-portal-screens/`)

## Next
- [x] Sizing reader on `daedalus-sizing` 1.0 (merged `origin/wave2/sizing` 220a4f4 to test against the real reports for arm, bimanual, biped). Reads `capacity.value_nm`/basis, `recommended.{id, reason}`, `required_source` + the pose behind it, `mass.used_kg`, `settings.basis/required_from`, `envelope.poses_evaluated/stances`, `summary.failing_joints`, `warnings`; still reads the pre-1.0 layout. Table: subtitle names the method, failing joints get a sub-row "Use X. <reason>", report warnings listed under the table, margins over 99× shown as ">99×", joints with no actuator anywhere are left out, `fail` status drives the warning. Stat order: margin before part count
- [x] `wave2/humanoid` (178b203) checked from local copies, no portal change needed: picker enables Humanoid, 62 parts across 6 layers (electronics and sensors appear), 29 DOF, 36.8 kg estimate; normal / exploded / isolated screenshots in `wave2-portal-screens/hu-*.png`
- [ ] After integration merges `wave2/humanoid`: recheck on the merged branch
- [x] Narrow screens (< 1024 px): the layers panel starts collapsed to a "Layers · N parts" pill (opens and closes), toolbar shows icons only with a shorter slider, inspector width fits the stage and scrolls, the "Isolated" pill moves above the toolbar
- [x] Explode travel per chain level comes from the median part size (1.25×, clamped to 0.12–0.42 × robot radius) instead of a fixed share of the robot radius; if derived travel still stacks the robot into a column taller than max(1.6 × height, 1.3 × exploded width), its vertical part is scaled down (`explode_mm` parts untouched). Humanoid, legs and two arms now explode into readable shapes; arm unchanged. Checked with the humanoid copied in locally (not committed)
- [ ] When `wave2/biped-rev` lands: recheck the legs framing and explode

## Decisions (Wave 2)
- `explode_mm` is absolute travel (the contract says "moves along explode_dir by explode_mm"); derived travel accumulates down the chain. If integration wants `explode_mm` to be relative to the parent, it's a one-line change in `prepare()` (the `absolute` set).
- Sizing values replace the spec's `required_torque_nm` and the catalog's rated torque when a report exists; a report's `margin: null` with status `pass` is shown as "no gravity load".
- Prismatic joints marked `not_sized` show "–" instead of the spec's demo number.

## Open questions (Wave 2)
- ~~Sizing report schema~~ resolved: `engine/sizing/sizing-report.schema.json` (format 1.0).
- Should `explode_mm` be relative to the parent part (children inherit) or absolute? The portal treats it as absolute.

## Screen face (Wave 2 follow-up)
- [x] `portal/src/components/viewer/EmotionFace.tsx` (three.js, self-contained): animated canvas texture on the part that carries the face, placed on its front (CAD +X) in the part's own frame; teal on black with an HDR colour so it blooms; follows the part's layer visibility and isolate fade; clicking it selects the part
- [x] `faceEmotions.ts` (no three.js): 7 emotions (neutral, happy, sad, surprised, angry, thinking, sleepy) as numeric face parameters, eased per frame; idle blink every 2–5.5 s; gaze follows the cursor (toggle); `faceHostFor(spec)` picks `display_face`, or a preview on a humanoid's `head` until that part exists
- [x] Controls: "Face" toggle in the stage toolbar opens an emotion picker; the same picker appears in the inspector when the face part is selected; `?face=happy&gaze=0` for screenshots
- [x] Checked with the merged humanoid (bbae0ab, no `display_face` yet): preview face on the head's front, below the depth camera; screenshots of every emotion in `wave2-portal-screens/face-*.png`
- Note: the Design chunk is ~175 kB because specs and sizing reports are bundled; the legs report alone carries ~40 kB of pose lists the portal doesn't use (trim at build time if it matters)

---

# Wave 3 · D3 · Portal: faces, import flow, corrections panel

**Branch:** `wave2/portal` (same session). Contract: `feat/portal-ui` b660b70 (merged), design in `docs/import-and-corrections.md`.

## Done
- [x] Spec types for Wave 3: `expressions` (action units, emotions, screen), `provenance`, part `source`, joint `mimic`, layer `skin`, morphology `head` (picker entry "Head")
- [x] Screen faces read `expressions.screen.part` (+ `width_mm`/`height_mm`) first, then `display_face`, then the humanoid head preview
- [x] Mechanical faces (`src/data/expressions.ts`): emotion → AU intensities → joint positions (additive, clamped to limits, `mimic` joints follow their leader). The stage now poses parts down the joint tree (revolute and prismatic, in the root frame) and eases toward the pose, combined with explode
- [x] Face panel: the spec's emotions as chips plus one slider per action unit (an edited mix shows as "custom mix"); the same chips in the inspector when a face part is selected; `?face=<emotion>`; head robots open with a near-frontal camera; on wide screens the panel docks right
- [x] Fixture `expressive_head` (generator `portal/scripts/make_head_fixture.py`, GLB under `portal/public/fixtures/`, spec under `portal/src/fixtures/robots/`): 29 parts, 11 AUs, 7 emotions, eye mimic; validated against the 0.2 schema; used only while no real `head` spec exists ("sample" chip in the picker)
- [x] Describe: "Describe a new robot" / "Start from an existing design" switch (`?mode=import&source=<url>`). Repo URL or file upload (files listed with the kind detected and what would be read), the licence policy, and the import report: source and commit, licence compatibility, files read/skipped, pipeline steps, counts, warnings, and "Review in 3D with corrections"
- [x] `src/data/imports.ts`: reads `imports/*/import_report.json`, `*.imported.robot.json`, `<id>.robot.json`, `corrections.json` at build time (real folders win; fixture `src/fixtures/imports/sample_arm/` otherwise; report read tolerantly). Applies accepted corrections through their JSON pointers to get the corrected spec
- [x] Design `?import=<id>`: provenance bar; stats, actuator table and inspector use the corrected spec (recomputed on every decision), the 3D geometry uses the imported spec so the view doesn't reset; Corrections panel (sorted by severity, filters, before → after, reason, evidence, accept / reject / undo, click to isolate the part in 3D, Decisions JSON export in the corrections schema, Markdown report export); "Original" toggle shows the imported design as a wireframe ghost (amber where corrections apply) that explodes with the model (`?ghost=1`)
- [x] Toolbar no longer wraps (`w-max`, scrolls if needed); category labels; failing-actuator note no longer promises recommendations when there is no sizing report
- [x] Checked: build passes; headless screenshots of every face emotion (screen and mechanical), Describe import, imported design with ghost; live checks of correction highlight, accept → actuator table, and both exports (captured as blobs, not downloaded)

## Next
- [ ] When `wave3/expressive-head` lands: delete the head fixture, check its screen or mechanical face
- [ ] When `wave3/importer` / `wave3/corrections` land: check `imports/<id>/` reading (the report format is read tolerantly; adjust `readReport()` only) and delete the sample import fixture
- [ ] Ghost of the original only differs from the corrected design where the corrected spec points to a different GLB; corrections that move geometry need a corrected GLB (or a transform in the corrections schema)

## Open questions (Wave 3)
- `import_report.json` has no schema; the portal assumes `{source_url, commit, license, license_compat, imported_at, files[{path, kind, size_bytes, sha256, read, note}], summary{parts, joints, moving_joints, actuators_matched, …}, steps[{name, status, detail}], warnings[]}` and falls back to `provenance`.
- Geometry corrections (a part moved or resized) have no field in the schema; for the 3D ghost to show them, either the corrected spec gets its own GLB or corrections carry a transform.
- Accept/reject is local state (exported as JSON); writing decisions back needs a backend or a PR flow.
