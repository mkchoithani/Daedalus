# /// script
# requires-python = ">=3.12"
# dependencies = ["jsonschema>=4.21", "mujoco>=3.3", "numpy"]
# ///
"""Check a robot spec with Daedalus's own tools and write its corrections file.

    uv run corrections/check.py imports/<id>/<id>.imported.robot.json      # -> imports/<id>/corrections.json
    uv run corrections/check.py spec/examples/arm.robot.json --out corrections/out/arm.corrections.json

Checks (each skipped, with a reason, when its inputs are missing): validate, naming/kinematics/assets,
mass, sizing (engine/sizing), sim (sim/checks.py on the MJCF), interference (cad), parts list, licence.
Existing accepted/rejected decisions in the output file survive re-runs.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from jsonschema import Draft202012Validator  # noqa: E402

from common import REPO, default_corrections_path, load_catalog, load_json, merge, rel, sort_findings, write_json  # noqa: E402
from checks import Context, Skip  # noqa: E402
from checks import bom, interference, licence, mass, sim, sizing, structure, validate  # noqa: E402

ALL = {"validate": validate, "structure": structure, "mass": mass, "sizing": sizing, "sim": sim,
       "interference": interference, "bom": bom, "licence": licence}


def check(spec_path: Path, out_path: Path | None = None, only=None, skip=(), opts=None, now=None,
          verbose=True) -> dict:
    spec_path = Path(spec_path).resolve()
    out_path = Path(out_path or default_corrections_path(spec_path)).resolve()
    now = now or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    try:
        spec = load_json(spec_path)
    except ValueError as e:
        raise SystemExit(f"{spec_path}: not valid JSON: {e}")
    ctx = Context(spec_path, spec, load_catalog(), dict(opts or {}))
    found, ran, skipped = [], set(), {}
    for name, mod in ALL.items():
        if (only and name not in only) or name in skip:
            skipped[name] = "not selected"
            continue
        try:
            fs = mod.run(ctx)
        except Skip as e:
            skipped[name] = str(e)
            continue
        found += fs
        ran |= set(mod.CHECKS)
        if name == "mass":   # sizing uses the mass errors' proposed fixes, or one typo poisons every motor
            ctx.opts["mass_fixes"] = [f for f in fs if f["severity"] == "error" and "after" in f and f.get("field")]
        if verbose:
            print(f"  {name:13s} {len(fs)} finding(s)")
    # Two checks can flag the same thing under one id; keep the first.
    uniq = {}
    for f in found:
        uniq.setdefault(f["id"], f)
    old = load_json(out_path).get("corrections", []) if out_path.exists() else []
    doc = {"corrections_version": "0.1", "source_spec": rel(spec_path),
           "corrections": merge(sort_findings(list(uniq.values())), old, ran, now)}
    schema = load_json(REPO / "spec" / "corrections.schema.json")
    errs = sorted(Draft202012Validator(schema).iter_errors(doc), key=str)
    if errs:
        raise SystemExit("internal error, corrections do not match the schema:\n" + "\n".join(
            f"  {'/'.join(map(str, e.absolute_path))}: {e.message}" for e in errs[:10]))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(out_path, doc)
    if verbose:
        for name, why in skipped.items():
            if why != "not selected":
                print(f"  {name:13s} skipped: {why}")
        for k, msg in ctx.log:
            print(f"  [{k}] {msg}")
    return {"doc": doc, "skipped": skipped, "out": out_path}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("spec", type=Path)
    ap.add_argument("--out", type=Path, help="corrections file (default: next to the spec)")
    ap.add_argument("--only", action="append", choices=sorted(ALL), help="run only these checks (repeatable)")
    ap.add_argument("--skip", action="append", default=[], choices=sorted(ALL), help="skip these checks (repeatable)")
    ap.add_argument("--quick", action="store_true", help="sim: load only, no joint sweep or stand test")
    ap.add_argument("--mjcf", type=Path, help="MuJoCo model to check (default: assets.mjcf or sim/<id>/)")
    ap.add_argument("--bom", type=Path, help="parts list CSV (default: the provenance file of kind 'bom')")
    ap.add_argument("--sizing-report", type=Path, help="use this engine/sizing report instead of running sizing")
    ap.add_argument("--sizing-arg", action="append", default=[], help="extra argument for engine/sizing/size.py")
    a = ap.parse_args(argv)
    opts = {"quick": a.quick, "mjcf": a.mjcf, "bom": a.bom, "sizing_report": a.sizing_report,
            "sizing_args": a.sizing_arg}
    print(f"checking {rel(a.spec)}")
    r = check(a.spec, a.out, a.only, a.skip, opts)
    cs = r["doc"]["corrections"]
    n = {s: sum(c["severity"] == s for c in cs) for s in ("error", "warning", "info")}
    fix = sum("after" in c for c in cs)
    print(f"wrote {rel(r['out'])}: {n['error']} errors, {n['warning']} warnings, {n['info']} info; "
          f"{fix} with an automatic fix")
    for c in cs:
        mark = {"accepted": "✓", "rejected": "✗"}.get(c["status"], " ")
        print(f"  {mark} {c['severity']:7s} {c['id']}")


if __name__ == "__main__":
    main()
