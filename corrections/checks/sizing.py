"""Actuators below the torque margin, from engine/sizing (run unmodified, output to a temp folder).

When engine/sizing/out/<id>.sizing.json was made from this same spec file, its inputs (overrides, pose set) are
reused, so the result matches the published sizing report.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from common import REPO, finding, load_json, ptr_set, rel
from checks import Context, Skip

CHECKS = ("sizing",)
SIZE = REPO / "engine" / "sizing" / "size.py"


def sizing_args(ctx: Context) -> list[str]:
    args = list(ctx.opts.get("sizing_args") or [])
    if args:
        return args
    prev = REPO / "engine" / "sizing" / "out" / f"{ctx.spec.get('id')}.sizing.json"
    if prev.exists():
        try:
            p = load_json(prev)
        except ValueError:
            return args
        if p.get("inputs", {}).get("spec") == rel(ctx.spec_path):
            inp, st = p["inputs"], p.get("settings", {})
            for k, flag in (("overrides", "--overrides"), ("pose_set", "--pose-set"), ("poses", "--poses"),
                            ("trajectory", "--trajectory")):
                if inp.get(k):
                    args += [flag, str(REPO / inp[k])]
            if st.get("max_poses"):
                args += ["--max-poses", str(st["max_poses"])]
            return args
    # No published report for this file: legged robots get the realistic biped pose set when its joints exist
    # here, as the sizing README recommends (the plain limit sweep counts poses no walking robot uses).
    ps = REPO / "engine" / "sizing" / "poses" / "biped.realistic.json"
    if ctx.spec.get("morphology") in ("biped", "biped_arms", "humanoid") and ps.exists():
        names = {j.get("name") for j in ctx.spec.get("joints", [])}
        used = {k for p in load_json(ps).get("poses", []) for k in p.get("q_deg", {})}
        if used and used <= names:
            args += ["--pose-set", str(ps)]
    return args


def run_sizing(ctx: Context) -> dict:
    with tempfile.TemporaryDirectory(prefix="daedalus-sizing-") as td:
        spec_in = ctx.spec_path
        fixes = ctx.opts.get("mass_fixes") or []
        if fixes:
            spec = json.loads(json.dumps(ctx.spec))
            for f in fixes:
                ptr_set(spec, f["field"], f["after"])
            spec_in = Path(td) / "in" / ctx.spec_path.name
            spec_in.parent.mkdir()
            spec_in.write_text(json.dumps(spec))
        cmd = [sys.executable, str(SIZE), str(spec_in), "--out", td] + sizing_args(ctx)
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800, cwd=REPO)
        reps = list(Path(td).glob("*.sizing.json"))
        if not reps:
            tail = (r.stderr or r.stdout).strip().splitlines()[-1:] or ["no output"]
            raise Skip(f"engine/sizing could not size this design: {tail[0]}")
        rep = load_json(reps[0])
        shown = [rel(Path(c)) if c.startswith(str(REPO)) else c for c in cmd[2:3] + cmd[5:]]
        rep["_cmd"] = "uv run engine/sizing/size.py " + " ".join(shown)
        if fixes:
            rep["_cmd"] = (f"sized with the proposed mass fixes applied ({', '.join(f['id'] for f in fixes)}); "
                           f"if you reject those, re-run the check; " + rep["_cmd"].replace(str(spec_in), rel(ctx.spec_path)))
        return rep


def run(ctx: Context) -> list[dict]:
    if ctx.opts.get("sizing_report"):
        rep = load_json(ctx.opts["sizing_report"])
    else:
        rep = run_sizing(ctx)
    ctx.log.append(("sizing", f"{rep['summary']['pass']} pass, {rep['summary']['fail']} fail"))
    cat = ctx.catalog
    out = []
    joints = ctx.spec.get("joints", [])
    for jr in rep.get("joints", []):
        name = jr["joint"]
        i = ctx.joint_index(name)
        if i is None:
            continue
        j = joints[i]
        if jr.get("status") == "fail":
            cur = jr.get("actuator")
            rec = (jr.get("recommended") or {}).get("id")
            cap = jr.get("capacity", {}) or {}
            need = jr.get("required_torque_nm") or 0
            target = rep.get("settings", {}).get("torque_margin_target", 1.5)
            a_cur, a_rec = cat.get(cur, {}), cat.get(rec, {})
            reason = (f"The motor at joint '{name}' ({a_cur.get('vendor', '')} {a_cur.get('model', cur)}) is too weak: "
                      f"holding the robot in its hardest {'realistic pose' if jr.get('required_source') == 'realistic' else 'position within its joint ranges'} needs {need:.2f} N·m, and the motor gives "
                      f"{cap.get('value_nm', 0):g} N·m continuously, a safety factor of {jr.get('margin') or 0:.2f} "
                      f"where {target:g} is needed. It would overheat or sag.")
            after = None
            if rec and rec != cur:
                after = rec
                reason += (f" Swap it for the {a_rec.get('vendor', '')} {a_rec.get('model', rec)} "
                           f"({a_rec.get('rated_torque_nm', a_rec.get('peak_torque_nm', '?'))} N·m"
                           f"{'' if a_rec.get('verified') else ', datasheet not yet verified'}).")
            details = (f"required from {jr.get('required_source')} pose "
                       f"{(jr.get(jr.get('required_source') or 'envelope') or {}).get('pose')}; "
                       f"capacity basis {cap.get('basis')}; recommendation: {(jr.get('recommended') or {}).get('reason')}; "
                       f"command: {rep.get('_cmd', '')}")
            ev = dict(value=jr.get("margin") or 0, limit=target, unit="x (capacity / required)", details=details)
            out.append(finding(f"sizing-{name}", "error", "actuator", "joint", name, reason, "sizing",
                               field=f"/joints/{i}/actuator", before=j.get("actuator"), after=after, **ev))
            # The motor body part that drives this joint carries the same catalog id.
            for k, p in enumerate(ctx.spec.get("parts", [])):
                if p.get("drives") == name and p.get("actuator") == cur and after:
                    out.append(finding(f"sizing-{name}-body", "error", "actuator", "part", p["label"],
                                       f"The motor body '{p['label']}' must change with joint '{name}': accept this "
                                       f"together with the joint's correction so the 3D model and parts list match.",
                                       "sizing", field=f"/parts/{k}/actuator", before=cur, after=after, **ev))
        elif jr.get("status") == "no_actuator" and j.get("type") == "revolute" and not j.get("mimic") \
                and (jr.get("required_torque_nm") or 0) > 0:
            rec = (jr.get("recommended") or {}).get("id")
            out.append(finding(f"sizing-no-actuator-{name}", "warning", "actuator", "joint", name,
                               f"Joint '{name}' moves but has no motor named, and it must hold "
                               f"{jr['required_torque_nm']:.2f} N·m."
                               + (f" The lightest catalog motor that holds it is '{rec}'." if rec else ""),
                               "sizing", field=f"/joints/{i}/actuator", after=rec,
                               value=jr["required_torque_nm"], unit="N·m"))
        need = jr.get("required_torque_nm")
        had = j.get("required_torque_nm")
        if need and had is not None and had > 0 and abs(need / had - 1) > 0.10:
            out.append(finding(f"sizing-required-torque-{name}", "info", "actuator", "joint", name,
                               f"The design records {had:g} N·m as the torque joint '{name}' needs, but the sizing "
                               f"check finds {need:.2f} N·m. The recorded number is out of date.", "sizing",
                               field=f"/joints/{i}/required_torque_nm", before=had, after=round(need, 3),
                               value=need, limit=had, unit="N·m"))
    return out
