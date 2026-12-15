"""Mesh reader: STL (binary/ASCII) and OBJ vertices, bounding box, triangle count, closed-mesh volume.
Other formats (DAE, PLY, GLB, 3MF) are listed as not read."""
from __future__ import annotations

import struct
from pathlib import Path

import numpy as np


def read_vertices(path: Path) -> tuple[np.ndarray | None, np.ndarray | None, str | None]:
    """(vertices Nx3, triangles Mx3x3 or None, error). Units as stored in the file."""
    ext = path.suffix.lower()
    try:
        if ext == ".stl":
            data = path.read_bytes()
            if len(data) >= 84:
                n = struct.unpack_from("<I", data, 80)[0]
                if 84 + 50 * n == len(data):
                    rec = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]),
                                        count=n, offset=84)
                    tris = rec["v"].astype(float)
                    return tris.reshape(-1, 3), tris, None
            txt = data.decode("ascii", errors="replace")
            vs = [list(map(float, line.split()[1:4])) for line in txt.splitlines() if line.strip().startswith("vertex")]
            if not vs:
                return None, None, "STL: no vertices"
            v = np.array(vs)
            return v, v[: len(v) // 3 * 3].reshape(-1, 3, 3), None
        if ext == ".obj":
            vs, faces = [], []
            for line in path.read_text(errors="replace").splitlines():
                if line.startswith("v "):
                    vs.append(list(map(float, line.split()[1:4])))
                elif line.startswith("f "):
                    idx = [int(t.split("/")[0]) for t in line.split()[1:]]
                    idx = [i - 1 if i > 0 else len(vs) + i for i in idx]
                    faces += [(idx[0], idx[k], idx[k + 1]) for k in range(1, len(idx) - 1)]
            v = np.array(vs)
            tris = v[np.array(faces)] if faces else None
            return v, tris, None
    except (OSError, ValueError, struct.error, IndexError) as e:
        return None, None, f"{ext}: {e}"
    return None, None, f"{ext} meshes are not read yet"


def summary(path: Path) -> dict:
    v, tris, err = read_vertices(path)
    if err:
        return {"read": False, "error": err}
    out = {"read": True, "vertices": int(len(v)), "bbox_min": v.min(0).round(6).tolist(), "bbox_max": v.max(0).round(6).tolist()}
    if tris is not None and len(tris):
        out["triangles"] = int(len(tris))
        vol = float(np.einsum("ij,ij->i", tris[:, 0], np.cross(tris[:, 1], tris[:, 2])).sum() / 6.0)
        out["signed_volume"] = vol  # meaningful only for a closed mesh; units^3 of the file
    ext = float((v.max(0) - v.min(0)).max())
    out["units_guess"] = "m" if ext < 5 else "mm"  # robot parts: > 5 units across is almost surely millimetres
    return out
