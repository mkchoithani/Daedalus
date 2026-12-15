# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = ["jsonschema>=4.21", "numpy", "openpyxl", "mujoco==4.1.0"]
# ///
"""Import an existing robot design into Daedalus without editing it.

    uv run importer/import.py <source> --id <id> [--commit SHA] [--yes]

<source> is a git URL (GitHub: https://github.com/owner/repo[@ref]), a local folder, or an archive
(.zip / .tar.gz, local or URL). Downloads need the user's approval: without --yes the importer prints
the name, URL and size and stops.

Steps: fetch and pin -> hash every file -> detect the licence -> read URDF / MJCF / STEP / meshes /
parts lists / KiCad -> write <id>.imported.robot.json and import_report.json.

Where things go (imports/<id>/_local/ is git-ignored):
  fetched files                       imports/<id>/_local/source/
  licence compatible (MIT, BSD, ...)  spec + report in imports/<id>/; with --commit-source the files are
                                      also copied to imports/<id>/source/ with ATTRIBUTION.md
  copyleft (GPL, CC BY-SA, ...)       spec + report in imports/<id>/_local/ (they carry the source's names and numbers)
  unknown / incompatible              nothing written outside _local/; stops and says what to ask the user
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
REPO = HERE.parent

from core import bom as bommod  # noqa: E402
from core import convert as conv  # noqa: E402
from core import licence as lic  # noqa: E402
from core import mesh as meshmod  # noqa: E402
from core import step as stepmod  # noqa: E402
from core.fetch import NeedsApproval, fetch, hash_tree  # noqa: E402

EXIT_LICENCE, EXIT_APPROVAL, EXIT_NOTHING = 2, 3, 4


def attribution_line(root: Path, findings) -> str | None:
    for f in findings:
        if f.how == "licence_text":
            txt = (root / f.file).read_text(errors="replace")
            m = re.search(r"^.*Copyright\s*(?:\(c\)|©)?\s*\d{4}.*$", txt, re.M | re.I)
            if m and "<year>" not in m.group(0) and "yyyy" not in m.group(0).lower():
                return m.group(0).strip()
    return None


def read_descriptions(root: Path, files: list[dict], only: str | None, report: dict):
    from core import mjcf as mjcfmod
    from core import urdf as urdfmod
    models = []
    for f in files:
        if f["kind"] not in ("urdf", "mjcf") or (only and f["path"] != only):
            continue
        p = root / f["path"]
        try:
            m = (urdfmod if f["kind"] == "urdf" else mjcfmod).read(p, root)
        except Exception as e:  # noqa: BLE001 - one bad file must not stop the import
            report["readers"][f["path"]] = {"kind": f["kind"], "read": False, "error": f"{type(e).__name__}: {e}"}
            continue
        report["readers"][f["path"]] = {"kind": f["kind"], "read": bool(m.links), "links": len(m.links),
                                        "joints": len(m.joints), "actuators": len(m.actuators), "unread": m.unread}
        if m.links:
            models.append(m)
    return models


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source")
    ap.add_argument("--id", required=True, help="robot id: lower case, digits, _ or -")
    ap.add_argument("--commit", help="commit, tag or branch to pin (git sources)")
    ap.add_argument("--name", help="display name (default: the model's name)")
    ap.add_argument("--description", help="URDF/MJCF to convert, relative to the source root (default: the largest)")
    ap.add_argument("--morphology", choices=["arm", "bimanual", "biped", "biped_arms", "humanoid", "head"])
    ap.add_argument("--base", choices=["floating", "fixed"], help="override the floating-base guess")
    ap.add_argument("--license", dest="licence", help="SPDX id confirmed by the user when detection fails")
    ap.add_argument("--yes", action="store_true", help="the user approved downloading this source")
    ap.add_argument("--commit-source", action="store_true", help="compatible licences only: copy files to imports/<id>/source/")
    ap.add_argument("--step-geometry", action="store_true", help="also read STEP shapes with build123d (slow)")
    ap.add_argument("--out", default=str(REPO / "imports"), help="imports folder (default: <repo>/imports)")
    a = ap.parse_args(argv)

    if not re.fullmatch(r"[a-z][a-z0-9_-]*", a.id):
        ap.error("--id must match ^[a-z][a-z0-9_-]*$")
    base = Path(a.out) / a.id
    local = base / "_local"
    try:
        got = fetch(a.source, local / "source", a.commit, approved=a.yes)
    except NeedsApproval as e:
        print(e, file=sys.stderr)
        return EXIT_APPROVAL
    root = got.root
    files = hash_tree(root)
    print(f"source   {got.source_url} @ {got.commit[:16]}  ({len(files)} files)")

    found = lic.detect(root)
    result = lic.decide(found.findings, a.licence) if a.licence else found
    print(f"licence  {result.spdx or 'not found'} -> {result.compat}")
    for n in result.notes:
        print(f"         {n}")
    if result.compat in ("unknown", "incompatible"):
        where = f"{local}/source" if got.kind != "local" else "the folder"
        print(
            f"\nSTOP: the licence is {result.compat}. Nothing was written to the repo; the files are in {where} "
            f"(git-ignored) so you can look.\nAsk the user what the licence is. If they confirm one, re-run with "
            f"--license <SPDX id>; an incompatible licence (non-commercial, no-derivatives) can still be imported "
            f"for local use with --license, and its outputs stay in _local/.",
            file=sys.stderr)
        return EXIT_LICENCE

    compatible = result.compat == "compatible"
    out_dir = base if compatible else local
    out_dir.mkdir(parents=True, exist_ok=True)
    if compatible and a.commit_source:
        dst = base / "source"
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(root, dst, ignore=shutil.ignore_patterns(".git", ".daedalus_pin"))
        asset_prefix = dst.relative_to(REPO).as_posix() if dst.is_relative_to(REPO) else str(dst)
    elif got.kind == "local":
        asset_prefix = got.source_url
    else:
        asset_prefix = (local / "source").relative_to(REPO).as_posix() if local.is_relative_to(REPO) else "_local/source"

    provenance = {
        "source_url": got.source_url, "commit": got.commit, "license": result.spdx or "NOASSERTION",
        "license_compat": result.compat,
        "imported_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "files": [{"path": f["path"], "kind": f["kind"], "sha256": f["sha256"]} for f in files],
    }
    attr = attribution_line(root, result.findings)
    if attr:
        provenance["attribution"] = attr

    report: dict = {
        "import_report_version": "0.1", "id": a.id,
        "source": {"url": got.source_url, "commit": got.commit, "kind": got.kind, "notes": got.notes},
        "licence": result.to_json(),
        "files": {k: sum(1 for f in files if f["kind"] == k) for k in sorted({f["kind"] for f in files})},
        "readers": {},
    }

    # --- secondary readers
    bom_items, step_parts = [], []
    for f in files:
        p = root / f["path"]
        if f["kind"] == "bom":
            r = bommod.read_table(p)
            report["readers"][f["path"]] = {"kind": "bom", **{k: v for k, v in r.items() if k != "items"},
                                            "items": len(r.get("items", []))}
            for it in r.get("items", []):
                bom_items.append({"file": f["path"], **it})
        elif f["kind"] == "kicad":
            r = bommod.read_kicad(p)
            report["readers"][f["path"]] = {"kind": "kicad", **{k: v for k, v in r.items() if k != "items"},
                                            "items": len(r.get("items", []))}
            report.setdefault("kicad_bom", []).extend({"file": f["path"], **it} for it in r.get("items", []))
        elif f["kind"] == "step":
            r = stepmod.scan(p)
            if a.step_geometry:
                r["geometry"] = stepmod.geometry(p)
            report["readers"][f["path"]] = {"kind": "step", **r}
            step_parts += [{"file": f["path"], **x} for x in r.get("parts", [])]
        elif f["kind"] == "mesh":
            report["readers"][f["path"]] = {"kind": "mesh", **meshmod.summary(p)}
    if bom_items:
        report["bom"] = bom_items

    catalog = json.loads((REPO / "actuators" / "catalog.json").read_text())["actuators"]
    models = read_descriptions(root, files, a.description, report)
    spec = None
    if models:
        models.sort(key=lambda m: (len(m.links) + len(m.joints), m.fmt == "urdf"), reverse=True)
        model = models[0]
        report["description_used"] = model.file
        report["other_descriptions"] = [m.file for m in models[1:]]
        floating = None if a.base is None else a.base == "floating"
        spec, rep = conv.convert(model, robot_id=a.id, name=a.name, src_root=root, provenance=provenance,
                                 catalog=catalog, asset_prefix=asset_prefix, morphology=a.morphology,
                                 bom_items=bom_items, floating=floating)
        report.update(rep)
    elif step_parts:
        spec, rep = step_only_spec(a, step_parts, provenance, asset_prefix)
        report.update(rep)
    else:
        report["gaps"] = ["no URDF, MJCF or STEP that could be read: no spec written"]

    if spec is not None:
        report["validation"] = validate(spec, {c["id"] for c in catalog})
        (out_dir / f"{a.id}.imported.robot.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n")
    (out_dir / "import_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str) + "\n")
    if compatible and a.commit_source:
        (base / "source" / "ATTRIBUTION.md").write_text(
            f"Files in this folder come from {got.source_url} at {got.commit}.\n\n"
            f"Licence: {result.spdx}. {attr or ''}\nImported unchanged by Daedalus importer/import.py; see "
            f"../{a.id}.imported.robot.json for file hashes.\n")

    rel = out_dir.relative_to(REPO) if out_dir.is_relative_to(REPO) else out_dir
    print(f"output   {rel}/  ({'committable' if compatible else 'local only, git-ignored'})")
    if spec is not None:
        v = report["validation"]
        print(f"spec     {len(spec['parts'])} parts, {len(spec['joints'])} joints, morphology {spec['morphology']}"
              f" ({report.get('morphology', {}).get('confidence', '?')}); valid: {v['valid']}")
        acts = report.get("actuators", {})
        print(f"actuators matched {len(acts.get('matched', []))}, unmatched {len(acts.get('unmatched', []))}")
        for e in v["errors"][:10]:
            print(f"  invalid: {e}")
    print(f"gaps     {len(report.get('gaps', []))}, unread {len(report.get('unread', []))} (see import_report.json)")
    return 0 if spec is not None else EXIT_NOTHING


def step_only_spec(a, step_parts, provenance, asset_prefix):
    taken: set[str] = set()
    parts, rp = [], []
    for sp in step_parts:
        lbl = conv.label(sp["name"], taken)
        layer, conf, why = conv.guess_layer(sp["name"], False)
        if layer == "actuators":  # an actuator part needs a joint to drive; STEP has none
            layer, conf, why = "links", "low", why + ", but there are no joints: kept on links"
        side, sside = conv.side_of(sp["name"], 0)
        parts.append({"label": lbl, "name": sp["name"], "layer": layer, "side": side,
                      "source": {"file": sp["file"], "original_label": sp["name"]}})
        rp.append({"label": lbl, "original": sp["name"], "layer": layer, "layer_confidence": conf,
                   "layer_reason": why, "instances": sp["instances"]})
    morph, mconf, mwhy, _ = conv.guess_morphology([p["name"] for p in parts])
    spec = {"spec_version": "0.2", "id": a.id, "name": a.name or a.id, "morphology": a.morphology or morph,
            "summary": f"Imported from STEP ({len(parts)} parts, no joints).",
            "description": "Parts read from STEP product names only; no joints, masses or poses.",
            "requirements": {}, "parts": parts, "joints": [],
            "assets": {"cad_module": f"{asset_prefix}/{step_parts[0]['file']}"}, "provenance": provenance}
    return spec, {"parts": rp, "morphology": {"value": spec["morphology"], "confidence": "low", "reason": mwhy},
                  "gaps": ["joints: STEP carries no kinematics; add a URDF/MJCF or describe the joints",
                           "masses: not in a STEP product tree", "assets.cad_module: points at the STEP file"]}


def validate(spec: dict, catalog_ids: set[str]) -> dict:
    from jsonschema import Draft202012Validator
    schema = json.loads((REPO / "spec" / "robot-spec.schema.json").read_text())
    errs = [f"{'/'.join(str(x) for x in e.absolute_path) or '(root)'}: {e.message}"
            for e in sorted(Draft202012Validator(schema).iter_errors(spec), key=str)]
    errs += conv.cross_check(spec, catalog_ids)
    return {"valid": not errs, "errors": errs}


if __name__ == "__main__":
    sys.exit(main())
