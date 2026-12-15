"""URDF reader: links, joints, axes, limits, masses, inertias, meshes, transmissions, mimic."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

from .model import Actuator, Geom, Joint, Link, Model, make_T, rpy_to_matrix


def _floats(s: str | None, n: int, default=0.0) -> tuple:
    if not s:
        return tuple([default] * n)
    v = [float(x) for x in s.split()]
    return tuple(v + [default] * (n - len(v)))[:n]


def _origin(el) -> np.ndarray:
    o = el.find("origin") if el is not None else None
    if o is None:
        return np.eye(4)
    return make_T(rpy_to_matrix(*_floats(o.get("rpy"), 3)), _floats(o.get("xyz"), 3))


def resolve_mesh(ref: str, urdf_path: Path, root: Path) -> str | None:
    """Map a mesh reference (package://pkg/..., file://..., relative) to a path under root."""
    candidates: list[Path] = []
    if ref.startswith("package://"):
        pkg, _, rest = ref[len("package://"):].partition("/")
        for px in root.rglob("package.xml"):
            m = re.search(r"<name>\s*([^<\s]+)\s*</name>", px.read_text(errors="replace"))
            if m and m.group(1) == pkg:
                candidates.append(px.parent / rest)
        candidates += [d / rest for d in root.rglob(pkg) if d.is_dir()]
        candidates.append(root / rest)
        if root.name == pkg:
            candidates.append(root / rest)
    elif ref.startswith("file://"):
        candidates.append(Path(ref[len("file://"):]))
    else:
        candidates.append(urdf_path.parent / ref)
    for c in candidates:
        try:
            if c.is_file() and c.resolve().is_relative_to(root.resolve()):
                return c.resolve().relative_to(root.resolve()).as_posix()
        except OSError:
            continue
    base = Path(ref).name  # last resort: unique basename anywhere in the source
    hits = [p for p in root.rglob(base) if p.is_file()]
    if len(hits) == 1:
        return hits[0].resolve().relative_to(root.resolve()).as_posix()
    return None


def _geoms(link_el, role: str, urdf_path: Path, root: Path, unread: list[str], link: str) -> list[Geom]:
    out = []
    for g in link_el.findall(role):
        T = _origin(g)
        geo = g.find("geometry")
        if geo is None or len(geo) == 0:
            unread.append(f"link {link}: {role} without geometry")
            continue
        shape = geo[0]
        if shape.tag == "mesh":
            ref = shape.get("filename", "")
            path = resolve_mesh(ref, urdf_path, root)
            if path is None:
                unread.append(f"link {link}: {role} mesh {ref!r} not found in the source")
            out.append(Geom("mesh", T, path, ref, _floats(shape.get("scale"), 3, 1.0), role=role))
        elif shape.tag == "box":
            out.append(Geom("box", T, size=tuple(x / 2 for x in _floats(shape.get("size"), 3)), role=role))
        elif shape.tag == "cylinder":
            out.append(Geom("cylinder", T, size=(float(shape.get("radius", 0)), float(shape.get("length", 0)) / 2), role=role))
        elif shape.tag == "sphere":
            out.append(Geom("sphere", T, size=(float(shape.get("radius", 0)),), role=role))
        else:
            unread.append(f"link {link}: {role} geometry <{shape.tag}> not supported")
    return out


def read(path: Path, root: Path) -> Model:
    text = path.read_text(errors="replace")
    rel = path.resolve().relative_to(root.resolve()).as_posix()
    if "xmlns:xacro" in text or "<xacro:" in text:
        m = Model(path.stem, "urdf", rel)
        m.unread.append(f"{rel} is xacro: expand it to plain URDF first (xacro {path.name} > robot.urdf), then import")
        return m
    tree = ET.fromstring(text)
    m = Model(tree.get("name") or path.stem, "urdf", rel)
    for l in tree.findall("link"):
        link = Link(l.get("name"))
        inert = l.find("inertial")
        if inert is not None:
            mass = inert.find("mass")
            link.mass = float(mass.get("value")) if mass is not None else None
            o = inert.find("origin")
            link.com = _floats(o.get("xyz") if o is not None else None, 3)
            rpy = _floats(o.get("rpy") if o is not None else None, 3)
            link.inertia_frame_rpy = rpy if any(rpy) else None
            i = inert.find("inertia")
            if i is not None:
                link.inertia = [float(i.get(k, 0)) for k in ("ixx", "ixy", "ixz", "iyy", "iyz", "izz")]
        link.geoms = _geoms(l, "visual", path, root, m.unread, link.name) + _geoms(l, "collision", path, root, m.unread, link.name)
        m.links[link.name] = link
    for j in tree.findall("joint"):
        jt = j.get("type")
        parent, child = j.find("parent").get("link"), j.find("child").get("link")
        joint = Joint(j.get("name"), jt, parent, child, _origin(j))
        ax = j.find("axis")
        if jt in ("revolute", "continuous", "prismatic", "planar"):
            joint.axis = _floats(ax.get("xyz"), 3) if ax is not None else (1.0, 0.0, 0.0)
        lim = j.find("limit")
        if lim is not None:
            if jt in ("revolute", "prismatic"):
                joint.lower = float(lim.get("lower", 0))
                joint.upper = float(lim.get("upper", 0))
            joint.effort = float(lim.get("effort")) if lim.get("effort") is not None else None
            joint.velocity = float(lim.get("velocity")) if lim.get("velocity") is not None else None
        elif jt in ("revolute", "prismatic"):
            m.unread.append(f"joint {joint.name}: {jt} without <limit> (URDF requires one)")
        mi = j.find("mimic")
        if mi is not None:
            joint.mimic = {"joint": mi.get("joint"), "multiplier": float(mi.get("multiplier", 1)),
                           "offset": float(mi.get("offset", 0))}
        for tag in ("dynamics", "safety_controller", "calibration"):
            if j.find(tag) is not None:
                m.notes.append(f"joint {joint.name}: <{tag}> kept in the report only")
        if jt in ("floating", "planar"):
            m.unread.append(f"joint {joint.name}: type {jt} has no equivalent in the spec")
        m.joints.append(joint)
    for t in tree.findall("transmission"):
        jn = t.find("joint")
        act = t.find("actuator")
        hints = [x for x in (t.get("name"), act.get("name") if act is not None else None) if x]
        red = act.find("mechanicalReduction") if act is not None else None
        if red is not None and red.text:
            hints.append(f"reduction {red.text.strip()}")
        m.actuators.append(Actuator(act.get("name") if act is not None else t.get("name"),
                                    jn.get("name") if jn is not None else None, "transmission", hints=hints))
    for tag in ("gazebo", "ros2_control"):
        if tree.find(tag) is not None:
            m.notes.append(f"<{tag}> blocks ignored")
    if m.links:
        m.root = m.find_root()
        # A plain URDF does not say whether the base floats; the converter decides from the morphology.
        m.floating = False
    return m
