# /// script
# requires-python = ">=3.10"
# dependencies = ["jsonschema>=4.21"]
# ///
"""Regression guard for wave 5 (docs/plans/DYNAMIC_LEGS_PLAN_v2.md, section 3, gate G0).

    uv run tools/regression_guard.py            # compare against feat/portal-ui
    uv run tools/regression_guard.py --base <ref>

Proves that work on a new robot leaves every existing robot alone:

1. Files: no file that belongs to an existing robot differs from the base ref (committed, staged,
   working-tree or untracked): its spec, sim/<id>/, GLB, capability folder, training TOML,
   committed sizing reports and the sizing inputs those reports name.
2. Sizing: every committed engine/sizing/out/<id>.sizing.json is re-run with the inputs and
   settings it records, into a temporary folder, and the JSON (report and sized spec) must match,
   ignoring run metadata (timestamps, commit ids). A report whose recorded inputs are missing from
   the repo cannot be re-run; it is listed as SKIP with the missing file, and the file check
   still covers it.
3. Schema: spec/validate.py passes (every spec and the catalog validate against the current schemas).

"Existing robots" are the specs in spec/examples/ at the base ref. Exit status 0 only if all pass.
Read-only: it writes nothing inside the repo.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIZE = ROOT / "engine" / "sizing" / "size.py"
OUT = ROOT / "engine" / "sizing" / "out"
# Run metadata that may legitimately change between runs (the report format has none today).
METADATA_KEYS = {"timestamp", "generated_at", "created_at", "date", "commit", "git_commit", "git_sha", "git", "run_id", "duration_s", "elapsed_s"}


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True, text=True).stdout


def existing_robots(base: str) -> dict[str, str]:
    """id -> spec path, from spec/examples/ at the base ref."""
    robots = {}
    for path in git("ls-tree", "--name-only", f"{base}:spec/examples").split():
        if path.endswith(".robot.json"):
            spec = json.loads(git("show", f"{base}:spec/examples/{path}"))
            robots[spec["id"]] = f"spec/examples/{path}"
    return robots


def robot_paths(base: str, robots: dict[str, str]) -> list[str]:
    paths = set(robots.values())
    for rid in robots:
        paths |= {
            f"sim/{rid}/",
            f"portal/public/models/{rid}.glb",
            f"portal/public/capabilities/{rid}/",
            f"training/locomotion/robots/{rid}.toml",
            f"training/locomotion/runs/{rid}/",
        }
    # committed sizing reports and the inputs they name
    for path in git("ls-tree", "--name-only", f"{base}:engine/sizing/out").split():
        paths.add(f"engine/sizing/out/{path}")
        if path.endswith(".sizing.json"):
            inputs = json.loads(git("show", f"{base}:engine/sizing/out/{path}")).get("inputs", {})
            for key, val in inputs.items():
                if isinstance(val, str) and key != "catalog":  # catalog may grow additively; check 2 covers it
                    paths.add(val)
    return sorted(paths)


def check_files(base: str, paths: list[str]) -> list[str]:
    changed = git("diff", "--name-only", base, "--", *paths).split()
    untracked = git("ls-files", "--others", "--exclude-standard", "--", *paths).split()
    return [f"changed vs {base}: {p}" for p in changed] + [f"untracked: {p}" for p in untracked]


def strip_metadata(x):
    if isinstance(x, dict):
        return {k: strip_metadata(v) for k, v in x.items() if k not in METADATA_KEYS}
    if isinstance(x, list):
        return [strip_metadata(v) for v in x]
    return x


def first_diff(a, b, path="$"):
    if type(a) is not type(b):
        return f"{path}: {type(a).__name__} != {type(b).__name__}"
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                return f"{path}.{k}: only in {'committed' if k in a else 're-run'}"
            d = first_diff(a[k], b[k], f"{path}.{k}")
            if d:
                return d
        return None
    if isinstance(a, list):
        if len(a) != len(b):
            return f"{path}: length {len(a)} != {len(b)}"
        for i, (u, v) in enumerate(zip(a, b)):
            d = first_diff(u, v, f"{path}[{i}]")
            if d:
                return d
        return None
    return None if a == b else f"{path}: {a!r} != {b!r}"


def sizing_args(report: dict) -> tuple[list[str], list[str]]:
    """CLI arguments that reproduce a committed report, and any recorded input that is missing."""
    inp, st = report["inputs"], report["settings"]
    args, missing = [inp["spec"]], []
    flags = {"catalog": "--catalog", "overrides": "--overrides", "pose_set": "--pose-set", "poses": "--poses",
             "trajectory": "--trajectory", "mjcf": "--mjcf", "inertials_from": "--inertials-from"}
    for key, flag in flags.items():
        if inp.get(key):
            args += [flag, inp[key]]
    for p in [inp["spec"]] + [inp[k] for k in flags if inp.get(k)]:
        if not (ROOT / p).exists():
            missing.append(p)
    args += ["--basis", st["basis"], "--steps", str(st["sweep_steps"]), "--max-poses", str(st["max_poses"]),
             "--required", st["required_from"], "--cop-excursion", str(st["cop_excursion"])]
    if not st["sweep"]:
        args.append("--no-sweep")
    if not st["balance"]:
        args.append("--no-balance")
    return args, missing


def base_rerun(base: str, args: list[str], rid: str, suffix: str, tmp: str):
    """Re-run sizing in an export of the base ref; returns the output JSON (or None if it can't run)."""
    tree = Path(tmp) / "base-tree"
    if not tree.exists():
        tree.mkdir()
        archive = subprocess.run(["git", "-C", str(ROOT), "archive", base], check=True, capture_output=True).stdout
        subprocess.run(["tar", "-x", "-C", str(tree)], input=archive, check=True)
    out = Path(tmp) / "base-out"
    if not (out / f"{rid}.sizing.json").exists():
        out.mkdir(exist_ok=True)
        run = subprocess.run([sys.executable, str(tree / "engine" / "sizing" / "size.py"), *args, "--out", str(out)],
                             cwd=tree, capture_output=True, text=True)
        if run.returncode != 0:
            return None
    p = out / f"{rid}{suffix}"
    return json.loads(p.read_text()) if p.exists() else None


def check_sizing(base: str) -> tuple[list[str], list[str], list[str], list[str]]:
    """A re-run that differs from the committed report is a regression only if it also differs from a re-run of the
    base ref's code and inputs; otherwise the committed report was already stale at the base (listed, not failed)."""
    fails, skips, passes, stale = [], [], [], []
    with tempfile.TemporaryDirectory(prefix="daedalus-guard-") as tmp:
        for rep_path in sorted(OUT.glob("*.sizing.json")):
            committed = json.loads(rep_path.read_text())
            rid = committed["robot"]
            args, missing = sizing_args(committed)
            if missing:
                skips.append(f"{rid}: recorded input missing from the repo: {', '.join(missing)}")
                continue
            run = subprocess.run([sys.executable, str(SIZE), *args, "--out", tmp], cwd=ROOT, capture_output=True, text=True)
            if run.returncode != 0:
                fails.append(f"{rid}: size.py exit {run.returncode}: {run.stderr.strip()[-400:]}")
                continue
            for suffix in (".sizing.json", ".sized.robot.json"):
                ref = OUT / f"{rid}{suffix}"
                new = Path(tmp) / f"{rid}{suffix}"
                if not ref.exists():
                    continue
                if not new.exists():
                    fails.append(f"{rid}{suffix}: not produced by the re-run")
                    continue
                head = strip_metadata(json.loads(new.read_text()))
                d = first_diff(strip_metadata(json.loads(ref.read_text())), head)
                if not d:
                    passes.append(f"{rid}{suffix}")
                    continue
                b = base_rerun(base, args, rid, suffix, tmp)
                if b is not None and first_diff(strip_metadata(b), head) is None:
                    stale.append(f"{rid}{suffix}: committed report already stale at {base} (first difference {d[:160]}); "
                                 f"re-run identical to {base}'s re-run")
                else:
                    fails.append(f"{rid}{suffix}: differs at {d[:300]}")
    return fails, skips, passes, stale


def check_schema() -> list[str]:
    run = subprocess.run([sys.executable, str(ROOT / "spec" / "validate.py")], cwd=ROOT, capture_output=True, text=True)
    return [] if run.returncode == 0 else [ln for ln in (run.stdout + run.stderr).splitlines() if ln.strip()]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="feat/portal-ui", help="ref the existing robots are compared with")
    a = ap.parse_args()

    robots = existing_robots(a.base)
    print(f"Base {a.base} @ {git('rev-parse', '--short', a.base).strip()}; existing robots: {', '.join(sorted(robots))}")
    ok = True

    file_fails = check_files(a.base, robot_paths(a.base, robots))
    print(f"\n1. Existing robots' files: {'PASS' if not file_fails else 'FAIL'}")
    for f in file_fails:
        print(f"   {f}")
    ok &= not file_fails

    s_fail, s_skip, s_pass, s_stale = check_sizing(a.base)
    print(f"\n2. Sizing re-run vs committed reports: {'PASS' if not s_fail else 'FAIL'} "
          f"({len(s_pass)} identical, {len(s_stale)} stale at base, {len(s_fail)} differ, {len(s_skip)} skipped)")
    for f in s_pass:
        print(f"   same  {f}")
    for f in s_stale:
        print(f"   STALE {f}")
    for f in s_fail:
        print(f"   DIFF  {f}")
    for f in s_skip:
        print(f"   SKIP  {f}")
    ok &= not s_fail

    v_fail = check_schema()
    print(f"\n3. Specs and catalog validate: {'PASS' if not v_fail else 'FAIL'}")
    for f in v_fail:
        print(f"   {f}")
    ok &= not v_fail

    print(f"\nG0 guard: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
