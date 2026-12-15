"""Naming conventions (docs/architecture.md) and joint-tree sanity that the schema cannot express."""
from __future__ import annotations

import math
import re

from common import finding, resolve_asset, rel
from checks import Context

CHECKS = ("naming", "kinematics", "assets")
SIDE_RE = re.compile(r"_(left|right)(_\d+)?$")


def run(ctx: Context) -> list[dict]:
    s = ctx.spec
    parts = s.get("parts", [])
    joints = s.get("joints", [])
    labels = [p.get("label") for p in parts]
    jnames = {j.get("name") for j in joints}
    out = []

    # ---- naming ----
    for i, p in enumerate(parts):
        lab = p.get("label", "")
        if p.get("layer") == "actuators" and p.get("drives") in jnames:
            want = "actuator_" + p["drives"]
            if lab != want:
                out.append(finding(f"naming-actuator-label-{lab}", "warning", "naming", "part", lab,
                                   f"Motor part '{lab}' turns joint '{p['drives']}', so by the Daedalus naming rule it "
                                   f"should be called '{want}'. Renaming touches every joint that refers to it, so it "
                                   f"is left to the designer.", "naming", details=f"expected label {want}"))
        m = SIDE_RE.search(lab)
        if m:
            side = m.group(1)
            if "side" not in p:
                out.append(finding(f"naming-side-{lab}", "info", "naming", "part", lab,
                                   f"Part '{lab}' is named as a {side}-side part but doesn't say which side it is on; "
                                   f"the viewer uses the side to mirror and group parts.", "naming",
                                   field=f"/parts/{i}/side", after=side))
            elif p["side"] != side:
                out.append(finding(f"naming-side-{lab}", "warning", "naming", "part", lab,
                                   f"Part '{lab}' is named as a {side}-side part but is marked as on the {p['side']} "
                                   f"side. One of the two is wrong; check which side it really is on.", "naming",
                                   field=f"/parts/{i}/side", before=p["side"], details=f"label suffix _{side}"))
    for kind, names in (("part", set(labels)), ("joint", jnames)):
        for n in sorted(x for x in names if isinstance(x, str)):
            m = SIDE_RE.search(n)
            if not m:
                continue
            other = n[:m.start()] + "_" + ("right" if m.group(1) == "left" else "left") + (m.group(2) or "")
            if other not in names:
                out.append(finding(f"naming-unpaired-{kind}-{n}", "info", "naming", kind, n,
                                   f"There is a {kind} '{n}' but no matching '{other}'. A two-sided robot usually has "
                                   f"both; check whether one is missing or misnamed.", "naming"))

    # ---- kinematics ----
    for i, j in enumerate(joints):
        name = j.get("name", f"#{i}")
        ax = j.get("axis")
        if isinstance(ax, list) and len(ax) == 3 and all(isinstance(a, (int, float)) for a in ax):
            n = math.sqrt(sum(a * a for a in ax))
            if n < 1e-9:
                out.append(finding(f"kinematics-axis-zero-{name}", "error", "kinematics", "joint", name,
                                   f"Joint '{name}' has no direction (its axis is all zeros), so nothing can say which "
                                   f"way it turns.", "kinematics", field=f"/joints/{i}/axis", before=ax))
            elif abs(n - 1) > 1e-3:
                unit = [round(a / n, 6) for a in ax]
                out.append(finding(f"kinematics-axis-unit-{name}", "warning", "kinematics", "joint", name,
                                   f"Joint '{name}' has its direction written with length {n:.3g} instead of 1. The "
                                   f"direction is clear, so it can be rescaled safely.", "kinematics",
                                   field=f"/joints/{i}/axis", before=ax, after=unit, value=n, limit=1))
        t = j.get("type")
        key = "limits_deg" if t == "revolute" else "limits_mm" if t == "prismatic" else None
        if key and j.get("mimic") is None:
            lim = j.get(key)
            if lim is None:
                out.append(finding(f"kinematics-no-limits-{name}", "warning", "kinematics", "joint", name,
                                   f"Joint '{name}' has no range of motion, so the simulator treats it as free to turn "
                                   f"forever and the motors get no safe stops.", "kinematics", field=f"/joints/{i}/{key}"))
            elif isinstance(lim, list) and len(lim) == 2 and lim[0] > lim[1]:
                out.append(finding(f"kinematics-limits-reversed-{name}", "error", "kinematics", "joint", name,
                                   f"Joint '{name}' has its range written backwards (minimum {lim[0]} is larger than "
                                   f"maximum {lim[1]}). Swapping the two keeps the same range.", "kinematics",
                                   field=f"/joints/{i}/{key}", before=lim, after=[lim[1], lim[0]]))
            elif t == "revolute" and isinstance(lim, list) and len(lim) == 2 and lim[1] - lim[0] > 360:
                out.append(finding(f"kinematics-limits-wide-{name}", "warning", "kinematics", "joint", name,
                                   f"Joint '{name}' can turn {lim[1] - lim[0]:g} degrees, more than a full turn; cables "
                                   f"and printed stops rarely allow that. Check the real range.", "kinematics",
                                   field=f"/joints/{i}/{key}", before=lim, value=lim[1] - lim[0], limit=360, unit="deg"))
            elif isinstance(lim, list) and len(lim) == 2 and not (lim[0] <= 0 <= lim[1]):
                out.append(finding(f"kinematics-limits-exclude-zero-{name}", "warning", "kinematics", "joint", name,
                                   f"Joint '{name}' has a range ({lim[0]} to {lim[1]}) that does not include the pose "
                                   f"the robot is built in, so it starts outside its own limits.", "kinematics",
                                   field=f"/joints/{i}/{key}", before=lim))

    # Joint tree: every part but one is the child of exactly one joint, and there are no loops.
    parents: dict[str, list[str]] = {}
    for j in joints:
        parents.setdefault(j.get("child"), []).append(j.get("name"))
    for child, js in parents.items():
        if child in labels and len(js) > 1:
            out.append(finding(f"kinematics-two-parents-{child}", "error", "kinematics", "part", child,
                               f"Part '{child}' is attached by {len(js)} joints ({', '.join(js)}). A part hangs from "
                               f"one joint only; a closed loop needs a coupling (mimic) instead.", "kinematics",
                               value=len(js), limit=1))
    roots = [l for l in labels if l not in parents]
    if len(roots) > 1:
        out.append(finding("kinematics-loose-parts", "error", "kinematics", "spec", "/joints",
                           f"{len(roots) - 1} part(s) are not attached to the robot by any joint: "
                           f"{', '.join(roots[1:8])}{'…' if len(roots) > 8 else ''}. They would float away in the "
                           f"simulator and have no place in the assembly.", "kinematics", value=len(roots) - 1, limit=0,
                           details=f"root candidates: {roots}"))
    child_to_parent = {j.get("child"): j.get("parent") for j in joints}
    for start in labels:
        seen, cur = set(), start
        while cur in child_to_parent and cur not in seen:
            seen.add(cur)
            cur = child_to_parent[cur]
        if cur in seen and cur == start:
            out.append(finding(f"kinematics-loop-{start}", "error", "kinematics", "part", start,
                               f"Following the joints up from '{start}' comes back to '{start}': the joint tree has a "
                               f"loop, which no simulator or controller can build.", "kinematics"))

    # ---- assets ----
    for key in ("cad_module", "glb", "urdf", "mjcf"):
        p = s.get("assets", {}).get(key)
        if p and resolve_asset(ctx.spec_path, p) is None:
            sev = "warning" if key == "cad_module" else "info"
            out.append(finding(f"assets-missing-{key}", sev, "other", "spec", f"/assets/{key}",
                               f"The design points to a {key.replace('_', ' ')} file '{p}' that isn't there, so the "
                               f"checks that need it could not run.", "assets", field=f"/assets/{key}", before=p))
    return out
