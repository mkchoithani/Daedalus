"""MuJoCo load, joint sweep (limits the geometry allows), hold / stand, and model mass, via sim/checks.py.

sim/checks.py is imported unmodified; its `load` is pointed at this design's MJCF instead of sim/<id>/.
The MJCF comes from --mjcf, else the spec's assets.mjcf, else sim/<id>/ when the spec is spec/examples/<id>.
"""
from __future__ import annotations

import importlib.util
import math
from pathlib import Path

from common import REPO, finding, rel, resolve_asset
from checks import Context, Skip

CHECKS = ("sim_load", "sim_sweep", "sim_hold", "sim_stand", "sim_model")
_simchecks = None


def simchecks():
    global _simchecks
    if _simchecks is None:
        try:
            import mujoco  # noqa: F401
        except ImportError:
            raise Skip("MuJoCo is not installed (run with `uv run`, which installs it)")
        spec = importlib.util.spec_from_file_location("daedalus_sim_checks", REPO / "sim" / "checks.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _simchecks = mod
    return _simchecks


def find_model(ctx: Context) -> tuple[Path, Path] | None:
    """(scene with floor, robot-only MJCF) for this spec, or None."""
    if ctx.opts.get("mjcf"):
        p = Path(ctx.opts["mjcf"]).resolve()
    else:
        p = resolve_asset(ctx.spec_path, ctx.spec.get("assets", {}).get("mjcf"))
        rid = ctx.spec.get("id")
        if p is None and rel(ctx.spec_path) == f"spec/examples/{rid}.robot.json" and (REPO / "sim" / rid / "scene.xml").exists():
            return REPO / "sim" / rid / "scene.xml", REPO / "sim" / rid / f"{rid}.xml"
    if p is None or not p.exists():
        return None
    if p.name == "scene.xml":
        robot = next((q for q in p.parent.glob("*.xml") if q.name != "scene.xml"), p)
        return p, robot
    scene = p.parent / "scene.xml"
    return (scene if scene.exists() else p), p


def run(ctx: Context) -> list[dict]:
    model = find_model(ctx)
    if model is None:
        raise Skip("no MuJoCo model for this design (no assets.mjcf, no sim/<id>/; build one with sim/build.py)")
    scene, robot = model
    sc = simchecks()
    import mujoco
    scene_path, robot_path = scene, robot

    def _load(robot_id, scene=True):
        return mujoco.MjModel.from_xml_path(str(scene_path if scene else robot_path))
    sc.load = _load
    ctx.log.append(("sim", f"model {rel(scene)}"))
    out: list[dict] = []
    spec_joints = {j["name"]: (i, j) for i, j in enumerate(ctx.spec.get("joints", []))}

    try:
        m0 = sc.load("x")
    except Exception as e:  # MuJoCo raises ValueError with the compiler message
        return [finding("sim-load", "error", "simulation", "spec", "/assets/mjcf",
                        "The simulation model of this robot doesn't load in MuJoCo, so it can't be simulated or "
                        "trained.", "sim_load", details=str(e).splitlines()[0][:300])]
    # sim/checks.py's sweep, hold and stand drive the home key with position servos, as sim/build.py writes them.
    # A model from elsewhere (torque motors, no home key) only gets the load and mass checks.
    position = all(int(m0.actuator_biastype[a]) == int(mujoco.mjtBias.mjBIAS_AFFINE) for a in range(m0.nu))
    native = m0.nkey >= 1 and m0.nu > 0 and position
    if native:
        load = sc.check_load("x")
    else:
        d0 = mujoco.MjData(m0)
        mujoco.mj_forward(m0, d0)
        load = {"ok": sc._healthy(d0), "floating_base": sc._floating(m0), "contacts_at_home": 0}
        why = ("it has no 'home' pose" if m0.nkey < 1 else "its motors are " + ("missing" if m0.nu == 0 else
               "torque motors, not position servos"))
        out.append(finding("sim-model-not-daedalus", "info", "simulation", "spec", "/assets/mjcf",
                           f"The simulation model came with the design and {why}, so only the load and weight checks "
                           f"ran; the joint-range, hold and stand tests need a model built by Daedalus (sim/build.py).",
                           "sim_model", details=f"{m0.nu} actuators, {m0.nkey} keyframes"))
    if not load["ok"]:
        out.append(finding("sim-load", "error", "simulation", "spec", "/assets/mjcf",
                           "The simulation model loads but its state blows up (NaN) in the very first step.", "sim_load"))
        return out

    # Is the model built from this spec? Compare joint ranges.
    m = sc.load("x", scene=False)
    stale = []
    for name, jid, adr, (lo, hi) in sc._joints(m):
        if name not in spec_joints:
            stale.append(f"{name} not in spec")
            continue
        j = spec_joints[name][1]
        hinge = int(m.jnt_type[jid]) == sc.HINGE
        lim = j.get("limits_deg" if hinge else "limits_mm")
        if lim and m.jnt_limited[jid]:
            got = [math.degrees(lo), math.degrees(hi)] if hinge else [lo * 1000, hi * 1000]
            if any(abs(a - b) > 0.5 for a, b in zip(got, lim)):
                stale.append(f"{name} range {[round(x, 1) for x in got]} vs spec {lim}")
    if stale:
        out.append(finding("sim-model-stale", "info", "simulation", "spec", "/assets/mjcf",
                           "The simulation model was built from an older version of this design, so the simulation "
                           "results below may not match it. Rebuild it with sim/build.py.", "sim_model",
                           value=len(stale), limit=0, details="; ".join(stale[:10])))
    stale_joints = {s.split()[0] for s in stale}

    if load.get("contacts_at_home", 0) > 0:
        out.append(finding("sim-contacts-at-home", "warning", "collision", "spec", "/parts",
                           f"In the pose it is built in, {load['contacts_at_home']} pairs of parts already touch or "
                           f"overlap in the simulator. Parts that overlap can't both be printed and assembled.",
                           "sim_load", value=load["contacts_at_home"], limit=0))

    if native and not ctx.opts.get("quick"):
        sw = sc.check_sweep("x")
        if not (sw["kinematic_ok"] and sw["dynamic_ok"]):
            out.append(finding("sim-sweep-unstable", "error", "simulation", "spec", "/joints",
                               "Moving the joints through their ranges makes the simulation blow up (NaN). Usually a "
                               "part with almost no mass or inertia, or parts jammed into each other.", "sim_sweep"))
        if sw["warnings"]:
            out.append(finding("sim-sweep-warnings", "warning", "simulation", "spec", "/joints",
                               "MuJoCo reported problems while moving the joints.", "sim_sweep",
                               details=", ".join(f"{k}×{v}" for k, v in sw["warnings"].items())))
        for name, v in sw.get("blocked", {}).items():
            if name not in spec_joints or name in stale_joints:
                continue
            i, j = spec_joints[name]
            (lo, hi), (qlo, qhi) = v["range"], v["reached"]
            hinge = j.get("type") == "revolute"
            key, unit = ("limits_deg", "deg") if hinge else ("limits_mm", "mm")
            new_lo = lo if abs(qlo) >= 0.9 * abs(lo) else math.ceil(qlo)
            new_hi = hi if abs(qhi) >= 0.9 * abs(hi) else math.floor(qhi)
            before = j.get(key)
            if not before:
                continue
            after = [before[0] if new_lo == lo else new_lo, before[1] if new_hi == hi else new_hi]
            short = [f"{'minimum' if s == 0 else 'maximum'} {r:g} {unit} (stops at {q:g})"
                     for s, (r, q) in enumerate(((lo, qlo), (hi, qhi))) if abs(r) > 1e-6 and abs(q) < 0.9 * abs(r)]
            out.append(finding(f"sim-limit-{name}", "warning", "kinematics", "joint", name,
                               f"Joint '{name}' can't reach its full range: in the simulator its parts run into each "
                               f"other before the {' and '.join(short)}. Either the range is wider than the parts "
                               f"allow, or the parts need reshaping. Narrowing the range to what the parts allow is safe.",
                               "sim_sweep", field=f"/joints/{i}/{key}", before=before, after=after,
                               value=qlo if new_lo != lo else qhi, limit=lo if new_lo != lo else hi, unit=unit,
                               details=f"range {v['range']}, reached {v['reached']} with gravity off and self-collision on"))

    if not native:
        pass
    elif load["floating_base"]:
        if not ctx.opts.get("quick"):
            st = sc.check_stand("x")
            a = st["at_generated_gains"]
            if not st["ok"]:
                out.append(finding("sim-stand", "error", "simulation", "spec", "/",
                                   f"The robot can't stand still on flat ground in the simulator: over "
                                   f"{st['seconds']:g} s its body drops from {a['height_start_m']} m to "
                                   f"{a['height_end_m']} m and tilts {a['tilt_deg']}°. Usually the centre of mass is "
                                   f"outside the feet or the motors are too weak.", "sim_stand",
                                   value=a["tilt_deg"], limit=sc.STAND_MAX_TILT_DEG, unit="deg tilt"))
            else:
                worst = max(a["peak_force_fraction_of_limit"].items(), key=lambda kv: kv[1], default=None)
                if worst and worst[1] > 0.67:
                    out.append(finding(f"sim-stand-effort-{worst[0]}", "warning", "actuator", "joint", worst[0],
                                       f"Just standing uses {worst[1]:.0%} of the motor force at joint '{worst[0]}', "
                                       f"leaving little for walking or recovering a push.", "sim_stand",
                                       value=worst[1], limit=0.67, unit="fraction of force limit"))
    else:
        h = sc.check_hold("x")
        if not h["ok"]:
            worst = max(h["drift"].items(), key=lambda kv: abs(kv[1]))
            out.append(finding("sim-hold", "error", "simulation", "joint", worst[0],
                               f"Held still in its built pose, the robot sags under its own weight in the simulator: "
                               f"joint '{worst[0]}' drifts {abs(worst[1]):g}° in {h['seconds']:g} s (more than "
                               f"{h['threshold_deg']:g}°). The motors are too weak or the gains too low.", "sim_hold",
                               value=h["max_drift_deg"], limit=h["threshold_deg"], unit="deg"))

    # Model mass vs the spec's estimate.
    total = float(sum(m.body_mass))
    est = (ctx.spec.get("estimates") or {}).get("total_mass_kg")
    if est and abs(total / est - 1) > 0.15:
        out.append(finding("sim-mass-vs-estimate", "info", "mass", "spec", "/estimates/total_mass_kg",
                           f"The simulation model weighs {total:.2f} kg but the design's estimate is {est:g} kg "
                           f"({(total / est - 1) * 100:+.0f} %). One of them is missing parts or uses wrong masses.",
                           "sim_model", value=total, limit=est, unit="kg"))
    return out
