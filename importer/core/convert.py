"""Turn a parsed model (URDF or MJCF) plus parts lists, STEP scans and meshes into a Daedalus robot spec
(0.2, mm / deg / kg, joints in the robot root frame at the source's zero pose) and an import report.

Nothing is invented: a value the source does not give is left out of the spec and listed under `gaps`."""
from __future__ import annotations

import math
import re
from pathlib import Path

import numpy as np

from . import mesh as meshmod
from .model import Model

LAYER_RULES = [  # first match wins; (regex over the original link name, layer, reason)
    (r"camera|imu|lidar|sensor|depth|realsense|tof|mic", "sensors", "name suggests a sensor"),
    (r"battery|pcb|board|computer|nuc|jetson|electronic|driver|controller", "electronics", "name suggests electronics"),
    (r"gripper|finger|hand|claw|thumb|palm|jaw_grip", "gripper", "name suggests a gripper or hand"),
    (r"motor|actuator|servo|rotor", "actuators", "name suggests an actuator body"),
    (r"skin|cover|shell|face_mask", "skin", "name suggests a cover"),
    (r"screw|bolt|nut|washer|bearing", "fasteners", "name suggests hardware"),
    (r"base|pelvis|torso|trunk|chest|waist|body|world|root|mount|frame", "structure", "name suggests the main structure"),
]

GROUPS = {
    "leg": r"hip|knee|ankle|leg|foot|thigh|shin|calf|toe",
    "arm": r"shoulder|elbow|wrist|arm|forearm",
    "head": r"neck|head|eye|jaw|brow|lip|mouth|eyelid|cheek|nose",
    "waist": r"waist|torso|trunk|spine|chest",
    "gripper": r"gripper|finger|hand|thumb|claw",
}


def label(name: str, taken: set[str]) -> str:
    s = re.sub(r"[^a-z0-9_]+", "_", re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()).strip("_")
    s = re.sub(r"_+", "_", s) or "unnamed"
    if not s[0].isalpha():
        s = "p_" + s
    out, k = s, 2
    while out in taken:
        out, k = f"{s}_{k}", k + 1
    taken.add(out)
    return out


def side_of(name: str, y_mm: float) -> tuple[str, str]:
    n = name.lower()
    if re.search(r"(^|[_\-\s])(left|l)([_\-\s]|$)|left", n):
        return "left", "name"
    if re.search(r"(^|[_\-\s])(right|r)([_\-\s]|$)|right", n):
        return "right", "name"
    if abs(y_mm) > 5:
        return ("left" if y_mm > 0 else "right"), f"position (y = {y_mm:.0f} mm; +Y is the robot's left)"
    return "center", "position on the mid-plane"


def guess_layer(name: str, is_root: bool) -> tuple[str, str, str]:
    for rx, layer, why in LAYER_RULES:
        if re.search(rx, name, re.I):
            return layer, "medium", why
    if is_root:
        return "structure", "medium", "root link"
    return "links", "low", "no hint in the name; default for a moving body"


def guess_morphology(names: list[str]) -> tuple[str, str, str, dict]:
    counts = {g: sum(1 for n in names if re.search(rx, n, re.I)) for g, rx in GROUPS.items()}
    sides = {g: {s for n in names if re.search(rx, n, re.I) for s in ("left", "right") if side_of(n, 0)[0] == s}
             for g, rx in GROUPS.items()}
    legs, arms, head = counts["leg"] >= 4 and len(sides["leg"]) == 2, counts["arm"] >= 2, counts["head"] > 0
    if legs and arms and (head or counts["waist"]):
        return "humanoid", "medium", "two legs, arms and a waist/torso or head joint", counts
    if legs and arms:
        return "biped_arms", "medium", "two legs and arms, no torso or head joints", counts
    if legs:
        return "biped", "medium", "two legs, no arm joints", counts
    if head and not counts["arm"]:
        return "head", "medium", "face/neck joints only", counts
    if counts["arm"] and len(sides["arm"]) == 2:
        return "bimanual", "medium", "arm joints on both sides", counts
    if counts["arm"]:
        return "arm", "medium", "arm joints on one side only", counts
    return "arm", "low", "no legs, arms or face found; default", counts


# ------------------------------------------------------------------ actuators

def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def catalog_keys(a: dict) -> list[str]:
    keys = {_norm(a["id"]), _norm(a["id"].split("-", 1)[-1])}
    for tok in re.split(r"[\s(),]+", a.get("model", "")):
        t = _norm(tok)
        if len(t) >= 4 and re.search(r"\d", t) and re.search(r"[a-z]", t):
            keys.add(t)
    return sorted(k for k in keys if len(k) >= 4)


def match_actuator(hints: list[str], effort: float | None, velocity: float | None, catalog: list[dict]) -> dict:
    text = _norm(" ".join(hints))
    if text:
        for a in catalog:
            for k in catalog_keys(a):
                if k in text:
                    return {"actuator": a["id"], "by": "name", "confidence": "high", "key": k}
    if effort:
        cands = []
        for a in catalog:
            pk = a.get("peak_torque_nm")
            if not pk:
                continue
            rel = abs(pk - effort) / effort
            if rel <= 0.10:
                spd = a.get("rated_speed_rpm")
                if velocity and spd and abs(spd * 2 * math.pi / 60 - velocity) / velocity > 0.30:
                    continue
                cands.append((rel, a["id"]))
        cands.sort()
        if len(cands) == 1:
            return {"actuator": cands[0][1], "by": "specs", "confidence": "medium",
                    "key": f"peak torque within {cands[0][0] * 100:.0f} % of the source's {effort:g} N·m"}
        near = sorted(catalog, key=lambda a: abs((a.get("peak_torque_nm") or 1e9) - effort))[:3]
        return {"actuator": None, "by": None,
                "candidates": [{"id": a["id"], "peak_torque_nm": a.get("peak_torque_nm")} for a in near],
                "why": "several catalog actuators fit" if cands else "no catalog actuator within 10 % of the source's torque"}
    return {"actuator": None, "by": None, "why": "the source gives no torque limit or product name"}


# ------------------------------------------------------------------ geometry

def _geom_points(g, root: Path) -> np.ndarray | None:
    if g.verts is not None:
        return g.verts
    if g.kind == "mesh" and g.mesh:
        v, _, err = meshmod.read_vertices(root / g.mesh)
        return None if err else v * np.asarray(g.scale)
    s = g.size
    if g.kind == "box" and len(s) >= 3:
        hx, hy, hz = s[:3]
        return np.array([[x, y, z] for x in (-hx, hx) for y in (-hy, hy) for z in (-hz, hz)])
    if g.kind in ("cylinder", "capsule") and len(s) >= 2:
        r, h = s[0], s[1] / 2
        return np.array([[x, y, z] for x in (-r, r) for y in (-r, r) for z in (-h, h)])
    if g.kind == "sphere" and s:
        r = s[0]
        return np.array([[x, y, z] for x in (-r, r) for y in (-r, r) for z in (-r, r)])
    return None


def world_bbox(model: Model, frames: dict, root: Path) -> tuple[np.ndarray | None, int, int]:
    pts, used, missed = [], 0, 0
    for name, link in model.links.items():
        if name not in frames:
            continue
        vis = [g for g in link.geoms if g.role == "visual"] or link.geoms
        for g in vis:
            p = _geom_points(g, root)
            if p is None or not len(p):
                missed += 1
                continue
            T = frames[name] @ g.T
            pts.append(p @ T[:3, :3].T + T[:3, 3])
            used += 1
    if not pts:
        return None, used, missed
    allp = np.vstack(pts)
    return np.vstack([allp.min(0), allp.max(0)]), used, missed


# ------------------------------------------------------------------ main conversion

def r6(v) -> list[float]:
    return [float(round(x, 6)) + 0.0 for x in v]


def convert(model: Model, *, robot_id: str, name: str | None, src_root: Path, provenance: dict,
            catalog: list[dict], asset_prefix: str, morphology: str | None = None, bom_items: list[dict] | None = None,
            floating: bool | None = None) -> tuple[dict, dict]:
    report = {"parts": [], "joints": [], "actuators": {"matched": [], "unmatched": []}, "gaps": [],
              "unread": list(model.unread), "notes": list(model.notes)}
    # drop an empty "world" link (fixed-base URDFs bolt the robot to it)
    fixed_to_world = False
    root = model.root or model.find_root()
    w = model.links.get(root)
    if w is not None and not w.geoms and not w.mass and root.lower() == "world":
        kids = [j for j in model.joints if j.parent == root]
        if len(kids) == 1:
            model.joints.remove(kids[0])
            del model.links[root]
            root = model.root = kids[0].child
            fixed_to_world = True
            report["notes"].append(f"link 'world' dropped; {root} is the root and was fixed to the world ({kids[0].name})")
    frames = model.world_frames()
    unreached = [n for n in model.links if n not in frames]
    if unreached:
        report["unread"].append(f"links not connected to the root {root}: {unreached} (left out)")

    taken: set[str] = set()
    lab = {n: label(n, taken) for n in model.links if n in frames}
    jtaken: set[str] = set()
    jlab = {j.name: label(j.name, jtaken) for j in model.joints}

    # morphology and floating base
    morph, mconf, mwhy, counts = guess_morphology([j.name for j in model.joints] + list(model.links))
    if morphology:
        morph, mconf, mwhy = morphology, "given", "set with --morphology"
    report["morphology"] = {"value": morph, "confidence": mconf, "reason": mwhy, "keyword_counts": counts}
    if floating is None:
        floating = model.floating or (not fixed_to_world and morph in ("biped", "biped_arms", "humanoid"))
    report["floating_base"] = {"value": bool(floating), "reason": "free joint in the MJCF" if model.floating else
                               ("fixed to 'world' in the URDF" if fixed_to_world else f"guessed from the morphology ({morph})")}

    # which joint moves each link (for actuator parts' `drives`)
    moved_by = {j.child: j for j in model.joints if j.type not in ("fixed",)}

    parts = []
    for n, link in model.links.items():
        if n not in frames:
            continue
        T = frames[n]
        y_mm = float(T[1, 3]) * 1000
        side, side_why = side_of(n, y_mm)
        layer, conf, why = guess_layer(n, n == root)
        p = {"label": lab[n], "name": n, "layer": layer, "side": side,
             "source": {"file": model.file, "original_label": n}}
        if layer == "actuators":
            j = moved_by.get(n)
            if j and j.name in jlab:
                p["drives"] = jlab[j.name]
            else:
                layer, conf, why = "links", "low", why + ", but no joint moves it: kept on links"
                p["layer"] = layer
        if link.mass is not None and link.mass > 0:
            p["mass_kg"] = round(link.mass, 6)
        elif not link.virtual:
            report["gaps"].append(f"part {lab[n]}: no mass in the source")
        meshes = sorted({g.mesh or g.mesh_ref for g in link.geoms if g.kind == "mesh" and (g.mesh or g.mesh_ref)})
        parts.append(p)
        report["parts"].append({
            "label": lab[n], "original": n, "layer": layer, "layer_confidence": conf, "layer_reason": why,
            "side": side, "side_reason": side_why, "mass_kg": link.mass, "com_m": link.com, "inertia_kg_m2": link.inertia,
            "inertia_frame_rpy": link.inertia_frame_rpy, "frame_origin_mm": r6(T[:3, 3] * 1000),
            "meshes": meshes, "virtual": link.virtual,
        })
        if link.virtual:
            report["notes"].append(f"part {lab[n]} is a virtual link added by the importer (no geometry, no mass)")

    # actuators: by joint
    act_by_joint: dict[str, list] = {}
    for a in model.actuators:
        if a.joint:
            act_by_joint.setdefault(a.joint, []).append(a)

    joints = []
    for j in model.joints:
        if j.parent not in lab or j.child not in lab:
            continue
        if j.type in ("floating", "planar", "ball", "free"):
            report["unread"].append(f"joint {j.name}: type {j.type} has no spec equivalent; left out")
            continue
        T = frames[j.child]
        origin = T @ np.array([*j.anchor, 1.0])
        axis = T[:3, :3] @ np.asarray(j.axis, dtype=float)
        nrm = np.linalg.norm(axis)
        axis = axis / nrm if nrm else axis
        jt = "revolute" if j.type == "continuous" else j.type
        sj = {"name": jlab[j.name], "type": jt, "parent": lab[j.parent], "child": lab[j.child],
              "axis": r6(axis if jt != "fixed" else (1.0, 0.0, 0.0)), "origin_mm": [round(float(x) * 1000, 3) + 0.0 for x in origin[:3]]}
        if jt == "revolute":
            if j.lower is not None and j.upper is not None:
                sj["limits_deg"] = [round(math.degrees(j.lower), 3), round(math.degrees(j.upper), 3)]
            else:
                report["gaps"].append(f"joint {jlab[j.name]}: no limits in the source ({j.type})")
        elif jt == "prismatic":
            if j.lower is not None and j.upper is not None:
                sj["limits_mm"] = [round(j.lower * 1000, 3), round(j.upper * 1000, 3)]
            else:
                report["gaps"].append(f"joint {jlab[j.name]}: no travel limits in the source")
        if j.mimic:
            leader = jlab.get(j.mimic["joint"])
            if leader is None:
                report["unread"].append(f"joint {j.name}: mimics {j.mimic['joint']!r}, which is not a joint")
            else:
                off = j.mimic.get("offset", 0.0)
                off = math.degrees(off) if jt == "revolute" else off * 1000
                sj["mimic"] = {"joint": leader, "ratio": j.mimic["multiplier"], "offset": round(off, 6)}
        rj = {"name": sj["name"], "original": j.name, "source_type": j.type, "effort": j.effort, "velocity": j.velocity}
        if jt in ("revolute", "prismatic") and not j.mimic:
            acts = act_by_joint.get(j.name, [])
            hints = [h for a in acts for h in a.hints]
            eff = j.effort if j.effort else next((a.effort for a in acts if a.effort), None)
            if j.effort == 0 and eff is None:
                report["notes"].append(f"joint {sj['name']}: effort 0 in the source, read as 'not set'")
            # the catalog is rotary (N·m): a prismatic joint's force (N) is only matched by product name
            m = match_actuator(hints, eff if jt == "revolute" else None, j.velocity, catalog)
            entry = {"joint": sj["name"], "source_effort": eff, "source_velocity": j.velocity,
                     "source_actuators": [{"name": a.name, "kind": a.kind, "effort": a.effort} for a in acts], **m}
            if m["actuator"]:
                sj["actuator"] = m["actuator"]
                report["actuators"]["matched"].append(entry)
            else:
                report["actuators"]["unmatched"].append(entry)
            if eff is None:
                report["gaps"].append(f"joint {sj['name']}: no torque/force limit in the source")
        joints.append(sj)
        report["joints"].append(rj)
    if any(j.mimic for j in model.joints):
        report["notes"].append("mimic joints copied from the source; they get no actuator of their own")

    # BOM mentions of catalog actuators
    if bom_items:
        hits = []
        for it in bom_items:
            txt = " ".join(str(it.get(k, "")) for k in ("item", "part_number", "supplier"))
            m = match_actuator([txt], None, None, catalog)
            if m["actuator"]:
                hits.append({"bom_line": it.get("line"), "item": it.get("item"), "qty": it.get("qty"), "actuator": m["actuator"]})
        report["actuators"]["bom_mentions"] = hits

    # height and mass
    bbox, used, missed = world_bbox(model, frames, src_root)
    req = {}
    if bbox is not None:
        lo, hi = bbox * 1000
        req["height_mm"] = round(float(hi[2] - lo[2]) if floating else float(hi[2]), 1)
        report["geometry"] = {"bbox_mm": [r6(lo), r6(hi)], "geoms_used": used, "geoms_not_read": missed,
                              "height_rule": "max z − min z of the visual geometry at the zero pose" if floating
                              else "max z above the root frame at the zero pose"}
        if missed:
            report["gaps"].append(f"height: {missed} geoms could not be read; height may be low")
    else:
        report["gaps"].append("height: no readable geometry")
    masses = [l.mass for n, l in model.links.items() if n in frames and not l.virtual]
    est = {}
    if masses and all(m is not None for m in masses):
        est["total_mass_kg"] = round(sum(masses), 3)
        est["notes"] = "Sum of the link masses in the source; not checked."
    else:
        report["gaps"].append("total mass: some links have no mass")

    src = provenance["source_url"]
    commit = provenance.get("commit", "")
    spec = {
        "spec_version": "0.2",
        "id": robot_id,
        "name": name or model.name or robot_id,
        "morphology": morph,
        "summary": f"Imported from {src.split('://')[-1]}"[:110] + f" ({len(parts)} parts, {len(joints)} joints).",
        "description": (f"Imported by importer/import.py from {model.file} ({model.fmt.upper()}) at {commit[:12]}. "
                        f"Layers, sides and morphology are guesses (see import_report.json). Joints are in the root "
                        f"frame ({lab[root]}) at the source's zero pose."),
        "requirements": req,
        "parts": parts,
        "joints": joints,
        "assets": {"cad_module": f"{asset_prefix}/{model.file}", model.fmt: f"{asset_prefix}/{model.file}"},
        "provenance": provenance,
    }
    if est:
        spec["estimates"] = est
    report["gaps"].append("assets.cad_module: imported designs have no build123d module; it points at the source description")
    if not any(p["layer"] == "actuators" for p in parts):
        report["notes"].append("no separate actuator parts in the source (Daedalus labels them actuator_<joint>); none were invented")
    return spec, report


def cross_check(spec: dict, catalog_ids: set[str]) -> list[str]:
    """The cross-reference checks of spec/validate.py, for a spec outside spec/examples/."""
    errs = []
    labels = [p["label"] for p in spec.get("parts", [])]
    names = [j["name"] for j in spec.get("joints", [])]
    if len(labels) != len(set(labels)):
        errs.append("duplicate part labels")
    if len(names) != len(set(names)):
        errs.append("duplicate joint names")
    for j in spec.get("joints", []):
        for end in ("parent", "child"):
            if j.get(end) not in labels:
                errs.append(f"joint {j['name']} {end} '{j.get(end)}' is not a part label")
        if "actuator" in j and j["actuator"] not in catalog_ids:
            errs.append(f"joint {j['name']} uses unknown actuator '{j['actuator']}'")
        if j.get("type") == "prismatic" and "limits_deg" in j:
            errs.append(f"prismatic joint {j['name']} must use limits_mm")
        if j.get("type") == "revolute" and "limits_mm" in j:
            errs.append(f"revolute joint {j['name']} must use limits_deg")
        if "mimic" in j and j["mimic"]["joint"] not in names:
            errs.append(f"joint {j['name']} mimics unknown joint '{j['mimic']['joint']}'")
    for p in spec.get("parts", []):
        if "drives" in p and p["drives"] not in names:
            errs.append(f"part {p['label']} drives unknown joint '{p['drives']}'")
        if p.get("layer") == "actuators" and "drives" not in p:
            errs.append(f"actuator part {p['label']} has no 'drives' joint")
    return errs
