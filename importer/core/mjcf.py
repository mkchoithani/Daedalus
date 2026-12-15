"""MJCF reader. MuJoCo compiles the file (defaults, includes, angle units, mesh recentring), then the
compiled model is read back at qpos0, which is the source's zero pose."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .model import Actuator, Geom, Joint, Link, Model, make_T, quat_to_matrix

JNT_TYPES = {0: "free", 1: "ball", 2: "prismatic", 3: "revolute"}


def _T(xpos, xmat) -> np.ndarray:
    return make_T(np.asarray(xmat).reshape(3, 3), xpos)


def read(path: Path, root: Path) -> Model:
    rel = path.resolve().relative_to(root.resolve()).as_posix()
    m = Model(path.stem, "mjcf", rel)
    try:
        import mujoco
    except ImportError:
        m.unread.append("mujoco is not installed: MJCF not read")
        return m
    try:
        mm = mujoco.MjModel.from_xml_path(str(path))
    except Exception as e:  # noqa: BLE001 - MuJoCo raises ValueError with the compiler message
        m.unread.append(f"{rel}: MuJoCo could not compile it ({str(e).splitlines()[0]})")
        return m
    d = mujoco.MjData(mm)
    d.qpos[:] = mm.qpos0
    mujoco.mj_kinematics(mm, d)
    m.name = bytes(mm.names).split(b"\0", 1)[0].decode() or path.stem

    def bname(b: int) -> str:
        return mm.body(b).name or f"body_{b}"

    world_T = {b: _T(d.xpos[b], d.xmat[b]) for b in range(mm.nbody)}
    tops = [b for b in range(1, mm.nbody) if mm.body_parentid[b] == 0]
    if not tops:
        m.unread.append("no bodies under worldbody")
        return m

    def n_desc(b):
        return sum(1 for c in range(1, mm.nbody) if _is_desc(mm, c, b))

    top = max(tops, key=n_desc)
    for b in tops:
        if b != top:
            m.unread.append(f"body {bname(b)} is a separate tree under worldbody (scenery or a second robot): skipped")
    keep = [b for b in range(1, mm.nbody) if _is_desc(mm, b, top)]

    mesh_files = {}
    for k in range(mm.nmesh):
        adr = mm.mesh_pathadr[k]
        if adr >= 0:
            p = mm.paths[adr:].split(b"\0", 1)[0].decode()
            mesh_files[k] = p

    for b in keep:
        name = bname(b)
        link = Link(name, mass=float(mm.body_mass[b]), com=tuple(map(float, mm.body_ipos[b])))
        R = quat_to_matrix(*mm.body_iquat[b])
        I = R @ np.diag(mm.body_inertia[b]) @ R.T
        link.inertia = [float(I[0, 0]), float(I[0, 1]), float(I[0, 2]), float(I[1, 1]), float(I[1, 2]), float(I[2, 2])]
        for g in range(mm.ngeom):
            if mm.geom_bodyid[g] != b:
                continue
            Tg = make_T(quat_to_matrix(*mm.geom_quat[g]), mm.geom_pos[g])
            role = "visual" if (mm.geom_contype[g] == 0 and mm.geom_conaffinity[g] == 0) else "collision"
            gt = int(mm.geom_type[g])
            if gt == int(mujoco.mjtGeom.mjGEOM_MESH):
                k = int(mm.geom_dataid[g])
                va, vn = mm.mesh_vertadr[k], mm.mesh_vertnum[k]
                ref = mesh_files.get(k)
                resolved = _resolve(ref, path, root, mm)
                if ref and resolved is None:
                    m.unread.append(f"body {name}: mesh file {ref!r} not under the source root")
                m_ = Geom("mesh", Tg, resolved, ref, role=role, verts=np.array(mm.mesh_vert[va:va + vn], dtype=float))
                link.geoms.append(m_)
            else:
                kind = {int(mujoco.mjtGeom.mjGEOM_BOX): "box", int(mujoco.mjtGeom.mjGEOM_CYLINDER): "cylinder",
                        int(mujoco.mjtGeom.mjGEOM_SPHERE): "sphere", int(mujoco.mjtGeom.mjGEOM_CAPSULE): "capsule"}.get(gt, "other")
                link.geoms.append(Geom(kind, Tg, size=tuple(map(float, mm.geom_size[g])), role=role))
        m.links[name] = link

        parent_b = int(mm.body_parentid[b])
        T_rel = np.linalg.inv(world_T[parent_b]) @ world_T[b] if b != top else np.eye(4)
        jids = [j for j in range(mm.njnt) if mm.jnt_bodyid[j] == b]
        if b == top:
            for j in jids:
                if mm.jnt_type[j] == 0:
                    m.floating = True
                else:
                    m.unread.append(f"joint {mm.joint(j).name}: on the root body (not a free joint); not represented")
            continue
        prev = bname(parent_b)
        if not jids:
            m.joints.append(Joint(f"{name}_fixed", "fixed", prev, name, T_rel))
            m.notes.append(f"body {name} has no joint: welded to {prev} (joint name {name}_fixed made up by the importer)")
            continue
        real = [j for j in jids if mm.jnt_type[j] in (2, 3)]
        for j in jids:
            if mm.jnt_type[j] in (0, 1):
                m.unread.append(f"joint {mm.joint(j).name or j}: {JNT_TYPES[int(mm.jnt_type[j])]} joint inside the tree; not represented")
        if not real:
            m.joints.append(Joint(f"{name}_fixed", "fixed", prev, name, T_rel))
            continue
        for i, j in enumerate(real):
            last = i == len(real) - 1
            child = name if last else f"{name}_v{i + 1}"
            if not last:
                m.links[child] = Link(child, mass=0.0, virtual=True)
                m.notes.append(f"body {name} has {len(real)} joints: virtual link {child} added between them")
            jt = JNT_TYPES[int(mm.jnt_type[j])]
            J = Joint(mm.joint(j).name or f"joint_{j}", jt, prev, child, T_rel if i == 0 else np.eye(4),
                      axis=tuple(map(float, mm.jnt_axis[j])), anchor=tuple(map(float, mm.jnt_pos[j])))
            qadr = mm.jnt_qposadr[j]
            J.ref = float(mm.qpos0[qadr])
            if mm.jnt_limited[j]:
                J.lower, J.upper = float(mm.jnt_range[j][0]) - J.ref, float(mm.jnt_range[j][1]) - J.ref
                if J.ref:
                    m.notes.append(f"joint {J.name}: ref {J.ref:g} ≠ 0, limits made relative to the zero pose")
            if getattr(mm, "jnt_actfrclimited", None) is not None and mm.jnt_actfrclimited[j]:
                J.effort = float(max(abs(mm.jnt_actfrcrange[j][0]), abs(mm.jnt_actfrcrange[j][1])))
            m.joints.append(J)
            prev = child  # a virtual link sits on the body frame, so later joints use identity transforms

    for a in range(mm.nu):
        an = mm.actuator(a).name or f"actuator_{a}"
        if mm.actuator_trntype[a] != int(mujoco.mjtTrn.mjTRN_JOINT):
            m.unread.append(f"actuator {an}: transmission other than a joint (tendon, site, ...) not read")
            continue
        jn = mm.joint(int(mm.actuator_trnid[a][0])).name
        gear = float(mm.actuator_gear[a][0])
        bias = int(mm.actuator_biastype[a])
        kind = "motor" if bias == 0 else ("position" if mm.actuator_biasprm[a][1] != 0 else "velocity")
        eff = None
        if mm.actuator_forcelimited[a]:
            eff = float(max(abs(x) for x in mm.actuator_forcerange[a])) * abs(gear)
        elif kind == "motor" and mm.actuator_ctrllimited[a]:
            eff = float(max(abs(x) for x in mm.actuator_ctrlrange[a])) * abs(gear)
        act = Actuator(an, jn, kind, effort=eff, hints=[an])
        m.actuators.append(act)
        for J in m.joints:
            if J.name == jn and J.effort is None and eff is not None:
                J.effort = eff
    m.root = bname(top)
    if not m.actuators:
        m.notes.append("no actuators in the MJCF")
    return m


def _is_desc(mm, b: int, top: int) -> bool:
    while b > 0:
        if b == top:
            return True
        b = int(mm.body_parentid[b])
    return False


def _resolve(ref: str | None, mjcf: Path, root: Path, mm) -> str | None:
    if not ref:
        return None
    cands = [Path(ref), mjcf.parent / ref]
    for c in cands:
        if c.is_file():
            try:
                return c.resolve().relative_to(root.resolve()).as_posix()
            except ValueError:
                return None
    # meshdir / assetdir from the compiler: search by name under the source
    hits = [p for p in root.rglob(Path(ref).name) if p.is_file()]
    if len(hits) == 1:
        return hits[0].resolve().relative_to(root.resolve()).as_posix()
    return None
