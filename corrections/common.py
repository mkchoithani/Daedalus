"""Shared helpers for the corrections tools: paths, loading, findings, JSON pointers, merging."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CATALOG = REPO / "actuators" / "catalog.json"
SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}
DECIDED = ("accepted", "rejected")


def load_json(p: Path):
    return json.loads(Path(p).read_text())


def write_json(p: Path, doc) -> None:
    Path(p).write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n")


def load_catalog() -> dict[str, dict]:
    return {a["id"]: a for a in load_json(CATALOG).get("actuators", [])}


def rel(p: Path) -> str:
    """Path relative to the repo when inside it, else absolute."""
    p = Path(p).resolve()
    try:
        return str(p.relative_to(REPO))
    except ValueError:
        return str(p)


def slug(s: str) -> str:
    s = re.sub(r"[^a-z0-9_-]+", "-", str(s).lower()).strip("-_")
    return s or "x"


def short_hash(*parts) -> str:
    return hashlib.sha1("|".join(str(p) for p in parts).encode()).hexdigest()[:8]


def snake(s: str) -> str:
    """'Upper-Arm Left' -> 'upper_arm_left' (a valid contract label when it starts with a letter)."""
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", str(s))
    s = re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower()
    s = re.sub(r"_+", "_", s)
    if s and not s[0].isalpha():
        s = "p_" + s
    return s


def finding(id, severity, category, kind, ref, reason, check, *, field=None, before=None, after=None,
            value=None, limit=None, unit=None, details=None, has_before=None, has_after=None) -> dict:
    """One correction entry in the corrections.schema.json shape (status 'proposed').

    `before`/`after` are included when given; pass has_before/has_after=True to include a None value."""
    f = {"id": slug(id), "severity": severity, "category": category, "target": {"kind": kind, "ref": str(ref)}}
    if field is not None:
        f["field"] = field
    if before is not None or has_before:
        f["before"] = before
    if after is not None or has_after:
        f["after"] = after
    f["reason"] = reason
    ev = {"check": check}
    if value is not None:
        ev["value"] = round(float(value), 4)
    if limit is not None:
        ev["limit"] = round(float(limit), 4)
    if unit:
        ev["unit"] = unit
    if details:
        ev["details"] = details
    f["evidence"] = ev
    f["status"] = "proposed"
    return f


# ---- JSON pointers (RFC 6901) ----

def _tokens(ptr: str) -> list[str]:
    if ptr in ("", "/"):
        return []
    if not ptr.startswith("/"):
        raise ValueError(f"not a JSON pointer: {ptr!r}")
    return [t.replace("~1", "/").replace("~0", "~") for t in ptr[1:].split("/")]


def ptr_get(doc, ptr: str, default=KeyError):
    cur = doc
    try:
        for t in _tokens(ptr):
            cur = cur[int(t)] if isinstance(cur, list) else cur[t]
        return cur
    except (KeyError, IndexError, ValueError, TypeError):
        if default is KeyError:
            raise KeyError(ptr)
        return default


def ptr_set(doc, ptr: str, value) -> None:
    toks = _tokens(ptr)
    if not toks:
        raise ValueError("cannot replace the whole document")
    parent = ptr_get(doc, "/" + "/".join(t.replace("~", "~0").replace("/", "~1") for t in toks[:-1])) if len(toks) > 1 else doc
    last = toks[-1]
    if isinstance(parent, list):
        if last == "-":
            parent.append(value)
        else:
            parent[int(last)] = value
    else:
        parent[last] = value


def esc(token: str) -> str:
    return str(token).replace("~", "~0").replace("/", "~1")


# ---- merging a new run with an existing corrections file ----

def merge(new: list[dict], old: list[dict], ran_checks: set[str], when: str) -> list[dict]:
    """Keep the user's decisions across re-runs.

    - Same id, same before/after: an accepted/rejected decision (with decided_by/at and note) is kept.
    - Same id, but the proposed fix changed: back to 'proposed', with a note saying what was decided before.
    - An old entry the latest run did not produce: dropped if still 'proposed' and its check ran; kept
      (with a note) if it was decided; kept unchanged if its check did not run this time.
    """
    old_by_id = {c["id"]: c for c in old}
    out = []
    seen = set()
    for f in new:
        seen.add(f["id"])
        o = old_by_id.get(f["id"])
        if o and o.get("status") in DECIDED:
            same = o.get("before") == f.get("before") and o.get("after") == f.get("after")
            if same:
                for k in ("status", "decided_by", "decided_at", "note"):
                    if k in o:
                        f[k] = o[k]
            else:
                f["note"] = (f"Re-opened {when[:10]}: this was {o['status']} when the proposed fix was "
                             f"{json.dumps(o.get('after'))}; the latest check proposes {json.dumps(f.get('after'))}.")
        elif o and "note" in o:
            f["note"] = o["note"]
        out.append(f)
    for o in old:
        if o["id"] in seen:
            continue
        check = (o.get("evidence") or {}).get("check", "")
        if check not in ran_checks:
            out.append(o)
        elif o.get("status") in DECIDED:
            o = dict(o)
            msg = f"Not found by the check run of {when[:10]}; kept because it was {o['status']}."
            if msg not in o.get("note", ""):
                o["note"] = (o.get("note", "") + " " + msg).strip()
            out.append(o)
    return sort_findings(out)


def sort_findings(fs: list[dict]) -> list[dict]:
    return sorted(fs, key=lambda f: (SEVERITY_ORDER.get(f["severity"], 9), f["category"], f["id"]))


def git_tracked(paths: list[Path]) -> list[str]:
    """Which of these paths (files or folders) git tracks in this repo."""
    out = []
    for p in paths:
        try:
            r = subprocess.run(["git", "ls-files", "--", str(p)], cwd=REPO, capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            continue
        out += [l for l in r.stdout.splitlines() if l.strip()]
    return out


def default_corrections_path(spec_path: Path) -> Path:
    """imports/<id>/<id>.imported.robot.json -> imports/<id>/corrections.json;
    anything else: <name>.robot.json -> <name>.corrections.json next to it."""
    spec_path = Path(spec_path)
    if spec_path.name.endswith(".imported.robot.json"):
        return spec_path.with_name("corrections.json")
    stem = spec_path.name.removesuffix(".json").removesuffix(".robot")
    return spec_path.with_name(stem + ".corrections.json")


def default_corrected_path(spec_path: Path) -> Path:
    """imports/<id>/<id>.imported.robot.json -> imports/<id>/<id>.robot.json; else <name>.corrected.robot.json."""
    spec_path = Path(spec_path)
    if spec_path.name.endswith(".imported.robot.json"):
        return spec_path.with_name(spec_path.name.replace(".imported.robot.json", ".robot.json"))
    stem = spec_path.name.removesuffix(".json").removesuffix(".robot")
    return spec_path.with_name(stem + ".corrected.robot.json")


def resolve_asset(spec_path: Path, p: str | None) -> Path | None:
    """An asset path from the spec: tried relative to the repo, then to the spec's folder."""
    if not p:
        return None
    here = Path(spec_path).resolve().parent
    # Repo root, the spec's folder, then its ancestors (an import's paths are relative to its own checkout).
    for base in (REPO, here, *here.parents):
        q = (base / p)
        if q.exists():
            return q.resolve()
    return None
