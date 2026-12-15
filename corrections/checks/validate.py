"""Schema and cross-reference errors, from the project's own validator (spec/validate.py).

spec/validate.py checks every spec in spec/examples/ and takes no path, so this runs an unmodified copy of it
in a temporary repo layout whose spec/examples/ holds only the spec under test (the catalog is linked in).
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from common import REPO, finding, ptr_get, short_hash, slug, snake, esc
from checks import Context

CHECKS = ("validate",)
LABEL_RE = re.compile(r"^[a-z][a-z0-9_]*$")
LABEL_FIELDS = ("label", "name", "parent", "child", "joint", "drives", "part")


def run_validator(spec_path: Path) -> tuple[int, list[str]]:
    with tempfile.TemporaryDirectory(prefix="daedalus-validate-") as td:
        t = Path(td)
        (t / "spec" / "examples").mkdir(parents=True)
        for f in (REPO / "spec").glob("*.json"):
            shutil.copy(f, t / "spec" / f.name)
        shutil.copy(REPO / "spec" / "validate.py", t / "spec" / "validate.py")
        (t / "actuators").symlink_to(REPO / "actuators", target_is_directory=True)
        name = "spec_under_test.robot.json"
        shutil.copy(spec_path, t / "spec" / "examples" / name)
        r = subprocess.run([sys.executable, str(t / "spec" / "validate.py")], capture_output=True, text=True, timeout=120)
        prefix = f"spec/examples/{name}: "
        lines = [l[len(prefix):] for l in (r.stdout + r.stderr).splitlines() if l.startswith(prefix)]
        return r.returncode, lines


def run(ctx: Context) -> list[dict]:
    code, lines = run_validator(ctx.spec_path)
    spec = ctx.spec
    labels = {p.get("label") for p in spec.get("parts", [])}
    joint_names = {j.get("name") for j in spec.get("joints", [])}
    out = []
    for line in lines:
        m = re.match(r"^([^:]+): (.*)$", line)
        loc, msg = (m.group(1), m.group(2)) if m and ("/" in m.group(1) or m.group(1) == "(root)") else (None, line)
        if loc is not None:
            out.append(_schema_error(spec, loc, msg, labels))
        else:
            out.append(_xref_error(spec, msg, labels, joint_names))
    if code != 0 and not lines:
        out.append(finding("validate-crash", "error", "other", "spec", "", "The Daedalus validator could not read "
                           "this design file at all, so none of its contents could be checked.", "validate",
                           details="spec/validate.py exited with an error and no per-field message"))
    return out


def _schema_error(spec, loc, msg, labels) -> dict:
    ptr = "" if loc == "(root)" else "/" + "/".join(esc(t) for t in loc.split("/"))
    before = ptr_get(spec, ptr, None) if ptr else None
    key = loc.split("/")[-1]
    fid = f"validate-{slug(loc)}-{short_hash(msg)[:6]}"
    if "does not match" in msg and key in LABEL_FIELDS and isinstance(before, str):
        new = snake(before)
        ok = bool(LABEL_RE.match(new))
        # A renamed part label must not collide with another part's label.
        if key == "label" and loc.startswith("parts/") and new in labels and new != before:
            ok = False
        reason = (f"The name '{before}' does not follow the Daedalus naming rule (lower-case words joined by "
                  f"underscores, starting with a letter), so the 3D viewer, simulator and parts list can't match it up.")
        if ok:
            reason += f" Renaming it '{new}' (here and everywhere it is referred to) fixes that."
        kind, ref = _target(spec, loc, ptr)
        return finding(fid, "error", "naming", kind, ref, reason, "validate", field=ptr, before=before,
                       after=new if ok else None, details=f"{loc}: {msg}")
    if "is not valid under any of the given schemas" in msg or "is not one of" in msg:
        reason = f"The value at {loc} is not one of the values Daedalus understands, so tools will ignore or reject it."
    elif "is a required property" in msg:
        reason = f"Something Daedalus needs is missing at {loc}: {msg.split(' is a required')[0]}."
    elif "Additional properties are not allowed" in msg:
        reason = f"The design has fields at {loc} that the Daedalus format does not define; they would be lost."
    else:
        reason = f"The value at {loc} does not fit the Daedalus format ({msg})."
    kind, ref = _target(spec, loc, ptr or "/")
    return finding(fid, "error", "other", kind, ref, reason, "validate", field=ptr or None,
                   before=before, details=f"{loc}: {msg}")


def _target(spec, loc, ptr):
    t = loc.split("/")
    if len(t) >= 2 and t[0] in ("parts", "joints") and t[1].isdigit():
        item = ptr_get(spec, f"/{t[0]}/{t[1]}", {}) or {}
        ref = item.get("label" if t[0] == "parts" else "name")
        if isinstance(ref, str):
            return ("part" if t[0] == "parts" else "joint"), ref
    return "spec", ptr


def _xref_error(spec, msg, labels, joint_names) -> dict:
    fid = f"validate-{short_hash(msg)}"
    m = re.match(r"joint (\S+) (parent|child) '(.*)' is not a part label", msg)
    if m:
        j, end, val = m.groups()
        i = next((k for k, x in enumerate(spec["joints"]) if x.get("name") == j), None)
        return finding(f"validate-joint-{j}-{end}", "error", "kinematics", "joint", j,
                       f"Joint '{j}' says its {end} is '{val}', but no part has that name, so the robot falls apart "
                       f"at this joint in the viewer and simulator.", "validate",
                       field=f"/joints/{i}/{end}" if i is not None else None, before=val, details=msg)
    m = re.match(r"(joint|part) (\S+) uses unknown actuator '(.*)'", msg)
    if m:
        kind, ref, act = m.groups()
        coll = "joints" if kind == "joint" else "parts"
        key = "name" if kind == "joint" else "label"
        i = next((k for k, x in enumerate(spec[coll]) if x.get(key) == ref), None)
        return finding(f"validate-{kind}-{ref}-actuator", "error", "actuator", kind if kind == "joint" else "part", ref,
                       f"The motor '{act}' named for {kind} '{ref}' is not in the Daedalus actuator catalog, so its "
                       f"torque, mass and size are unknown and it can't be checked or bought from the parts list.",
                       "validate", field=f"/{coll}/{i}/actuator" if i is not None else None, before=act, details=msg)
    m = re.match(r"actuator part (\S+) has no 'drives' joint", msg)
    if m:
        lab = m.group(1)
        i = next((k for k, x in enumerate(spec["parts"]) if x.get("label") == lab), None)
        guess = lab[len("actuator_"):] if lab.startswith("actuator_") else None
        after = guess if guess in joint_names else None
        reason = f"Motor part '{lab}' doesn't say which joint it turns."
        if after:
            reason += f" Its name says it drives joint '{after}'."
        return finding(f"validate-part-{lab}-drives", "error", "naming", "part", lab, reason, "validate",
                       field=f"/parts/{i}/drives" if i is not None else None, after=after, details=msg)
    if msg.startswith("duplicate part labels"):
        return finding(fid, "error", "naming", "spec", "/parts", "Two or more parts share the same name, so the "
                       "viewer and simulator can't tell them apart.", "validate", details=msg)
    if msg.startswith("duplicate joint names"):
        return finding(fid, "error", "naming", "spec", "/joints", "Two or more joints share the same name, so the "
                       "simulator and the motor controller can't tell them apart.", "validate", details=msg)
    m = re.match(r"(prismatic|revolute) joint (\S+) must use (\S+), not (\S+)", msg)
    if m:
        typ, j, good, bad = m.groups()
        return finding(f"validate-joint-{j}-limit-units", "error", "kinematics", "joint", j,
                       f"Joint '{j}' is a {'sliding' if typ == 'prismatic' else 'turning'} joint but its range is given "
                       f"in {'degrees' if bad == 'limits_deg' else 'millimetres'}.", "validate", details=msg)
    return finding(fid, "error", "other", "spec", "/", f"The design file has an inconsistency: {msg}.", "validate",
                   details=msg)
