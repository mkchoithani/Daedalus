"""Intermediate model shared by the URDF and MJCF readers (SI units: m, rad, kg), plus small transform maths."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np


def rpy_to_matrix(r: float, p: float, y: float) -> np.ndarray:
    """URDF fixed-axis roll-pitch-yaw: R = Rz(y) Ry(p) Rx(r)."""
    cr, sr, cp, sp, cy, sy = math.cos(r), math.sin(r), math.cos(p), math.sin(p), math.cos(y), math.sin(y)
    return np.array([
        [cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
        [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
        [-sp, cp * sr, cp * cr],
    ])


def quat_to_matrix(w: float, x: float, y: float, z: float) -> np.ndarray:
    n = math.sqrt(w * w + x * x + y * y + z * z) or 1.0
    w, x, y, z = w / n, x / n, y / n, z / n
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])


def make_T(R: np.ndarray | None = None, t=(0.0, 0.0, 0.0)) -> np.ndarray:
    T = np.eye(4)
    if R is not None:
        T[:3, :3] = R
    T[:3, 3] = t
    return T


@dataclass
class Geom:
    """A visual or collision shape, placed in its link frame."""
    kind: str                       # mesh | box | cylinder | sphere | capsule | other
    T: np.ndarray                   # 4x4 in the link frame
    mesh: str | None = None         # path relative to the source root, when resolved
    mesh_ref: str | None = None     # as written in the source (package://..., relative path)
    scale: tuple = (1.0, 1.0, 1.0)
    size: tuple = ()                # primitive half-extents (m), MuJoCo style: box (hx,hy,hz), cylinder (r, half-length), sphere (r)
    role: str = "visual"            # visual | collision
    verts: np.ndarray | None = None # compiled vertices in the geom frame (m), when the reader has them


@dataclass
class Link:
    name: str
    mass: float | None = None
    com: tuple | None = None        # m, link frame
    inertia: list | None = None     # [ixx, ixy, ixz, iyy, iyz, izz] kg m², about the COM, in the inertial frame
    inertia_frame_rpy: tuple | None = None
    geoms: list[Geom] = field(default_factory=list)
    virtual: bool = False           # created by the importer (several joints in one MJCF body)


@dataclass
class Joint:
    name: str
    type: str                       # revolute | continuous | prismatic | fixed | floating | planar | ball | free
    parent: str
    child: str
    T: np.ndarray                   # child link frame in the parent link frame, at q = 0
    axis: tuple = (1.0, 0.0, 0.0)   # in the child link frame
    anchor: tuple = (0.0, 0.0, 0.0) # joint position in the child link frame (MJCF joint pos; 0 for URDF)
    lower: float | None = None
    upper: float | None = None
    effort: float | None = None
    velocity: float | None = None
    mimic: dict | None = None       # {"joint", "multiplier", "offset"}
    ref: float = 0.0                # MJCF ref: joint value in the source's zero pose


@dataclass
class Actuator:
    name: str
    joint: str | None
    kind: str                       # motor | position | velocity | general | transmission
    effort: float | None = None     # N m or N
    velocity: float | None = None
    hints: list[str] = field(default_factory=list)  # names / types that may identify the product


@dataclass
class Model:
    name: str
    fmt: str                        # urdf | mjcf
    file: str                       # path relative to the source root
    links: dict[str, Link] = field(default_factory=dict)
    joints: list[Joint] = field(default_factory=list)
    actuators: list[Actuator] = field(default_factory=list)
    root: str | None = None
    floating: bool = False
    unread: list[str] = field(default_factory=list)   # things in the file this reader could not use
    notes: list[str] = field(default_factory=list)

    def find_root(self) -> str:
        children = {j.child for j in self.joints}
        roots = [n for n in self.links if n not in children]
        if not roots:
            raise ValueError("no root link (the joint graph has a cycle)")
        if len(roots) > 1:
            self.unread.append(f"several root links {roots}; using {roots[0]}, the others are disconnected")
        return roots[0]

    def world_frames(self) -> dict[str, np.ndarray]:
        """Each link frame in the root link frame, at the source's zero pose (all joints at 0)."""
        root = self.root or self.find_root()
        frames = {root: np.eye(4)}
        by_parent: dict[str, list[Joint]] = {}
        for j in self.joints:
            by_parent.setdefault(j.parent, []).append(j)
        stack = [root]
        while stack:
            p = stack.pop()
            for j in by_parent.get(p, []):
                if j.child in frames:
                    self.unread.append(f"link {j.child} reached twice (closed loop at joint {j.name}); second path ignored")
                    continue
                frames[j.child] = frames[p] @ j.T
                stack.append(j.child)
        return frames
