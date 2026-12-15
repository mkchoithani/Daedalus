# /// script
# requires-python = ">=3.12"
# dependencies = ["jsonschema>=4.21"]
# ///
"""Write the corrected spec: the imported spec plus every accepted correction, then validate it.

    uv run corrections/apply.py imports/<id>/<id>.imported.robot.json imports/<id>/corrections.json
        # -> imports/<id>/<id>.robot.json

The imported spec is never changed. A correction is applied only if it is accepted, has a field and an
`after`, and the value at its field still equals its `before` (else it is skipped and reported: the import
changed since the check). The output is checked with spec/validate.py; exit status 1 if it fails.
"""
from __future__ import annotations

import argparse
import copy
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import default_corrected_path, load_json, ptr_get, ptr_set, rel, write_json  # noqa: E402
from checks.validate import run_validator  # noqa: E402

MISSING = object()


def apply(spec: dict, corrections: list[dict], force: bool = False) -> tuple[dict, list[str], list[str]]:
    out = copy.deepcopy(spec)
    applied, skipped = [], []
    for c in corrections:
        if c.get("status") != "accepted":
            continue
        if "field" not in c or "after" not in c:
            skipped.append(f"{c['id']}: accepted but has no automatic fix (change it by hand)")
            continue
        cur = ptr_get(out, c["field"], MISSING)
        if "before" in c and not force:
            if cur is MISSING or cur != c["before"]:
                skipped.append(f"{c['id']}: {c['field']} is {'missing' if cur is MISSING else repr(cur)} in the "
                               f"spec, expected {c['before']!r}; re-run check.py")
                continue
        elif "before" not in c and cur is not MISSING and cur != c["after"] and not force:
            skipped.append(f"{c['id']}: {c['field']} already holds {cur!r}; the correction expected it empty")
            continue
        try:
            ptr_set(out, c["field"], copy.deepcopy(c["after"]))
        except (KeyError, IndexError, ValueError, TypeError) as e:
            skipped.append(f"{c['id']}: cannot set {c['field']}: {e}")
            continue
        applied.append(c["id"])
    return out, applied, skipped


def consistency(spec: dict) -> list[str]:
    """Warnings for half-applied pairs, e.g. a joint's motor changed but not its motor body."""
    warn = []
    acts = {j.get("name"): j.get("actuator") for j in spec.get("joints", [])}
    for p in spec.get("parts", []):
        d = p.get("drives")
        if d and p.get("actuator") and acts.get(d) and acts[d] != p["actuator"]:
            warn.append(f"part {p['label']} is {p['actuator']} but joint {d} uses {acts[d]}: accept or reject both")
    return warn


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("spec", type=Path, help="the spec as imported")
    ap.add_argument("corrections", type=Path)
    ap.add_argument("--out", type=Path, help="corrected spec (default: <id>.robot.json next to the import)")
    ap.add_argument("--force", action="store_true", help="apply even where the spec no longer matches `before`")
    a = ap.parse_args(argv)
    spec = load_json(a.spec)
    corr = load_json(a.corrections)
    out_path = a.out or default_corrected_path(a.spec)
    if out_path.resolve() == a.spec.resolve():
        raise SystemExit("refusing to overwrite the imported spec")
    new, applied, skipped = apply(spec, corr.get("corrections", []), a.force)
    if "provenance" in new:
        new["provenance"]["corrections"] = os.path.relpath(a.corrections.resolve(), out_path.resolve().parent)
    write_json(out_path, new)
    print(f"wrote {rel(out_path)}: {len(applied)} correction(s) applied, {len(skipped)} skipped")
    for s in skipped:
        print(f"  skipped {s}")
    for w in consistency(new):
        print(f"  warning: {w}")
    code, errs = run_validator(out_path)
    if errs or code:
        print("corrected spec does not validate:")
        for e in errs:
            print(f"  {e}")
        sys.exit(1)
    print("corrected spec validates")


if __name__ == "__main__":
    main()
